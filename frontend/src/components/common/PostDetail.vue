<script setup>
import { computed, onMounted, onUnmounted, ref, nextTick, watch } from 'vue'
import { extractTOC, renderMarkdown } from '../../utils/markdown'
import ParticleCanvas from '../effects/ParticleCanvas.vue'

const props = defineProps({
  post: { type: Object, required: true },
  sectionLabel: { type: String, default: '' },
  sectionClass: { type: String, default: '' },
  sectionPath: { type: String, default: '' },
})

const resolvedSectionPath = computed(() => {
  if (props.sectionPath) return props.sectionPath
  const sec = props.post?.section
  if (sec === 'ctf' || sec === 'editing' || sec === 'games') return `/${sec}`
  return '/'
})

const renderedContent = computed(() => renderMarkdown(props.post.content))
const tocItems = computed(() => extractTOC(props.post.content).filter(item => item.level <= 3))
const mobileTocOpen = ref(false)
const activeSlug = ref('')
const showBackToTop = ref(false)
const articleBodyRef = ref(null)

// 图片灯箱状态
const lightbox = ref({
  open: false,
  src: '',
  alt: '',
  zoomed: false,
})
let scrollRaf = 0

// 发布日期只展示年月日，避免原始 ISO 串直接上屏
const formattedDate = computed(() => {
  const v = props.post.published_at
  if (!v) return ''
  const d = new Date(String(v).replace(' ', 'T'))
  if (Number.isNaN(d.getTime())) return String(v).slice(0, 10)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
})

// 阅读进度
const progress = ref(0)

const videoEmbed = computed(() => {
  if (props.post.post_type !== 'video' || !props.post.video_url) return null
  const url = props.post.video_url

  const biliMatch = url.match(/bilibili\.com\/video\/(BV[\w]+)/)
  if (biliMatch) {
    return { type: 'bilibili', src: `https://player.bilibili.com/player.html?bvid=${biliMatch[1]}&high_quality=1` }
  }

  const ytMatch = url.match(/(?:youtube\.com\/watch\?v=|youtu\.be\/)([\w-]+)/)
  if (ytMatch) {
    return { type: 'youtube', src: `https://www.youtube.com/embed/${ytMatch[1]}` }
  }

  const vimeoMatch = url.match(/vimeo\.com\/(\d+)/)
  if (vimeoMatch) {
    return { type: 'vimeo', src: `https://player.vimeo.com/video/${vimeoMatch[1]}` }
  }

  if (/\.(mp4|webm|mov)(\?.*)?$/i.test(url)) {
    return { type: 'video', src: url }
  }

  return null
})

// 代码块 + 阅读进度 + 目录高亮 + 灯箱快捷键
onMounted(() => {
  window.addEventListener('scroll', handleScroll, { passive: true })
  window.addEventListener('keydown', handleKeydown)
  updateScrollState()

  nextTick(() => {
    enhanceCodeBlocks()
    updateActiveHeading()
  })
})

onUnmounted(() => {
  window.removeEventListener('scroll', handleScroll)
  window.removeEventListener('keydown', handleKeydown)
  if (scrollRaf) cancelAnimationFrame(scrollRaf)
  document.body.style.overflow = ''
})

watch(() => props.post.id, () => {
  closeLightbox()
  mobileTocOpen.value = false
  nextTick(() => {
    enhanceCodeBlocks()
    updateScrollState()
  })
})

function handleScroll() {
  if (scrollRaf) return
  scrollRaf = requestAnimationFrame(() => {
    scrollRaf = 0
    updateScrollState()
  })
}

function updateScrollState() {
  const scrollTop = window.scrollY
  const docHeight = document.documentElement.scrollHeight - window.innerHeight
  progress.value = docHeight > 0 ? Math.min(100, (scrollTop / docHeight) * 100) : 0
  showBackToTop.value = scrollTop > 360
  updateActiveHeading()
}

