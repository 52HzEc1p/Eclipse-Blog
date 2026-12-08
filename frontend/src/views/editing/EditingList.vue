<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { POSTS_PAGE_SIZE, usePostStore } from '../../stores/post'
import { getSectionPage } from '../../api'
import { isExternalVideoPost } from '../../utils/postLinks'
import LightRays from '../../components/effects/LightRays.vue'
import PaginationControls from '../../components/common/PaginationControls.vue'

const postStore = usePostStore()
const activeCategory = ref(null)
const currentVideoIndex = ref(0)

const defaultSectionPage = {
  eyebrow: 'selected projects',
  title: 'Projects',
  description: '作品展示的示例栏目。用一段演示视频介绍项目，再写下它的背景、制作过程和最终成果。',
  stat_one: { value: '01', label: 'selected work' },
  stat_two: { value: 'Demo', label: 'project showcase' },
  tags: ['projects', 'design', 'experiments', 'process', 'showcase'],
  filters: [{ name: 'All', slug: null }],
  filter_aria_label: '作品分类',
  extra: {
    panel_topline_left: 'PROJECT / 01',
    panel_topline_right: 'demo showcase',
    featured_empty_label: 'NO PROJECTS',
    featured_empty_title: '暂时没有可展示的作品',
    featured_empty_body: '发布第一条带视频的作品后，它会出现在这里。',
    loading_title: '正在读取作品',
    loading_label: 'loading projects',
  },
}

const sectionPage = ref({ ...defaultSectionPage })
const sectionExtra = computed(() => ({ ...defaultSectionPage.extra, ...(sectionPage.value.extra || {}) }))
const filters = computed(() => sectionPage.value.filters?.length ? sectionPage.value.filters : defaultSectionPage.filters)
const tags = computed(() => sectionPage.value.tags?.length ? sectionPage.value.tags : defaultSectionPage.tags)
const videoPosts = computed(() => postStore.posts.filter(isExternalVideoPost))
const currentVideo = computed(() => videoPosts.value[currentVideoIndex.value] || videoPosts.value[0] || null)

onMounted(async () => {
  try {
    const data = await getSectionPage('editing')
    sectionPage.value = {
      ...defaultSectionPage,
      ...data,
      extra: { ...defaultSectionPage.extra, ...(data.extra || {}) },
    }
  } catch {
    sectionPage.value = { ...defaultSectionPage }
  }
  fetchPage(1)
})

watch(videoPosts, () => {
  currentVideoIndex.value = 0
})

function filterByCategory(slug) {
  activeCategory.value = activeCategory.value === slug ? null : slug
  fetchPage(1)
}

function fetchPage(page) {
  postStore.fetchPosts({
    section: 'editing',
    category: activeCategory.value || undefined,
    page,
    page_size: POSTS_PAGE_SIZE,
  })
}

function prevVideo() {
  if (!videoPosts.value.length) return
  currentVideoIndex.value = (currentVideoIndex.value - 1 + videoPosts.value.length) % videoPosts.value.length
}

function nextVideo() {
  if (!videoPosts.value.length) return
  currentVideoIndex.value = (currentVideoIndex.value + 1) % videoPosts.value.length
}

function selectVideo(index) {
  if (index >= 0 && index < videoPosts.value.length) {
    currentVideoIndex.value = index
  }
}

function videoHref(post) {
  return post?.video_url || '#'
}

function categoryName(post) {
  return post.category_name || post.category?.name || post.section || 'work'
}
</script>

