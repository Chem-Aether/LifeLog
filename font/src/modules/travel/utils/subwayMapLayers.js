export function subwayMapLayers(source, prefix, theme = 'light') {
  const dark = theme === 'dark'
  const casing = dark ? '#07101d' : '#ffffff'
  const label = dark ? '#f5fbff' : '#263a42'
  return [
    {
      id: `${prefix}-route-casing`,
      type: 'line',
      source,
      'source-layer': 'subway_route',
      minzoom: 9,
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: {
        'line-color': casing,
        'line-width': ['interpolate', ['linear'], ['zoom'], 9, 1.1, 11, 2, 16, 3.2],
        'line-opacity': 0.72
      }
    },
    {
      id: `${prefix}-routes`,
      type: 'line',
      source,
      'source-layer': 'subway_route',
      minzoom: 9,
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: {
        'line-color': ['coalesce', ['get', 'color'], '#d13c56'],
        'line-width': ['interpolate', ['linear'], ['zoom'], 9, 0.7, 11, 1.5, 16, 2.6],
        'line-opacity': 0.94
      }
    },
    {
      id: `${prefix}-stations`,
      type: 'circle',
      source,
      'source-layer': 'subway_station',
      minzoom: 12,
      filter: ['!=', ['get', 'has_icon'], 1],
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 8, 1.8, 12, 3, 17, 5],
        'circle-color': ['coalesce', ['get', 'color'], '#d13c56'],
        'circle-stroke-color': casing,
        'circle-stroke-width': 1.2
      }
    },
    {
      id: `${prefix}-station-icons`,
      type: 'symbol',
      source,
      'source-layer': 'subway_station',
      minzoom: 12,
      filter: ['==', ['get', 'has_icon'], 1],
      layout: {
        'icon-image': ['concat', 'subway-station-icon-', ['get', 'icon_id']],
        'icon-size': 0.28,
        'icon-anchor': 'center',
        'icon-allow-overlap': true,
        'icon-ignore-placement': false,
        'icon-optional': true
      }
    },
    {
      id: `${prefix}-station-labels`,
      type: 'symbol',
      source,
      'source-layer': 'subway_station',
      minzoom: 13,
      layout: {
        'text-field': ['get', 'name'],
        'text-size': 10,
        'text-offset': [0, 0.8],
        'text-anchor': 'top',
        'text-optional': true
      },
      paint: {
        'text-color': label,
        'text-halo-color': casing,
        'text-halo-width': 1.4
      }
    }
  ]
}
