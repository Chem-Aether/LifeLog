<template>
  <div class="map-shell">
    <div ref="mapContainer" class="map-canvas"></div>
    <div class="map-legend">
      <template v-if="visibleLayers.includes('foot')">
        <span><i class="legend-swatch explored"></i>已到访地区</span>
        <span><i class="legend-swatch transit-region"></i>途经地区</span>
        <span><i class="legend-swatch travel-place"></i>旅行地点</span>
      </template>
      <span v-if="visibleLayers.includes('flight')"><i class="legend-swatch flight"></i>航线记录</span>
      <span v-if="visibleLayers.includes('train')"><i class="legend-swatch train"></i>铁路记录</span>
      <template v-if="visibleLayers.includes('trajectory')">
        <span><i class="legend-swatch trajectory-walk"></i>步行</span>
        <span><i class="legend-swatch trajectory-bike"></i>骑行</span>
        <span><i class="legend-swatch trajectory-drive"></i>驾车</span>
        <span><i class="legend-swatch trajectory-transit"></i>公共交通</span>
        <span><i class="legend-swatch trajectory-ship"></i>船舶</span>
        <span><i class="legend-swatch trajectory-other"></i>其他轨迹</span>
      </template>
    </div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { maplibregl } from '@/utils/maplibre.js'
import 'maplibre-gl/dist/maplibre-gl.css'
import { getFootprints, getLitRegions, getMapTrajectories } from '@/modules/travel/apis/travel.js'
import { enrichFootprintRegions, getAirportsByIcao, getRegionBoundaries } from '@/modules/travel/apis/sysResource.js'
import { getAllFlights } from '@/modules/travel/apis/flightTickets.js'
import { getAllTrains } from '@/modules/travel/apis/trainTickets.js'
import { toFlightTrip, toTrainTrip } from '@/modules/travel/utils/tripView.js'
import { getCityRegionNode } from '@/modules/travel/utils/footprintRegion.js'
import { smoothTrajectoryGeometry } from '@/modules/travel/utils/trajectorySmoothing.js'
import { loadFootprintIconSprite } from '@/modules/travel/utils/footprintIconSprite.js'
import { TRAVEL_ROUTES_CHANGED_EVENT } from '@/modules/travel/utils/regionLighting.js'
import { subwayMapLayers } from '@/modules/travel/utils/subwayMapLayers.js'
import { useTravleStore } from '@/modules/travel/stores/TravelStore.js'
import { footprintCategoryOptions, getFootprintCategoryIcon, loadFootprintCategories } from '@/modules/travel/stores/footprintCategories.js'
import { MAP_BASE_URL } from '@/utils/request.js'

const EMPTY_COLLECTION = { type: 'FeatureCollection', features: [] }
const FOOTPRINT_MIN_ZOOM = 5.5
const FOOTPRINT_DETAIL_ZOOM = 9
const TRAJECTORY_MIN_ZOOM = 2
const COUNTRY_REGION_MAX_ZOOM = 2.75
const props = defineProps({
  selectedYear: {
    type: [String, Number],
    default: 'all'
  }
})
const emit = defineEmits(['select-route', 'select-place', 'blank-click', 'footprint-summary', 'footprint-timeline'])
const store = useTravleStore()
const { visibleLayers } = storeToRefs(store)
const mapContainer = ref(null)
let map
let popup
let exploredRegions = EMPTY_COLLECTION
let displayedRegionTier = null
let flightFeatures = EMPTY_COLLECTION
let trainFeatures = EMPTY_COLLECTION
let flightRecords = []
let trainRecords = []
let footprintRecords = []
let litRegionRecords = []
let litRegionLoadPromise = null
let litRegionRecordsLoaded = false
let visibleFootprintRecords = []
const loadedDataYears = { foot: null, flight: null, train: null }
const pendingDataRequests = new Map()
const knownTimelineYears = new Set()
let footprintFeatures = EMPTY_COLLECTION
let trajectoryFeatures = EMPTY_COLLECTION
let trajectoryRequestId = 0
let trajectoryRequestTimer
let footprintIconsPromise
let footprintUpdateId = 0
let travelLayersPromise
let planeAnimationFrame = 0
let lastPlaneFrame = 0
let trainAnimationFrame = 0
let lastTrainFrame = 0

function baseLayers(source, prefix) {
  const textName = ['coalesce', ['get', 'name:zh-Hans'], ['get', 'name']]
  return [
    { id: `${prefix}-earth`, type: 'fill', source, 'source-layer': 'earth', paint: { 'fill-color': '#081522' } },
    { id: `${prefix}-landuse`, type: 'fill', source, 'source-layer': 'landuse', minzoom: 2, paint: { 'fill-color': ['match', ['get', 'kind'], ['park', 'forest', 'nature_reserve'], '#123a35', '#101f2b'], 'fill-opacity': 0.8 } },
    { id: `${prefix}-water`, type: 'fill', source, 'source-layer': 'water', paint: { 'fill-color': '#07101d' } },
    { id: `${prefix}-boundaries`, type: 'line', source, 'source-layer': 'boundaries', paint: { 'line-color': '#39708a', 'line-width': ['interpolate', ['linear'], ['zoom'], 2, 0.35, 10, 0.8], 'line-opacity': 0.62 } },
    { id: `${prefix}-roads`, type: 'line', source, 'source-layer': 'roads', minzoom: 9, filter: ['!=', ['get', 'kind'], 'rail'], paint: { 'line-color': ['match', ['get', 'kind'], ['highway', 'major_road'], '#b0a184', '#7b9098'], 'line-width': ['interpolate', ['linear'], ['zoom'], 9, 0.28, 14, 2.5], 'line-opacity': 0.34 } },
    { id: `${prefix}-buildings`, type: 'fill', source, 'source-layer': 'buildings', minzoom: 12, paint: { 'fill-color': '#263c49', 'fill-outline-color': '#3f5965' } },
    { id: `${prefix}-road-labels`, type: 'symbol', source, 'source-layer': 'roads', minzoom: 11, layout: { 'symbol-placement': 'line', 'text-field': textName, 'text-size': 11 }, paint: { 'text-color': '#c6d3d7', 'text-halo-color': '#071019', 'text-halo-width': 1.4 } },
    { id: `${prefix}-place-labels-overview`, type: 'symbol', source, 'source-layer': 'places', minzoom: 2, maxzoom: 8, filter: ['<', ['get', 'min_zoom'], 8], layout: { 'text-field': textName, 'text-size': ['interpolate', ['linear'], ['zoom'], 2, 10, 8, 14] }, paint: { 'text-color': '#dce9ec', 'text-halo-color': '#071019', 'text-halo-width': 1.6 } },
    { id: `${prefix}-place-labels-city`, type: 'symbol', source, 'source-layer': 'places', minzoom: 8, filter: ['>=', ['get', 'min_zoom'], 8], layout: { 'text-field': textName, 'text-size': ['interpolate', ['linear'], ['zoom'], 8, 11, 13, 14], 'text-optional': true }, paint: { 'text-color': '#dce9ec', 'text-halo-color': '#071019', 'text-halo-width': 1.5 } },
    ...subwayMapLayers(source, `${prefix}-subway`, 'dark'),
  ]
}

