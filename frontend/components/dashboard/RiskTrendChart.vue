<script setup lang="ts">
import type { RiskTrendPoint } from '~/types'
import type { EChartsOption } from 'echarts'

const props = defineProps<{
  trend: RiskTrendPoint[]
}>()

const chartEl = ref<HTMLElement | null>(null)
const { setOption } = useChart(chartEl)

watch(
  () => props.trend,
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
      grid: {
        left: 40, right: 16, top: 16, bottom: 24,
      },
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
          name: 'AVG_RISK',
          type: 'line',
          data: points.map((p) => p.avg_score),
          smooth: true,
          symbol: 'none',
          lineStyle: { width: 2, color: '#4F46E5' },
          areaStyle: {
            color: {
              type: 'linear',
              x: 0, y: 0, x2: 0, y2: 1,
              colorStops: [
                { offset: 0, color: 'rgba(79, 70, 229, 0.3)' },
                { offset: 1, color: 'rgba(79, 70, 229, 0.02)' },
              ],
            },
          },
        },
      ],
    }

    setOption(option, false)
  },
  { immediate: true },
)
</script>

<template>
  <div class="bg-industrial border border-zinc-800 flex flex-col">
    <div class="border-b border-zinc-800 p-4 flex justify-between items-center bg-zinc-900/50">
      <h3 class="text-xs font-bold tracking-widest uppercase">RISK_TREND_30D</h3>
      <button class="text-[10px] font-bold text-primary border border-primary px-2 py-0.5 hover:bg-primary/10">
        EX_LOG
      </button>
    </div>
    <div class="flex-1 p-6">
      <div v-if="trend.length" ref="chartEl" class="h-56 w-full" />
      <p v-else class="py-8 text-center text-[10px] text-zinc-500 uppercase">
        No trend data
      </p>
    </div>
  </div>
</template>
