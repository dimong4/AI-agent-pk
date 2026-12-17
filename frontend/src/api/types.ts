// Зеркало backend/app/schemas.py и моделей чата/памяти — меняем синхронно.

export type Currency = 'RUB' | 'USD'

export type PartCategory = 'cpu' | 'motherboard' | 'gpu' | 'ram' | 'psu' | 'case' | 'storage'

export interface Part {
  id: string
  category: PartCategory
  name: string
  price: number
  socket: string | null
  spec_url: string | null
  price_source?: string | null
}

export interface BuildRequest {
  budget: number
  currency: Currency
  owned_part_ids: string[]
  comment?: string
  full_build?: boolean
}

export type CheckStatus = 'ok' | 'warning' | 'error'

export interface CompatibilityIssue {
  status: CheckStatus
  message: string
  part_ids: string[]
  source_url: string | null
}

export interface CompatibilityReport {
  is_compatible: boolean
  issues: CompatibilityIssue[]
}

export interface BuildOption {
  title: string
  parts: Part[]
  purchase_price: number
  report: CompatibilityReport
}

export interface BuildResponse {
  owned_parts: Part[]
  options: BuildOption[]
  message?: string | null
}

export type DemoScenario = 'compatible' | 'socket_conflict'

export interface RagSource {
  doc_id: string
  doc_title: string
  page: number
  section: string
  url: string
  snippet: string
  score: number
}

export type ActionStatus = 'pending' | 'approved' | 'rejected'

export interface PendingAction {
  id: string
  action_type: string
  summary: string
  payload: Record<string, unknown>
  status: ActionStatus
  created_at: string
  resolved_at: string | null
}

export interface RunEvent {
  kind: string
  name: string
  duration_ms: number
  tokens: number
  status: string
  detail: string
}

export interface RunMetrics {
  steps_used: number
  max_steps: number
  total_tokens: intOrNumber
  max_tokens: number
  duration_ms: number
  estimated_cost_rub: number
  events: RunEvent[]
}

type intOrNumber = number

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  created_at: string
  sources: RagSource[]
  builds: BuildOption[]
  pending_actions: PendingAction[]
  exchange_files: string[]
  metrics: RunMetrics | null
  blocked: boolean
}

export interface ChatThread {
  id: string
  title: string
  created_at: string
  messages: ChatMessage[]
}

export interface ChatTurnResponse {
  thread: ChatThread
  reply: ChatMessage
}

export interface MemoryItem {
  id: string
  key: string
  label: string
  value: string
  updated_at: string
}
