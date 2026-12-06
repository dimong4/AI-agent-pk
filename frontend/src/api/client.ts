import type { BuildRequest, BuildResponse, DemoScenario, Part } from './types'

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message)
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = typeof body?.detail === 'string' ? body.detail : response.statusText
    throw new ApiError(detail || 'Ошибка сервера', response.status)
  }
  return response.json() as Promise<T>
}

export const api = {
  listParts: () => request<Part[]>('/parts'),
  createBuild: (payload: BuildRequest) =>
    request<BuildResponse>('/builds', { method: 'POST', body: JSON.stringify(payload) }),
  demo: (scenario: DemoScenario) => request<BuildResponse>(`/demo/${scenario}`),
}