<template>
  <section class="frame-page">
    <LightRays
      rays-color="#f472b6"
      rays-origin="top-center"
      :rays-speed="0.65"
      :light-spread="1.75"
      :ray-length="3.6"
      :pulsating="true"
      :follow-mouse="true"
      :mouse-influence="0.12"
      :saturation="1.15"
    />
    <div class="frame-vignette"></div>

    <div class="frame-shell">
      <header class="showcase-hero">
        <div class="showcase-copy">
          <span class="showcase-kicker">{{ sectionPage.eyebrow }}</span>
          <h1>{{ sectionPage.title }}</h1>
          <p>{{ sectionPage.description }}</p>

          <nav v-if="filters.length > 1" class="showcase-filters" :aria-label="sectionPage.filter_aria_label">
            <button
              v-for="filter in filters"
              :key="filter.slug || 'all'"
              type="button"
              class="showcase-chip"
              :class="{ active: activeCategory === filter.slug || (!activeCategory && !filter.slug) }"
              @click="filterByCategory(filter.slug)"
            >
              {{ filter.name }}
            </button>
          </nav>
        </div>

        <aside class="showcase-panel dark-frame">
          <div class="panel-topline">
            <span>{{ sectionExtra.panel_topline_left }}</span>
            <span>{{ sectionExtra.panel_topline_right }}</span>
          </div>
          <div class="panel-stats">
            <div>
              <strong>{{ sectionPage.stat_one.value }}</strong>
              <span>{{ sectionPage.stat_one.label }}</span>
            </div>
            <div>
              <strong>{{ sectionPage.stat_two.value }}</strong>
              <span>{{ sectionPage.stat_two.label }}</span>
            </div>
          </div>
          <div class="signal-list">
            <span v-for="tag in tags" :key="tag"><i></i>{{ tag }}</span>
          </div>
        </aside>
      </header>

      <main class="showcase-layout">
        <div v-if="currentVideo" class="prime-work dark-frame">
          <a
            class="work-media"
            :href="videoHref(currentVideo)"
            target="_blank"
            rel="noreferrer"
            :aria-label="`观看视频：${currentVideo.title}`"
          >
            <img
              v-if="currentVideo.cover_image"
              :src="currentVideo.cover_image"
              :alt="currentVideo.title"
              loading="eager"
            />
            <div v-else class="work-fallback">
              <small>{{ categoryName(currentVideo) }}</small>
              <span>REEL</span>
            </div>
            <div class="media-play-veil">
              <span class="play-badge">
                <svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true">
                  <path d="M8 5.5v13l11-6.5-11-6.5Z" />
                </svg>
              </span>
            </div>
            <span class="vf-corner tl" aria-hidden="true"></span>
            <span class="vf-corner tr" aria-hidden="true"></span>
            <span class="vf-corner bl" aria-hidden="true"></span>
            <span class="vf-corner br" aria-hidden="true"></span>
          </a>

          <div class="work-copy">
            <div class="work-meta">
              <span class="work-cat">{{ categoryName(currentVideo) }}</span>
              <span class="work-counter">
                {{ String(currentVideoIndex + 1).padStart(2, '0') }} / {{ String(videoPosts.length).padStart(2, '0') }}
              </span>
            </div>

            <a
              class="work-title-link"
              :href="videoHref(currentVideo)"
              target="_blank"
              rel="noreferrer"
            >
              <h2>{{ currentVideo.title }}</h2>
            </a>
            <p v-if="currentVideo.excerpt" class="work-excerpt">{{ currentVideo.excerpt }}</p>

            <div class="work-actions">
              <a
                class="watch-btn"
                :href="videoHref(currentVideo)"
                target="_blank"
                rel="noreferrer"
              >
                <span>观看原片</span>
                <span aria-hidden="true">↗</span>
              </a>

              <div v-if="videoPosts.length > 1" class="reel-controls">
                <button
                  type="button"
                  class="ctrl-btn"
                  aria-label="上一个视频"
                  @click="prevVideo"
                >
                  ←
                </button>
                <button
                  type="button"
                  class="ctrl-btn"
                  aria-label="下一个视频"
                  @click="nextVideo"
                >
                  →
                </button>
              </div>
            </div>
          </div>
        </div>

        <div v-else-if="!postStore.loading" class="prime-work empty-work dark-frame">
          <span>{{ sectionExtra.featured_empty_label }}</span>
          <h2>{{ sectionExtra.featured_empty_title }}</h2>
          <p>{{ sectionExtra.featured_empty_body }}</p>
        </div>

        <aside class="reel-index dark-frame" aria-label="剪辑作品列表">
          <div class="reel-index-head">
            <span>REEL INDEX</span>
            <span>{{ videoPosts.length }} CUTS</span>
          </div>

          <div v-if="videoPosts.length" class="reel-rows">
            <div
              v-for="(post, index) in videoPosts"
              :key="post.id"
              class="reel-row"
              :class="{ active: currentVideo && post.id === currentVideo.id }"
              @click="selectVideo(index)"
            >
              <span class="reel-no">{{ String(index + 1).padStart(2, '0') }}</span>
              <div class="reel-thumb">
                <img v-if="post.cover_image" :src="post.cover_image" :alt="post.title" loading="lazy" />
                <span v-else>CUT</span>
              </div>
              <div class="reel-info">
                <strong>{{ post.title }}</strong>
                <small>{{ categoryName(post) }}</small>
              </div>
              <a
                class="reel-ext"
                :href="videoHref(post)"
                target="_blank"
                rel="noreferrer"
                :aria-label="`打开 ${post.title}`"
                title="在新标签页打开"
                @click.stop
              >
                ↗
              </a>
            </div>
          </div>

          <div v-else-if="postStore.loading" class="reel-loading">
            <strong>{{ sectionExtra.loading_title }}</strong>
            <small>{{ sectionExtra.loading_label }}</small>
          </div>
        </aside>
      </main>

      <PaginationControls
        :current-page="postStore.currentPage"
        :total-count="postStore.totalCount"
        :page-size="POSTS_PAGE_SIZE"
        :loading="postStore.loading"
        accent="#f472b6"
        @change="fetchPage"
      />
    </div>
  </section>
