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
  async (points) => {
    if (!points.length) return
    await nextTick()

    const dates = points.map((p) => {
      const d = new Date(p.period)
      return `${d.getMonth() + 1}/${d.getDate()}`
    })

    const option: EChartsOption = {
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#1A1A1A',
        borderColor: '#333',
        textStyle: { color: '#e2e8f0', fontFamily: 'JetBrains Mono', fontSize: 10 },
      },
      grid: { left: 40, right: 16, top: 16, bottom: 24 },
      xAxis: {
        type: 'category',
        data: dates,
        axisLine: { lineStyle: { color: '#333' } },
        axisLabel: { color: '#52525b', fontSize: 8, fontFamily: 'JetBrains Mono' },
        splitLine: { show: false },
      },
      yAxis: {
        type: 'value',
        min: 0,
        max: 100,
        axisLine: { show: false },
        axisLabel: { color: '#52525b', fontSize: 8, fontFamily: 'JetBrains Mono' },
        splitLine: { lineStyle: { color: '#27272a' } },
      },
      series: [
        {
          name: 'AVG',
          type: 'line',
          data: points.map((p) => p.avg_score),
          smooth: true,
          symbol: 'none',
          lineStyle: { width: 2, color: '#CCFF00' },
          areaStyle: {
            color: {
              type: 'linear',
              x: 0, y: 0, x2: 0, y2: 1,
              colorStops: [
                { offset: 0, color: 'rgba(204, 255, 0, 0.2)' },
                { offset: 1, color: 'rgba(204, 255, 0, 0.01)' },
              ],
            },
          },
        },
        {
          name: 'MAX',
          type: 'line',
          data: points.map((p) => p.max_score),
          smooth: true,
          symbol: 'none',
          lineStyle: { width: 1, color: '#FF0033', type: 'dashed' },
        },
        {
          name: 'MIN',
          type: 'line',
          data: points.map((p) => p.min_score),
          smooth: true,
          symbol: 'none',
          lineStyle: { width: 1, color: '#00FF99', type: 'dashed' },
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
    <p v-else class="py-8 text-center text-[10px] text-zinc-500 uppercase">
      No risk history yet
    </p>
  </div>
</template>
