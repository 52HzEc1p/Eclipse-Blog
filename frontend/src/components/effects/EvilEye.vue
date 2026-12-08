<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { Renderer, Program, Mesh, Triangle, Texture } from 'ogl'

const props = defineProps({
  eyeColor: { type: String, default: '#6366f1' },
  coreColor: { type: String, default: '#dc2626' },
  coreMix: { type: Number, default: 0.8 },
  intensity: { type: Number, default: 1.5 },
  pupilSize: { type: Number, default: 0.6 },
  irisWidth: { type: Number, default: 0.25 },
  glowIntensity: { type: Number, default: 0.35 },
  scale: { type: Number, default: 0.8 },
  noiseScale: { type: Number, default: 1.0 },
  pupilFollow: { type: Number, default: 1.0 },
  flameSpeed: { type: Number, default: 1.0 },
  backgroundColor: { type: String, default: '#000000' },
  openProgress: { type: Number, default: 1.0 },
  isClosing: { type: Boolean, default: false },
  tremorIntensity: { type: Number, default: 0 },
  tremorSpeed: { type: Number, default: 1.0 },
  enableFocusPulse: { type: Boolean, default: true },
})

const containerRef = ref(null)
let animationFrameId = null
let cleanupFn = null

function hexToVec3(hex) {
  const h = hex.replace('#', '')
  return [
    parseInt(h.slice(0, 2), 16) / 255,
    parseInt(h.slice(2, 4), 16) / 255,
    parseInt(h.slice(4, 6), 16) / 255,
  ]
}

function generateNoiseTexture(size = 256) {
  const data = new Uint8Array(size * size * 4)
  function hash(x, y, s) {
    let n = x * 374761393 + y * 668265263 + s * 1274126177
    n = Math.imul(n ^ (n >>> 13), 1274126177)
    return ((n ^ (n >>> 16)) >>> 0) / 4294967296
  }
  function noise(px, py, freq, seed) {
    const fx = (px / size) * freq
    const fy = (py / size) * freq
    const ix = Math.floor(fx)
    const iy = Math.floor(fy)
    const tx = fx - ix
    const ty = fy - iy
    const w = freq | 0
    const v00 = hash(((ix % w) + w) % w, ((iy % w) + w) % w, seed)
    const v10 = hash((((ix + 1) % w) + w) % w, ((iy % w) + w) % w, seed)
    const v01 = hash(((ix % w) + w) % w, (((iy + 1) % w) + w) % w, seed)
    const v11 = hash((((ix + 1) % w) + w) % w, (((iy + 1) % w) + w) % w, seed)
    return v00 * (1 - tx) * (1 - ty) + v10 * tx * (1 - ty) + v01 * (1 - tx) * ty + v11 * tx * ty
  }
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      let v = 0
      let amp = 0.4
      let totalAmp = 0
      for (let o = 0; o < 8; o++) {
        const f = 32 * (1 << o)
        v += amp * noise(x, y, f, o * 31)
        totalAmp += amp
        amp *= 0.65
      }
      v /= totalAmp
      v = (v - 0.5) * 2.2 + 0.5
      v = Math.max(0, Math.min(1, v))
      const val = Math.round(v * 255)
      const i = (y * size + x) * 4
      data[i] = val
      data[i + 1] = val
      data[i + 2] = val
      data[i + 3] = 255
    }
  }
  return data
}

const vertexShader = `
attribute vec2 uv;
attribute vec2 position;
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = vec4(position, 0, 1);
}
`

