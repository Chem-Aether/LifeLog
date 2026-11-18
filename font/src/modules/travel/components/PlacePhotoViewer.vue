<template>
  <el-dialog
    v-model="visible"
    class="place-photo-viewer"
    width="min(980px, 94vw)"
    :show-close="false"
    :close-on-click-modal="true"
    append-to-body
  >
    <template #header>
      <div class="viewer-header">
        <div class="viewer-heading">
          <span class="viewer-eyebrow">TRAVEL MEMORY</span>
          <strong>{{ place?.name || '地点照片' }}</strong>
        </div>
        <button class="viewer-close" type="button" aria-label="关闭照片" @click="visible = false">
          <el-icon><Close /></el-icon>
        </button>
      </div>
    </template>

    <div v-if="photo" class="viewer-content">
      <button
        class="viewer-arrow"
        type="button"
        aria-label="上一张"
        :disabled="activeIndex === 0"
        @click="showPrevious"
      >
        <el-icon><ArrowLeft /></el-icon>
      </button>

      <div class="film-stage">
        <div class="film-frame">
          <div class="film-edge" aria-hidden="true"></div>
          <div class="photo-frame" :class="{ 'image-failed': imageError }">
            <img v-if="!imageError" :src="photo.originalUrl" :alt="`${place?.name || '旅行地点'}照片 ${activeIndex + 1}`" @error="imageError = true">
            <div v-if="imageError" class="image-error">
              <el-icon><Picture /></el-icon>
              <span>照片加载失败</span>
            </div>
          </div>
          <div class="film-edge" aria-hidden="true"></div>
        </div>
      </div>

      <button
        class="viewer-arrow"
        type="button"
        aria-label="下一张"
        :disabled="activeIndex >= photoCount - 1"
        @click="showNext"
      >
        <el-icon><ArrowRight /></el-icon>
      </button>
    </div>

    <footer v-if="photo" class="viewer-footer">
      <span class="photo-date">{{ photo.visitDate || photo.regionName || '旅行记录' }}</span>
      <div class="photo-position" aria-live="polite">
        <span>{{ String(activeIndex + 1).padStart(2, '0') }}</span>
        <i></i>
        <span>{{ String(photoCount).padStart(2, '0') }}</span>
      </div>
      <span class="photo-hint">使用两侧按钮切换照片</span>
    </footer>
  </el-dialog>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { ArrowLeft, ArrowRight, Close, Picture } from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  place: { type: Object, default: null },
})

const emit = defineEmits(['update:modelValue'])
const activeIndex = ref(0)
const imageError = ref(false)

const visible = computed({
  get: () => props.modelValue,
  set: value => emit('update:modelValue', value),
})
const photoCount = computed(() => props.place?.photos?.length || 0)
const photo = computed(() => props.place?.photos?.[activeIndex.value] || null)

watch(() => [props.place?.key, photo.value?.key], () => {
  if (activeIndex.value >= photoCount.value) activeIndex.value = 0
  imageError.value = false
}, { immediate: true })

function showPrevious() {
  if (activeIndex.value > 0) activeIndex.value -= 1
}

function showNext() {
  if (activeIndex.value < photoCount.value - 1) activeIndex.value += 1
}
</script>

<style scoped>
.viewer-header { display:flex; align-items:center; justify-content:space-between; gap:16px; }
.viewer-heading { display:flex; min-width:0; flex-direction:column; gap:4px; }
.viewer-eyebrow { color:#258b88; font-size:9px; font-weight:700; letter-spacing:1px; }
.viewer-heading strong { overflow:hidden; color:#293b49; font-size:17px; font-weight:700; text-overflow:ellipsis; white-space:nowrap; }
.viewer-close,.viewer-arrow { display:grid; flex:0 0 auto; place-items:center; border:1px solid #dce5e7; background:#fff; color:#45636b; cursor:pointer; }
.viewer-close { width:34px; height:34px; border-radius:50%; font-size:16px; }
.viewer-content { display:grid; grid-template-columns:42px minmax(0,1fr) 42px; min-height:220px; align-items:center; gap:12px; }
.viewer-arrow { width:38px; height:38px; border-radius:50%; font-size:18px; transition:background .16s ease,color .16s ease,border-color .16s ease; }
.viewer-arrow:not(:disabled):hover,.viewer-close:hover { border-color:#a9d0cc; background:#eef7f5; color:#147c78; }
.viewer-arrow:disabled { color:#c7d0d2; cursor:not-allowed; }
.film-stage { display:flex; min-width:0; justify-content:center; }
.film-frame { display:grid; width:fit-content; max-width:100%; grid-template-rows:14px auto 14px; gap:10px; padding:14px 16px; border:1px solid #30434a; border-radius:5px; background:#17262c; box-shadow:0 14px 34px rgba(20,39,45,.18); }
.film-edge { min-width:0; background:radial-gradient(ellipse 5px 6px at center, #dce5e2 96%, transparent 100%) 0 0 / 24px 100% repeat-x; }
.photo-frame { position:relative; display:grid; max-width:100%; max-height:min(64vh,680px); place-items:center; overflow:hidden; background:#0b1418; }
.photo-frame img { display:block; width:auto; height:auto; max-width:min(calc(100vw - 220px),760px); max-height:min(64vh,680px); object-fit:contain; }
.photo-frame.image-failed { width:min(560px,100%); aspect-ratio:4/3; }
.image-error { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; flex-direction:column; gap:8px; background:#edf2f1; color:#71868a; font-size:12px; }
.image-error .el-icon { font-size:25px; }
.viewer-footer { display:grid; grid-template-columns:minmax(0,1fr) auto minmax(0,1fr); align-items:center; gap:12px; margin:14px 54px 0; color:#849398; font-size:11px; }
.photo-date { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.photo-position { display:flex; align-items:center; gap:7px; color:#8a999d; font-size:10px; font-variant-numeric:tabular-nums; }
.photo-position span:first-child { color:#287e7b; font-size:14px; font-weight:700; }
.photo-position i { width:20px; height:1px; background:#cbd6d7; }
.photo-hint { overflow:hidden; text-align:right; text-overflow:ellipsis; white-space:nowrap; }

:global(.place-photo-viewer .el-dialog) { overflow:hidden; border:1px solid #e1e8e8; border-radius:8px; background:#fbfcfc; box-shadow:0 24px 70px rgba(13,32,39,.24); }
:global(.place-photo-viewer .el-dialog__header) { margin:0; padding:18px 20px 14px; border-bottom:1px solid #e8eded; }
:global(.place-photo-viewer .el-dialog__body) { padding:18px 20px 20px; }

@media(max-width:600px) {
  .viewer-content { grid-template-columns:32px minmax(0,1fr) 32px; gap:5px; }
  .viewer-arrow { width:30px; height:30px; font-size:15px; }
  .film-frame { grid-template-rows:11px auto 11px; gap:7px; padding:10px 11px; }
  .film-edge { background-size:20px 100%; }
  .photo-frame img { max-width:calc(100vw - 130px); max-height:56vh; }
  .viewer-footer { grid-template-columns:minmax(0,1fr) auto; margin:11px 35px 0; }
  .photo-hint { display:none; }
  :global(.place-photo-viewer .el-dialog__header) { padding:14px 15px 11px; }
  :global(.place-photo-viewer .el-dialog__body) { padding:14px 10px 16px; }
}

@media(prefers-reduced-motion:reduce) { .viewer-arrow { transition:none; } }
</style>