</template>

<style lang="scss" scoped>
.frame-page {
  min-height: 100vh;
  position: relative;
  overflow: hidden;
  background: #07050a;
  color: var(--color-ink);
}

:deep(.light-rays-container) {
  position: fixed;
  inset: 0;
  z-index: 0;
  opacity: 0.92;
  filter: brightness(1.18) saturate(1.12);
}

.frame-vignette {
  position: fixed;
  inset: 0;
  z-index: 1;
  pointer-events: none;
  background:
    radial-gradient(circle at 58% 8%, rgba(244, 114, 182, 0.2), transparent 36%),
    linear-gradient(90deg, rgba(7, 5, 10, 0.72) 0%, rgba(7, 5, 10, 0.3) 48%, rgba(7, 5, 10, 0.68) 100%),
    linear-gradient(180deg, rgba(7, 5, 10, 0.08) 0%, rgba(7, 5, 10, 0.82) 100%);
}

.frame-shell {
  width: min(1180px, calc(100% - 48px));
  margin: 0 auto;
  padding: 108px 0 76px;
  position: relative;
  z-index: 2;
}

.showcase-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(300px, 390px);
  align-items: end;
  gap: 32px;
  margin-bottom: 34px;
}

.showcase-copy {
  max-width: 760px;

  h1 {
    margin: 16px 0 18px;
    font-family: var(--font-heading);
    font-size: clamp(54px, 9vw, 116px);
    line-height: 0.84;
    color: #fbf2f7;
    text-shadow: 0 0 42px rgba(244, 114, 182, 0.2);
    overflow-wrap: anywhere;
  }

  p {
    max-width: 620px;
    color: rgba(244, 232, 240, 0.72);
    font-size: 16px;
    line-height: 1.75;
  }
}

.showcase-kicker {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 4px 12px;
  border: 1px solid rgba(244, 114, 182, 0.34);
  border-radius: 3px;
  color: #f9a8d4;
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  background: rgba(16, 7, 14, 0.72);
}

.showcase-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 24px;
}

.showcase-chip {
  min-height: 36px;
  padding: 0 14px;
  border: 1px solid rgba(255, 210, 236, 0.16);
  border-radius: 3px;
  color: rgba(255, 236, 247, 0.74);
  background: rgba(14, 8, 14, 0.76);
  font-family: var(--font-mono);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.22s ease;

  &.active,
  &:hover {
    color: #14060f;
    border-color: #f472b6;
    background: #f472b6;
  }
}

