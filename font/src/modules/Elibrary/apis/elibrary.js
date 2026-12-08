import { elibraryRequest } from '@/utils/request.js'
const request = config => elibraryRequest(config).then(result => result.data)
export const listBooks = params => request({ url: '/elibrary/books', method: 'get', params })
export const getBook = id => request({ url: `/elibrary/books/${id}`, method: 'get' })
export const createBook = data => request({ url: '/elibrary/books', method: 'post', data })
export const updateBook = (id, data) => request({ url: `/elibrary/books/${id}`, method: 'put', data })
export const deleteBook = id => request({ url: `/elibrary/books/${id}`, method: 'delete' })
export const listTags = () => request({ url: '/elibrary/tags', method: 'get' })
export const listCategories = () => request({ url: '/elibrary/categories', method: 'get' })
export const uploadBookFile = file => {
  const data = new FormData()
  data.append('file', file)
  return request({ url: '/elibrary/files', method: 'post', data, timeout: 30 * 60_000 })
}
export const uploadBookCover = file => {
  const data = new FormData()
  data.append('file', file)
  return request({ url: '/elibrary/covers', method: 'post', data, timeout: 60_000 })
}
export const downloadBookCover = id => elibraryRequest({ url: `/elibrary/books/${id}/cover`, method: 'get', responseType: 'blob' })
export const downloadBookFile = id => elibraryRequest({ url: `/elibrary/books/${id}/file`, method: 'get', responseType: 'blob', timeout: 30 * 60_000 })
