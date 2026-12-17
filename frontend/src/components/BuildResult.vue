<script setup lang="ts">
import type { BuildResponse } from '@/api/types'
import { CATEGORY_LABELS, formatPrice } from '@/format'

import CompatibilityReport from './CompatibilityReport.vue'

const props = defineProps<{ result: BuildResponse }>()

const isOwned = (id: string) => props.result.owned_parts.some((part) => part.id === id)
</script>

<template>
  <div class="result">
    <p v-if="!result.options.length" class="empty">
      {{ result.message || 'Подходящих вариантов сборки не найдено.' }}
    </p>

    <article v-for="option in result.options" :key="option.title" class="option">
      <header class="option__header">
        <h3 class="option__title">{{ option.title }}</h3>
        <span class="option__price mono">{{ formatPrice(option.purchase_price) }}</span>
      </header>

      <div class="table-wrap" tabindex="0" role="region" :aria-label="option.title">
        <table class="parts">
          <thead>
            <tr>
              <th scope="col">Категория</th>
              <th scope="col">Модель</th>
              <th scope="col" class="parts__price-col">Цена</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="part in option.parts" :key="part.id">
              <th scope="row" class="parts__category">{{ CATEGORY_LABELS[part.category] }}</th>
              <td class="parts__model" data-label="Модель">
                <a v-if="part.spec_url" :href="part.spec_url" target="_blank" rel="noopener">
                  {{ part.name }}
                </a>
                <template v-else>{{ part.name }}</template>
                <span v-if="part.socket" class="parts__socket mono">{{ part.socket }}</span>
                <span v-if="part.price_source && !isOwned(part.id)" class="parts__source">
                  {{ part.price_source }}
                </span>
              </td>
              <td class="parts__price mono" data-label="Цена">
                <span v-if="isOwned(part.id)" class="parts__owned">есть</span>
                <template v-else>{{ formatPrice(part.price) }}</template>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <CompatibilityReport :report="option.report" />
    </article>
  </div>
</template>

<style scoped>
.result {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
}

.empty {
  margin: 0;
  padding: 16px;
  border: 1px solid rgb(245 158 11 / 45%);
  border-radius: var(--radius-md);
  background: rgb(245 158 11 / 8%);
  color: var(--color-text);
  line-height: 1.5;
}

.option {
  min-width: 0;
  padding: 18px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface-raised);
}

.option__header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}

.option__title {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
}

.option__price {
  font-size: 1.15rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: var(--color-accent-muted);
}

.table-wrap {
  container-type: inline-size;
  max-inline-size: 100%;
  overflow-x: auto;
  margin-bottom: 14px;
}

.parts {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
}

.parts thead th {
  padding: 6px 0 8px;
  border-bottom: 1px solid var(--color-border-strong);
  text-align: left;
  font-size: 0.76rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--color-text-muted);
}

.parts th.parts__price-col {
  text-align: right;
}

.parts tbody th,
.parts tbody td {
  padding: 9px 8px 9px 0;
  border-bottom: 1px solid var(--color-border);
  vertical-align: top;
}

.parts__category {
  width: 165px;
  text-align: left;
  font-weight: 500;
  color: var(--color-text-muted);
}

.parts__model {
  min-width: 0;
  overflow-wrap: break-word;
}

.parts__socket {
  display: inline-block;
  margin-left: 6px;
  padding: 1px 6px;
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  background: var(--color-bg);
  font-size: 0.74rem;
  color: var(--color-text-muted);
}

.parts__source {
  display: block;
  margin-top: 2px;
  font-size: 0.76rem;
  color: var(--color-text-muted);
}

.parts__price {
  padding-right: 0;
  text-align: right;
  white-space: nowrap;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.parts__owned {
  padding: 2px 8px;
  border: 1px solid rgb(52 211 153 / 40%);
  border-radius: var(--radius-sm);
  background: rgb(52 211 153 / 10%);
  color: var(--color-ok);
  font-size: 0.76rem;
}

@container (width < 480px) {
  .parts,
  .parts tbody,
  .parts tr,
  .parts th,
  .parts td {
    display: block;
    width: 100%;
  }

  .parts thead {
    display: none;
  }

  .parts tbody tr {
    padding: 8px 0;
    border-bottom: 1px solid var(--color-border);
  }

  .parts tbody th,
  .parts tbody td {
    padding: 2px 0;
    border-bottom: 0;
  }

  .parts__category {
    font-size: 0.76rem;
  }

  .parts__price {
    text-align: left;
    margin-top: 4px;
  }
}

@media (max-width: 639px) {
  .option {
    padding: 1rem;
  }
}
</style>
