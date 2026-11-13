<template>
  <canvas ref="canvas" class="weather-sprite-icon" :style="{ width: `${size}px`, height: `${size}px` }" :aria-label="alt" role="img" />
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { loadWeatherSprite } from '../utils/weather.js'

const props = defineProps({
  icon: { type: [Number, String], default: 99 },
  size: { type: Number, default: 24 },
  alt: { type: String, default: '' },
})

const canvas = ref(null)

async function drawIcon() {
  if (!canvas.value) return
  try {
    const { image, index } = await loadWeatherSprite()
    const rect = index.icons[String(props.icon)] || index.icons['99']
    if (!rect) return
    const ratio = window.devicePixelRatio || 1
    const element = canvas.value
    element.width = Math.round(props.size * ratio)
    element.height = Math.round(props.size * ratio)
    const context = element.getContext('2d')
    context.clearRect(0, 0, element.width, element.height)
    const scale = Math.min(element.width / rect.width, element.height / rect.height)
    const width = rect.width * scale
    const height = rect.height * scale
    context.drawImage(image, rect.x, rect.y, rect.width, rect.height,
      (element.width - width) / 2, (element.height - height) / 2, width, height)
  } catch { /* Keep the layout stable while the sprite endpoint is unavailable. */ }
}

onMounted(drawIcon)
watch(() => [props.icon, props.size], drawIcon)
</script>

<style scoped>
.weather-sprite-icon { display:inline-block; flex:0 0 auto; vertical-align:middle; }
</style>
