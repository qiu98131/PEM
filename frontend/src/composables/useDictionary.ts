import { ref, onMounted } from 'vue'
import api from '@/api'

export interface DictOption {
  label: string
  value: string
  css_tag?: string
  is_default?: boolean
  sort_order?: number
  notes?: string
}

/**
 * 通用数据字典 Composable
 * @param typeCode 字典类型唯一编码，如 'plm_material_type', 'sys_unit'
 * @param autoLoad 是否在组件挂载时自动拉取
 */
export function useDictionary(typeCode: string, autoLoad = true) {
  const options = ref<DictOption[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  const loadDict = async () => {
    loading.value = true
    error.value = null
    try {
      const res = await api.get(`/dictionaries/options/${typeCode}`)
      options.value = res || []
    } catch (e: any) {
      error.value = e.message || '加载字典失败'
      console.error(`[useDictionary] 获取字典 [${typeCode}] 异常:`, e)
    } finally {
      loading.value = false
    }
  }

  const getLabel = (val: string | number) => {
    const target = options.value.find((opt) => opt.value === String(val))
    return target ? target.label : val
  }

  const getTagType = (val: string | number) => {
    const target = options.value.find((opt) => opt.value === String(val))
    return target && target.css_tag ? target.css_tag : 'info'
  }

  if (autoLoad) {
    onMounted(() => {
      loadDict()
    })
  }

  return {
    options,
    loading,
    error,
    loadDict,
    getLabel,
    getTagType
  }
}
