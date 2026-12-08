<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import gsap from 'gsap'
import { getAboutPage } from '../api'
import { site } from '../config/site'
import BrandLogo from '../components/common/BrandLogo.vue'

const rootRef = ref(null)
const contentRef = ref(null)
const videoReady = ref(false)
const copiedKey = ref('')
let copyTimer = null

const defaultAboutContent = {
  brand_name: 'Eclipse',
  kicker: 'ABOUT / DEMO',
  hero_title: '你好，这里是你的名字。',
  hero_body: '这是一段作者介绍示例。你可以在这里介绍自己正在做的事、感兴趣的领域，以及希望通过这个博客分享的内容。',
  identity_mark: 'YOU',
  identity_name: 'Your Name',
  identity_meta: 'Your role / Your interests',
  current_direction_label: '正在做的事',
  current_direction: '用一小段文字介绍近期的计划、正在推进的项目，或希望继续探索的方向。这里的示例文字可以全部替换。',
  contact_label: '找到你',
  facets: [
    {
      label: '01 / WRITE',
      title: 'Articles',
      text: '分享知识、记录学习，也可以写日常随笔。用文章介绍你关注的话题。',
    },
    {
      label: '02 / CREATE',
      title: 'Projects',
      text: '展示已经完成或正在进行的作品，补充项目背景、过程和成果。',
    },
    {
      label: '03 / COLLECT',
      title: 'Gallery',
      text: '收集影像、片段与灵感，让值得保存的画面有一个展示的位置。',
    },
  ],
  contacts: [
    {
      name: 'GitHub',
      value: '你的代码主页（示例链接）',
      url: 'https://github.com/',
    },
    {
      name: 'Website',
      value: '你的其他网站（示例链接）',
      url: 'https://example.com/',
    },
  ],
}

const aboutContent = ref({ ...defaultAboutContent })

const facets = computed(() => aboutContent.value.facets?.length
  ? aboutContent.value.facets
  : defaultAboutContent.facets)

const contactLinks = computed(() => aboutContent.value.contacts?.length
  ? aboutContent.value.contacts
  : defaultAboutContent.contacts)

async function copyContact(link) {
  const text = link?.name || ''
  if (!text) return
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text)
    } else {
      const textarea = document.createElement('textarea')
      textarea.value = text
      textarea.setAttribute('readonly', '')
      textarea.style.position = 'fixed'
      textarea.style.opacity = '0'
      document.body.appendChild(textarea)
      textarea.select()
      document.execCommand('copy')
      document.body.removeChild(textarea)
    }
    copiedKey.value = text
    clearTimeout(copyTimer)
    copyTimer = setTimeout(() => {
      copiedKey.value = ''
    }, 2000)
  } catch {
    copiedKey.value = ''
  }
}

onMounted(() => {
  getAboutPage()
    .then((data) => {
      aboutContent.value = {
        ...defaultAboutContent,
        ...data,
        facets: data.facets?.length ? data.facets : defaultAboutContent.facets,
        contacts: data.contacts?.length ? data.contacts : defaultAboutContent.contacts,
      }
    })
    .catch(() => {
      aboutContent.value = { ...defaultAboutContent }
    })

  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (reduce) return

  gsap.fromTo(
    rootRef.value?.querySelectorAll('.about-lid'),
    { scaleY: 1 },
    { scaleY: 0, duration: 1.15, ease: 'power4.inOut', stagger: 0.05, delay: 0.12 }
  )

  gsap.from(contentRef.value?.querySelectorAll('.about-animate'), {
    y: 34,
    opacity: 0,
    duration: 0.9,
    stagger: 0.08,
    ease: 'power3.out',
    delay: 0.76,
  })
})

onUnmounted(() => {
  clearTimeout(copyTimer)
})
</script>

