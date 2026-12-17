import type {
  BuildRequest,
  BuildResponse,
  ChatThread,
  ChatTurnResponse,
  DemoScenario,
  MemoryItem,
  Part,
  PendingAction,
} from './types'

const PASSWORD_STORAGE_KEY = 'pc_builder_api_password'

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message)
  }
}

export function getApiPassword(): string {
  try {
    return sessionStorage.getItem(PASSWORD_STORAGE_KEY) ?? ''
  } catch {
    return ''
  }
}

export function setApiPassword(password: string): void {
  try {
    if (password) {
      sessionStorage.setItem(PASSWORD_STORAGE_KEY, password)
    } else {
      sessionStorage.removeItem(PASSWORD_STORAGE_KEY)
    }
  } catch {
    // Игнорируем ограничения storage в изолированных окружениях
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const password = getApiPassword()
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (password) {
    headers.Authorization = `Bearer ${password}`
  }
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: { ...headers, ...(init?.headers as Record<string, string> | undefined) },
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

  listChats: () => request<ChatThread[]>('/chats'),
  createChat: (title = 'Новый подбор ПК') =>
    request<ChatThread>('/chats', { method: 'POST', body: JSON.stringify({ title }) }),
  getChat: (chatId: string) => request<ChatThread>(`/chats/${chatId}`),
  sendMessage: (chatId: string, content: string) =>
    request<ChatTurnResponse>(`/chats/${chatId}/messages`, {
      method: 'POST',
      body: JSON.stringify({ content }),
    }),

  listMemory: () => request<MemoryItem[]>('/memory'),
  upsertMemory: (id: string, payload: { key: string; label: string; value: string }) =>
    request<MemoryItem>(`/memory/${encodeURIComponent(id)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  deleteMemory: (id: string) =>
    request<{ deleted: boolean }>(`/memory/${encodeURIComponent(id)}`, { method: 'DELETE' }),

  confirmAction: (actionId: string) =>
    request<PendingAction>(`/actions/${encodeURIComponent(actionId)}/confirm`, { method: 'POST' }),
  rejectAction: (actionId: string) =>
    request<PendingAction>(`/actions/${encodeURIComponent(actionId)}/reject`, { method: 'POST' }),

  readExchange: (filename: string) =>
    request<{ filename: string; content: string }>(`/exchange/${encodeURIComponent(filename)}`),
}
