<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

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
const headerRef = ref<HTMLElement | null>(null)

const { result, isLoading, error, errorStatus, build, runDemo } = useBuild()

let headerObserver: ResizeObserver | null = null

function updateHeaderHeight() {
  if (!headerRef.value) return
  const h = Math.ceil(headerRef.value.getBoundingClientRect().height)
  document.documentElement.style.setProperty('--header-height', `${h}px`)
}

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
      catalogError.value = 'Требуется пароль API для доступа к каталогу и чату.'
    } else {
      catalogError.value =
        err instanceof Error ? err.message : 'Не удалось загрузить каталог. Проверьте бэкенд.'
    }
  }
}

onMounted(() => {
  loadCatalog()
  updateHeaderHeight()
  if (headerRef.value && typeof ResizeObserver !== 'undefined') {
    headerObserver = new ResizeObserver(updateHeaderHeight)
    headerObserver.observe(headerRef.value)
  }
})

onBeforeUnmount(() => {
  headerObserver?.disconnect()
})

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
  <div class="app-shell">
    <header ref="headerRef" class="app-header">
      <div class="app-header__inner">
        <div class="brand">
          <h1 class="brand__title">Конфигуратор ПК</h1>
          <p class="brand__sub">Каталог из 50 комплектующих, проверка совместимости и бюджет</p>
        </div>

        <nav class="primary-nav" aria-label="Режимы работы">
          <button
            type="button"
            class="nav-tab"
            :class="{ 'nav-tab--active': activeTab === 'chat' }"
            :aria-current="activeTab === 'chat' ? 'page' : undefined"
            @click="activeTab = 'chat'"
          >
            Чат с агентами
          </button>
          <button
            type="button"
            class="nav-tab"
            :class="{ 'nav-tab--active': activeTab === 'quick' }"
            :aria-current="activeTab === 'quick' ? 'page' : undefined"
            @click="activeTab = 'quick'"
          >
            Быстрый подбор
          </button>
        </nav>
      </div>
    </header>

    <div class="page">
      <div v-if="needsAuth" class="card auth-card">
        <label for="api-password" class="auth__label">Пароль API</label>
        <div class="auth__row">
          <input
            id="api-password"
            v-model="apiPassword"
            class="auth__input"
            type="password"
            placeholder="Пароль из backend/.env"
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
            {{ isLoading ? 'Выполняется подбор…' : 'Подобрать сборку' }}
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
          <p v-if="isLoading" class="placeholder">Выполняется подбор…</p>
          <p v-else-if="error" class="error">{{ error }}</p>
          <BuildResult v-else-if="result" :result="result" />
          <p v-else class="placeholder">Укажите бюджет и нажмите «Подобрать сборку».</p>
        </section>
      </main>
    </div>
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100dvh;
}

.app-header {
  position: sticky;
  top: 0;
  z-index: 10;
  border-bottom: 1px solid var(--color-border);
  background: var(--color-surface);
}

.app-header__inner {
  max-width: 1280px;
  margin: 0 auto;
  padding: 12px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.brand {
  min-width: 0;
}

.brand__title {
  margin: 0;
  font-size: clamp(1.15rem, 1rem + 0.9vw, 1.55rem);
  font-weight: 800;
  letter-spacing: -0.015em;
}

.brand__sub {
  margin: 2px 0 0;
  color: var(--color-text-muted);
  font-size: 0.85rem;
}

.primary-nav {
  display: flex;
  flex-wrap: wrap;
  flex-shrink: 0;
  gap: 6px;
  padding: 4px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-bg);
}

.nav-tab {
  padding: 7px 14px;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-text-muted);
  font-size: 0.88rem;
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    color var(--transition-fast),
    border-color var(--transition-fast);
}

.nav-tab:hover {
  color: var(--color-text);
}

.nav-tab--active {
  border-color: var(--color-accent);
  background: var(--color-accent);
  color: var(--color-accent-ink);
}

.page {
  max-width: 1280px;
  margin: 0 auto;
  padding: 20px 24px 36px;
}

.auth-card {
  max-width: 460px;
  margin: 24px auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.layout {
  display: grid;
  grid-template-columns: 400px minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}

.card {
  min-width: 0;
  padding: 20px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
}

.card--form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.full-toggle {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: var(--target-size);
  padding: 8px 12px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface-raised);
  font-size: 0.88rem;
  cursor: pointer;
}

.full-toggle input {
  flex-shrink: 0;
  width: 18px;
  height: 18px;
  accent-color: var(--color-accent);
}

.auth__label {
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--color-text-muted);
}

.auth__row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.auth__input {
  flex: 1 1 180px;
  min-width: 0;
  padding: 8px 12px;
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  background: var(--color-bg);
  color: var(--color-text);
}

.auth__btn {
  padding: 8px 16px;
  border: 1px solid var(--color-accent);
  border-radius: var(--radius-sm);
  background: var(--color-accent);
  color: var(--color-accent-ink);
  font-weight: 700;
  cursor: pointer;
}

.primary {
  padding: 10px 18px;
  border: 1px solid var(--color-accent);
  border-radius: var(--radius-sm);
  background: var(--color-accent);
  color: var(--color-accent-ink);
  font-weight: 700;
  font-size: 0.96rem;
  cursor: pointer;
  transition: opacity var(--transition-fast);
}

.primary:hover:not(:disabled) {
  opacity: 0.92;
}

.primary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.demo {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding-top: 14px;
  border-top: 1px solid var(--color-border);
}

.demo__label {
  width: 100%;
  font-size: 0.82rem;
  color: var(--color-text-muted);
}

.ghost {
  padding: 7px 12px;
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-text-muted);
  font-size: 0.84rem;
  cursor: pointer;
  transition:
    border-color var(--transition-fast),
    color var(--transition-fast);
}

.ghost:hover {
  border-color: var(--color-accent);
  color: var(--color-text);
}

.placeholder {
  margin: 0;
  color: var(--color-text-muted);
  font-size: 0.94rem;
}

.error {
  margin: 0;
  color: var(--color-error);
}

@media (max-width: 959px) {
  .layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 639px) {
  .app-header__inner {
    padding: 10px 16px;
    flex-direction: column;
    align-items: stretch;
    gap: 10px;
  }

  .primary-nav {
    width: 100%;
    gap: 4px;
  }

  .nav-tab {
    flex: 1 1 auto;
    padding: 7px 10px;
    text-align: center;
    font-size: 0.82rem;
  }

  .page {
    padding: 14px 12px 28px;
  }

  .card {
    padding: 1rem;
  }
}

@media (max-width: 479px) {
  .primary,
  .auth__btn {
    width: 100%;
  }
}
</style>
