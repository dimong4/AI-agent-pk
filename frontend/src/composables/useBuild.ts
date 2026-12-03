import { ref } from 'vue'

import { api } from '@/api/client'
import type { BuildRequest, BuildResponse, DemoScenario } from '@/api/types'

export function useBuild() {
  const result = ref<BuildResponse | null>(null)
  const isLoading = ref(false)
  const error = ref<string | null>(null)

  async function run(load: () => Promise<BuildResponse>) {
    isLoading.value = true
    error.value = null
    try {
      result.value = await load()
    } catch (err) {
      result.value = null
      error.value = err instanceof Error ? err.message : 'Неизвестная ошибка'
    } finally {
      isLoading.value = false
    }
  }

  return {
    result,
    isLoading,
    error,
    build: (payload: BuildRequest) => run(() => api.createBuild(payload)),
    runDemo: (scenario: DemoScenario) => run(() => api.demo(scenario)),
  }
}
