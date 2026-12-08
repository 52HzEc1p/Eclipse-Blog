<script setup>
import { onMounted, onUnmounted, ref, computed, reactive } from 'vue'
import { useRouter } from 'vue-router'
import gsap from 'gsap'
import { getSectionPage } from '../api'
import EvilEye from '../components/effects/EvilEye.vue'
import BorderGlow from '../components/effects/BorderGlow.vue'
import TrueFocus from '../components/effects/TrueFocus.vue'
import ShinyText from '../components/effects/ShinyText.vue'
import { site } from '../config/site'

const router = useRouter()
const heroRef = ref(null)
const titleRef = ref(null)
const sloganRef = ref(null)
const scrollRef = ref(null)
const sectionsRef = ref(null)
const prefersReducedMotion = ref(false)
const eyeState = reactive({
  openProgress: 0.0,
  isClosing: false,
})
let introTimeline = null
let isClosingForNavigation = false

// 视频背景: 为空时只显示 EvilEye 效果，有值时渲染视频
const videoSrc = ref('')
const hasVideo = computed(() => !!videoSrc.value)

const defaultSectionLinks = [
  {
    section: 'ctf',
    roman: 'I',
    name: 'Articles',
    path: '/ctf',
    color: 'var(--color-ctf)',
    desc: '文章 · 笔记 · 随笔',
    icon: 'blade',
    glowColors: ['#22d3ee', '#38bdf8', '#6366f1'],
  },
  {
    section: 'editing',
    roman: 'II',
    name: 'Projects',
    path: '/editing',
    color: 'var(--color-editing)',
    desc: '作品 · 演示 · 创作过程',
    icon: 'keyframe',
    glowColors: ['#f472b6', '#e879f9', '#fb7185'],
  },
  {
    section: 'games',
    roman: 'III',
    name: 'Gallery',
    path: '/games',
    color: 'var(--color-games)',
    desc: '影像 · 片段 · 灵感收藏',
    icon: 'crosshair',
    glowColors: ['#a78bfa', '#c084fc', '#818cf8'],
  },
]
const sectionLinks = ref(defaultSectionLinks.map(link => ({ ...link })))

function getIcon(name) {
  const icons = {
    // Articles: angular emblem
    blade: `<svg viewBox="0 0 40 40" aria-hidden="true"><path class="emblem-dim" d="M20 4.5 31 11v14.5L20 35.5 9 25.5V11L20 4.5Z"/><path class="emblem-bright" d="M20 7.5v25M14.5 14 20 19.5 25.5 14"/><path class="emblem-stroke" d="M15.5 25.5 20 30l4.5-4.5"/><circle class="emblem-dot" cx="20" cy="13.5" r="1.4"/></svg>`,
    // Projects: cinema frame brackets + diamond keyframes
    keyframe: `<svg viewBox="0 0 40 40" aria-hidden="true"><path class="emblem-dim" d="M6 13V8h5M34 13V8h-5M6 27v5h5M34 27v5h-5"/><path class="emblem-stroke" d="M8 20h6M26 20h6"/><path class="emblem-bright" d="M20 12.5 26 20l-6 7.5L14 20l6-7.5Z"/><path class="emblem-fill" d="M20 15.8 23.4 20 20 24.2 16.6 20 20 15.8Z"/><circle class="emblem-dot" cx="10.5" cy="20" r="1.3"/><circle class="emblem-dot" cx="29.5" cy="20" r="1.3"/></svg>`,
    // Gallery: crosshair + 4-point star
    crosshair: `<svg viewBox="0 0 40 40" aria-hidden="true"><circle class="emblem-dim" cx="20" cy="20" r="12.5"/><path class="emblem-stroke" d="M20 4v5.5M20 30.5V36M4 20h5.5M30.5 20H36"/><path class="emblem-bright" d="M20 12.2 22.3 17.7 27.8 20 22.3 22.3 20 27.8 17.7 22.3 12.2 20 17.7 17.7 20 12.2Z"/><circle class="emblem-dot" cx="20" cy="20" r="1.5"/></svg>`,
  }
  return icons[name] || ''
}

function navigateTo(path) {
  router.push(path)
}

