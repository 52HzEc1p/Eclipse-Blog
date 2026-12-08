<script setup>
import DecryptedText from '../effects/DecryptedText.vue'
import { site } from '../../config/site'

defineProps({
  size: { type: Number, default: 32 },
  showText: { type: Boolean, default: true },
  animated: { type: Boolean, default: true },
})
</script>

<template>
  <span class="brand-logo">
    <svg
      class="brand-mark"
      :width="size"
      :height="size"
      viewBox="0 0 64 64"
      fill="none"
      aria-hidden="true"
    >
      <defs>
        <radialGradient id="navBerserkAura" cx="50%" cy="42%" r="56%">
          <stop offset="0%" stop-color="#ef4444" stop-opacity="0.44" />
          <stop offset="48%" stop-color="#991b1b" stop-opacity="0.2" />
          <stop offset="100%" stop-color="#070509" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="navCrimsonRing" x1="32" y1="8" x2="32" y2="54" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#fee2e2" />
          <stop offset="22%" stop-color="#ef4444" />
          <stop offset="65%" stop-color="#991b1b" />
          <stop offset="100%" stop-color="#450a0a" stop-opacity="0.45" />
        </linearGradient>
        <linearGradient id="navBrandSteel" x1="32" y1="7" x2="32" y2="57" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#fdfaf4" />
          <stop offset="58%" stop-color="#e7ded1" />
          <stop offset="100%" stop-color="#fca5a5" />
        </linearGradient>
      </defs>

      <circle cx="32" cy="31" r="28" fill="url(#navBerserkAura)" />
      <circle cx="32" cy="31" r="21.2" stroke="url(#navCrimsonRing)" stroke-width="2.8" />
      <circle cx="32" cy="32.4" r="19.3" fill="#070509" />

      <path
        d="M32 7L33.4 12.2V51.2L32 57L30.6 51.2V12.2L32 7Z"
        fill="url(#navBrandSteel)"
      />
      <path
        d="M25.6 13.2L19.6 22.8L32 32.8L41.4 42.4L32 55.6"
        stroke="url(#navBrandSteel)"
        stroke-width="2.25"
        stroke-linecap="round"
        stroke-linejoin="miter"
        stroke-miterlimit="8"
      />
      <path
        d="M38.4 13.2L44.4 22.8L32 32.8L22.6 42.4L32 55.6"
        stroke="url(#navBrandSteel)"
        stroke-width="2.25"
        stroke-linecap="round"
        stroke-linejoin="miter"
        stroke-miterlimit="8"
      />
    </svg>

    <span v-if="showText" class="brand-wordmark">
      <DecryptedText
        v-if="animated"
        :text="site.name"
        :speed="40"
        :max-iterations="8"
        class="logo-text"
      />
      <span v-else class="logo-text">{{ site.name }}</span>
    </span>
  </span>
</template>

<style lang="scss" scoped>
.brand-logo {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.brand-mark {
  flex-shrink: 0;
  display: block;
  filter: drop-shadow(0 0 10px rgba(220, 38, 38, 0.3));
  transition: transform 0.32s ease, filter 0.32s ease;
}

.brand-logo:hover .brand-mark {
  transform: scale(1.07);
  filter: drop-shadow(0 0 16px rgba(239, 68, 68, 0.58));
}

.brand-wordmark {
  display: inline-flex;
  align-items: baseline;
}

.logo-text {
  font-family: var(--font-heading);
  font-size: 19px;
  font-weight: 700;
  color: #f6f2eb;
  letter-spacing: -0.01em;
}
</style>