.dark-frame {
  position: relative;
  overflow: hidden;
  border: 1px solid rgba(255, 232, 246, 0.09);
  border-radius: 4px;
  background: rgba(11, 7, 14, 0.86);
  box-shadow: 0 20px 52px rgba(0, 0, 0, 0.52);

  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 1px;
    background: linear-gradient(90deg, rgba(244, 114, 182, 0.55), rgba(255, 255, 255, 0.12) 45%, transparent 82%);
    pointer-events: none;
  }
}

.showcase-panel {
  padding: 22px 24px;
}

.panel-topline,
.work-meta,
.reel-index-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  color: rgba(255, 220, 241, 0.52);
  font-family: var(--font-mono);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.12em;
}

.panel-stats {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin: 22px 0 20px;
  padding: 18px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.07);
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);

  strong {
    display: block;
    color: #fff3fa;
    font-family: var(--font-heading);
    font-size: 32px;
    line-height: 1;
  }

  span {
    display: block;
    margin-top: 8px;
    color: rgba(255, 232, 246, 0.54);
    font-family: var(--font-mono);
    font-size: 11px;
  }
}

.signal-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 14px;

  span {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    color: rgba(255, 232, 246, 0.72);
    font-family: var(--font-mono);
    font-size: 11.5px;

    i {
      width: 5px;
      height: 5px;
      background: #f472b6;
      transform: rotate(45deg);
      opacity: 0.78;
    }
  }
}

.showcase-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.32fr) minmax(300px, 380px);
  gap: 20px;
  align-items: stretch;
}

.prime-work {
  display: flex;
  flex-direction: column;
}

.work-media {
  position: relative;
  display: block;
  aspect-ratio: 16 / 9;
  overflow: hidden;
  background: #0a070d;
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);

  img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    transition: transform 0.55s cubic-bezier(0.22, 1, 0.36, 1), filter 0.45s ease;
  }

  &:hover {
    img {
      transform: scale(1.04);
      filter: brightness(0.84);
    }

    .media-play-veil {
      opacity: 1;
    }

    .play-badge {
      transform: scale(1);
    }
  }
}

.media-play-veil {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  background: rgba(8, 4, 12, 0.34);
  opacity: 0;
  transition: opacity 0.28s ease;
}

.play-badge {
  width: 60px;
  height: 60px;
  border-radius: 999px;
  border: 1px solid rgba(244, 114, 182, 0.65);
  background: rgba(14, 6, 16, 0.78);
  color: #fff2fa;
  display: grid;
  place-items: center;
  padding-left: 3px;
  transform: scale(0.88);
  transition: transform 0.28s ease;
}

.vf-corner {
  position: absolute;
  width: 14px;
  height: 14px;
  border-color: rgba(255, 240, 248, 0.6);
  border-style: solid;
  border-width: 0;
  pointer-events: none;

  &.tl { top: 14px; left: 14px; border-top-width: 1px; border-left-width: 1px; }
  &.tr { top: 14px; right: 14px; border-top-width: 1px; border-right-width: 1px; }
  &.bl { bottom: 14px; left: 14px; border-bottom-width: 1px; border-left-width: 1px; }
  &.br { bottom: 14px; right: 14px; border-bottom-width: 1px; border-right-width: 1px; }
}

.work-fallback {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: rgba(244, 114, 182, 0.32);
  font-family: var(--font-heading);

  small {
    color: rgba(255, 210, 236, 0.62);
    font-family: var(--font-mono);
    font-size: 11px;
    letter-spacing: 0.14em;
    text-transform: uppercase;
  }

  span {
    font-size: 64px;
    line-height: 0.9;
  }
}

.work-copy {
  padding: 24px 28px 26px;
  display: flex;
  flex-direction: column;
  flex: 1;
}

.work-cat {
  color: #f472b6;
}

.work-title-link {
  color: inherit;
  text-decoration: none;

  h2 {
    margin: 14px 0 0;
    color: #fbf2f7;
    font-family: var(--font-heading);
    font-size: clamp(26px, 3vw, 38px);
    line-height: 1.15;
    transition: color 0.2s ease;
  }

  &:hover h2 {
    color: #f9a8d4;
  }
}

.work-excerpt {
  margin-top: 10px;
  color: rgba(244, 230, 238, 0.64);
  font-size: 14.5px;
  line-height: 1.65;
}