function closeEyeAndNavigate(path) {
  if (!path || isClosingForNavigation) return
  isClosingForNavigation = true
  eyeState.isClosing = true
  introTimeline?.kill()
  gsap.killTweensOf(eyeState)
  gsap.killTweensOf(heroRef.value)
  window.scrollTo({ top: 0, left: 0, behavior: 'auto' })
  gsap.set(heroRef.value, { opacity: 1, y: 0, filter: 'none' })
  const eyeDuration = prefersReducedMotion.value ? 1.0 : 1.55

  const closingTargets = [
    titleRef.value,
    sloganRef.value,
    scrollRef.value,
  ].filter(Boolean)

  const tl = gsap.timeline({
    onComplete: () => router.push(path),
  })

  tl.to(closingTargets, {
    opacity: 0,
    y: -16,
    duration: 0.45,
    ease: 'power2.in',
  }, 0)
  .to(eyeState, {
    openProgress: 0.0,
    duration: eyeDuration,
    ease: 'power3.inOut',
  }, 0)
}

function playIntro() {
  isClosingForNavigation = false
  eyeState.isClosing = false
  introTimeline?.kill()
  gsap.killTweensOf([eyeState, titleRef.value, sloganRef.value, scrollRef.value])
  eyeState.openProgress = 0.0
  gsap.set(heroRef.value, { opacity: 1, y: 0, filter: 'none' })
  gsap.set([titleRef.value, sloganRef.value, scrollRef.value], { opacity: 0, y: 0 })

  // Deliberate 3-beat cinematic pacing:
  // 0.0-0.9s crimson lightning strike -> 0.9-1.7s abyss rift hold -> 1.7-3.7s grand tear expansion
  const introDuration = prefersReducedMotion.value ? 1.5 : 3.7
  const titleDelay = prefersReducedMotion.value ? 0.65 : 2.15

  const tl = gsap.timeline({ delay: 0.06 })
  introTimeline = tl

  tl.to(eyeState, {
    openProgress: 1,
    duration: introDuration,
    ease: 'none',
  }, 0)
  .fromTo(titleRef.value, {
    y: 34,
    opacity: 0,
  }, {
    y: 0,
    opacity: 1,
    duration: 1.25,
    ease: 'power3.out',
  }, titleDelay)
  .fromTo(sloganRef.value, {
    y: 18,
    opacity: 0,
  }, {
    y: 0,
    opacity: 1,
    duration: 0.85,
    ease: 'power3.out',
  }, '-=0.55')
  .fromTo(scrollRef.value, {
    opacity: 0,
  }, {
    opacity: 1,
    duration: 0.55,
    ease: 'power2.out',
  }, '-=0.25')
}

function handleCloseAndNavigate(event) {
  closeEyeAndNavigate(event.detail?.path)
}

onMounted(() => {
  Promise.all(
    defaultSectionLinks.map(async (link) => {
      try {
        const page = await getSectionPage(link.section)
        return {
          ...link,
          name: page.title || link.name,
          desc: page.description || link.desc,
        }
      } catch {
        return link
      }
    })
  ).then((links) => {
    sectionLinks.value = links
  })

  window.scrollTo({ top: 0, left: 0, behavior: 'auto' })
  window.addEventListener('eclipse:home-close-and-navigate', handleCloseAndNavigate)
  prefersReducedMotion.value = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  playIntro()

  // 滚动时 Hero 淡出
  gsap.to(heroRef.value, {
    opacity: 0,
    y: -50,
    scrollTrigger: {
      trigger: heroRef.value,
      start: 'top top',
      end: '80% top',
      scrub: true,
    },
  })

  // 板块卡片交错入场
  if (sectionsRef.value) {
    gsap.from(sectionsRef.value.querySelectorAll('.section-card-wrapper'), {
      y: 40,
      opacity: 0,
      duration: 0.7,
      stagger: 0.12,
      ease: 'power3.out',
      scrollTrigger: { trigger: sectionsRef.value, start: 'top 80%' },
    })
  }
})

onUnmounted(() => {
  window.removeEventListener('eclipse:home-close-and-navigate', handleCloseAndNavigate)
  introTimeline?.kill()
})
</script>

