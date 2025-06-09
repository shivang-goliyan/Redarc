<script setup lang="ts">
import type { RiskHistoryPoint } from '~/types'
import type { EChartsOption } from 'echarts'

const props = defineProps<{
  history: RiskHistoryPoint[]
}>()

const chartEl = ref<HTMLElement | null>(null)
const { setOption } = useChart(chartEl)

watch(
  () => props.history,
  (points) => {
    if (!points.length) return

    const dates = points.map((p) => {
      const d = new Date(p.period)
      return `${d.getMonth() + 1}/${d.getDate()}`
    })

    const option: EChartsOption = {
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#1c1f2e',
        borderColor: '#374151',
        textStyle: { color: '#e5e7eb', fontSize: 12 },
      },
      legend: {
        data: ['Avg', 'Max', 'Min'],
        textStyle: { color: '#9ca3af' },
        top: 0,
        right: 0,
      },
      grid: { left: 40, right: 16, top: 32, bottom: 24 },
      xAxis: {
        type: 'category',
        data: dates,
        axisLine: { lineStyle: { color: '#374151' } },
        axisLabel: { color: '#9ca3af', fontSize: 11 },
        splitLine: { show: false },
      },
      yAxis: {
        type: 'value',
        min: 0,
        max: 100,
        axisLine: { show: false },
        axisLabel: { color: '#9ca3af', fontSize: 11 },
        splitLine: { lineStyle: { color: '#1f2937' } },
      },
      series: [
        {
          name: 'Avg',
          type: 'line',
          data: points.map((p) => p.avg_score),
          smooth: true,
          symbol: 'none',
          lineStyle: { width: 2, color: '#6366f1' },
          areaStyle: {
            color: {
              type: 'linear',
              x: 0, y: 0, x2: 0, y2: 1,
              colorStops: [
                { offset: 0, color: 'rgba(99, 102, 241, 0.2)' },
                { offset: 1, color: 'rgba(99, 102, 241, 0.01)' },
              ],
            },
          },
        },
        {
          name: 'Max',
          type: 'line',
          data: points.map((p) => p.max_score),
          smooth: true,
          symbol: 'none',
          lineStyle: { width: 1.5, color: '#ef4444', type: 'dashed' },
        },
        {
          name: 'Min',
          type: 'line',
          data: points.map((p) => p.min_score),
          smooth: true,
          symbol: 'none',
          lineStyle: { width: 1.5, color: '#22c55e', type: 'dashed' },
        },
      ],
    }

    setOption(option, false)
  },
  { immediate: true },
)
</script>

<template>
  <div>
    <div v-if="history.length" ref="chartEl" class="h-64 w-full" />
    <p v-else class="py-8 text-center text-sm text-gray-500">
      No risk history yet
    </p>
  </div>
</template>
