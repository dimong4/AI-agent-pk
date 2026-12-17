// Зеркало backend/app/schemas.py — меняем синхронно.

export type Currency = 'RUB' | 'USD'

export type PartCategory = 'cpu' | 'motherboard' | 'gpu' | 'ram' | 'psu' | 'case' | 'storage'

export interface Part {
  id: string
  category: PartCategory
  name: string
  price: number
  socket: string | null
  spec_url: string | null
}

export interface BuildRequest {
  budget: number
  currency: Currency
  owned_part_ids: string[]
  comment?: string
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