function updateActiveHeading() {
  if (!tocItems.value.length || !articleBodyRef.value) {
    activeSlug.value = ''
    return
  }
  const headings = Array.from(articleBodyRef.value.querySelectorAll('h1[id], h2[id], h3[id]'))
  if (!headings.length) return

  const offset = 132
  let current = headings[0].id
  for (const el of headings) {
    if (el.getBoundingClientRect().top <= offset) {
      current = el.id
    } else {
      break
    }
  }
  activeSlug.value = current
}

function scrollToHeading(slug) {
  mobileTocOpen.value = false
  const target = document.getElementById(slug)
  if (target) {
    target.scrollIntoView({ behavior: 'smooth', block: 'start' })
    activeSlug.value = slug
  }
}

function scrollToTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function handleBodyClick(event) {
  const target = event.target
  if (!(target instanceof HTMLImageElement)) return
  if (target.closest('a')) return
  openLightbox(target.currentSrc || target.src, target.alt || '')
}

function openLightbox(src, alt) {
  if (!src) return
  lightbox.value = { open: true, src, alt, zoomed: false }
  document.body.style.overflow = 'hidden'
}

function closeLightbox() {
  if (!lightbox.value.open) return
  lightbox.value = { open: false, src: '', alt: '', zoomed: false }
  document.body.style.overflow = ''
}

function toggleLightboxZoom() {
  lightbox.value.zoomed = !lightbox.value.zoomed
}

function handleKeydown(event) {
  if (event.key === 'Escape' && lightbox.value.open) {
    closeLightbox()
  }
}

function enhanceCodeBlocks() {
  document.querySelectorAll('.article-body pre.hljs-code').forEach(pre => {
    if (pre.querySelector('.code-copy')) return

    const lang = pre.getAttribute('data-lang') || ''

    // 语言标签
    if (lang) {
      const label = document.createElement('span')
      label.className = 'code-lang'
      label.textContent = lang
      pre.appendChild(label)
    }

    // 复制按钮
    if (pre.scrollHeight > 560) {
      pre.classList.add('code-collapsible', 'is-collapsed')
      const expandBtn = document.createElement('button')
      expandBtn.type = 'button'
      expandBtn.className = 'code-expand'
      expandBtn.textContent = '展开代码'
      expandBtn.setAttribute('aria-expanded', 'false')
      expandBtn.addEventListener('click', () => {
        const collapsed = pre.classList.toggle('is-collapsed')
        expandBtn.textContent = collapsed ? '展开代码' : '收起代码'
        expandBtn.setAttribute('aria-expanded', String(!collapsed))
      })
      pre.appendChild(expandBtn)
    }

    const btn = document.createElement('button')
    btn.type = 'button'
    btn.className = 'code-copy'
    btn.setAttribute('aria-label', '复制代码')
    btn.innerHTML = '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>'
    btn.addEventListener('click', () => {
      const code = pre.querySelector('code')
      if (!code) return
      navigator.clipboard.writeText(code.innerText).then(() => {
        btn.classList.add('copied')
        btn.setAttribute('aria-label', '代码已复制')
        btn.innerHTML = '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>'
        setTimeout(() => {
          btn.classList.remove('copied')
          btn.setAttribute('aria-label', '复制代码')
          btn.innerHTML = '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>'
        }, 2000)
      })
    })
    pre.appendChild(btn)
  })
}

</script>