.work-actions {
  margin-top: auto;
  padding-top: 22px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}

.watch-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px 18px;
  border-radius: 3px;
  border: 1px solid rgba(244, 114, 182, 0.5);
  background: rgba(244, 114, 182, 0.14);
  color: #ffe4f3;
  font-size: 13px;
  font-weight: 600;
  text-decoration: none;
  transition: all 0.22s ease;

  &:hover {
    background: #f472b6;
    color: #160510;
    border-color: #f472b6;
  }
}

.reel-controls {
  display: inline-flex;
  gap: 8px;
}

.ctrl-btn {
  width: 38px;
  height: 38px;
  border-radius: 3px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.03);
  color: rgba(255, 236, 247, 0.78);
  font-size: 15px;
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    color: #ffffff;
    border-color: rgba(244, 114, 182, 0.55);
    background: rgba(244, 114, 182, 0.14);
  }
}

.empty-work {
  min-height: 360px;
  padding: 32px;
  justify-content: flex-end;
  gap: 10px;

  > span {
    color: #f472b6;
    font-family: var(--font-mono);
    font-size: 11px;
    letter-spacing: 0.14em;
  }
}

.reel-index {
  display: flex;
  flex-direction: column;
}

.reel-index-head {
  padding: 18px 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.075);
}

.reel-rows {
  display: flex;
  flex-direction: column;
}

.reel-row {
  position: relative;
  display: grid;
  grid-template-columns: 26px 76px minmax(0, 1fr) 28px;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.065);
  cursor: pointer;
  transition: background 0.22s ease;

  &::before {
    content: '';
    position: absolute;
    left: 0;
    top: 10px;
    bottom: 10px;
    width: 2px;
    background: #f472b6;
    transform: scaleY(0);
    transition: transform 0.22s ease;
  }

  &:hover {
    background: rgba(255, 255, 255, 0.03);
  }

  &.active {
    background: rgba(244, 114, 182, 0.08);

    &::before {
      transform: scaleY(1);
    }

    .reel-no {
      color: #f472b6;
    }

    .reel-info strong {
      color: #ffffff;
    }
  }
}

.reel-no {
  font-family: var(--font-mono);
  font-size: 12px;
  color: rgba(255, 232, 246, 0.42);
}

.reel-thumb {
  width: 76px;
  aspect-ratio: 16 / 10;
  border-radius: 2px;
  overflow: hidden;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: #140b18;
  display: grid;
  place-items: center;

  img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }

  span {
    font-family: var(--font-mono);
    font-size: 10px;
    color: rgba(244, 114, 182, 0.45);
  }
}

.reel-info {
  min-width: 0;

  strong {
    display: block;
    color: rgba(255, 242, 250, 0.88);
    font-size: 14px;
    line-height: 1.35;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  small {
    display: block;
    margin-top: 4px;
    color: rgba(255, 232, 246, 0.46);
    font-family: var(--font-mono);
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
  }
}

.reel-ext {
  width: 28px;
  height: 28px;
  display: grid;
  place-items: center;
  border-radius: 3px;
  color: rgba(255, 232, 246, 0.48);
  text-decoration: none;
  font-size: 14px;
  transition: color 0.2s ease, background 0.2s ease;

  &:hover {
    color: #f472b6;
    background: rgba(244, 114, 182, 0.14);
  }
}

.reel-loading {
  padding: 24px 20px;
  display: flex;
  flex-direction: column;
  gap: 6px;

  small {
    color: rgba(255, 232, 246, 0.48);
    font-family: var(--font-mono);
    font-size: 11px;
  }
}

@media (max-width: 960px) {
  .frame-shell {
    width: min(100% - 32px, 760px);
    padding-top: 96px;
  }

  .showcase-hero,
  .showcase-layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .showcase-copy h1 {
    font-size: clamp(42px, 16vw, 68px);
  }

  .work-copy {
    padding: 20px;
  }

  .reel-row {
    grid-template-columns: 24px 64px minmax(0, 1fr) 26px;
    padding: 12px 14px;
  }

  .reel-thumb {
    width: 64px;
  }
}
</style>