const fragmentShader = `
precision highp float;

uniform float uTime;
uniform vec3 uResolution;
uniform sampler2D uNoiseTexture;
uniform float uPupilSize;
uniform float uIrisWidth;
uniform float uGlowIntensity;
uniform float uIntensity;
uniform float uScale;
uniform float uNoiseScale;
uniform vec2 uIrisOffset;
uniform vec2 uPupilOffset;
uniform float uMouseActive;
uniform float uFlameSpeed;
uniform float uOpenProgress;
uniform float uIsClosing;
uniform float uTremor;
uniform float uPulse;
uniform vec3 uEyeColor;
uniform vec3 uCoreColor;
uniform float uCoreMix;
uniform vec3 uBgColor;

// Sharp 4-octave jagged lightning path (high-voltage angular kinks + fine electric crackle)
float boltZig(float y, float seed) {
  float z = 0.0;
  z += (abs(fract(y * 1.65 + seed) * 2.0 - 1.0) - 0.5) * 0.24;
  z += (abs(fract(y * 4.35 - seed * 1.9) * 2.0 - 1.0) - 0.5) * 0.115;
  z += (abs(fract(y * 10.7 + seed * 3.1) * 2.0 - 1.0) - 0.5) * 0.048;
  z += (abs(fract(y * 23.5 - seed * 4.7) * 2.0 - 1.0) - 0.5) * 0.018;
  // Pull bolt fiercely through the eyeball center while staying wild above & below
  float pinch = smoothstep(0.0, 0.52, abs(y)) * 0.72 + 0.28;
  return z * pinch;
}

// Inverse-distance plasma glow: razor white-hot filament + electric scarlet sheath
vec2 plasmaArc(float dist, float coreW, float sheathW) {
  float core = pow(coreW / (dist + coreW), 2.5);
  float sheath = pow(sheathW / (dist + sheathW), 1.85);
  return vec2(core, sheath);
}

void main() {
  vec2 screenUv = (gl_FragCoord.xy * 2.0 - uResolution.xy) / uResolution.y;
  screenUv /= uScale;
  float openAmount = clamp(uOpenProgress, 0.0, 1.0);

  // Layer 1 (fixed): outer eye socket & wide flames anchored strictly at center
  vec2 socketUv = screenUv;
  // Layer 2 (autonomous): circular eyeball / iris gently prowls inside the fixed socket (ignores mouse)
  vec2 uv = screenUv - uIrisOffset;

  float ft = uTime * uFlameSpeed;

  // Seamless periodic polar coordinates for the eyeball / iris
  float polarRadius = length(uv) * 2.0;
  float theta = atan(uv.x, uv.y);
  float normAngle = theta / 6.2831853 + 0.5;
  float swirl = polarRadius * 0.068 + sin(ft * 0.22 + polarRadius * 1.5) * 0.015;

  vec4 noiseA = texture2D(uNoiseTexture, vec2(polarRadius * 0.2 * uNoiseScale - ft * 0.1, (normAngle + swirl) * 4.0));
  vec4 noiseB = texture2D(uNoiseTexture, vec2(polarRadius * 0.3 * uNoiseScale - ft * 0.2, (normAngle + swirl * 0.8) * 3.0));
  vec4 noiseC = texture2D(uNoiseTexture, vec2(polarRadius * 0.1 * uNoiseScale - ft * 0.1, (normAngle + swirl * 0.6) * 3.0));

  float distanceMask = 1.0 - length(uv);

  // Inner iris ring (moves with autonomous eyeball)
  float innerRing = clamp(-1.0 * ((distanceMask - 0.7) / uIrisWidth), 0.0, 1.0);
  innerRing = (innerRing * distanceMask - 0.2) / 0.28;
  innerRing += noiseA.r - 0.5;
  innerRing *= 1.3;
  innerRing = clamp(innerRing, 0.0, 1.0);

  float outerRing = clamp(-1.0 * ((distanceMask - 0.5) / 0.2), 0.0, 1.0);
  outerRing = (outerRing * distanceMask - 0.1) / 0.38;
  outerRing += noiseC.r - 0.5;
  outerRing *= 1.3;
  outerRing = clamp(outerRing, 0.0, 1.0);

  float irisBody = innerRing + outerRing;

  // Inner eye texture (moves with autonomous eyeball)
  float innerEye = distanceMask - 0.2;
  innerEye *= noiseB.r * 2.0;

  // Layer 3 (mouse-steered): vertical crimson-rimmed slit pupil inside the moving eyeball
  // During opening, eyelids physically pry apart while the demonic pupil awakens & constricts sharply
  float wakeOpen = (uIsClosing > 0.5) ? smoothstep(0.08, 0.96, openAmount) : smoothstep(0.36, 0.96, openAmount);
  float wakeFocus = (uIsClosing > 0.5)
    ? 0.0
    : exp(-pow((openAmount - 0.64) / 0.13, 2.0));
  // Dilated dark slit when first cracked open -> snaps tight into razor predator slit as eye wakes
  float wakePupilConstriction = (uIsClosing > 0.5)
    ? mix(0.72, 1.0, wakeOpen)
    : mix(0.62, 1.0, smoothstep(0.42, 0.78, openAmount)) + wakeFocus * 0.24;

  float nerveJitter = (sin(uTime * 54.0) * 0.55 + sin(uTime * 119.0) * 0.45) * uTremor;
  vec2 pupilMicroShift = vec2(
    sin(uTime * 67.0) * 0.006,
    cos(uTime * 59.0) * 0.004
  ) * uTremor;

  vec2 relPupil = (uPupilOffset - uIrisOffset) + pupilMicroShift;
  vec2 pupilUv = uv - relPupil;

  // Subtle 3D eyeball foreshortening as the pupil glances sideways/up/down
  float foreshortenX = 1.0 + abs(relPupil.x) * 1.15;
  float foreshortenY = 1.0 + abs(relPupil.y) * 0.45;

  float slitTighten = (1.0 + uTremor * 0.42 + nerveJitter * 0.16 - uPulse * 0.22) * foreshortenX * wakePupilConstriction;
  float slitHeight = (2.22 - uTremor * 0.14 - wakeFocus * 0.18) * foreshortenY;
  float slitDist = length(pupilUv * vec2(8.6 * slitTighten, slitHeight));
  float pupil = 1.0 - slitDist;
  pupil *= uPupilSize;
  pupil = clamp(pupil, 0.0, 1.0);
  pupil /= 0.35;

  // Molten crimson eclipse corona hugging the movable red-rimmed pupil
  float gazeIntensityBoost = 1.0 + uMouseActive * 0.28 + uTremor * 0.92 + uPulse * 1.1 + wakeFocus * 0.95;
  float pupilRim = exp(-pow((slitDist - 0.88) / 0.25, 2.0)) * (0.76 + noiseA.r * 0.56) * gazeIntensityBoost;

  // Secondary crimson Geass iris ring hugs the eyeball core
  float innerEclipseHalo = exp(-pow((length(pupilUv) - 0.40) / 0.13, 2.0)) * (0.58 + noiseB.r * 0.72) * (1.0 + uMouseActive * 0.2 + uTremor * 0.45 + uPulse * 0.55 + wakeFocus * 0.65);

  // Outer eye socket flames use FIXED socketUv so the socket never shifts
  vec2 outerUv = socketUv / 1.34;
  float outerPolarRadius = length(outerUv) * 2.0;
  float outerNormAngle = atan(outerUv.x, outerUv.y) / 6.2831853 + 0.5;
  vec4 outerNoise = texture2D(
    uNoiseTexture,
    vec2(outerPolarRadius * 0.1 * uNoiseScale - ft * 0.1, (outerNormAngle + outerPolarRadius * 0.045) * 3.0)
  );
  float outerDistanceMask = 1.0 - length(outerUv);

  // Outer eye flames (deep abyssal indigo) — surge outward from the iris as the eyelids pry open
  float outerFlameSurge = (uIsClosing > 0.5)
    ? smoothstep(0.14, 0.86, openAmount)
    : smoothstep(0.46, 0.92, openAmount);
  float flameReach = mix(0.55, 2.65, pow(outerFlameSurge, 1.15));
  float radialFlameIgnite = 1.0 - smoothstep(flameReach - 0.55, flameReach + 0.25, length(socketUv));

  float outerEyeGlow = 1.0 - length(outerUv * vec2(0.5, 1.5));
  outerEyeGlow = clamp(outerEyeGlow + 0.5, 0.0, 1.0);
  outerEyeGlow += outerNoise.r - 0.5;
  float outerBgGlow = outerEyeGlow;
  outerEyeGlow = pow(outerEyeGlow, 2.0);
  outerEyeGlow += outerDistanceMask;
  outerEyeGlow *= uGlowIntensity;
  outerEyeGlow = clamp(outerEyeGlow, 0.0, 1.0);
  outerEyeGlow *= pow(1.0 - outerDistanceMask, 2.0) * 2.45 * radialFlameIgnite;

  outerBgGlow += outerDistanceMask;
  outerBgGlow = pow(outerBgGlow, 0.5);
  outerBgGlow *= 0.18 * radialFlameIgnite;

  // Dual-tone eye composition: abyssal indigo flames + crimson pupil/iris core
  float irisIgnite = (uIsClosing > 0.5)
    ? smoothstep(0.05, 0.55, openAmount)
    : smoothstep(0.24, 0.68, openAmount);
  float baseEnergy = clamp(max((irisBody + innerEye) * mix(0.42, 1.0, irisIgnite), outerEyeGlow + outerBgGlow * 0.9) - pupil, 0.0, 2.6);
  float radialCoreMask = smoothstep(0.92, 0.20, length(pupilUv)) * uCoreMix;

  vec3 tint = mix(uEyeColor, mix(uEyeColor, uCoreColor, 0.62), radialCoreMask * 0.76);
  vec3 eyeColorFull = tint * uIntensity * baseEnergy;

  vec3 hotCrimson = mix(uCoreColor, vec3(1.0, 0.78, 0.74), 0.24);
  eyeColorFull += hotCrimson * (pupilRim * 1.08 + innerEclipseHalo * 0.46) * uCoreMix * uIntensity * clamp(1.0 - pupil * 0.85, 0.0, 1.0);

  eyeColorFull = eyeColorFull / (1.0 + eyeColorFull * 0.22);
  eyeColorFull += uBgColor;

  vec3 finalColor = eyeColorFull;

  if (openAmount < 0.999) {
    float r = length(socketUv);
    float socketTheta = atan(socketUv.x, socketUv.y);
    float tearNoise = (noiseA.r - 0.5) * 0.28 + (noiseB.r - 0.5) * 0.14;
    float lidWisp = (outerNoise.r - 0.5) * 0.18 + (noiseA.r - 0.5) * 0.11;

    if (uIsClosing > 0.5) {
      // === CLOSING TO /about: HEAVY DEMONIC EYELIDS SLOWLY SEALING SHUT (ZERO LIGHTNING!) ===
      float lidClose = smoothstep(0.04, 0.96, openAmount);
      float lidHalfW = mix(0.68, 3.85, pow(lidClose, 1.15));
      float xUnclamped = abs(socketUv.x) / lidHalfW;
      float xNorm = clamp(xUnclamped, 0.0, 1.0);
      float upperArch = pow(max(0.0, 1.0 - xNorm * xNorm), 1.05);
      float lowerArch = pow(max(0.0, 1.0 - xNorm * xNorm), 1.35);
      float lidVortex = sin(3.0 * (socketTheta + r * 1.35) - lidClose * 4.2) * 0.065 * smoothstep(0.08, 0.65, lidClose) * (1.0 - smoothstep(0.75, 1.0, lidClose));

      float upperLidY = mix(0.0, 2.55, pow(lidClose, 1.55)) * upperArch + (lidWisp * 0.26 + lidVortex) * smoothstep(0.06, 0.55, lidClose);
      float lowerLidY = mix(0.0, 2.25, pow(lidClose, 1.42)) * lowerArch - (lidWisp * 0.22 - lidVortex) * smoothstep(0.06, 0.55, lidClose);

      float distToUpper = upperLidY - socketUv.y;
      float distToLower = socketUv.y + lowerLidY;
      float lidMargin = min(distToUpper, distToLower);
      float cornerMask = smoothstep(1.04, 0.92, xUnclamped);

      float lidOpenMask = smoothstep(-0.035, 0.055, lidMargin) * cornerMask * smoothstep(0.02, 0.12, openAmount);
      float shadowDepth = 1.0 - smoothstep(0.76, 1.0, lidClose);
      float upperShadow = mix(1.0, smoothstep(-0.01, 0.34, distToUpper), shadowDepth * 0.92);
      float lowerShadow = mix(1.0, smoothstep(-0.01, 0.22, distToLower), shadowDepth * 0.72);
      float lidShadow = upperShadow * lowerShadow;

      float seamFade = smoothstep(0.03, 0.22, openAmount) * (1.0 - smoothstep(0.80, 0.99, openAmount));
      float seamRim = exp(-pow(lidMargin / 0.048, 2.0)) * (0.55 + noiseA.r * 0.55) * smoothstep(1.02, 0.78, xUnclamped) * seamFade;

      vec3 shadowedEye = mix(uBgColor, eyeColorFull, lidShadow);
      finalColor = mix(uBgColor, shadowedEye, lidOpenMask);
      finalColor += mix(uCoreColor, uEyeColor, 0.42 * lidClose) * seamRim * 0.85;
    } else {
      // === OPENING: CRIMSON THUNDERBOLT -> ABYSS FISSURE -> DEMONIC EYELIDS PRYING OPEN ===
      // Beat 1 (0.00 - 0.29): Violent double-strike crimson plasma thunderbolt
      float strikeSweep = smoothstep(0.01, 0.11, openAmount);
      float boltHeadY = mix(1.32, -1.25, pow(strikeSweep, 0.72));
      float boltSpanY = smoothstep(boltHeadY - 0.04, boltHeadY + 0.10, socketUv.y) * smoothstep(1.35, 0.96, socketUv.y);

      // Double-strike high-voltage strobe: fierce initial strike -> brief dark split -> blinding restrike -> afterglow
      float strike1 = smoothstep(0.01, 0.04, openAmount) * (1.0 - smoothstep(0.125, 0.155, openAmount));
      float strike2 = smoothstep(0.158, 0.178, openAmount) * (1.0 - smoothstep(0.215, 0.30, openAmount));
      float boltEnvelope = max(strike1 * 1.15, strike2 * 1.38);
      float highFreqCrack = 0.82 + 0.18 * sin(uTime * 145.0);

      // Slight momentary micro-recoil ONLY on the lightning impact window
      float impactRecoil = exp(-pow((openAmount - 0.115) / 0.022, 2.0)) * 0.018
                         + exp(-pow((openAmount - 0.180) / 0.024, 2.0)) * 0.022;
      vec2 strikeUv = socketUv + vec2(sin(uTime * 190.0), cos(uTime * 160.0)) * impactRecoil;

      // Secondary restrike jumps slightly onto a fresh jagged channel
      float activeSeed = openAmount > 0.156 ? 1.18 : 0.37;
      float mainBoltX = boltZig(strikeUv.y, activeSeed);
      float mainBoltDist = abs(strikeUv.x - mainBoltX);

      // Main plasma channel: razor-sharp incandescent core + wide scarlet corona
      float boltThickness = mix(0.0055, 0.0095, strike2);
      vec2 mainArc = plasmaArc(mainBoltDist, boltThickness, 0.032);
      float skyBloom = exp(-mainBoltDist * 3.8) * 0.55;

      // 4 sharp tapering lightning forks snapping outward from the main bolt
      float f1T = clamp((0.52 - strikeUv.y) / 0.62, 0.0, 1.0);
      float f1X = mainBoltX + pow(f1T, 0.85) * 0.52 + boltZig(strikeUv.y * 1.7, activeSeed + 1.4) * 0.45 * f1T;
      float f1Mask = smoothstep(0.54, 0.48, strikeUv.y) * smoothstep(-0.14, 0.06, strikeUv.y) * (1.0 - f1T * 0.7) * smoothstep(0.04, 0.10, openAmount);
      vec2 fork1 = plasmaArc(abs(strikeUv.x - f1X), 0.0032, 0.016) * f1Mask * 0.92;

      float f2T = clamp((0.26 - strikeUv.y) / 0.58, 0.0, 1.0);
      float f2X = mainBoltX - pow(f2T, 0.88) * 0.48 + boltZig(strikeUv.y * 1.9, activeSeed + 2.7) * 0.42 * f2T;
      float f2Mask = smoothstep(0.28, 0.22, strikeUv.y) * smoothstep(-0.36, -0.14, strikeUv.y) * (1.0 - f2T * 0.72) * smoothstep(0.06, 0.12, openAmount);
      vec2 fork2 = plasmaArc(abs(strikeUv.x - f2X), 0.0030, 0.015) * f2Mask * 0.86;

      float f3T = clamp((-0.06 - strikeUv.y) / 0.60, 0.0, 1.0);
      float f3X = mainBoltX + pow(f3T, 0.82) * 0.44 + boltZig(strikeUv.y * 2.1, activeSeed + 4.1) * 0.38 * f3T;
      float f3Mask = smoothstep(-0.04, -0.10, strikeUv.y) * smoothstep(-0.70, -0.45, strikeUv.y) * (1.0 - f3T * 0.75) * smoothstep(0.09, 0.14, openAmount);
      vec2 fork3 = plasmaArc(abs(strikeUv.x - f3X), 0.0028, 0.014) * f3Mask * 0.78;

      float f4T = clamp((-0.24 - strikeUv.y) / 0.52, 0.0, 1.0);
      float f4X = mainBoltX - pow(f4T, 0.85) * 0.42 + boltZig(strikeUv.y * 2.3, activeSeed + 5.6) * 0.36 * f4T;
      float f4Mask = smoothstep(-0.22, -0.28, strikeUv.y) * smoothstep(-0.80, -0.58, strikeUv.y) * (1.0 - f4T * 0.78) * smoothstep(0.11, 0.17, openAmount);
      vec2 fork4 = plasmaArc(abs(strikeUv.x - f4X), 0.0025, 0.013) * f4Mask * 0.72;

      float totalBoltCore = (mainArc.x * 1.45 + fork1.x + fork2.x + fork3.x + fork4.x) * boltSpanY * boltEnvelope * highFreqCrack;
      float totalBoltSheath = (mainArc.y * 1.35 + fork1.y + fork2.y + fork3.y + fork4.y + skyBloom) * boltSpanY * boltEnvelope * highFreqCrack;

      // Blinding eyeball cleavage flash + rapid crimson shock-ring bursting from center on strike
      float impactFlash = (exp(-pow((openAmount - 0.11) / 0.026, 2.0)) * 0.85
                         + exp(-pow((openAmount - 0.18) / 0.032, 2.0)) * 1.05) * exp(-r * 1.15);
      float stormSkyFlash = (exp(-pow((openAmount - 0.11) / 0.022, 2.0)) * 0.22
                           + exp(-pow((openAmount - 0.18) / 0.028, 2.0)) * 0.26) * (0.45 + noiseA.r * 0.55);

      float shockProgress = smoothstep(0.10, 0.30, openAmount);
      float shockR = mix(0.04, 1.45, pow(shockProgress, 0.75));
      float shockRing = exp(-pow((r - shockR) / 0.035, 2.0)) * (1.0 - shockProgress) * smoothstep(0.10, 0.13, openAmount) * (0.65 + noiseB.r * 0.6);

      // Beat 2 (0.12 - 0.42): Burning vertical crimson abyss scar carved on the eyeball,
      // then cleanly retracts into the pupil right as the eyelids begin prying apart (NO "+" cross!)
      float fissureAppear = smoothstep(0.11, 0.22, openAmount);
      float fissureRetract = 1.0 - smoothstep(0.32, 0.45, openAmount);
      float fissureLife = fissureAppear * fissureRetract;
      float scarBoltX = boltZig(socketUv.y, 0.37);
      float scarOffsetX = scarBoltX * 0.24 * (1.0 - smoothstep(0.28, 0.42, openAmount));
      float eyeSpanY = mix(0.16, 0.62, fissureRetract);
      float verticalProfile = pow(clamp(1.0 - pow(abs(socketUv.y) / max(eyeSpanY, 0.05), 1.8), 0.0, 1.0), 0.65);
      float fissureW = mix(0.016, 0.075, smoothstep(0.18, 0.34, openAmount));
      float fissureDist = abs(socketUv.x - scarOffsetX) - (fissureW * verticalProfile + tearNoise * 0.06);
      float verticalClip = smoothstep(eyeSpanY + 0.06, eyeSpanY - 0.10, abs(socketUv.y));
      float fissureMask = (1.0 - smoothstep(-0.035, 0.055, fissureDist)) * verticalClip * fissureLife;

      // Beat 3 (0.36 - 0.98): TRUE ANATOMICAL DEMONIC EYELID OPENING
      // Stage A (0.36-0.52): Heavy dark eyelids crack open into a menacing narrow almond squint
      // Stage B (0.50-0.96): Arched upper eyelid & gentler lower eyelid forcefully pry wide open
      float squintCrack = smoothstep(0.34, 0.50, openAmount);
      float widePry = smoothstep(0.48, 0.96, openAmount);
      float lidOpen = clamp(squintCrack * 0.16 + pow(widePry, 1.24) * 0.84, 0.0, 1.0);

      // Almond width grows organically from eyeball width (~0.88) out past the screen
      float lidHalfW = mix(0.88, 4.15, pow(widePry, 1.28));
      float xUnclamped = abs(socketUv.x) / lidHalfW;
      float xNorm = clamp(xUnclamped, 0.0, 1.0);
      // Anatomical eye contour: higher arched upper eyelid + flatter lower eyelid + subtle fierce outer corner upsweep
      float cornerTilt = pow(xNorm, 2.0) * 0.065 * (1.0 - smoothstep(0.66, 0.95, openAmount));
      float upperArch = pow(max(0.0, 1.0 - xNorm * xNorm), 1.02);
      float lowerArch = pow(max(0.0, 1.0 - xNorm * xNorm), 1.38);

      // Swirling 3-arm vortex tendrils peel off the retracting dark eyelids once wide-open begins
      float rimDissolve = smoothstep(0.52, 0.68, openAmount) * (1.0 - smoothstep(0.85, 1.0, openAmount));
      float vortexTendril = (sin(3.0 * (socketTheta + r * 1.4) - widePry * 4.8) * 0.095
                           + sin(2.0 * (socketTheta + r * 0.9) - widePry * 3.1) * 0.055) * rimDissolve;
      float lidEdgeOrganic = lidWisp * mix(0.10, 0.38, rimDissolve) + vortexTendril;

      // Upper eyelid starts slightly hooded then lifts dramatically higher than lower lid
      float upperHeight = mix(0.0, 2.70, pow(lidOpen, 1.52));
      float lowerHeight = mix(0.0, 2.28, pow(lidOpen, 1.36));
      float lidTwitch = sin(uTime * 18.0) * 0.010 * squintCrack * (1.0 - smoothstep(0.48, 0.62, openAmount));

      float upperLidY = upperHeight * upperArch + cornerTilt + lidEdgeOrganic + lidTwitch;
      float lowerLidY = lowerHeight * lowerArch - cornerTilt * 0.65 - lidEdgeOrganic * 0.82;

      float distToUpper = upperLidY - socketUv.y;
      float distToLower = socketUv.y + lowerLidY;
      float lidMargin = min(distToUpper, distToLower);
      // Strict corner cutoff using UNCLAMPED xUnclamped so zero stray whiskers appear outside eye corners
      float cornerMask = smoothstep(1.03, 0.90, xUnclamped);

      float edgeSoft = mix(0.024, 0.14, pow(widePry, 1.35));
      float eyelidMask = smoothstep(-edgeSoft * 0.55, edgeSoft, lidMargin) * cornerMask * smoothstep(0.34, 0.42, openAmount);

      // Curved ambient-occlusion shadow cast by thick upper & lower eyelids onto the eyeball surface
      float shadowStrength = 1.0 - smoothstep(0.78, 0.99, openAmount);
      float upperShadowBand = mix(0.24, 0.44, widePry);
      float lowerShadowBand = mix(0.14, 0.26, widePry);
      float upperLidShadow = mix(1.0, smoothstep(-0.01, upperShadowBand, distToUpper), shadowStrength * 0.95);
      float lowerLidShadow = mix(1.0, smoothstep(-0.01, lowerShadowBand, distToLower), shadowStrength * 0.76);
      float cornerShadow = mix(1.0, 1.0 - 0.62 * pow(xNorm, 2.0), shadowStrength * 0.88);
      float eyeballDepthShadow = upperLidShadow * lowerLidShadow * cornerShadow;

      float revealMask = max(fissureMask, eyelidMask);
      vec3 fissureInterior = eyeColorFull * vec3(1.22, 0.34, 0.40);
      vec3 shadowedEyeball = mix(uBgColor, eyeColorFull, eyeballDepthShadow);
      float eyelidDominance = smoothstep(0.36, 0.48, openAmount) * eyelidMask;
      vec3 interiorColor = mix(fissureInterior, shadowedEyeball, eyelidDominance);

      // Crimson burning rim on the vertical fissure (fades out cleanly before eyelids widen)
      float holdPulse = 0.86 + 0.14 * sin(uTime * 11.0);
      float fissureRim = exp(-pow(fissureDist / 0.042, 2.0)) * (0.68 + noiseA.r * 0.62) * verticalClip * fissureLife;

      // Smoldering crimson-violet rim strictly hugging the pointed upper & lower eyelid edges (no whiskers!)
      float lidRimFade = smoothstep(0.36, 0.48, openAmount) * (1.0 - smoothstep(0.80, 0.99, openAmount));
      float lidRimWidth = mix(0.020, 0.085, widePry);
      float lidRim = exp(-pow(lidMargin / lidRimWidth, 2.0)) * (0.58 + noiseA.r * 0.60) * smoothstep(1.02, 0.80, xUnclamped) * lidRimFade;

      // Molten scarlet eye-awakening gleam right as the pupil constricts inside the opening lids
      float wakeGleam = exp(-pow(length(pupilUv) / 0.48, 2.0)) * wakeFocus * eyelidMask * 0.52;

      finalColor = mix(uBgColor, interiorColor, revealMask);
      finalColor += mix(uCoreColor, vec3(1.0, 0.76, 0.72), 0.28) * fissureRim * (1.28 * holdPulse);
      finalColor += mix(uCoreColor, uEyeColor, 0.38 * widePry) * lidRim * 1.10;
      finalColor += mix(uCoreColor, vec3(1.0, 0.72, 0.68), 0.35) * wakeGleam;

      // High-voltage crimson plasma layers: deep crimson storm flash + electric scarlet sheath + blinding white-hot filament
      vec3 electricCrimson = vec3(1.0, 0.11, 0.22);
      vec3 whiteHot = vec3(1.45, 1.32, 1.30);
      finalColor += vec3(0.55, 0.04, 0.10) * stormSkyFlash;
      finalColor += electricCrimson * (totalBoltSheath * 1.15 + impactFlash * 0.95 + shockRing * 1.05);
      finalColor += whiteHot * (totalBoltCore * 1.25 + impactFlash * 0.32);
    }
  }

  gl_FragColor = vec4(finalColor, 1.0);
}
`

