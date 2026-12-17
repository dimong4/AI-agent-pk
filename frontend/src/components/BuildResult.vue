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
        <span class="option__price">{{ formatPrice(option.purchase_price) }}</span>
      </header>

      <table class="parts">
        <tbody>
          <tr v-for="part in option.parts" :key="part.id">
            <td class="parts__category">{{ CATEGORY_LABELS[part.category] }}</td>
            <td>
              <a v-if="part.spec_url" :href="part.spec_url" target="_blank" rel="noopener">
                {{ part.name }}
              </a>
              <template v-else>{{ part.name }}</template>
              <span v-if="part.socket" class="parts__socket">{{ part.socket }}</span>
            </td>
            <td class="parts__price">
              <span v-if="isOwned(part.id)" class="parts__owned">есть</span>
              <template v-else>{{ formatPrice(part.price) }}</template>
            </td>
          </tr>
        </tbody>
      </table>

      <CompatibilityReport :report="option.report" />
    </article>
  </div>
</template>

<style scoped>
.result {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.empty {
  margin: 0;
  padding: 24px;
  border: 1px solid rgb(245 196 81 / 35%);
  border-radius: var(--radius-lg);
  background: rgb(245 196 81 / 10%);
  color: var(--color-text);
  line-height: 1.5;
}

.option {
  padding: 24px;
  border-radius: var(--radius-lg);
  background: var(--color-surface-raised);
}

.option__header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 16px;
}

.option__title {
  margin: 0;
  font-size: 1.2rem;
}

.option__price {
  font-size: 1.3rem;
  font-weight: 800;
  color: var(--color-accent-light);
}

.parts {
  width: 100%;
  margin-bottom: 18px;
  border-collapse: collapse;
  font-size: 0.95rem;
}

.parts td {
  padding: 10px 0;
  border-bottom: 1px solid var(--color-border);
}

.parts__category {
  width: 34%;
  color: var(--color-text-muted);
}

.parts__socket {
  margin-left: 8px;
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  background: var(--color-surface);
  font-size: 0.75rem;
  color: var(--color-text-muted);
}

.parts__price {
  text-align: right;
  white-space: nowrap;
}

.parts__owned {
  color: var(--color-text-muted);
}
</style>