<template>
  <section ref="rootRef" class="about-page" :class="{ ready: videoReady }">
    <video
      class="about-video"
      :src="site.aboutVideo"
      autoplay
      muted
      loop
      playsinline
      @canplay="videoReady = true"
    ></video>

    <div class="about-scrim"></div>
    <div class="about-lid about-lid-top"></div>
    <div class="about-lid about-lid-bottom"></div>

    <div ref="contentRef" class="about-shell">
      <p class="about-kicker about-animate">{{ aboutContent.kicker }}</p>

      <div class="about-hero">
        <div class="about-title-group about-animate">
          <h1>{{ aboutContent.hero_title }}</h1>
          <p>{{ aboutContent.hero_body }}</p>
        </div>

        <aside class="identity-panel about-animate">
          <div class="identity-top">
            <div class="identity-badge">
              <span class="identity-mark">{{ aboutContent.identity_mark }}</span>
              <span class="identity-sub">ECLIPSE · SEAL</span>
            </div>
            <div class="identity-crest">
              <BrandLogo :size="46" :show-text="false" :animated="false" />
            </div>
          </div>

          <div class="identity-divider" aria-hidden="true"></div>

          <div class="identity-bottom">
            <p class="identity-name">{{ aboutContent.identity_name }}</p>
            <small class="identity-meta">{{ aboutContent.identity_meta }}</small>
          </div>
        </aside>
      </div>

      <div class="facet-grid">
        <article
          v-for="item in facets"
          :key="item.label"
          class="facet-card about-animate"
        >
          <span>{{ item.label }}</span>
          <h2>{{ item.title }}</h2>
          <p>{{ item.text }}</p>
        </article>
      </div>

      <div class="about-bottom">
        <div class="philosophy about-animate">
          <span>{{ aboutContent.current_direction_label }}</span>
          <p>{{ aboutContent.current_direction }}</p>
        </div>

        <div class="contact-panel about-animate">
          <span>{{ aboutContent.contact_label }}</span>
          <template v-for="link in contactLinks" :key="`${link.value}-${link.name}`">
            <a
              v-if="link.url"
              class="contact-item"
              :href="link.url"
              target="_blank"
              rel="noreferrer"
            >
              <div class="contact-info">
                <strong>{{ link.name }}</strong>
                <small>{{ link.value }}</small>
              </div>
              <span class="copy-badge">↗</span>
            </a>
            <button
              v-else
              type="button"
              class="contact-item"
              :class="{ copied: copiedKey === link.name }"
              :aria-label="`复制${link.value}：${link.name}`"
              @click="copyContact(link)"
            >
              <div class="contact-info">
                <strong>{{ link.name }}</strong>
                <small>{{ link.value }}</small>
              </div>
              <span class="copy-badge">
                {{ copiedKey === link.name ? '已复制' : '点击复制' }}
              </span>
            </button>
          </template>
        </div>
      </div>
    </div>
  </section>
</template>

<style lang="scss" scoped>
.about-page {
  position: relative;
  min-height: calc(100vh - 64px);
  overflow: hidden;
  background: #050508;
  isolation: isolate;
}

.about-video {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center center;
  opacity: 0;
  transform: translateZ(0);
  filter: saturate(1.02) contrast(1.08) brightness(1.2);
  transition: opacity 0.8s ease;
  z-index: 0;
}

.about-page.ready .about-video {
  opacity: 1;
}

.about-scrim {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(90deg, rgba(5, 5, 8, 0.52) 0%, rgba(5, 5, 8, 0.16) 46%, rgba(5, 5, 8, 0.44) 100%),
    linear-gradient(180deg, rgba(5, 5, 8, 0.42) 0%, rgba(5, 5, 8, 0.06) 44%, rgba(5, 5, 8, 0.58) 100%);
  z-index: 1;
}

.about-lid {
  position: absolute;
  left: 0;
  right: 0;
  height: 50vh;
  background: #050508;
  z-index: 4;
  pointer-events: none;
  transform-origin: center bottom;
}

.about-lid-top {
  top: 0;
  transform-origin: center top;
}

.about-lid-bottom {
  bottom: 0;
  transform-origin: center bottom;
}

.about-shell {
  position: relative;
  z-index: 3;
  width: min(1180px, calc(100% - 48px));
  min-height: calc(100vh - 64px);
  margin: 0 auto;
  padding: 82px 0 64px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 30px;
}

.about-kicker {
  margin: 0;
  color: rgba(229, 234, 255, 0.58);
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0;
  text-transform: uppercase;
}

.about-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 32px;
  align-items: end;
}

.about-title-group {
  max-width: 860px;

  h1 {
    margin: 0;
    max-width: 15ch;
    color: #f6f1e8;
    font-family: 'HarmonyOS Sans SC', 'MiSans', 'Alibaba PuHuiTi 3.0', 'Microsoft YaHei UI', 'PingFang SC', 'Noto Sans SC', sans-serif;
    font-size: clamp(42px, 5.8vw, 78px);
    font-weight: 800;
    line-height: 1.12;
    letter-spacing: 0;
    text-wrap: balance;
    text-shadow:
      0 12px 40px rgba(0, 0, 0, 0.72),
      0 0 26px rgba(220, 38, 38, 0.2);
  }

  p {
    max-width: 680px;
    margin: 28px 0 0;
    color: rgba(237, 241, 255, 0.74);
    font-size: 17px;
    line-height: 1.9;
    white-space: pre-line;
  }
}

.identity-panel,
.facet-card,
.philosophy,
.contact-panel {
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 8px;
  background: rgba(10, 12, 20, 0.42);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(18px);
}

