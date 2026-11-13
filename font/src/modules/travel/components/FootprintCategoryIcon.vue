<template>
  <span
    ref="container"
    class="footprint-category-icon"
    :style="{ width: `${width}px`, height: `${height}px` }"
    role="img"
    :aria-label="alt"
  >
    <canvas v-if="visible" ref="canvas" />
  </span>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { loadFootprintIconSprite } from '@/modules/travel/utils/footprintIconSprite.js'

const props = defineProps({
  icon: { type: String, required: true },
  alt: { type: String, default: '' },
  width: { type: Number, default: 22 },
  height: { type: Number, default: 24 },
})

const container = ref(null)
const canvas = ref(null)
const visible = ref(false)
let observer

async function drawIcon() {
  if (!visible.value || !props.icon) return
  await nextTick()
  if (!canvas.value) return
  try {
    const { metadata, image } = await loadFootprintIconSprite()
    const icon = metadata[props.icon]
    if (!icon) return
    const ratio = 2
    const targetSize = Math.round(Math.min(props.width, props.height) * ratio)
    canvas.value.width = targetSize
    canvas.value.height = targetSize
    const context = canvas.value.getContext('2d')
    context.drawImage(image, icon.x, icon.y, icon.width, icon.height, 0, 0, targetSize, targetSize)
  } catch (error) {
    console.warn('地点分类图标加载失败', error)
  }
}

onMounted(() => {
  if (!('IntersectionObserver' in window)) {
    visible.value = true
    void drawIcon()
    return
  }
  observer = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return
    visible.value = true
    observer.disconnect()
    void drawIcon()
  })
  observer.observe(container.value)
})

watch(() => props.icon, () => { void drawIcon() })
onBeforeUnmount(() => observer?.disconnect())
</script>

<style scoped>
.footprint-category-icon { display:inline-flex; flex:none; align-items:center; justify-content:center; vertical-align:middle; }
.footprint-category-icon canvas { display:block; width:100%; height:100%; }
</style>
