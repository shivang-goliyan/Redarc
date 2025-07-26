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
  async (hosts) => {
    if (!hosts.length) return
    await nextTick()
    const cols = Math.min(hosts.length, 10)
    const rows = Math.ceil(hosts.length / cols)

    const xLabels = Array.from({ length: cols }, (_, i) => String(i))
    const yLabels = Array.from({ length: rows }, (_, i) => String(i))

    const data = hosts.map((h, i) => [i % cols, Math.floor(i / cols), h.risk_score])

    const option: EChartsOption = {
      backgroundColor: 'transparent',
      tooltip: {
        backgroundColor: '#1A1A1A',
        borderColor: '#333',
        textStyle: { color: '#e2e8f0', fontFamily: 'JetBrains Mono', fontSize: 10 },
        formatter(params: any) {
          const idx = params.data[1] * cols + params.data[0]
          const h = hosts[idx]
          if (!h) return ''
          return [
            `<b style="color:#CCFF00">${h.ip_address}</b>`,
            h.hostname ? h.hostname : '',
            `Risk: <b>${h.risk_score}</b>`,
            `Ports: ${h.open_port_count}`,
          ].filter(Boolean).join('<br/>')
        },
      },
      grid: {
        left: 4, right: 4, top: 4, bottom: 4,
        containLabel: false,
      },
      xAxis: { type: 'category', data: xLabels, show: false },
      yAxis: { type: 'category', data: yLabels, show: false },
      visualMap: {
        min: 0,
        max: 100,
        show: false,
        inRange: {
          color: ['#27272a', '#4a2020', '#7f1d1d', '#dc2626', '#FF0033'],
        },
      },
      series: [
        {
          type: 'heatmap',
          data,
          label: { show: false },
          itemStyle: {
            borderColor: '#0F0F0F',
            borderWidth: 2,
          },
          emphasis: {
            itemStyle: {
              borderColor: '#CCFF00',
              borderWidth: 2,
              shadowBlur: 8,
              shadowColor: 'rgba(204, 255, 0, 0.3)',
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
  <div class="bg-industrial border border-zinc-800 flex flex-col">
    <div class="border-b border-zinc-800 p-4 flex justify-between items-center bg-zinc-900/50">
      <h3 class="text-xs font-bold tracking-widest uppercase">HOST_HEATMAP_GRID [10x5]</h3>
      <div class="flex items-center gap-4">
        <div class="flex items-center gap-1">
          <div class="w-2 h-2 bg-zinc-800"></div>
          <span class="text-[10px] text-zinc-500">LOW</span>
        </div>
        <div class="flex items-center gap-1">
          <div class="w-2 h-2 bg-accent-crimson"></div>
          <span class="text-[10px] text-zinc-500">HIGH</span>
        </div>
      </div>
    </div>
    <div class="p-6">
      <div
        v-if="hosts.length"
        ref="chartEl"
        class="w-full"
        :style="{ height: Math.max(200, Math.ceil(hosts.length / 10) * 48) + 'px' }"
      />
      <p v-else class="py-8 text-center text-[10px] text-zinc-500 uppercase">
        No host data — run a scan to populate
      </p>
      <div class="mt-4 flex justify-between text-[10px] text-zinc-500 border-t border-zinc-800 pt-3">
        <span>SUBNET_SCAN_RANGE: 192.168.1.0/24</span>
        <span>LAST_UPDATE: {{ new Date().toLocaleString('en-IN') }}</span>
      </div>
    </div>
  </div>
</template>
