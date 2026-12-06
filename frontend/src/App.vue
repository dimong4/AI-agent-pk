<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { api } from '@/api/client'
import type { Part } from '@/api/types'
import BudgetSlider from '@/components/BudgetSlider.vue'
import BuildResult from '@/components/BuildResult.vue'
import OwnedPartsList from '@/components/OwnedPartsList.vue'
import { useBuild } from '@/composables/useBuild'

const budget = ref(120_000)
const ownedPartIds = ref<string[]>([])
const catalog = ref<Part[]>([])
const catalogError = ref<string | null>(null)

const { result, isLoading, error, build, runDemo } = useBuild()

onMounted(async () => {
  try {
    catalog.value = await api.listParts()
  } catch {
    catalogError.value = 'Не удалось загрузить каталог — бэкенд запущен?'
  }
})

function submit() {
  build({ budget: budget.value, currency: 'RUB', owned_part_ids: ownedPartIds.value })
}
</script>

<template>
  <div class="page">
    <header class="page__header">
      <h1 class="page__title">Соберём <span class="accent">ПК</span> без конфликтов</h1>
      <p class="page__subtitle">Укажите бюджет и что уже куплено — агенты подберут остальное.</p>
    </header>

    <main class="layout">
      <form class="card card--form" @submit.prevent="submit">
        <BudgetSlider v-model="budget" />
        <OwnedPartsList v-model="ownedPartIds" :catalog="catalog" />
        <p v-if="catalogError" class="error">{{ catalogError }}</p>

        <button class="primary" type="submit" :disabled="isLoading">
          {{ isLoading ? 'Подбираем…' : 'Подобрать сборку' }}
        </button>

        <div class="demo">
          <span class="demo__label">Тестовые ответы</span>
          <button type="button" class="ghost" @click="runDemo('compatible')">
            Совместимая пара
          </button>
          <button type="button" class="ghost" @click="runDemo('socket_conflict')">
            Конфликт сокетов
          </button>
        </div>
      </form>

      <section class="card card--result" aria-live="polite">
        <p v-if="isLoading" class="placeholder">Агенты думают…</p>
        <p v-else-if="error" class="error">{{ error }}</p>
        <BuildResult v-else-if="result" :result="result" />
        <p v-else class="placeholder">Здесь появятся варианты сборки и отчёт о совместимости.</p>
      </section>
    </main>
  </div>
</template>

<style scoped>
.page {
  max-width: 1200px;
  margin: 0 auto;
  padding: 48px 24px;
}

.page__header {
  margin-bottom: 36px;
  text-align: center;
}

.page__title {
  margin: 0 0 12px;
  font-size: clamp(2rem, 5vw, 3.2rem);
  font-weight: 800;
  line-height: 1.1;
}

.accent {
  color: var(--color-accent-light);
}

.page__subtitle {
  margin: 0;
  color: var(--color-text-muted);
}

.layout {
  display: grid;
  grid-template-columns: minmax(320px, 420px) 1fr;
  gap: 24px;
  align-items: start;
}

@media (width < 860px) {
  .layout {
    grid-template-columns: 1fr;
  }
}

.card {
  padding: 32px;
  border-radius: var(--radius-lg);
  background: var(--color-surface);
  box-shadow: var(--shadow);
}

.card--form {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.card--result {
  min-height: 320px;
}

.primary {
  padding: 18px;
  border: none;
  border-radius: var(--radius-pill);
  background: linear-gradient(135deg, var(--color-accent), #18a7b5);
  color: var(--color-text);
  font-size: 1.1rem;
  font-weight: 800;
  cursor: pointer;
  transition:
    transform 0.15s ease,
    opacity 0.15s ease;
}

.primary:hover:not(:disabled) {
  transform: translateY(-2px);
}

.primary:disabled {
  opacity: 0.6;
  cursor: progress;
}

.demo {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.demo__label {
  width: 100%;
  font-size: 0.8rem;
  color: var(--color-text-muted);
}

.ghost {
  padding: 8px 16px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--color-text-muted);
  cursor: pointer;
}

.ghost:hover {
  border-color: var(--color-accent);
  color: var(--color-accent-light);
}

.placeholder {
  margin: 0;
  padding: 120px 0;
  text-align: center;
  color: var(--color-text-muted);
}

.error {
  margin: 0;
  color: var(--color-error);
}
</style>