<template>
  <div class="post-detail" :class="sectionClass">
    <!-- 粒子背景 -->
    <ParticleCanvas
      :enable-mouse-follow="false"
      :particle-density="0.15"
      :max-particles="160"
      :speed-multiplier="2.0"
      :connection-distance="130"
      :hue="200"
      :hue-range="40"
      :fixed="true"
    />

    <!-- 阅读进度条 -->
    <div class="reading-progress" :style="{ width: progress + '%' }"></div>

    <div v-if="tocItems.length" class="mobile-toc">
      <button
        type="button"
        class="mobile-toc-toggle"
        :aria-expanded="mobileTocOpen"
        aria-controls="mobile-article-toc"
        @click="mobileTocOpen = !mobileTocOpen"
      >
        目录
      </button>
      <div
        v-show="mobileTocOpen"
        id="mobile-article-toc"
        class="mobile-toc-panel"
      >
        <a
          v-for="item in tocItems"
          :key="`mobile-${item.slug}-${item.level}`"
          :href="`#${item.slug}`"
          class="mobile-toc-link"
          :class="[`level-${item.level}`, { active: activeSlug === item.slug }]"
          @click.prevent="scrollToHeading(item.slug)"
        >
          {{ item.text }}
        </a>
      </div>
    </div>

    <div class="container">
      <!-- 统一文章卡片 -->
      <div class="article-layout">
      <article class="article-card">
        <header class="article-header">
          <span class="section-tag" :class="sectionClass">{{ sectionLabel }}</span>
          <h1 class="article-title">{{ post.title }}</h1>
          <p class="article-excerpt" v-if="post.excerpt">{{ post.excerpt }}</p>
          <div class="article-meta">
            <span class="meta-item" v-if="post.category">{{ post.category.name }}</span>
            <span class="meta-item">{{ post.views_count }} 阅读</span>
            <span class="meta-item" v-if="formattedDate">{{ formattedDate }}</span>
          </div>
          <div class="article-tags" v-if="post.tags?.length">
            <span
              v-for="tag in post.tags"
              :key="tag.id"
              class="tag"
              :style="{ borderColor: tag.color, color: tag.color }"
            >{{ tag.name }}</span>
          </div>
        </header>

        <div class="article-divider"></div>

        <!-- 视频嵌入 (iframe) -->
        <div class="video-embed" v-if="videoEmbed && videoEmbed.type !== 'video'">
          <div class="video-wrapper">
            <iframe
              :src="videoEmbed.src"
              frameborder="0"
              allowfullscreen
              loading="lazy"
              :allow="videoEmbed.type !== 'bilibili' ? 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture' : ''"
            ></iframe>
          </div>
        </div>

        <!-- 视频嵌入 (MP4/WebM 直链) -->
        <div class="video-embed" v-if="videoEmbed && videoEmbed.type === 'video'">
          <video
            :src="videoEmbed.src"
            controls
            preload="metadata"
            class="direct-video"
          ></video>
        </div>

        <!-- 文章正文 -->
        <div
          ref="articleBodyRef"
          class="article-body"
          v-html="renderedContent"
          @click="handleBodyClick"
        ></div>

        <!-- 底部阅读导航 -->
        <footer class="article-footer-nav">
          <router-link :to="resolvedSectionPath" class="back-list-btn">
            <span aria-hidden="true">←</span>
            <span>返回 {{ sectionLabel || '列表' }}</span>
          </router-link>

          <nav
            v-if="post.prev_post || post.next_post"
            class="sibling-nav"
            aria-label="上一篇与下一篇"
          >
            <router-link
              v-if="post.prev_post"
              :to="`${resolvedSectionPath}/${post.prev_post.slug}`"
              class="sibling-card prev"
            >
              <span class="sibling-label">← 上一篇</span>
              <strong>{{ post.prev_post.title }}</strong>
            </router-link>
            <div v-else class="sibling-placeholder"></div>

            <router-link
              v-if="post.next_post"
              :to="`${resolvedSectionPath}/${post.next_post.slug}`"
              class="sibling-card next"
            >
              <span class="sibling-label">下一篇 →</span>
              <strong>{{ post.next_post.title }}</strong>
            </router-link>
          </nav>
        </footer>
      </article>

      <aside v-if="tocItems.length" class="toc-panel" aria-label="文章目录">
        <div class="toc-inner">
          <span class="toc-kicker">ON THIS PAGE</span>
          <a
            v-for="item in tocItems"
            :key="`${item.slug}-${item.level}`"
            :href="`#${item.slug}`"
            class="toc-link"
            :class="[`level-${item.level}`, { active: activeSlug === item.slug }]"
            @click.prevent="scrollToHeading(item.slug)"
          >
            {{ item.text }}
          </a>
        </div>
      </aside>
      </div>

    </div>

    <!-- 回到顶部 -->
    <button
      v-show="showBackToTop"
      type="button"
      class="back-to-top"
      :class="{ 'with-mobile-toc': tocItems.length > 0 }"
      aria-label="回到顶部"
      title="回到顶部"
      @click="scrollToTop"
    >
      <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M18 15l-6-6-6 6" />
      </svg>
    </button>

    <!-- 图片灯箱 -->
    <Teleport to="body">
      <div
        v-if="lightbox.open"
        class="img-lightbox"
        role="dialog"
        aria-modal="true"
        aria-label="图片放大预览"
        @click.self="closeLightbox"
      >
        <div class="lightbox-toolbar">
          <span v-if="lightbox.alt" class="lightbox-caption">{{ lightbox.alt }}</span>
          <span v-else class="lightbox-hint">点击图片可切换缩放 · ESC 退出</span>
          <button
            type="button"
            class="lightbox-close"
            aria-label="关闭预览"
            @click="closeLightbox"
          >
            ×
          </button>
        </div>
        <div class="lightbox-stage" :class="{ zoomed: lightbox.zoomed }" @click.self="closeLightbox">
          <img
            :src="lightbox.src"
            :alt="lightbox.alt"
            @click="toggleLightboxZoom"
          />
        </div>
      </div>
    </Teleport>
  </div>