.identity-panel {
  position: relative;
  overflow: hidden;
  padding: 24px;
  min-height: 224px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 18px;
  background:
    radial-gradient(240px circle at 90% 14%, rgba(220, 38, 38, 0.16), transparent 64%),
    linear-gradient(160deg, rgba(20, 16, 24, 0.68) 0%, rgba(10, 10, 16, 0.76) 100%);
  border-color: rgba(255, 255, 255, 0.14);

  .identity-top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 14px;
  }

  .identity-badge {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .identity-mark {
    display: inline-flex;
    align-items: center;
    align-self: flex-start;
    padding: 3px 9px;
    border-radius: 999px;
    border: 1px solid rgba(248, 113, 113, 0.34);
    background: rgba(220, 38, 38, 0.12);
    color: #fecaca;
    font-family: var(--font-code);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.06em;
  }

  .identity-sub {
    color: rgba(229, 224, 218, 0.48);
    font-family: var(--font-code);
    font-size: 10px;
    letter-spacing: 0.18em;
  }

  .identity-crest {
    display: grid;
    place-items: center;
    padding: 4px;
    border-radius: 999px;
    background: radial-gradient(circle, rgba(220, 38, 38, 0.18), transparent 72%);
  }

  .identity-divider {
    height: 1px;
    background: linear-gradient(90deg, rgba(220, 38, 38, 0.48), rgba(255, 255, 255, 0.12) 55%, transparent);
  }

  .identity-bottom {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .identity-name {
    margin: 0;
    color: #faf6ef;
    font-family: var(--font-heading);
    font-size: 40px;
    font-weight: 700;
    font-variant-numeric: lining-nums;
    line-height: 1.02;
    letter-spacing: 0.01em;
  }

  .identity-meta {
    color: rgba(232, 228, 222, 0.68);
    font-family: var(--font-code);
    font-size: 12px;
    letter-spacing: 0.04em;
  }
}

.facet-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.facet-card {
  min-height: 190px;
  padding: 22px;
  display: grid;
  grid-template-rows: 18px auto 1fr;
  align-content: start;
  gap: 12px;

  span {
    align-self: start;
    color: rgba(248, 180, 180, 0.78);
    font-family: var(--font-code);
    font-size: 12px;
    line-height: 18px;
    font-weight: 700;
  }

  h2 {
    margin: 0;
    color: #ffffff;
    font-family: var(--font-heading);
    font-size: 24px;
    line-height: 1.08;
    letter-spacing: 0;
  }

  p {
    margin: 0;
    color: rgba(234, 238, 255, 0.66);
    font-size: 14px;
    line-height: 1.7;
  }
}

.about-bottom {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 360px;
  gap: 14px;
}

.philosophy,
.contact-panel {
  padding: 24px;

  > span {
    color: rgba(255, 255, 255, 0.48);
    font-size: 12px;
    font-weight: 800;
    text-transform: uppercase;
  }
}

.philosophy p {
  max-width: 720px;
  margin: 14px 0 0;
  color: rgba(243, 246, 255, 0.78);
  font-size: 16px;
  line-height: 1.85;
  white-space: pre-line;
}

.contact-panel {
  display: grid;
  gap: 10px;
}

.contact-item {
  width: 100%;
  min-height: 58px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 10px;
  margin: 0 -10px;
  border: 0;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 6px;
  background: transparent;
  color: #ffffff;
  text-align: left;
  text-decoration: none;
  font: inherit;
  cursor: pointer;
  transition: background 0.2s ease, border-color 0.2s ease;

  &:hover {
    background: rgba(255, 255, 255, 0.06);

    .copy-badge {
      color: #a5f3fc;
      border-color: rgba(34, 211, 238, 0.38);
      background: rgba(34, 211, 238, 0.12);
    }
  }

  &:focus-visible {
    outline: 2px solid rgba(34, 211, 238, 0.6);
    outline-offset: 2px;
  }

  &.copied .copy-badge {
    color: #041317;
    border-color: rgba(34, 211, 238, 0.9);
    background: #22d3ee;
  }
}

.contact-info {
  min-width: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;

  strong {
    font-size: 16px;
    word-break: break-all;
  }

  small {
    margin-top: 4px;
    color: rgba(234, 238, 255, 0.56);
    font-size: 12px;
  }
}

.copy-badge {
  flex-shrink: 0;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: rgba(255, 255, 255, 0.04);
  color: rgba(234, 238, 255, 0.68);
  font-size: 12px;
  font-weight: 600;
  transition: all 0.2s ease;
}

@media (max-width: 920px) {
  .about-hero,
  .about-bottom {
    grid-template-columns: 1fr;
  }

  .facet-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .about-title-group h1 {
    max-width: none;
  }
}

@media (max-width: 620px) {
  .about-shell {
    width: min(100% - 32px, 1180px);
    padding: 48px 0;
  }

  .about-title-group h1 {
    font-size: clamp(36px, 11vw, 56px);
  }

  .about-title-group p {
    font-size: 15px;
    line-height: 1.8;
  }

  .facet-grid {
    grid-template-columns: 1fr;
  }

  .identity-panel,
  .facet-card {
    min-height: 170px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .about-lid {
    display: none;
  }

  .about-video {
    transition: opacity 0.2s ease;
  }
}
</style>