function createStyle() {
  return {
    version: 8,
    sprite: `${MAP_BASE_URL}/api/subway/sprite`,
    sources: {
      basemap: { type: 'vector', url: `${MAP_BASE_URL}/api/tiles/tilejson.json`, attribution: '© OpenStreetMap contributors' },
    },
    layers: [
      { id: 'background', type: 'background', paint: { 'background-color': '#07101d' } },
      ...baseLayers('basemap', 'basemap'),
    ],
  }
}

function lineCollection(records, kind) {
  const features = []
  const points = new Map()
  const routeTotals = new Map()
  const routeIndexes = new Map()
  if (kind === 'flight') {
    for (const record of records) {
      const from = [Number(record.fromLongitude), Number(record.fromLatitude)]
      const to = [Number(record.toLongitude), Number(record.toLatitude)]
      if (![...from, ...to].every(Number.isFinite)) continue
      const key = routeKey(from, to)
      routeTotals.set(key, (routeTotals.get(key) || 0) + 1)
    }
  }
  for (const record of records) {
    if (kind === 'train') {
      const routeStations = Array.isArray(record.routeStations)
        ? record.routeStations
            .map(station => ({ name: station.name, coordinates: [Number(station.longitude), Number(station.latitude)] }))
            .filter(station => station.coordinates.every(Number.isFinite))
        : []
      const stations = routeStations
      let geometry = null
      try {
        geometry = typeof record.routeGeoJson === 'string' ? JSON.parse(record.routeGeoJson) : record.routeGeoJson
      } catch {
        geometry = null
      }
      const lines = geometry?.type === 'MultiLineString'
        ? geometry.coordinates
        : geometry?.type === 'LineString' ? [geometry.coordinates] : []
      const fallbackLines = stations.length >= 2
        ? stations.slice(0, -1).map((station, index) => [station.coordinates, stations[index + 1].coordinates])
        : []
      ;(lines.length ? lines : fallbackLines).forEach((coordinates, index) => {
        features.push({
          type: 'Feature',
          properties: {
            kind: 'train',
            title: `${record.From} → ${record.To}`,
            number: record.Number || '',
            ticketType: 'train',
            ticketId: record.trainId,
            trainId: record.trainId,
            segmentIndex: index
          },
          geometry: { type: 'LineString', coordinates }
        })
      })
      stations.forEach((station, index) => {
        const endpoint = index === 0 || index === stations.length - 1
        const existing = points.get(station.name)
        const pointKind = endpoint || existing?.pointKind === 'train-point' ? 'train-point' : 'train-waypoint'
        points.set(station.name, { coordinates: station.coordinates, pointKind })
      })
      continue
    }
    const from = [Number(record.fromLongitude), Number(record.fromLatitude)]
    const to = [Number(record.toLongitude), Number(record.toLatitude)]
    if (![...from, ...to].every(Number.isFinite)) continue
    let lane = 0
    if (kind === 'flight') {
      const key = routeKey(from, to)
      const index = routeIndexes.get(key) || 0
      lane = index - ((routeTotals.get(key) || 1) - 1) / 2
      routeIndexes.set(key, index + 1)
    }
    const coordinates = kind === 'flight' ? flightArc(from, to, lane) : [from, to]
    const title = `${record.From} → ${record.To}`
    features.push({
      type: 'Feature',
      properties: {
        kind,
        title,
        number: record.Number || '',
        lane,
        ticketType: kind,
        ticketId: kind === 'flight' ? record.flightId : record.trainId
      },
      geometry: { type: 'LineString', coordinates }
    })
    points.set(record.From, { coordinates: from, pointKind: `${kind}-point` })
    points.set(record.To, { coordinates: to, pointKind: `${kind}-point` })
  }
  for (const [name, point] of points) {
    features.push({ type: 'Feature', properties: { kind: point.pointKind, title: name }, geometry: { type: 'Point', coordinates: point.coordinates } })
  }
  return { type: 'FeatureCollection', features }
}

function routeKey(from, to) {
  return `${from[0].toFixed(5)},${from[1].toFixed(5)}>${to[0].toFixed(5)},${to[1].toFixed(5)}`
}

function flightArc(from, to, lane = 0, segments = 96) {
  const start = projectMercator(from)
  const end = projectMercator(to)
  let dx = end[0] - start[0]
  if (dx > 0.5) dx -= 1
  if (dx < -0.5) dx += 1
  const dy = end[1] - start[1]
  const distance = Math.hypot(dx, dy)
  if (distance < 1e-8) return [from, to]

  const curveFactor = Math.max(0.16, Math.min(0.8, 0.42 + lane * 0.11))
  const curve = distance * curveFactor
  const control = [
    start[0] + dx / 2 - (dy / distance) * curve,
    start[1] + dy / 2 + (dx / distance) * curve
  ]
  const coordinates = []
  for (let index = 0; index <= segments; index++) {
    const t = index / segments
    const inverse = 1 - t
    const x = inverse * inverse * start[0] + 2 * inverse * t * control[0] + t * t * (start[0] + dx)
    const y = inverse * inverse * start[1] + 2 * inverse * t * control[1] + t * t * end[1]
    coordinates.push(unprojectMercator([x, y]))
  }
  return coordinates
}

