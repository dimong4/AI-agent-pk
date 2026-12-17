import { ref } from 'vue'

import { ApiError, api } from '@/api/client'
import type { BuildRequest, BuildResponse, DemoScenario } from '@/api/types'

export function useBuild() {
  const result = ref<BuildResponse | null>(null)
  const isLoading = ref(false)
  const error = ref<string | null>(null)
  const errorStatus = ref<number | null>(null)

  async function run(load: () => Promise<BuildResponse>) {
    isLoading.value = true
    error.value = null
    errorStatus.value = null
    try {
      result.value = await load()
    } catch (err) {
      result.value = null
      errorStatus.value = err instanceof ApiError ? err.status : null
      error.value = err instanceof Error ? err.message : 'Неизвестная ошибка'
    } finally {
      isLoading.value = false
    }
  }

  return {
    result,
    isLoading,
    error,
    errorStatus,
    build: (payload: BuildRequest) => run(() => api.createBuild(payload)),
    runDemo: (scenario: DemoScenario) => run(() => api.demo(scenario)),
  }
}
