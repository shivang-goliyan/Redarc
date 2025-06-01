<script setup lang="ts">
import type { TopHost } from '~/types'
import type { EChartsOption } from 'echarts'

const props = defineProps<{
  hosts: TopHost[]
}>()

const chartEl = ref<HTMLElement | null>(null)
const { setOption, instance } = useChart(chartEl)

watch(
  () => props.hosts,
  (hosts) => {
    if (!hosts.length) return
    const cols = Math.min(hosts.length, 10)
    const rows = Math.ceil(hosts.length / cols)

    const xLabels = Array.from({ length: cols }, (_, i) => String(i))
    const yLabels = Array.from({ length: rows }, (_, i) => String(i))

    const data = hosts.map((h, i) => [i % cols, Math.floor(i / cols), h.risk_score])

    const option: EChartsOption = {
      backgroundColor: 'transparent',
      tooltip: {
        formatter(params: any) {
          const idx = params.data[1] * cols + params.data[0]
          const h = hosts[idx]
          if (!h) return ''
          return [
            `<b>${h.ip_address}</b>`,
            h.hostname ? h.hostname : '',
            `Risk: <b>${h.risk_score}</b>`,
            `Ports: ${h.open_port_count}`,
          ].filter(Boolean).join('<br/>')
        },
      },
      grid: {
        left: 4,
        right: 4,
        top: 4,
        bottom: 4,
        containLabel: false,
      },
      xAxis: {
        type: 'category',
        data: xLabels,
        show: false,
      },
      yAxis: {
        type: 'category',
        data: yLabels,
        show: false,
      },
      visualMap: {
        min: 0,
        max: 100,
        show: false,
        inRange: {
          color: ['#22c55e', '#86efac', '#eab308', '#f97316', '#ef4444'],
        },
      },
      series: [
        {
          type: 'heatmap',
          data,
          label: {
            show: true,
            formatter(params: any) {
              const idx = params.data[1] * cols + params.data[0]
              return hosts[idx]?.ip_address ?? ''
            },
            color: '#e5e7eb',
            fontSize: 10,
          },
          itemStyle: {
            borderColor: '#161822',
            borderWidth: 3,
            borderRadius: 4,
          },
          emphasis: {
            itemStyle: {
              borderColor: '#6366f1',
              borderWidth: 2,
              shadowBlur: 8,
              shadowColor: 'rgba(99, 102, 241, 0.4)',
            },
          },
        },
      ],
    }

    setOption(option, false)
  },
  { immediate: true },
)

const router = useRouter()
onMounted(() => {
  const unwatch = watch(instance, (chart) => {
    if (!chart) return
    chart.on('click', (params: any) => {
      const cols = Math.min(props.hosts.length, 10)
      const idx = params.data[1] * cols + params.data[0]
      const host = props.hosts[idx]
      if (host) router.push(`/hosts/${host.host_id}`)
    })
    unwatch()
  })
})
</script>

<template>
  <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-5">
    <h3 class="mb-4 text-sm font-medium text-gray-400">Host Risk Heatmap</h3>
    <div
      v-if="hosts.length"
      ref="chartEl"
      class="w-full"
      :style="{ height: Math.max(200, Math.ceil(hosts.length / 10) * 56) + 'px' }"
    />
    <p v-else class="py-8 text-center text-sm text-gray-500">
      No host data yet
    </p>
  </div>
</template>
