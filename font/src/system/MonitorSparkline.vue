<template><div ref="element" class="monitor-chart" /></template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({ points: { type: Array, default: () => [] } })
const element = ref()
let chart
let resizeObserver

function render() {
  if (!chart) return
  chart.setOption({
    animationDuration: 500,
    animationDurationUpdate: 700,
    animationEasingUpdate: 'cubicOut',
    grid: { top: 24, right: 54, bottom: 22, left: 36 },
    legend: { top: 0, right: 0, itemWidth: 9, itemHeight: 9, textStyle: { color: '#829197', fontSize: 10 } },
    tooltip: { trigger: 'axis', confine: true },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: props.points.map(point => point.time),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: '#9aa7ab', fontSize: 9, hideOverlap: true },
    },
    yAxis: [
      { type: 'value', min: 0, max: 100, splitNumber: 2, axisLabel: { color: '#9aa7ab', fontSize: 9, formatter: '{value}%' }, splitLine: { lineStyle: { color: '#edf1f2', type: 'dashed' } } },
      { type: 'value', min: 0, splitNumber: 2, axisLabel: { color: '#9aa7ab', fontSize: 9 }, splitLine: { show: false }, axisLine: { show: false } },
      { type: 'value', min: 0, max: value => Math.max(100, Math.ceil(value.max / 50) * 50), splitNumber: 2, position: 'right', offset: 0, axisLabel: { color: '#9aa7ab', fontSize: 9, formatter: '{value} MB' }, splitLine: { show: false }, axisLine: { show: false } },
    ],
    series: [
      {
        name: 'CPU', type: 'line', smooth: 0.35, showSymbol: false, connectNulls: false,
        data: props.points.map(point => point.cpu), yAxisIndex: 0,
        lineStyle: { width: 2, color: '#299a92' },
        itemStyle: { color: '#299a92' },
        areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: 'rgba(41,154,146,.20)' }, { offset: 1, color: 'rgba(41,154,146,.015)' }]) },
      },
      {
        name: '请求/秒', type: 'line', smooth: 0.35, showSymbol: false, connectNulls: false,
        data: props.points.map(point => point.rps), yAxisIndex: 1, xAxisIndex: 0,
        lineStyle: { width: 1.7, color: '#e28b58' }, itemStyle: { color: '#e28b58' },
      },
      {
        name: '内存 (MB)', type: 'line', smooth: 0.3, showSymbol: false, connectNulls: false,
        data: props.points.map(point => point.memory), yAxisIndex: 2,
        lineStyle: { width: 1.8, color: '#6385c6' }, itemStyle: { color: '#6385c6' },
        areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: 'rgba(99,133,198,.14)' }, { offset: 1, color: 'rgba(99,133,198,.01)' }]) },
      },
    ],
  })
}

onMounted(() => {
  chart = echarts.init(element.value)
  resizeObserver = new ResizeObserver(() => chart?.resize())
  resizeObserver.observe(element.value)
  render()
})
watch(() => props.points, render, { deep: true })
onBeforeUnmount(() => { resizeObserver?.disconnect(); chart?.dispose(); chart = null })
</script>

<style scoped>
.monitor-chart { width:100%; height:142px; }
</style>