function projectMercator([longitude, latitude]) {
  const limitedLatitude = Math.max(-85, Math.min(85, latitude))
  const sin = Math.sin(limitedLatitude * Math.PI / 180)
  return [(longitude + 180) / 360, 0.5 - Math.log((1 + sin) / (1 - sin)) / (4 * Math.PI)]
}

function unprojectMercator([x, y]) {
  const longitude = x * 360 - 180
  const latitude = Math.atan(Math.sinh(Math.PI * (1 - 2 * y))) * 180 / Math.PI
  return [longitude, latitude]
}

function mercatorBearing(from, to) {
  const start = projectMercator(from)
  const end = projectMercator(to)
  let dx = end[0] - start[0]
  if (dx > 0.5) dx -= 1
  if (dx < -0.5) dx += 1
  const dy = end[1] - start[1]
  return Math.atan2(dx, -dy) * 180 / Math.PI
}

function addPlaneIcon() {
  if (map.hasImage('flight-plane-icon')) return
  const canvas = document.createElement('canvas')
  canvas.width = 64
  canvas.height = 64
  const context = canvas.getContext('2d')
  context.beginPath()
  context.moveTo(32, 3)
  context.lineTo(38, 28)
  context.lineTo(59, 37)
  context.lineTo(59, 44)
  context.lineTo(38, 39)
  context.lineTo(39, 52)
  context.lineTo(47, 58)
  context.lineTo(47, 62)
  context.lineTo(32, 57)
  context.lineTo(17, 62)
  context.lineTo(17, 58)
  context.lineTo(25, 52)
  context.lineTo(26, 39)
  context.lineTo(5, 44)
  context.lineTo(5, 37)
  context.lineTo(26, 28)
  context.closePath()
  context.fillStyle = '#ffd47d'
  context.fill()
  context.lineWidth = 3
  context.strokeStyle = '#06101a'
  context.lineJoin = 'round'
  context.stroke()
  map.addImage('flight-plane-icon', context.getImageData(0, 0, 64, 64), { pixelRatio: 2 })
}

function addTravelLayers() {
  if (map.getSource('lit-boundaries')) return
  if (!travelLayersPromise) travelLayersPromise = buildTravelLayers()
  return travelLayersPromise
}