function initWebGL() {
  if (!containerRef.value) return
  const container = containerRef.value
  const renderer = new Renderer({ alpha: true, premultipliedAlpha: false })
  const gl = renderer.gl
  gl.clearColor(0, 0, 0, 0)

  const noiseData = generateNoiseTexture(256)
  const noiseTexture = new Texture(gl, {
    image: noiseData,
    width: 256,
    height: 256,
    generateMipmaps: false,
    flipY: false,
  })
  noiseTexture.minFilter = gl.LINEAR
  noiseTexture.magFilter = gl.LINEAR
  noiseTexture.wrapS = gl.REPEAT
  noiseTexture.wrapT = gl.REPEAT

  // Separate heavier eyeball/iris tracking and agile crimson pupil control
  const mouse = { tx: 0, ty: 0, lastMoveTime: -10 }
  const irisPos = { x: 0, y: 0 }
  const pupilPos = { x: 0, y: 0 }
  let mouseActiveSmooth = 0
  let pulseValue = 0
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches

  function onMouseMove(e) {
    const rect = container.getBoundingClientRect()
    if (!rect.width || !rect.height) return
    const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1
    const ny = -(((e.clientY - rect.top) / rect.height) * 2 - 1)
    mouse.tx = Math.max(-1.1, Math.min(1.1, nx))
    mouse.ty = Math.max(-1.1, Math.min(1.1, ny))
    mouse.lastMoveTime = performance.now() * 0.001
  }
  function onMouseLeave() {
    mouse.lastMoveTime = -10
  }
  function onClick() {
    pulseValue = 1.0
  }

  window.addEventListener('mousemove', onMouseMove, { passive: true })
  document.addEventListener('mouseleave', onMouseLeave)
  container.addEventListener('click', onClick)

  let program
  function resize() {
    renderer.setSize(container.offsetWidth, container.offsetHeight)
    if (program) {
      program.uniforms.uResolution.value = [gl.canvas.width, gl.canvas.height, gl.canvas.width / gl.canvas.height]
    }
  }
  window.addEventListener('resize', resize)
  resize()

  const geometry = new Triangle(gl)
  program = new Program(gl, {
    vertex: vertexShader,
    fragment: fragmentShader,
    uniforms: {
      uTime: { value: 0 },
      uResolution: { value: [gl.canvas.width, gl.canvas.height, gl.canvas.width / gl.canvas.height] },
      uNoiseTexture: { value: noiseTexture },
      uPupilSize: { value: props.pupilSize },
      uIrisWidth: { value: props.irisWidth },
      uGlowIntensity: { value: props.glowIntensity },
      uIntensity: { value: props.intensity },
      uScale: { value: props.scale },
      uNoiseScale: { value: props.noiseScale },
      uIrisOffset: { value: [0, 0] },
      uPupilOffset: { value: [0, 0] },
      uMouseActive: { value: 0 },
      uFlameSpeed: { value: props.flameSpeed },
      uOpenProgress: { value: props.openProgress },
      uIsClosing: { value: props.isClosing ? 1.0 : 0.0 },
      uTremor: { value: 0 },
      uPulse: { value: 0 },
      uEyeColor: { value: hexToVec3(props.eyeColor) },
      uCoreColor: { value: hexToVec3(props.coreColor) },
      uCoreMix: { value: props.coreMix },
      uBgColor: { value: hexToVec3(props.backgroundColor) },
    },
  })

  const mesh = new Mesh(gl, { geometry, program })
  container.appendChild(gl.canvas)

  function update(time) {
    animationFrameId = requestAnimationFrame(update)
    const elapsed = time * 0.001
    const nowSec = performance.now() * 0.001
    const isMouseControlling = (nowSec - mouse.lastMoveTime) < 2.8 ? 1.0 : 0.0
    mouseActiveSmooth += (isMouseControlling - mouseActiveSmooth) * 0.055

    // Layer 2 (eyeball / iris): subtle autonomous disdainful sweep inside fixed socket — IGNORES MOUSE
    const roamScale = props.isClosing
      ? 0.0
      : Math.max(0.0, Math.min(1.0, (props.openProgress - 0.68) / 0.26))
    const saccadeStep = Math.sin(elapsed * 0.52) + Math.sin(elapsed * 1.04) * 0.36
    const idleSweepX = Math.tanh(saccadeStep * 1.15)
    const idleSweepY = Math.cos(elapsed * 0.36) * 0.72 + Math.sin(elapsed * 0.74) * 0.28

    // Subtle, weighty eyeball excursion inside the anchored eye socket (never follows mouse)
    const targetIrisX = idleSweepX * 0.145 * roamScale
    const targetIrisY = (-0.028 + idleSweepY * 0.085) * roamScale
    irisPos.x += (targetIrisX - irisPos.x) * 0.048
    irisPos.y += (targetIrisY - irisPos.y) * 0.048

    // Layer 3 (crimson slit pupil):
    // - When mouse is idle: leads slightly ahead of the autonomously glancing eyeball
    // - When mouse moves: steered directly by cursor inside the eyeball bounds
    const idleRelX = idleSweepX * 0.085
    const idleRelY = (-0.018 + idleSweepY * 0.05)
    const mouseRelX = mouse.tx * props.pupilFollow * 0.25
    const mouseRelY = mouse.ty * props.pupilFollow * 0.19

    let relX = (idleRelX * (1.0 - mouseActiveSmooth) + mouseRelX * mouseActiveSmooth) * roamScale
    let relY = (idleRelY * (1.0 - mouseActiveSmooth) + mouseRelY * mouseActiveSmooth) * roamScale
    const relLen = Math.hypot(relX, relY)
    const maxRel = 0.25
    if (relLen > maxRel) {
      relX = (relX / relLen) * maxRel
      relY = (relY / relLen) * maxRel
    }

    const targetPupilX = irisPos.x + relX
    const targetPupilY = irisPos.y + relY
    pupilPos.x += (targetPupilX - pupilPos.x) * 0.115
    pupilPos.y += (targetPupilY - pupilPos.y) * 0.115

    // Occasional predator pupil contraction + crimson lock pulse
    let focusLock = 0
    if (props.enableFocusPulse && !reducedMotion && props.openProgress > 0.98 && !props.isClosing) {
      const cycle = elapsed % 8.2
      if (cycle > 7.45 && cycle < 8.05) {
        const phase = (cycle - 7.45) / 0.60
        focusLock = Math.sin(phase * Math.PI)
        focusLock *= focusLock
      }
    }

    const tremorWindow = Math.max(0, Math.sin(elapsed * props.tremorSpeed * 1.45) - 0.88) / 0.12
    const pupilTremor = props.openProgress > 0.98 && !props.isClosing
      ? (tremorWindow * tremorWindow * props.tremorIntensity + focusLock * 0.85)
      : 0

    pulseValue *= 0.91
    if (pulseValue < 0.002) pulseValue = 0

    program.uniforms.uIrisOffset.value = [irisPos.x, irisPos.y]
    program.uniforms.uPupilOffset.value = [pupilPos.x, pupilPos.y]
    program.uniforms.uMouseActive.value = mouseActiveSmooth
    program.uniforms.uTime.value = elapsed
    program.uniforms.uOpenProgress.value = props.openProgress
    program.uniforms.uIsClosing.value = props.isClosing ? 1.0 : 0.0
    program.uniforms.uTremor.value = pupilTremor
    program.uniforms.uPulse.value = Math.max(pulseValue, focusLock * 0.45)
    renderer.render({ scene: mesh })
  }
  animationFrameId = requestAnimationFrame(update)

  cleanupFn = () => {
    cancelAnimationFrame(animationFrameId)
    window.removeEventListener('resize', resize)
    window.removeEventListener('mousemove', onMouseMove)
    document.removeEventListener('mouseleave', onMouseLeave)
    container.removeEventListener('click', onClick)
    if (gl.canvas.parentNode) container.removeChild(gl.canvas)
    gl.getExtension('WEBGL_lose_context')?.loseContext()
  }
}

onMounted(() => {
  initWebGL()
})

onUnmounted(() => {
  cleanupFn?.()
})
</script>

<template>
  <div ref="containerRef" class="evil-eye-container" />
</template>

<style scoped>
.evil-eye-container {
  width: 100%;
  height: 100%;
  position: absolute;
  inset: 0;
  z-index: 0;
}
</style>
