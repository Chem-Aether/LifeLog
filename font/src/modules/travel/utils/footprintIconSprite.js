import { TRAVEL_BASE_URL } from '@/utils/request.js'

const spriteBaseUrl = `${TRAVEL_BASE_URL}/travel/icons/sprite`
let spritePromise

export function loadFootprintIconSprite() {
  if (!spritePromise) {
    spritePromise = Promise.all([
      fetch(`${spriteBaseUrl}.json`, { cache: 'no-cache' }).then(response => {
        if (!response.ok) throw new Error(`图标索引加载失败 (${response.status})`)
        return response.json()
      }),
      new Promise((resolve, reject) => {
        const image = new Image()
        image.crossOrigin = 'anonymous'
        image.onload = () => resolve(image)
        image.onerror = () => reject(new Error('图标精灵图加载失败'))
        image.src = `${spriteBaseUrl}.png`
      }),
    ]).then(([metadata, image]) => ({ metadata, image }))
      .catch(error => {
        spritePromise = null
        throw error
      })
  }
  return spritePromise
}
