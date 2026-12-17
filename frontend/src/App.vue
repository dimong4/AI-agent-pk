<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'

import { ApiError, api, getApiPassword, setApiPassword } from '@/api/client'
import type { Part } from '@/api/types'
import BudgetSlider from '@/components/BudgetSlider.vue'
import BuildResult from '@/components/BuildResult.vue'
import ChatWorkspace from '@/components/ChatWorkspace.vue'
import OwnedPartsList from '@/components/OwnedPartsList.vue'
import { useBuild } from '@/composables/useBuild'

const activeTab = ref<'chat' | 'quick'>('chat')
const budget = ref(120_000)
const fullBuild = ref(true)
const ownedPartIds = ref<string[]>([])
const catalog = ref<Part[]>([])
const catalogError = ref<string | null>(null)
const apiPassword = ref(getApiPassword())
const needsAuth = ref(false)
const authorized = ref(false)
const chatRef = ref<InstanceType<typeof ChatWorkspace> | null>(null)

const { result, isLoading, error, errorStatus, build, runDemo } = useBuild()

async function loadCatalog() {
  catalogError.value = null
  try {
    catalog.value = await api.listParts()
    needsAuth.value = false
    authorized.value = true
    await chatRef.value?.loadInitial()
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      needsAuth.value = true
      authorized.value = false
      catalogError.value = 'Введите пароль API, чтобы загрузить каталог и чат.'
    } else {
      catalogError.value =
        err instanceof Error ? err.message : 'Не удалось загрузить каталог — бэкенд запущен?'
    }
  }
}

onMounted(loadCatalog)

watch(errorStatus, (status) => {
  if (status === 401) {
    needsAuth.value = true
    authorized.value = false
  }
})

async function authorize() {
  setApiPassword(apiPassword.value.trim())
  await loadCatalog()
}

function submit() {
  build({
    budget: budget.value,
    currency: 'RUB',
    owned_part_ids: ownedPartIds.value,
    full_build: fullBuild.value,
  })
}
</script>

<template>
  <div class="page">
    <header class="page__header">
      <h1 class="page__title">Соберём <span class="accent">ПК</span> без конфликтов</h1>
      <p class="page__subtitle">
        Мультиагентный подбор, MCP-каталог и расчёт бюджета, RAG-спецификации и память.
      </p>
      <div class="tabs">
        <button
          type="button"
          class="tab-btn"
          :class="{ 'tab-btn--active': activeTab === 'chat' }"
          @click="activeTab = 'chat'"
        >
          Чат с агентами
        </button>
        <button
          type="button"
          class="tab-btn"
          :class="{ 'tab-btn--active': activeTab === 'quick' }"
          @click="activeTab = 'quick'"
        >
          Быстрый подбор
        </button>
      </div>
    </header>

    <div v-if="needsAuth" class="card auth-card">
      <label for="api-password" class="auth__label">Пароль API</label>
      <div class="auth__row">
        <input
          id="api-password"
          v-model="apiPassword"
          class="auth__input"
          type="password"
          placeholder="Введите пароль из backend/.env"
          autocomplete="current-password"
          @keydown.enter.prevent="authorize"
        />
        <button type="button" class="auth__btn" @click="authorize">Войти</button>
      </div>
      <p v-if="catalogError" class="error">{{ catalogError }}</p>
    </div>

    <ChatWorkspace
      v-show="activeTab === 'chat' && !needsAuth"
      ref="chatRef"
      :authorized="authorized"
      @auth-required="needsAuth = true"
    />

    <main v-show="activeTab === 'quick' && !needsAuth" class="layout">
      <form class="card card--form" @submit.prevent="submit">
        <BudgetSlider v-model="budget" />
        <label class="full-toggle">
          <input v-model="fullBuild" type="checkbox" />
          <span>Полная сборка (CPU, плата, RAM, GPU, БП, корпус, SSD)</span>
        </label>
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
  max-width: 1260px;
  margin: 0 auto;
  padding: 36px 24px;
}

.page__header {
  margin-bottom: 28px;
  text-align: center;
}

.page__title {
  margin: 0 0 10px;
  font-size: clamp(2rem, 4vw, 2.8rem);
  font-weight: 800;
  letter-spacing: -0.02em;
}

.accent {
  color: var(--color-accent-light);
}

.page__subtitle {
  margin: 0 0 18px;
  color: var(--color-text-muted);
  font-size: 1.05rem;
}

.tabs {
  display: inline-flex;
  gap: 8px;
  padding: 6px;
  border-radius: var(--radius-pill);
  background: var(--color-surface);
}

.tab-btn {
  padding: 10px 20px;
  border: 0;
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--color-text-muted);
  font-weight: 700;
  cursor: pointer;
}

.tab-btn--active {
  background: var(--color-accent);
  color: #11181a;
}

.auth-card {
  max-width: 480px;
  margin: 0 auto 24px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.layout {
  display: grid;
  grid-template-columns: 420px 1fr;
  gap: 28px;
  align-items: start;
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
  gap: 26px;
}

.full-toggle {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface-raised);
  font-size: 0.9rem;
  cursor: pointer;
}

.full-toggle input {
  width: 18px;
  height: 18px;
  accent-color: var(--color-accent);
}

.auth__label {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--color-text-muted);
}

.auth__row {
  display: flex;
  gap: 10px;
}

.auth__input {
  flex: 1;
  min-width: 0;
  padding: 10px 14px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface-raised);
  color: var(--color-text);
}

.auth__btn {
  padding: 10px 18px;
  border: 0;
  border-radius: var(--radius-md);
  background: var(--color-accent);
  color: #11181a;
  font-weight: 700;
  cursor: pointer;
}

.primary {
  padding: 16px 24px;
  border: 0;
  border-radius: var(--radius-pill);
  background: var(--color-accent);
  color: #11181a;
  font-weight: 700;
  font-size: 1.05rem;
  cursor: pointer;
  transition: transform 0.15s ease, background 0.15s ease;
}

.primary:hover:not(:disabled) {
  background: var(--color-accent-light);
  transform: translateY(-1px);
}

.primary:disabled {
  opacity: 0.6;
  cursor: wait;
}

.demo {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding-top: 18px;
  border-top: 1px solid var(--color-border);
}

.demo__label {
  width: 100%;
  font-size: 0.85rem;
  color: var(--color-text-muted);
}

.ghost {
  padding: 8px 14px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--color-text-muted);
  font-size: 0.85rem;
  cursor: pointer;
}

.ghost:hover {
  border-color: var(--color-accent);
  color: var(--color-text);
}

.placeholder {
  margin: 0;
  color: var(--color-text-muted);
  line-height: 1.6;
}

.error {
  margin: 0;
  color: var(--color-error);
}

@media (max-width: 900px) {
  .layout {
    grid-template-columns: 1fr;
  }
}
</style>