async function buildTravelLayers() {
  await ensureFootprintIcons()
  addPlaneIcon()
  map.addSource('lit-boundaries', { type: 'geojson', data: exploredRegions })
  map.addSource('travel-lines', { type: 'geojson', data: EMPTY_COLLECTION })
  map.addSource('trajectory-lines', { type: 'geojson', data: trajectoryFeatures })
  map.addSource('animated-planes', { type: 'geojson', data: EMPTY_COLLECTION })
  map.addSource('animated-train-dots', { type: 'geojson', data: EMPTY_COLLECTION })
  map.addSource('footprint-points', {
    type: 'geojson',
    data: footprintFeatures,
    cluster: true,
    clusterMaxZoom: FOOTPRINT_DETAIL_ZOOM - 1,
    clusterRadius: 40
  })
  map.addLayer({ id: 'explored-fill', type: 'fill', source: 'lit-boundaries', paint: { 'fill-color': ['match', ['get', 'litType'], 'transit', '#f2d58a', '#37e6a5'], 'fill-opacity': 0.34 } })
  map.addLayer({ id: 'explored-outline', type: 'line', source: 'lit-boundaries', paint: { 'line-color': ['match', ['get', 'litType'], 'transit', '#fff0b8', '#7effcf'], 'line-width': 1.6, 'line-opacity': 0.95 } })
  map.addLayer({ id: 'flight-route-glow', type: 'line', source: 'travel-lines', filter: ['==', ['get', 'kind'], 'flight'], paint: { 'line-color': '#ffbd59', 'line-width': 7, 'line-opacity': 0.18, 'line-blur': 4 } })
  map.addLayer({ id: 'travel-routes', type: 'line', source: 'travel-lines', filter: ['==', ['geometry-type'], 'LineString'], paint: { 'line-color': ['match', ['get', 'kind'], 'flight', '#ffbd59', '#59d8ff'], 'line-width': 2.4, 'line-opacity': 0.92, 'line-dasharray': [2, 1.2] } })
  const trajectoryColor = ['match', ['get', 'activityType'], 'walk', '#20f2e3', 'bike', '#ff9b42', 'drive', '#ff5268', 'transit', '#49f28a', 'ship', '#3b9dff', '#aab6c4']
  const trajectoryOffset = ['coalesce', ['get', 'lineOffset'], 0]
  map.addLayer({ id: 'trajectory-glow', type: 'line', source: 'trajectory-lines', minzoom: TRAJECTORY_MIN_ZOOM, layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': trajectoryColor, 'line-width': ['interpolate', ['linear'], ['zoom'], 8.5, 6, 12, 8, 15, 10], 'line-offset': trajectoryOffset, 'line-opacity': 0.26, 'line-blur': 3.5 } })
  map.addLayer({ id: 'trajectory-casing', type: 'line', source: 'trajectory-lines', minzoom: TRAJECTORY_MIN_ZOOM, layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': '#071522', 'line-width': ['interpolate', ['linear'], ['zoom'], 8.5, 2.2, 12, 2.7, 15, 3.2], 'line-offset': trajectoryOffset, 'line-opacity': 0.82 } })
  map.addLayer({ id: 'trajectory-routes', type: 'line', source: 'trajectory-lines', minzoom: TRAJECTORY_MIN_ZOOM, layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': trajectoryColor, 'line-width': ['interpolate', ['linear'], ['zoom'], 8.5, 1.25, 12, 1.55, 15, 1.9], 'line-offset': trajectoryOffset, 'line-opacity': 1 } })
  map.addLayer({ id: 'travel-points', type: 'circle', source: 'travel-lines', filter: ['in', ['get', 'kind'], ['literal', ['flight-point', 'train-point', 'train-waypoint']]], paint: { 'circle-radius': ['match', ['get', 'kind'], 'train-waypoint', 4, 6], 'circle-color': ['match', ['get', 'kind'], 'flight-point', '#ffbd59', 'train-waypoint', '#b7f4ff', '#59d8ff'], 'circle-stroke-color': '#06101a', 'circle-stroke-width': ['match', ['get', 'kind'], 'train-waypoint', 1.4, 2] } })
  map.addLayer({ id: 'train-station-labels', type: 'symbol', source: 'travel-lines', minzoom: 5.5, filter: ['in', ['get', 'kind'], ['literal', ['train-point', 'train-waypoint']]], layout: { 'text-field': ['get', 'title'], 'text-size': ['match', ['get', 'kind'], 'train-waypoint', 10, 11], 'text-offset': [0, 1.15], 'text-anchor': 'top', 'text-optional': true }, paint: { 'text-color': '#d8f7ff', 'text-halo-color': '#07101d', 'text-halo-width': 1.5 } })
  map.addLayer({ id: 'flight-plane-glow', type: 'circle', source: 'animated-planes', paint: { 'circle-radius': 11, 'circle-color': '#ffbd59', 'circle-opacity': 0.22, 'circle-blur': 0.75 } })
  map.addLayer({ id: 'flight-planes', type: 'symbol', source: 'animated-planes', layout: { 'icon-image': 'flight-plane-icon', 'icon-size': 0.72, 'icon-rotate': ['get', 'bearing'], 'icon-rotation-alignment': 'map', 'icon-pitch-alignment': 'map', 'icon-allow-overlap': true, 'icon-ignore-placement': true } })
  map.addLayer({ id: 'train-dot-glow', type: 'circle', source: 'animated-train-dots', paint: { 'circle-radius': 8, 'circle-color': '#59d8ff', 'circle-opacity': 0.2, 'circle-blur': 0.8 } })
  map.addLayer({ id: 'train-moving-dots', type: 'circle', source: 'animated-train-dots', paint: { 'circle-radius': 3.2, 'circle-color': '#d8fbff', 'circle-stroke-color': '#188ca4', 'circle-stroke-width': 1.2 } })
  map.addLayer({
    id: 'footprint-clusters', type: 'circle', source: 'footprint-points', minzoom: FOOTPRINT_MIN_ZOOM, maxzoom: FOOTPRINT_DETAIL_ZOOM,
    filter: ['has', 'point_count'],
    paint: {
      'circle-color': '#37e6a5',
      'circle-radius': ['step', ['get', 'point_count'], 10, 5, 12, 20, 14],
      'circle-opacity': 0.76,
      'circle-stroke-color': '#a5f5db', 'circle-stroke-width': 1.25
    }
  })
  map.addLayer({
    id: 'footprint-cluster-count', type: 'symbol', source: 'footprint-points', minzoom: FOOTPRINT_MIN_ZOOM, maxzoom: FOOTPRINT_DETAIL_ZOOM,
    filter: ['has', 'point_count'],
    layout: { 'text-field': ['get', 'point_count_abbreviated'], 'text-size': 10 },
    paint: { 'text-color': '#eafff7', 'text-halo-color': '#124d3e', 'text-halo-width': 1 }
  })
  map.addLayer({
    id: 'footprint-single-points', type: 'circle', source: 'footprint-points',
    minzoom: FOOTPRINT_MIN_ZOOM,
    maxzoom: FOOTPRINT_DETAIL_ZOOM,
    filter: ['!', ['has', 'point_count']],
    paint: {
      'circle-radius': 6,
      'circle-color': '#37e6a5',
      'circle-stroke-color': '#07141d', 'circle-stroke-width': 2
    }
  })
  map.addLayer({
    id: 'footprint-category-icons', type: 'symbol', source: 'footprint-points', minzoom: FOOTPRINT_DETAIL_ZOOM,
    filter: ['!', ['has', 'point_count']],
    layout: {
      'icon-image': ['get', 'iconKey'],
      'icon-size': ['interpolate', ['linear'], ['zoom'], FOOTPRINT_DETAIL_ZOOM, 0.5, 12, 0.58, 16, 0.66],
      'icon-anchor': 'center',
      'icon-allow-overlap': true,
      'icon-ignore-placement': true
    }
  })
  updateMode()
}

async function ensureFootprintIcons() {
  const categories = new Map(footprintCategoryOptions.value.map(category => [category.icon, category]))
  if (!footprintIconsPromise) {
    footprintIconsPromise = loadFootprintIconSprite().catch(error => {
      footprintIconsPromise = null
      throw error
    })
  }
  try {
    const { metadata, image } = await footprintIconsPromise
    for (const category of categories.values()) {
      if (map.hasImage(category.icon)) continue
      const icon = metadata[category.icon]
      if (!icon) continue
      const canvas = document.createElement('canvas')
      canvas.width = icon.width
      canvas.height = icon.height
      const context = canvas.getContext('2d', { willReadFrequently: true })
      context.drawImage(image, icon.x, icon.y, icon.width, icon.height, 0, 0, icon.width, icon.height)
      map.addImage(category.icon, context.getImageData(0, 0, icon.width, icon.height), { pixelRatio: icon.pixelRatio || 2 })
    }
  } catch (error) {
    console.warn('足迹图标精灵图加载失败', error)
  }
}

function validCoordinates(item) {
  if (item.longitude == null || item.longitude === '' || item.latitude == null || item.latitude === '') return false
  const longitude = Number(item.longitude)
  const latitude = Number(item.latitude)
  return Number.isFinite(longitude) && Number.isFinite(latitude) && longitude >= -180 && longitude <= 180 && latitude >= -90 && latitude <= 90
}

function simplifyTrajectoryGeometry(geometry, zoom) {
  // Douglas–Peucker tolerance is measured in screen pixels at the current zoom.
  const tolerance = zoom < 8 ? 1.8 : zoom < 10 ? 1.2 : 0.65
  const project = ([longitude, latitude]) => {
    const x = (longitude + 180) / 360
    const sin = Math.sin(Math.max(-85.0511, Math.min(85.0511, latitude)) * Math.PI / 180)
    const y = 0.5 - Math.log((1 + sin) / (1 - sin)) / (4 * Math.PI)
    return [x, y]
  }
  const simplifyLine = coordinates => {
    if (coordinates.length <= 2) return coordinates
    const projected = coordinates.map(project)
    const worldPixels = 512 * 2 ** zoom
    const limit = (tolerance / worldPixels) ** 2
    const keep = new Uint8Array(coordinates.length)
    keep[0] = keep[coordinates.length - 1] = 1
    const stack = [[0, coordinates.length - 1]]
    while (stack.length) {
      const [start, end] = stack.pop()
      const [ax, ay] = projected[start]
      const [bx, by] = projected[end]
      const dx = bx - ax
      const dy = by - ay
      let maxDistance = limit
      let farthest = -1
      for (let i = start + 1; i < end; i++) {
        const [px, py] = projected[i]
        const length = dx * dx + dy * dy
        const ratio = length ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / length)) : 0
        const ex = px - (ax + ratio * dx)
        const ey = py - (ay + ratio * dy)
        const distance = ex * ex + ey * ey
        if (distance > maxDistance) { maxDistance = distance; farthest = i }
      }
      if (farthest >= 0) {
        keep[farthest] = 1
        stack.push([start, farthest], [farthest, end])
      }
    }
    return coordinates.filter((_, index) => keep[index])
  }
  if (geometry.type === 'LineString') return { ...geometry, coordinates: simplifyLine(geometry.coordinates) }
  return { ...geometry, coordinates: geometry.coordinates.map(simplifyLine) }
}

function trajectoryGeometryKey(geometry) {
  const lines = geometry.type === 'LineString' ? [geometry.coordinates] : geometry.coordinates
  const encode = parts => parts.map(line => line
    .map(([longitude, latitude]) => `${Number(longitude).toFixed(5)},${Number(latitude).toFixed(5)}`)
    .join(';')).join('|')
  const forward = encode(lines)
  const reverse = encode([...lines].reverse().map(line => [...line].reverse()))
  return forward <= reverse
    ? { key: forward, direction: 1 }
    : { key: reverse, direction: -1 }
}

function trajectoryMicroOffset(id) {
  const hash = [...String(id ?? '')].reduce((value, character) => (value * 31 + character.charCodeAt(0)) | 0, 0)
  return ((Math.abs(hash) % 3) - 1) * 0.7
}

const ACTIVITY_LANE = { walk: -3.5, bike: -2.5, drive: -1.5, transit: -0.5, train: 0.5, plane: 1.5, ship: 2.5, other: 3.5 }

function updateMode() {
  if (!map?.getSource('travel-lines')) return
  const layers = new Set(visibleLayers.value)
  const footMode = layers.has('foot')
  map.setLayoutProperty('explored-fill', 'visibility', footMode ? 'visible' : 'none')
  map.setLayoutProperty('explored-outline', 'visibility', footMode ? 'visible' : 'none')
  map.setLayoutProperty('footprint-clusters', 'visibility', footMode ? 'visible' : 'none')
  map.setLayoutProperty('footprint-cluster-count', 'visibility', footMode ? 'visible' : 'none')
  map.setLayoutProperty('footprint-single-points', 'visibility', footMode ? 'visible' : 'none')
  map.setLayoutProperty('footprint-category-icons', 'visibility', footMode ? 'visible' : 'none')
  const routeFeatures = [
    ...(layers.has('flight') ? flightFeatures.features : []),
    ...(layers.has('train') ? trainFeatures.features : [])
  ]
  map.getSource('travel-lines').setData({ type: 'FeatureCollection', features: routeFeatures })
  map.setLayoutProperty('trajectory-glow', 'visibility', layers.has('trajectory') ? 'visible' : 'none')
  map.setLayoutProperty('trajectory-casing', 'visibility', layers.has('trajectory') ? 'visible' : 'none')
  map.setLayoutProperty('trajectory-routes', 'visibility', layers.has('trajectory') ? 'visible' : 'none')
  map.getSource('trajectory-lines')?.setData(trajectoryFeatures)
  if (layers.has('flight')) startPlaneAnimation()
  else stopPlaneAnimation()
  if (layers.has('train')) startTrainAnimation()
  else stopTrainAnimation()
}

async function refreshTrajectoryRoutes() {
  if (!map) return
  clearTimeout(trajectoryRequestTimer)
  const requestId = ++trajectoryRequestId
  if (!visibleLayers.value.includes('trajectory') || map.getZoom() < TRAJECTORY_MIN_ZOOM) {
    trajectoryFeatures = EMPTY_COLLECTION
    map.getSource('trajectory-lines')?.setData(trajectoryFeatures)
    return
  }
  const bounds = map.getBounds()
  const query = {
    west: bounds.getWest(), south: bounds.getSouth(), east: bounds.getEast(), north: bounds.getNorth(),
    zoom: map.getZoom(), ...(String(props.selectedYear) === 'all' ? {} : { year: props.selectedYear })
  }
  trajectoryRequestTimer = setTimeout(async () => {
    try {
      const response = await getMapTrajectories(query)
      if (requestId !== trajectoryRequestId || !visibleLayers.value.includes('trajectory')) return
      const features = (response?.data || []).flatMap(record => {
        try {
          const geometry = typeof record.routeGeoJson === 'string' ? JSON.parse(record.routeGeoJson) : record.routeGeoJson
          if (!['LineString', 'MultiLineString'].includes(geometry?.type)) return []
          const { key, direction } = trajectoryGeometryKey(geometry)
          return [{
            type: 'Feature',
            properties: { trajectoryId: record.trajectoryId, name: record.name, activityType: record.activityType, overlapKey: key, overlapDirection: direction, lineOffset: ((ACTIVITY_LANE[record.activityType] ?? ACTIVITY_LANE.other) * 2.8 + trajectoryMicroOffset(record.trajectoryId)) * direction },
            geometry: smoothTrajectoryGeometry(simplifyTrajectoryGeometry(geometry, map.getZoom()))
          }]
        } catch { return [] }
      })
      const overlappingRoutes = new Map()
      features.forEach(feature => {
        const key = feature.properties.overlapKey
        if (!overlappingRoutes.has(key)) overlappingRoutes.set(key, [])
        overlappingRoutes.get(key).push(feature)
      })
      overlappingRoutes.forEach(routes => {
        if (routes.length < 2) return
        routes.forEach((feature, lane) => {
          const centeredOffset = (lane - (routes.length - 1) / 2) * 2.8
          feature.properties.lineOffset += centeredOffset * feature.properties.overlapDirection
        })
      })
      features.forEach(feature => {
        delete feature.properties.overlapKey
        delete feature.properties.overlapDirection
      })
      trajectoryFeatures = { type: 'FeatureCollection', features }
      map.getSource('trajectory-lines')?.setData(trajectoryFeatures)
    } catch {
      if (requestId === trajectoryRequestId) {
        trajectoryFeatures = EMPTY_COLLECTION
        map.getSource('trajectory-lines')?.setData(trajectoryFeatures)
      }
    }
  }, 180)
}

function planeCollection(timestamp) {
  const routes = flightFeatures.features.filter(feature => feature.geometry?.type === 'LineString' && feature.properties?.kind === 'flight')
  const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  return {
    type: 'FeatureCollection',
    features: routes.map((route, index) => {
      const coordinates = route.geometry.coordinates
      const progress = reducedMotion ? 0.5 : ((timestamp / 12000) + index / Math.max(routes.length, 1)) % 1
      const position = progress * (coordinates.length - 1)
      const point = interpolateRoute(coordinates, position)
      const before = interpolateRoute(coordinates, Math.max(0, position - 0.75))
      const after = interpolateRoute(coordinates, Math.min(coordinates.length - 1, position + 0.75))
      return {
        type: 'Feature',
        properties: { ...route.properties, kind: 'flight-plane', bearing: mercatorBearing(before, after) },
        geometry: { type: 'Point', coordinates: point }
      }
    })
  }
}

function interpolateRoute(coordinates, position) {
  const segment = Math.min(Math.floor(position), coordinates.length - 2)
  const fraction = position - segment
  const from = coordinates[segment]
  const to = coordinates[segment + 1]
  return [from[0] + (to[0] - from[0]) * fraction, from[1] + (to[1] - from[1]) * fraction]
}

function animatePlanes(timestamp) {
  planeAnimationFrame = 0
  if (!map || !visibleLayers.value.includes('flight') || !map.getSource('animated-planes')) return
  if (timestamp - lastPlaneFrame >= 40) {
    map.getSource('animated-planes').setData(planeCollection(timestamp))
    lastPlaneFrame = timestamp
  }
  if (!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
    planeAnimationFrame = requestAnimationFrame(animatePlanes)
  }
}

function startPlaneAnimation() {
  if (planeAnimationFrame || !map?.getSource('animated-planes')) return
  lastPlaneFrame = 0
  planeAnimationFrame = requestAnimationFrame(animatePlanes)
}

function stopPlaneAnimation() {
  if (planeAnimationFrame) cancelAnimationFrame(planeAnimationFrame)
  planeAnimationFrame = 0
  map?.getSource('animated-planes')?.setData(EMPTY_COLLECTION)
}

function trainDotCollection(timestamp) {
  const segments = trainFeatures.features.filter(feature => feature.geometry?.type === 'LineString' && feature.properties?.kind === 'train')
  const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  const routes = new Map()
  for (const segment of segments) {
    const routeId = String(segment.properties?.trainId ?? segment.properties?.number ?? '')
    if (!routes.has(routeId)) routes.set(routeId, [])
    routes.get(routeId).push(segment)
  }
  return {
    type: 'FeatureCollection',
    features: Array.from(routes.values()).map((routeSegments, routeIndex) => {
      routeSegments.sort((left, right) => Number(left.properties.segmentIndex) - Number(right.properties.segmentIndex))
      const progress = reducedMotion ? 0.5 : ((timestamp / 7200) + routeIndex / Math.max(routes.size, 1)) % 1
      const routePosition = progress * routeSegments.length
      const segmentIndex = Math.min(Math.floor(routePosition), routeSegments.length - 1)
      const segment = routeSegments[segmentIndex]
      const coordinates = segment.geometry.coordinates
      const segmentProgress = routePosition - segmentIndex
      return {
        type: 'Feature',
        properties: { ...segment.properties, kind: 'train-moving-dot' },
        geometry: { type: 'Point', coordinates: interpolateRoute(coordinates, segmentProgress * (coordinates.length - 1)) }
      }
    })
  }
}

function animateTrainDots(timestamp) {
  trainAnimationFrame = 0
  if (!map || !visibleLayers.value.includes('train') || !map.getSource('animated-train-dots')) return
  if (timestamp - lastTrainFrame >= 40) {
    map.getSource('animated-train-dots').setData(trainDotCollection(timestamp))
    lastTrainFrame = timestamp
  }
  if (!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
    trainAnimationFrame = requestAnimationFrame(animateTrainDots)
  }
}

function startTrainAnimation() {
  if (trainAnimationFrame || !map?.getSource('animated-train-dots')) return
  lastTrainFrame = 0
  trainAnimationFrame = requestAnimationFrame(animateTrainDots)
}

function stopTrainAnimation() {
  if (trainAnimationFrame) cancelAnimationFrame(trainAnimationFrame)
  trainAnimationFrame = 0
  map?.getSource('animated-train-dots')?.setData(EMPTY_COLLECTION)
}

async function loadTravelData() {
  const year = String(props.selectedYear)
  await Promise.allSettled(visibleLayers.value.map(layer => loadLayerData(layer, year)))
  if (year !== String(props.selectedYear)) return
  const dates = [
    ...(visibleLayers.value.includes('foot') ? footprintRecords.map(item => item.visitDate) : []),
    ...(visibleLayers.value.includes('flight') ? flightRecords.map(getTicketTime) : []),
    ...(visibleLayers.value.includes('train') ? trainRecords.map(getTicketTime) : [])
  ]
  dates.map(value => String(value || '').slice(0, 4))
    .filter(value => /^\d{4}$/.test(value)).forEach(value => knownTimelineYears.add(Number(value)))
  emit('footprint-timeline', [...knownTimelineYears].sort((left, right) => left - right))
  await updateTravelDataByYear()
}

function loadLayerData(layer, year) {
  if (loadedDataYears[layer] === year) return Promise.resolve()
  const key = `${layer}:${year}`
  if (pendingDataRequests.has(key)) return pendingDataRequests.get(key)

  const task = (async () => {
    if (layer === 'foot') {
      const response = await getFootprints(year === 'all' ? {} : { year })
      if (String(props.selectedYear) !== year) return
      footprintRecords = await enrichFootprintRegions(response?.data?.records || [])
      if (String(props.selectedYear) !== year) return
    } else if (layer === 'flight') {
      const flights = await getAllFlights(year)
      const missingCoordinateCodes = [...new Set(flights.flatMap(item => [
        item.departureLongitude == null || item.departureLatitude == null ? item.departureIcao : null,
        item.arrivalLongitude == null || item.arrivalLatitude == null ? item.arrivalIcao : null
      ]).filter(Boolean).map(code => String(code).trim().toUpperCase()))]
      let airports = {}
      if (missingCoordinateCodes.length) {
        try {
          const response = await getAirportsByIcao(missingCoordinateCodes)
          airports = Object.fromEntries((response?.data || []).map(airport => [
            String(airport.icao || '').trim().toUpperCase(), airport
          ]))
        } catch {
          airports = {}
        }
      }
      if (String(props.selectedYear) !== year) return
      flightRecords = flights.map(record => toFlightTrip(record, airports))
    } else if (layer === 'train') {
      const trains = await getAllTrains(year)
      if (String(props.selectedYear) !== year) return
      trainRecords = trains.map(toTrainTrip)
    }
    loadedDataYears[layer] = year
  })().finally(() => pendingDataRequests.delete(key))

  pendingDataRequests.set(key, task)
  return task
}

function getTicketTime(record) {
  return record.departureTime || ''
}

function filterByYear(records, timeGetter) {
  if (String(props.selectedYear) === 'all') return records
  const year = String(props.selectedYear)
  return records.filter(record => String(timeGetter(record) || '').startsWith(year))
}

function getPlaceKey(item) {
  if (item.footprintId != null) return `id:${item.footprintId}`
  return `${item.placeName || ''}:${item.longitude || ''}:${item.latitude || ''}`
}

function getCityNode(path) {
  return getCityRegionNode(path)
}

function getRegionDisplayTier(zoom = map?.getZoom() ?? 4) {
  if (zoom <= COUNTRY_REGION_MAX_ZOOM) return 'country'
  return 'city'
}

function getDisplayRegionNode(path, tier) {
  const nodes = (Array.isArray(path) ? path : []).filter(node => Number(node.level) >= 0)
  if (tier === 'country') {
    return nodes.find(node => Number(node.level) === 0 || node.type === 'country')
  }
  return getCityNode(nodes)
}

function aggregateRegionTypes(records, tier) {
  const regionTypes = new Map()
  for (const record of records) {
    const node = getDisplayRegionNode(record.path, tier)
    if (!node?.id) continue
    const id = String(node.id)
    if (record.type === 'visited' || !regionTypes.has(id)) {
      regionTypes.set(id, record.type === 'visited' ? 'visited' : 'transit')
    }
  }
  return regionTypes
}

async function updateTravelDataByYear() {
  const updateId = ++footprintUpdateId
  const year = String(props.selectedYear)
  const showFootprints = visibleLayers.value.includes('foot')
  visibleFootprintRecords = !showFootprints ? [] : year === 'all'
    ? footprintRecords
    : footprintRecords.filter(item => String(item.visitDate || '').startsWith(year))
  flightFeatures = lineCollection(filterByYear(flightRecords, getTicketTime), 'flight')
  trainFeatures = lineCollection(filterByYear(trainRecords, getTicketTime), 'train')

  if (showFootprints) await ensureLitRegions()
  const litYearRecords = litRegionRecords.filter(item => year === 'all' || regionRecordYear(item) === year)
  const cityTypesById = aggregateRegionTypes(litYearRecords, 'city')
  const regionTier = getRegionDisplayTier()
  const regionTypesById = aggregateRegionTypes(litYearRecords, regionTier)
  const regionIds = [...regionTypesById.keys()]
  let nextRegions = EMPTY_COLLECTION
  if (regionIds.length) {
    try {
      const boundaryData = await getRegionBoundaries(regionIds)
      if (updateId !== footprintUpdateId) return
      const featuresById = new Map((boundaryData.features || []).map(feature => [
        String(feature.properties?.id || feature.id || ''), feature
      ]))
      nextRegions = {
        type: 'FeatureCollection',
        features: regionIds.map(id => featuresById.get(String(id))).filter(Boolean).map(feature => ({
          ...feature,
          properties: { ...feature.properties, litType: regionTypesById.get(String(feature.properties?.id || feature.id || '')) || 'visited' }
        }))
      }
    } catch {
      if (updateId !== footprintUpdateId) return
    }
  }
  if (updateId !== footprintUpdateId) return

  exploredRegions = nextRegions
  displayedRegionTier = regionTier
  footprintFeatures = {
    type: 'FeatureCollection',
    features: visibleFootprintRecords.filter(validCoordinates).map(item => ({
      type: 'Feature',
      properties: { footprintId: item.footprintId, iconKey: getFootprintCategoryIcon(item.locationType).icon },
      geometry: { type: 'Point', coordinates: [Number(item.longitude), Number(item.latitude)] }
    }))
  }
  emit('footprint-summary', {
    cities: cityTypesById.size,
    places: new Set(visibleFootprintRecords.map(getPlaceKey)).size
  })
  map?.getSource('footprint-points')?.setData(footprintFeatures)
  map?.getSource('lit-boundaries')?.setData(exploredRegions)
  updateMode()
}

function refreshRegionDisplayLevel() {
  if (!map || getRegionDisplayTier() === displayedRegionTier) return
  updateTravelDataByYear()
}

async function ensureLitRegions() {
  if (!litRegionRecordsLoaded && !litRegionLoadPromise) {
    litRegionLoadPromise = getLitRegions()
      .then(response => {
        litRegionRecords = response?.data || []
        litRegionRecordsLoaded = true
      })
      .finally(() => { litRegionLoadPromise = null })
  }
  if (litRegionLoadPromise) {
    try {
      await litRegionLoadPromise
    } catch (error) {
      console.warn('点亮地区加载失败', error)
      return
    }
  }
}

function regionRecordYear(record) {
  const value = record?.time
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('en', { year: 'numeric', timeZone: 'Asia/Shanghai' }).format(date)
}

async function refreshLitRegions() {
  litRegionRecordsLoaded = false
  litRegionLoadPromise = null
  await ensureLitRegions()
  await updateTravelDataByYear()
}

const handleTravelRoutesChanged = () => { refreshLitRegions() }

onMounted(async () => {
  window.addEventListener(TRAVEL_ROUTES_CHANGED_EVENT, handleTravelRoutesChanged)
  try {
    await loadFootprintCategories()
  } catch (error) {
    console.error('足迹分类配置加载失败', error)
  }
  map = new maplibregl.Map({
    container: mapContainer.value,
    style: createStyle(),
    center: [104, 35],
    zoom: 4,
    minZoom: 1,
    maxZoom: 16,
    localIdeographFontFamily: 'Microsoft YaHei, sans-serif',
    attributionControl: false,
  })
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
  map.on('error', event => console.error('[MapLibre]', event.error))
  map.on('load', addTravelLayers)
  map.on('moveend', refreshTrajectoryRoutes)
  map.on('zoomend', refreshRegionDisplayLevel)
  await loadTravelData()
  if (map.loaded()) addTravelLayers()
  popup = new maplibregl.Popup({ closeButton: false, closeOnClick: true })
  map.on('click', async event => {
    const cluster = map.queryRenderedFeatures(event.point, { layers: ['footprint-clusters'] })[0]
    if (cluster) {
      const source = map.getSource('footprint-points')
      const zoom = await source.getClusterExpansionZoom(cluster.properties.cluster_id)
      map.easeTo({ center: cluster.geometry.coordinates, zoom: Math.min(zoom, FOOTPRINT_DETAIL_ZOOM) })
      return
    }
    const footprint = map.queryRenderedFeatures(event.point, { layers: ['footprint-single-points', 'footprint-category-icons'] })[0]
    if (footprint) {
      const place = visibleFootprintRecords.find(item => String(item.footprintId) === String(footprint.properties.footprintId))
      if (place) emit('select-place', place)
      return
    }
    const feature = map.queryRenderedFeatures(event.point, { layers: ['travel-routes', 'travel-points', 'flight-planes', 'train-moving-dots', 'explored-fill', 'trajectory-routes'] })[0]
    if (!feature) {
      emit('blank-click')
      return
    }
    const ticketType = feature.properties.ticketType
    if (ticketType === 'flight' || ticketType === 'train') {
      emit('select-route', {
        type: ticketType,
        id: feature.properties.ticketId,
        number: feature.properties.number || ''
      })
      return
    }
    if (feature.layer.id === 'trajectory-routes') {
      const distance = feature.properties.name ? `<br>${feature.properties.name}` : ''
      popup.setLngLat(event.lngLat).setHTML(`<strong>GPS轨迹</strong>${distance}`).addTo(map)
      return
    }
    const title = feature.properties.title || feature.properties.name || '已探索地区'
    const detailText = feature.properties.number || feature.properties.detail || ''
    const detail = detailText ? `<br>${detailText}` : ''
    popup.setLngLat(event.lngLat).setHTML(`<strong>${title}</strong>${detail}`).addTo(map)
  })
  map.on('mousemove', event => {
    const features = map.queryRenderedFeatures(event.point, { layers: ['travel-routes', 'flight-planes', 'train-moving-dots', 'trajectory-routes', 'footprint-clusters', 'footprint-single-points', 'footprint-category-icons'] })
    map.getCanvas().style.cursor = features.length ? 'pointer' : ''
  })
})

watch(visibleLayers, () => {
  updateMode()
  loadTravelData()
  refreshTrajectoryRoutes()
})
watch(() => props.selectedYear, () => { loadTravelData(); refreshTrajectoryRoutes() })

onBeforeUnmount(() => {
  window.removeEventListener(TRAVEL_ROUTES_CHANGED_EVENT, handleTravelRoutesChanged)
  stopPlaneAnimation()
  stopTrainAnimation()
  clearTimeout(trajectoryRequestTimer)
  trajectoryRequestId++
  popup?.remove()
  map?.remove()
})
</script>

<style scoped>
.map-shell {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #07101d;
}

.map-canvas {
  position: absolute;
  inset: 0
}

.map-legend {
  position: absolute;
  z-index: 2;
  background: rgba(5, 14, 24, .86);
  border: 1px solid rgba(77, 196, 207, .34);
  color: #b9d5dc;
  font-size: 12px;
  backdrop-filter: blur(6px)
}

.map-legend {
  right: 18px;
  bottom: 18px;
  display: flex;
  flex-wrap: wrap;
  width: min(320px, calc(100vw - 40px));
  box-sizing: border-box;
  max-height: calc(100vh - 40px);
  overflow-y: auto;
  align-content: flex-start;
  gap: 14px;
  padding: 8px 10px
}

.map-legend span {
  display: flex;
  align-items: center;
  gap: 6px
}

.legend-swatch {
  display: inline-block;
  width: 18px;
  height: 4px;
  background: #37e6a5
}

.legend-swatch.flight {
  background: #ffbd59
}

.legend-swatch.train {
  background: #59d8ff
}
.legend-swatch.trajectory-walk { background: #20f2e3; }
.legend-swatch.trajectory-bike { background: #ff9b42; }
.legend-swatch.trajectory-drive { background: #ff5268; }
.legend-swatch.trajectory-transit { background: #49f28a; }
.legend-swatch.trajectory-train { background: #ff765e; }
.legend-swatch.trajectory-plane { background: #a9b8ff; }
.legend-swatch.trajectory-ship { background: #3b9dff; }
.legend-swatch.trajectory-other { background: #aab6c4; }

.legend-swatch.travel-place { width: 9px; height: 9px; border: 2px solid #53e2b4; border-radius: 50%; background: #12372f; }
.legend-swatch.explored { height: 9px; }
.legend-swatch.transit-region { height: 9px; background: #f2d58a; }

@media (max-width: 900px) {
  .map-legend { right: 10px; bottom: 132px; width: min(320px, calc(100vw - 20px)); max-height: calc(100vh - 260px); }
}

:deep(.maplibregl-ctrl-group) {
  border-radius: 4px;
  background: #071522
}

:deep(.maplibregl-ctrl-group button) {
  background-color: #071522
}

:deep(.maplibregl-popup-content) {
  padding: 10px 12px;
  background: #081522;
  color: #dce9ec;
  border: 1px solid #2d6976;
  border-radius: 4px
}
</style>