</template>

<style lang="scss" scoped>
.post-detail {
  --detail-accent: var(--color-ctf);
  --detail-accent-soft: rgba(34, 211, 238, 0.14);
  padding: 88px 0 110px;
  min-height: 100vh;
  background:
    radial-gradient(circle at 18% 0%, color-mix(in srgb, var(--detail-accent) 11%, transparent), transparent 34%),
    linear-gradient(180deg, rgba(255, 255, 255, 0.012), transparent 28%);

  &.editing {
    --detail-accent: var(--color-editing);
    --detail-accent-soft: rgba(244, 114, 182, 0.14);
  }

  &.games {
    --detail-accent: #d4a574;
    --detail-accent-soft: rgba(212, 165, 116, 0.16);
  }
}

.container {
  max-width: 1180px;
  margin: 0 auto;
  padding: 0 20px;
  position: relative;
  z-index: 1;
}

.article-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 220px;
  gap: 22px;
  align-items: start;
}

.toc-panel {
  position: sticky;
  top: 92px;
}

.toc-inner {
  padding: 18px 16px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-top: 1px solid color-mix(in srgb, var(--detail-accent) 42%, transparent);
  border-radius: 4px;
  background: rgba(9, 10, 16, 0.86);
}

.toc-kicker {
  display: block;
  margin-bottom: 12px;
  color: var(--detail-accent);
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.1em;
}

.toc-link {
  display: block;
  padding: 7px 0 7px 8px;
  margin-left: -8px;
  color: rgba(224, 227, 229, 0.62);
  font-size: 13px;
  line-height: 1.35;
  text-decoration: none;
  border-top: 1px solid rgba(255, 255, 255, 0.045);
  border-left: 2px solid transparent;
  transition: color 0.2s ease, transform 0.2s ease, border-color 0.2s ease;

  &:hover {
    color: color-mix(in srgb, var(--detail-accent) 76%, #ffffff);
    transform: translateX(3px);
  }

  &.active {
    color: color-mix(in srgb, var(--detail-accent) 82%, #ffffff);
    font-weight: 600;
    border-left-color: var(--detail-accent);
  }

  &.level-3 {
    padding-left: 18px;
    font-size: 12px;
    color: rgba(224, 227, 229, 0.5);

    &.active {
      color: color-mix(in srgb, var(--detail-accent) 82%, #ffffff);
    }
  }
}

// === 统一文章卡片 ===
.article-card {
  min-width: 0;
  background: rgba(10, 11, 17, 0.92);
  border: 1px solid rgba(255, 255, 255, 0.085);
  border-top: 1px solid color-mix(in srgb, var(--detail-accent) 44%, rgba(255, 255, 255, 0.12));
  border-radius: 4px;
  box-shadow: 0 22px 68px rgba(0, 0, 0, 0.44);
  overflow: hidden;
  padding: 40px 50px 48px;
}

.article-divider {
  height: 1px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--detail-accent) 42%, transparent), rgba(255, 255, 255, 0.08) 55%, transparent);
  margin: 26px 0 30px;
}

