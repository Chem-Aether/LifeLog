import { computed, shallowRef } from 'vue'
import { getDiaryWeatherOptions } from '../apis/diary.js'
import { DIARY_BASE_URL, diaryRequest } from '@/utils/request.js'

export const weatherOptions = shallowRef([])
export const weatherGroups = computed(() => {
  const groups = new Map()
  for (const option of weatherOptions.value) {
    if (!groups.has(option.category)) groups.set(option.category, [])
    groups.get(option.category).push(option)
  }
  return [...groups].map(([category, options]) => ({ category, options }))
})

let optionsPromise
let optionsByCode = new Map()
let spritePromise

export function loadWeatherOptions() {
  if (weatherOptions.value.length) return Promise.resolve(weatherOptions.value)
  if (!optionsPromise) {
    optionsPromise = getDiaryWeatherOptions().then(options => {
      weatherOptions.value = options
      optionsByCode = new Map(options.map(option => [Number(option.code), option]))
      return options
    }).catch(error => {
      optionsPromise = null
      throw error
    })
  }
  return optionsPromise
}

export function weatherOption(code) {
  weatherOptions.value
  return optionsByCode.get(Number(code)) || null
}

export function loadWeatherSprite() {
  if (!spritePromise) {
    spritePromise = (async () => {
      const response = await diaryRequest({ url: '/diary/weather/sprite.json', method: 'get' })
      const index = response.data
      const image = new Image()
      image.crossOrigin = 'anonymous'
      image.src = `${DIARY_BASE_URL}/diary/weather/sprite.png`
      await new Promise((resolve, reject) => {
        image.onload = resolve
        image.onerror = () => reject(new Error('天气图标精灵图加载失败'))
      })
      return { index, image }
    })().catch(error => {
      spritePromise = null
      throw error
    })
  }
  return spritePromise
}
