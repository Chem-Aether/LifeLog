export function formatRegionPath(path) {
  return (Array.isArray(path) ? path : [])
    .filter(node => Number(node.level) > 0 && node.name)
    .map(node => node.name)
    .filter((name, index, names) => index === 0 || name !== names[index - 1])
    .join('·')
}

export function getCityRegionNode(path) {
  const nodes = Array.isArray(path) ? path : []
  const level1 = nodes.find(node => Number(node.level) === 1)
  const type = String(level1?.type || '').toLowerCase()
  const name = String(level1?.name || level1?.nameLocal || '').trim()
  const isMunicipality = /直辖市|municipality/.test(type)
    || (String(level1?.countryCode).toUpperCase() === 'CHN' && name.endsWith('市'))

  if (isMunicipality) return level1

  const level2 = nodes.find(node => Number(node.level) === 2)
  if (level2) return level2

  const level3 = nodes.find(node => Number(node.level) === 3)
  if (!level3) return level1
  if (!level1) return level3
  return level3
}

export function getFootprintRegion(footprint) {
  const path = Array.isArray(footprint?.regionPaths) ? footprint.regionPaths : []
  const namedPath = path.filter(node => Number(node.level) > 0 && node.name)
  const city = getCityRegionNode(namedPath)

  return {
    regionName: formatRegionPath(namedPath),
    provinceName: namedPath.find(node => Number(node.level) === 1)?.name || '',
    cityName: city?.name || '',
    cityRegionId: city?.id || ''
  }
}