// === 阅读进度条 ===
.reading-progress {
  position: fixed;
  top: 0;
  left: 0;
  height: 2px;
  background: var(--detail-accent);
  z-index: 200;
  transition: width 0.1s linear;
  box-shadow: 0 0 8px color-mix(in srgb, var(--detail-accent) 55%, transparent);
}

.mobile-toc {
  display: none;
}

.mobile-toc-toggle {
  position: fixed;
  right: 16px;
  bottom: 18px;
  z-index: 210;
  min-height: 44px;
  padding: 0 16px;
  border: 1px solid rgba(34, 211, 238, 0.3);
  border-radius: 999px;
  background: rgba(6, 10, 16, 0.86);
  color: #b8f4ff;
  font: 700 13px/1 var(--font-body);
  backdrop-filter: blur(16px);
  box-shadow: 0 14px 40px rgba(0, 0, 0, 0.32);
}

.mobile-toc-panel {
  position: fixed;
  left: 14px;
  right: 14px;
  bottom: 74px;
  z-index: 210;
  max-height: min(56vh, 420px);
  overflow: auto;
  padding: 12px;
  border: 1px solid rgba(34, 211, 238, 0.18);
  border-radius: 8px;
  background: rgba(7, 11, 18, 0.94);
  backdrop-filter: blur(18px);
  box-shadow: 0 24px 70px rgba(0, 0, 0, 0.42);
}

.mobile-toc-link {
  display: block;
  padding: 10px 8px;
  color: rgba(224, 247, 250, 0.78);
  font-size: 14px;
  line-height: 1.35;
  text-decoration: none;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  border-left: 2px solid transparent;

  &.active {
    color: #8ef7ff;
    font-weight: 600;
    border-left-color: var(--color-ctf);
  }

  &.level-3 {
    padding-left: 22px;
    color: rgba(224, 247, 250, 0.58);
    font-size: 13px;

    &.active {
      color: #8ef7ff;
    }
  }
}

// === 文章头部 ===
.article-header {
  max-width: 760px;
  text-align: left;
  margin: 0 auto;
}

.section-tag {
  font-size: 12px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.12em;
  padding: 6px 12px;
  border-radius: 999px;

  &.ctf { color: var(--color-ctf); background: rgba(34, 211, 238, 0.1); border: 1px solid rgba(34, 211, 238, 0.18); }
  &.editing { color: var(--color-editing); background: rgba(244, 114, 182, 0.1); border: 1px solid rgba(244, 114, 182, 0.18); }
  &.games { color: #d4a574; background: rgba(212, 165, 116, 0.12); border: 1px solid rgba(212, 165, 116, 0.24); }
}

.article-title {
  font-family: var(--font-heading);
  font-size: clamp(28px, 4.2vw, 42px);
  font-weight: 700;
  letter-spacing: 0;
  line-height: 1.05;
  margin: 18px 0 14px;
  text-wrap: balance;
}

.article-excerpt {
  font-size: 15px;
  color: rgba(222, 229, 235, 0.68);
  line-height: 1.68;
}

.article-meta {
  display: flex;
  justify-content: flex-start;
  flex-wrap: wrap;
  gap: 16px;
  margin-top: 20px;

  .meta-item {
    font-size: 13px;
    color: var(--color-ink-muted);
  }
}

.article-tags {
  display: flex;
  justify-content: flex-start;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 18px;

  .tag {
    font-size: 12px;
    padding: 4px 9px;
    border: 1px solid;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.035);
  }
}

// === 视频嵌入 ===
.video-embed {
  max-width: 100%;
  margin: 0 0 32px;
}

.video-wrapper {
  position: relative;
  padding-bottom: 56.25%;
  height: 0;
  overflow: hidden;
  border-radius: var(--radius-md);
  border: 1px solid var(--color-hairline);

  iframe {
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
  }
}

.direct-video {
  width: 100%;
  border-radius: var(--radius-md);
  border: 1px solid var(--color-hairline);
  aspect-ratio: 16 / 9;
  background: #000;
}

