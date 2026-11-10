const MEDIA_BASE_URL = import.meta.env.VITE_MEDIA_BASE_URL?.trim().replace(/\/+$/, '')
const MEDIA_THUMB_BASE_URL = import.meta.env.VITE_MEDIA_THUMB_BASE_URL?.trim().replace(/\/+$/, '')

if (!MEDIA_BASE_URL) throw new Error('Missing environment variable: VITE_MEDIA_BASE_URL')

export const resolveMediaUrl = path => path ? new URL(path, `${MEDIA_BASE_URL}/`).toString() : ''

export function resolveMediaThumbnailUrl(path, { width = 640, height = 640, mode = 'fit' } = {}) {
  if (!path) return ''
  if (!MEDIA_THUMB_BASE_URL) return resolveMediaUrl(path)

  // Stored media paths are /{bucket}/{object-key}; SeaweedFS Filer exposes S3
  // buckets under /buckets/{bucket} and resizes images from query parameters.
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  const params = new URLSearchParams({ width: String(width), height: String(height), mode })
  return new URL(`/buckets${normalizedPath}?${params}`, `${MEDIA_THUMB_BASE_URL}/`).toString()
}
