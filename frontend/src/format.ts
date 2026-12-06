import type { Currency, PartCategory } from '@/api/types'

export function formatPrice(value: number, currency: Currency = 'RUB'): string {
  return new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency,
    maximumFractionDigits: 0,
  }).format(value)
}

export const CATEGORY_LABELS: Record<PartCategory, string> = {
  cpu: 'Процессор',
  motherboard: 'Материнская плата',
  gpu: 'Видеокарта',
  ram: 'Память',
  psu: 'Блок питания',
  case: 'Корпус',
  storage: 'Накопитель',
}
