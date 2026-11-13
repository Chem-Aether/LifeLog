import { computed, shallowRef } from 'vue'
import { getFootprintCategories } from '@/modules/travel/apis/travel.js'

const categories = shallowRef([])
let categoriesRequest

export const footprintCategoryOptions = categories
export const footprintCategoryGroups = computed(() => {
  const groups = new Map()
  for (const category of categories.value) {
    if (!groups.has(category.group)) groups.set(category.group, [])
    groups.get(category.group).push(category)
  }
  return [...groups].map(([label, options]) => ({ label, options }))
})

export function loadFootprintCategories() {
  if (categories.value.length) return Promise.resolve(categories.value)
  if (!categoriesRequest) {
    categoriesRequest = getFootprintCategories()
      .then(response => {
        const rows = response?.data
        if (!Array.isArray(rows)) throw new Error('地点分类接口返回格式无效')
        categories.value = rows
        return rows
      })
      .catch(error => {
        categoriesRequest = null
        throw error
      })
  }
  return categoriesRequest
}

export function getFootprintCategory(value) {
  return categories.value.find(category => category.value === value) || null
}

export function getFootprintCategoryLabel(value) {
  return getFootprintCategory(value)?.label || '其他地点'
}

export function getFootprintCategoryIcon(value) {
  return getFootprintCategory(value) || categories.value.find(category => category.value === 'other_place') || {
    group: '其他', label: '其他地点', value: 'other_place', icon: 'pin'
  }
}

export function normalizeFootprintCategory(value) {
  if (value == null || value === '') return ''
  return getFootprintCategory(value)?.value || value
}
