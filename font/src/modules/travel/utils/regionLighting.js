import { mapRequest } from '@/utils/request.js'

export const TRAVEL_ROUTES_CHANGED_EVENT = 'lifelog:travel-routes-changed'

export function trajectoryGeometry(points = []) {
  const segments = new Map()
  for (const point of [...points].sort((left, right) => Number(left.sequence) - Number(right.sequence))) {
    const key = Number(point.segmentNo) || 1
    if (!segments.has(key)) segments.set(key, [])
    segments.get(key).push([Number(point.longitude), Number(point.latitude)])
  }
  const coordinates = [...segments.values()].filter(segment => segment.length >= 2)
  if (coordinates.length === 1) return { type: 'LineString', coordinates: coordinates[0] }
  return coordinates.length ? { type: 'MultiLineString', coordinates } : null
}

export async function calculateRouteRegionPaths(geometry, time) {
  if (!geometry || !['LineString', 'MultiLineString'].includes(geometry.type)) return []
  const response = await mapRequest.post('/api/regions/route-intersections', {
    routes: [{ id: 'route', time, geometry }],
  }, { timeout: 0 })
  return (response?.data || []).map(record => record.path).filter(path => Array.isArray(path) && path.length)
}

export function notifyTravelRoutesChanged() {
  if (typeof window !== 'undefined') window.dispatchEvent(new Event(TRAVEL_ROUTES_CHANGED_EVENT))
}
