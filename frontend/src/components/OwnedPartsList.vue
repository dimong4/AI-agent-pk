<script setup lang="ts">
import { computed, ref } from 'vue'

import type { Part } from '@/api/types'
import { CATEGORY_LABELS } from '@/format'

const props = defineProps<{ catalog: Part[] }>()
const ownedIds = defineModel<string[]>({ required: true })

const selectedId = ref('')

const ownedParts = computed(() => props.catalog.filter((part) => ownedIds.value.includes(part.id)))
const availableParts = computed(() =>
  props.catalog.filter((part) => !ownedIds.value.includes(part.id)),
)

function add() {
  if (!selectedId.value) return
  ownedIds.value = [...ownedIds.value, selectedId.value]
  selectedId.value = ''
}

function remove(id: string) {
  ownedIds.value = ownedIds.value.filter((ownedId) => ownedId !== id)
}
</script>

<template>
  <section class="owned">
    <h2 class="owned__title">Уже есть</h2>

    <div class="owned__picker">
      <select v-model="selectedId" class="owned__select" aria-label="Выберите деталь">
        <option value="" disabled>Выберите деталь…</option>
        <option v-for="part in availableParts" :key="part.id" :value="part.id">
          {{ CATEGORY_LABELS[part.category] }}: {{ part.name }}
        </option>
      </select>
      <button class="owned__add" type="button" :disabled="!selectedId" @click="add">
        Добавить
      </button>
    </div>

    <ul v-if="ownedParts.length" class="owned__list">
      <li v-for="part in ownedParts" :key="part.id" class="owned__chip">
        <span class="owned__category mono">{{ CATEGORY_LABELS[part.category] }}</span>
        <span class="owned__name">{{ part.name }}</span>
        <button
          class="owned__remove"
          type="button"
          :aria-label="`Убрать ${part.name}`"
          @click="remove(part.id)"
        >
          ×
        </button>
      </li>
    </ul>
    <p v-else class="owned__empty">Комплектующие не выбраны.</p>
  </section>
</template>

<style scoped>
.owned {
  min-width: 0;
}

.owned__title {
  margin: 0 0 10px;
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--color-text-muted);
}

.owned__picker {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.owned__select {
  flex: 1 1 200px;
  min-width: 0;
  padding: 8px 12px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface-raised);
  transition: border-color var(--transition-fast);
}

.owned__select:hover {
  border-color: var(--color-border-strong);
}

.owned__add {
  padding: 8px 16px;
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  background: var(--color-surface-raised);
  color: var(--color-accent-muted);
  font-weight: 600;
  cursor: pointer;
  transition:
    border-color var(--transition-fast),
    background-color var(--transition-fast);
}

.owned__add:hover:not(:disabled) {
  border-color: var(--color-accent);
}

.owned__add:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.owned__list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin: 12px 0 0;
  padding: 0;
  list-style: none;
}

.owned__chip {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  padding: 6px 8px 6px 12px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface-raised);
}

.owned__category {
  flex-shrink: 0;
  font-size: 0.74rem;
  color: var(--color-text-muted);
}

.owned__name {
  min-width: 0;
  overflow-wrap: break-word;
  font-size: 0.9rem;
}

.owned__remove {
  flex-shrink: 0;
  margin-left: auto;
  min-width: 36px;
  min-height: 36px;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-text-muted);
  font-size: 1.15rem;
  line-height: 1;
  cursor: pointer;
  transition: color var(--transition-fast);
}

.owned__remove:hover {
  color: var(--color-error);
}

.owned__empty {
  margin: 10px 0 0;
  color: var(--color-text-muted);
  font-size: 0.85rem;
}

@media (max-width: 479px) {
  .owned__add {
    width: 100%;
  }
}
</style>