<template>
  <div class="home">
    <!-- Hero 区域 -->
    <section ref="heroRef" class="hero">
      <!-- 视频背景 -->
      <video
        v-if="hasVideo"
        class="hero-video"
        :src="videoSrc"
        autoplay
        muted
        loop
        playsinline
      ></video>

      <!-- EvilEye 邪眼背景 (深渊靛紫 + 蚀之绯红内核 + 猩红雷劈裂隙开屏) -->
      <EvilEye
        eye-color="#5b5ee8"
        core-color="#dc2626"
        :core-mix="0.86"
        :intensity="1.05"
        :pupil-size="0.68"
        :iris-width="0.25"
        :glow-intensity="0.48"
        :scale="0.95"
        :noise-scale="1"
        :pupil-follow="1.0"
        :flame-speed="0.58"
        :open-progress="eyeState.openProgress"
        :is-closing="eyeState.isClosing"
        :tremor-intensity="0.82"
        :tremor-speed="1.08"
        background-color="#09080f"
      />

      <!-- 暗色渐变遮罩 (保证文字可读性) -->
      <div class="hero-overlay"></div>

      <!-- 内容 -->
      <div class="hero-content">
        <h1 class="sr-only">{{ site.heroTitle }}</h1>
        <div ref="titleRef" class="hero-title-wrap">
          <TrueFocus
            :sentence="site.heroTitle"
            :blur-amount="5"
            border-color="#dc2626"
            glow-color="rgba(220, 38, 38, 0.58)"
            :animation-duration="0.6"
            :pause-between-animations="1.5"
            font-size="clamp(48px, 10vw, 100px)"
          />
        </div>
        <div ref="sloganRef" class="hero-slogan">
          <ShinyText
            :text="site.slogan"
            :speed="3"
            color="#b6b0c4"
            shine-color="#fecaca"
            :spread="120"
            class="slogan-text"
          />
        </div>
        <div ref="scrollRef" class="scroll-hint">
          <span class="scroll-arrow"></span>
        </div>
      </div>

      <button
        type="button"
        class="replay-intro-btn"
        title="重播开屏动画"
        aria-label="重播开屏动画"
        @click.stop="playIntro()"
      >
        ↻
      </button>
    </section>

    <!-- 板块入口 -->
    <section ref="sectionsRef" class="sections container">
      <div class="section-cards">
        <div
          v-for="s in sectionLinks"
          :key="s.path"
          class="section-card-wrapper"
        >
          <BorderGlow
            :background-color="'rgba(18, 18, 26, 0.8)'"
            :colors="s.glowColors"
            :edge-sensitivity="25"
            :glow-radius="30"
            :glow-intensity="1.2"
            :border-radius="8"
            :fill-opacity="0.4"
          >
            <router-link
              :to="s.path"
              class="section-card"
              :style="{ '--accent': s.color }"
            >
              <div class="card-head">
                <div class="card-emblem" v-html="getIcon(s.icon)"></div>
                <span class="card-roman">{{ s.roman }}</span>
              </div>
              <h3>{{ s.name }}</h3>
              <p>{{ s.desc }}</p>
              <span class="card-arrow">→</span>
            </router-link>
          </BorderGlow>
        </div>
      </div>
    </section>

    <!-- 页脚 -->
    <footer class="footer">
      <div class="container">
        <p class="footer-text">{{ site.name }} · {{ site.slogan }}</p>
        <p v-if="site.icpNumber" class="footer-icp">
          <a href="https://beian.miit.gov.cn/" target="_blank" rel="noopener noreferrer">
            {{ site.icpNumber }}
          </a>
        </p>
      </div>
    </footer>
  </div>
</template>

<style lang="scss" scoped>
// === Hero ===
.hero {
  height: 100vh;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: #0a0a0f;
}

.hero-video {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  z-index: 0;
}

:deep(.evil-eye-container) {
  z-index: 1;
}

.hero-overlay {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(ellipse 46% 32% at 50% 50%, rgba(7, 6, 12, 0.62) 0%, rgba(7, 6, 12, 0.24) 52%, transparent 78%),
    linear-gradient(
      to bottom,
      rgba(9, 8, 15, 0.14) 0%,
      rgba(9, 8, 15, 0.2) 52%,
      rgba(9, 8, 15, 0.9) 100%
    );
  z-index: 3;
  pointer-events: none;
}

.hero-content {
  position: relative;
  z-index: 4;
  text-align: center;
  pointer-events: none;
}

