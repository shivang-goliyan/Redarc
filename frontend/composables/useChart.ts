import { onMounted, onUnmounted, shallowRef, type Ref } from 'vue'
import * as echarts from 'echarts'

export function useChart(el: Ref<HTMLElement | null>) {
  const instance = shallowRef<echarts.ECharts | null>(null)
  let observer: ResizeObserver | null = null

  function setOption(option: echarts.EChartsOption, merge = true) {
    if (!el.value) return
    if (!instance.value) {
      instance.value = echarts.init(el.value, null, { renderer: 'canvas' })
    }
    instance.value.setOption(option, { notMerge: !merge })
  }

  onMounted(() => {
    if (el.value) {
      observer = new ResizeObserver(() => instance.value?.resize())
      observer.observe(el.value)
    }
  })

  onUnmounted(() => {
    observer?.disconnect()
    instance.value?.dispose()
    instance.value = null
  })

  return { instance, setOption }
}