// === 文章正文 ===
.article-body {
  flex: 1;
  min-width: 0;
  max-width: 760px;
  margin: 0 auto;
  font-size: 14.75px;
  line-height: 1.72;
  color: rgba(224, 227, 229, 0.84);

  :deep(h1), :deep(h2), :deep(h3), :deep(h4), :deep(h5), :deep(h6) {
    font-family: var(--font-heading);
    font-weight: 700;
    color: var(--color-ink);
    scroll-margin-top: 88px;
  }

  :deep(h1) {
    font-size: 26px;
    letter-spacing: 0;
    line-height: 1.12;
    margin: 36px 0 14px;
  }
  :deep(h2) {
    position: relative;
    font-size: 21px;
    font-weight: 600;
    letter-spacing: 0;
    line-height: 1.18;
    margin: 34px 0 14px;
    padding: 10px 0 10px 14px;
    border-left: 3px solid var(--detail-accent);
    border-bottom: 1px solid color-mix(in srgb, var(--detail-accent) 20%, transparent);
    background: linear-gradient(90deg, color-mix(in srgb, var(--detail-accent) 8%, transparent), transparent 70%);
  }
  :deep(h3) {
    font-size: 17.5px;
    font-weight: 600;
    margin: 26px 0 10px;
    color: #eefcff;
  }

  :deep(h4) {
    font-size: 15.5px;
    margin: 22px 0 8px;
    color: #b8f4ff;
  }

  :deep(h5),
  :deep(h6) {
    font-size: 14px;
    margin: 18px 0 7px;
    color: rgba(184, 244, 255, 0.82);
  }

  :deep(p) {
    margin: 12px 0;
  }

  :deep(a) {
    color: var(--detail-accent);
    text-decoration: none;
    transition: color 0.2s;
  }

  :deep(a:hover) {
    color: color-mix(in srgb, var(--detail-accent) 75%, #ffffff);
  }

  :deep(ul), :deep(ol) {
    padding-left: 24px;
    margin: 14px 0;
  }

  :deep(li) {
    margin: 6px 0;
    padding: 6px 10px 6px 12px;
    border-left: 2px solid color-mix(in srgb, var(--detail-accent) 28%, transparent);
    border-radius: 3px;
    background: rgba(255, 255, 255, 0.02);
  }

  :deep(strong) {
    color: #f6f2eb;
    font-weight: 700;
  }

  :deep(blockquote) {
    border-left: 3px solid var(--detail-accent);
    padding: 14px 18px;
    margin: 22px 0;
    background:
      linear-gradient(90deg, color-mix(in srgb, var(--detail-accent) 10%, transparent), transparent),
      rgba(255, 255, 255, 0.02);
    border-radius: 0 4px 4px 0;
    color: rgba(232, 234, 238, 0.8);

    p { margin: 6px 0; }
  }

  // 表格
  :deep(.table-wrapper) {
    overflow-x: auto;
    margin: 22px 0;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 8px;
    background: rgba(255, 255, 255, 0.025);
  }

  :deep(table) {
    width: 100%;
    border-collapse: collapse;
    font-size: 14px;

    th, td {
      padding: 10px 12px;
      border: 1px solid rgba(255, 255, 255, 0.07);
      text-align: left;
    }

    th {
      background: color-mix(in srgb, var(--detail-accent) 9%, transparent);
      font-weight: 600;
      color: var(--color-ink);
    }

    td {
      color: rgba(224, 227, 229, 0.82);
    }
  }

  // 代码块
  :deep(pre.hljs-code) {
    position: relative;
    background:
      linear-gradient(180deg, color-mix(in srgb, var(--detail-accent) 6%, transparent), transparent 48%),
      #090b12;
    border: 1px solid color-mix(in srgb, var(--detail-accent) 22%, transparent);
    border-radius: 4px;
    padding: 38px 16px 16px;
    overflow-x: auto;
    margin: 18px 0;
    max-width: 100%;
    box-sizing: border-box;
    font-family: var(--font-mono);
    font-size: 13px;
    line-height: 1.58;
    font-variant-ligatures: contextual;
    box-shadow:
      inset 0 1px 0 rgba(255, 255, 255, 0.05),
      0 14px 42px rgba(0, 0, 0, 0.18);
  }

  :deep(pre.hljs-code code) {
    font-family: var(--font-mono);
    font-size: inherit;
    letter-spacing: 0;
    tab-size: 2;
  }

  // 语言标签
  :deep(.code-lang) {
    position: absolute;
    top: 12px;
    left: 16px;
    transform: none;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #080a0f;
    background: var(--detail-accent);
    padding: 3px 10px;
    border-radius: 3px;
    border: 1px solid color-mix(in srgb, var(--detail-accent) 65%, #ffffff);
  }

  // 复制按钮
  :deep(.code-copy) {
    position: absolute;
    top: 10px;
    right: 10px;
    width: 32px;
    height: 32px;
    border-radius: 6px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: var(--color-ink-muted);
    cursor: pointer;
    display: grid;
    place-items: center;
    opacity: 0;
    transition: opacity 0.2s, background 0.2s, color 0.2s;
  }

  :deep(.code-copy:hover) {
    background: rgba(255, 255, 255, 0.08);
    color: var(--color-ink);
  }

  :deep(.code-copy:focus-visible),
  :deep(.code-expand:focus-visible) {
    opacity: 1;
    outline: 2px solid rgba(34, 211, 238, 0.65);
    outline-offset: 2px;
  }

  :deep(.code-copy.copied) {
    color: var(--color-ctf);
    border-color: rgba(34, 211, 238, 0.3);
  }

  :deep(pre.hljs-code:hover .code-copy) {
    opacity: 1;
  }

  :deep(pre.hljs-code.code-collapsible) {
    padding-bottom: 64px;
  }

  :deep(pre.hljs-code.code-collapsible.is-collapsed) {
    max-height: 560px;
    overflow-x: auto;
    overflow-y: hidden;
  }

  :deep(pre.hljs-code.code-collapsible.is-collapsed::after) {
    content: '';
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    height: 120px;
    pointer-events: none;
    background: linear-gradient(180deg, transparent, #090b12 72%);
  }

  :deep(.code-expand) {
    position: absolute;
    left: 50%;
    bottom: 14px;
    z-index: 2;
    min-height: 34px;
    transform: translateX(-50%);
    padding: 0 14px;
    border: 1px solid rgba(34, 211, 238, 0.24);
    border-radius: 999px;
    background: rgba(7, 13, 18, 0.92);
    color: #8ef7ff;
    font: 700 12px/1 var(--font-body);
    cursor: pointer;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.28);
  }

  :deep(code:not(.hljs)) {
    font-family: var(--font-mono);
    font-size: 0.9em;
    background: var(--detail-accent-soft);
    border: 1px solid color-mix(in srgb, var(--detail-accent) 22%, transparent);
    padding: 2px 6px;
    border-radius: 4px;
    color: color-mix(in srgb, var(--detail-accent) 78%, #ffffff);
    display: inline-block;
    max-width: 100%;
    overflow-wrap: break-word;
    vertical-align: baseline;
  }

  // 图片
  :deep(img) {
    max-width: 100%;
    border-radius: 8px;
    margin: 24px auto;
    border: 1px solid rgba(255, 255, 255, 0.08);
    box-shadow: 0 18px 60px rgba(0, 0, 0, 0.28);
    display: block;
    cursor: zoom-in;
    transition: border-color 0.22s ease, transform 0.22s ease;

    &:hover {
      border-color: color-mix(in srgb, var(--detail-accent) 44%, transparent);
    }
  }

  :deep(hr) {
    border: none;
    border-top: 1px solid var(--color-hairline);
    margin: 32px 0;
  }
}

// === 底部阅读导航 ===
.article-footer-nav {
  max-width: 760px;
  margin: 44px auto 0;
  padding-top: 26px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.back-list-btn {
  align-self: flex-start;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 4px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.03);
  color: rgba(224, 234, 246, 0.8);
  font-size: 13px;
  font-weight: 600;
  text-decoration: none;
  transition: border-color 0.2s ease, color 0.2s ease, background 0.2s ease;

  &:hover {
    color: color-mix(in srgb, var(--detail-accent) 82%, #ffffff);
    border-color: color-mix(in srgb, var(--detail-accent) 48%, transparent);
    background: color-mix(in srgb, var(--detail-accent) 10%, transparent);
  }
}

.sibling-nav {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.sibling-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 16px 18px;
  border-radius: 4px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(255, 255, 255, 0.024);
  color: inherit;
  text-decoration: none;
  transition: border-color 0.2s ease, background 0.2s ease, transform 0.2s ease;

  &.next {
    text-align: right;
  }

  &:hover {
    border-color: color-mix(in srgb, var(--detail-accent) 44%, transparent);
    background: color-mix(in srgb, var(--detail-accent) 8%, transparent);
    transform: translateY(-2px);
  }

  .sibling-label {
    font-family: var(--font-mono);
    font-size: 11px;
    color: color-mix(in srgb, var(--detail-accent) 82%, #ffffff);
    letter-spacing: 0.04em;
  }

  strong {
    font-size: 14px;
    line-height: 1.45;
    color: #eef4ff;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
}

// === 回到顶部 ===
.back-to-top {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 205;
  width: 42px;
  height: 42px;
  border-radius: 999px;
  border: 1px solid color-mix(in srgb, var(--detail-accent) 34%, transparent);
  background: rgba(9, 10, 16, 0.88);
  color: color-mix(in srgb, var(--detail-accent) 82%, #ffffff);
  display: grid;
  place-items: center;
  cursor: pointer;
  backdrop-filter: blur(14px);
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.36);
  transition: transform 0.2s ease, border-color 0.2s ease, background 0.2s ease, color 0.2s ease;

  &:hover {
    transform: translateY(-2px);
    color: #ffffff;
    border-color: color-mix(in srgb, var(--detail-accent) 72%, transparent);
    background: color-mix(in srgb, var(--detail-accent) 20%, transparent);
  }
}

// === 响应式 ===
@media (max-width: 1080px) {
  .container {
    max-width: 960px;
  }

  .article-layout {
    display: block;
  }

  .toc-panel {
    display: none;
  }

  .mobile-toc {
    display: block;
  }

  .back-to-top.with-mobile-toc {
    right: 16px;
    bottom: 72px;
  }
}

@media (max-width: 768px) {
  .container {
    padding: 0;
  }

  .article-card {
    border-radius: 0;
    border-left: none;
    border-right: none;
    padding: 26px 17px;
  }

  .article-body {
    font-size: 14.5px;
    line-height: 1.68;
  }

  .sibling-nav {
    grid-template-columns: 1fr;
  }

  .sibling-card.next {
    text-align: left;
  }

  .sibling-placeholder {
    display: none;
  }
}
</style>

<style lang="scss">
.img-lightbox {
  position: fixed;
  inset: 0;
  z-index: 9999;
  background: rgba(5, 7, 13, 0.9);
  backdrop-filter: blur(10px);
  display: flex;
  flex-direction: column;
  padding: 18px 24px 24px;
}

.lightbox-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 12px;
  color: rgba(232, 238, 255, 0.78);
  font-size: 13px;
}

.lightbox-caption,
.lightbox-hint {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.lightbox-hint {
  color: rgba(200, 210, 235, 0.56);
  font-size: 12px;
}

.lightbox-close {
  flex-shrink: 0;
  width: 38px;
  height: 38px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.16);
  background: rgba(255, 255, 255, 0.06);
  color: #f3f6ff;
  font-size: 22px;
  line-height: 1;
  cursor: pointer;
  display: grid;
  place-items: center;
  transition: background 0.2s ease, border-color 0.2s ease;

  &:hover {
    background: rgba(255, 255, 255, 0.14);
    border-color: rgba(34, 211, 238, 0.5);
  }
}

.lightbox-stage {
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: auto;

  img {
    max-width: 92vw;
    max-height: calc(100vh - 96px);
    object-fit: contain;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    box-shadow: 0 24px 80px rgba(0, 0, 0, 0.55);
    cursor: zoom-in;
    transition: transform 0.22s ease;
  }

  &.zoomed {
    align-items: flex-start;
    justify-content: flex-start;

    img {
      max-width: none;
      max-height: none;
      margin: auto;
      cursor: zoom-out;
    }
  }
}
</style>