.hero-title-wrap {
  display: flex;
  justify-content: center;
  filter: drop-shadow(0 6px 28px rgba(0, 0, 0, 0.78)) drop-shadow(0 0 60px rgba(220, 38, 38, 0.22));
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.hero-slogan {
  font-size: 17px;
  margin-top: 18px;
  letter-spacing: 4px;
  font-family: var(--font-heading);
  text-shadow: 0 4px 18px rgba(0, 0, 0, 0.92);

  .slogan-text {
    font-family: inherit;
  }
}

.scroll-hint {
  margin-top: 64px;
  display: flex;
  justify-content: center;

  .scroll-arrow {
    display: block;
    width: 24px;
    height: 24px;
    border-right: 2px solid var(--color-ink-muted);
    border-bottom: 2px solid var(--color-ink-muted);
    transform: rotate(45deg);
    animation: scrollBounce 2s infinite;
  }
}

@keyframes scrollBounce {
  0%, 100% { transform: rotate(45deg) translateY(0); opacity: 1; }
  50% { transform: rotate(45deg) translateY(8px); opacity: 0.5; }
}

.replay-intro-btn {
  position: absolute;
  right: 24px;
  bottom: 86px;
  z-index: 6;
  width: 36px;
  height: 36px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(9, 8, 15, 0.58);
  color: rgba(232, 224, 220, 0.62);
  font-size: 16px;
  cursor: pointer;
  display: grid;
  place-items: center;
  backdrop-filter: blur(10px);
  transition: color 0.22s ease, border-color 0.22s ease, background 0.22s ease, transform 0.25s ease;

  &:hover {
    color: #fecaca;
    border-color: rgba(220, 38, 38, 0.52);
    background: rgba(220, 38, 38, 0.16);
    transform: rotate(-45deg);
  }
}

// === 板块入口 ===
.sections {
  padding: 80px 24px;
}

.section-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 28px;
  align-items: stretch;

  @media (max-width: 768px) {
    grid-template-columns: 1fr;
  }
}

.section-card-wrapper {
  cursor: pointer;
  height: 100%;
}

:deep(.border-glow-card),
:deep(.border-glow-inner) {
  height: 100%;
}

.section-card {
  display: flex;
  flex-direction: column;
  padding: 34px 30px 32px;
  text-decoration: none;
  color: var(--color-ink);
  position: relative;
  min-height: 230px;
  height: 100%;

  .card-head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    margin-bottom: 26px;
    padding-bottom: 18px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  }

  .card-roman {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 18px;
    font-weight: 600;
    letter-spacing: 0.14em;
    color: rgba(232, 226, 218, 0.34);
    transition: color 0.3s ease;
  }

  .card-emblem {
    width: 44px;
    height: 44px;
    display: grid;
    place-items: center;
    color: var(--accent);

    :deep(svg) {
      width: 42px;
      height: 42px;
      overflow: visible;
      filter: drop-shadow(0 0 12px color-mix(in srgb, var(--accent) 26%, transparent));
      transition: transform 0.32s cubic-bezier(0.22, 1, 0.36, 1), filter 0.32s ease;
    }

    :deep(.emblem-dim) {
      fill: none;
      stroke: currentColor;
      stroke-width: 1.25;
      stroke-linecap: square;
      stroke-linejoin: miter;
      opacity: 0.48;
    }

    :deep(.emblem-stroke) {
      fill: none;
      stroke: currentColor;
      stroke-width: 1.4;
      stroke-linecap: square;
      stroke-linejoin: miter;
      opacity: 0.78;
    }

    :deep(.emblem-bright) {
      fill: none;
      stroke: #f6f2ea;
      stroke-width: 1.55;
      stroke-linecap: square;
      stroke-linejoin: miter;
      opacity: 0.94;
    }

    :deep(.emblem-fill) {
      fill: currentColor;
      opacity: 0.24;
    }

    :deep(.emblem-dot) {
      fill: currentColor;
      opacity: 0.95;
    }
  }

  h3 {
    font-family: var(--font-heading);
    font-size: 26px;
    font-weight: 700;
    color: #f4f0e8;
    margin-bottom: 10px;
    transition: color 0.25s ease;
  }

  p {
    font-size: 14.5px;
    color: var(--color-ink-muted);
    line-height: 1.65;
    min-height: 48px;
    max-width: 30ch;
    padding-right: 28px;
  }

  .card-arrow {
    position: absolute;
    bottom: 28px;
    right: 28px;
    font-size: 20px;
    color: var(--accent);
    opacity: 0.78;
    transition: transform 0.3s ease, opacity 0.3s ease;
  }

  &:hover .card-arrow {
    transform: translateX(6px);
    opacity: 1;
  }

  &:hover h3 {
    color: var(--accent);
  }

  &:hover .card-roman {
    color: color-mix(in srgb, var(--accent) 72%, #f4f0e8);
  }

  &:hover .card-emblem :deep(svg) {
    transform: translateY(-2px) scale(1.06);
    filter: drop-shadow(0 0 18px color-mix(in srgb, var(--accent) 52%, transparent));
  }
}

// === 页脚 ===
.footer {
  padding: 40px 0;
  border-top: 1px solid var(--color-hairline);
  text-align: center;

  .footer-text {
    font-size: 13px;
    color: var(--color-ink-muted);
  }

  .footer-icp {
    margin-top: 8px;
    font-size: 13px;

    a {
      color: var(--color-ink-muted);

      &:hover {
        color: var(--color-accent-glow);
      }
    }
  }
}
</style>
