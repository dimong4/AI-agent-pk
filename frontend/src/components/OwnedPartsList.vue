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
          {{ CATEGORY_LABELS[part.category] }} · {{ part.name }}
        </option>
      </select>
      <button class="owned__add" type="button" :disabled="!selectedId" @click="add">
        Добавить
      </button>
    </div>

    <TransitionGroup v-if="ownedParts.length" tag="ul" name="chip" class="owned__list">
      <li v-for="part in ownedParts" :key="part.id" class="owned__chip">
        <span class="owned__category">{{ CATEGORY_LABELS[part.category] }}</span>
        {{ part.name }}
        <button
          class="owned__remove"
          type="button"
          :aria-label="`Убрать ${part.name}`"
          @click="remove(part.id)"
        >
          ×
        </button>
      </li>
    </TransitionGroup>
    <p v-else class="owned__empty">Ничего нет — подберём всё с нуля.</p>
  </section>
</template>

<style scoped>
.owned__title {
  margin: 0 0 14px;
  font-size: 1rem;
  font-weight: 600;
  color: var(--color-text-muted);
}

.owned__picker {
  display: flex;
  gap: 10px;
}

.owned__select {
  flex: 1;
  min-width: 0;
  padding: 12px 16px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-pill);
  background: var(--color-surface-raised);
}

.owned__add {
  padding: 12px 20px;
  border: none;
  border-radius: var(--radius-pill);
  background: var(--color-surface-raised);
  color: var(--color-accent-light);
  font-weight: 600;
  cursor: pointer;
}

.owned__add:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.owned__list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 16px 0 0;
  padding: 0;
  list-style: none;
}

.owned__chip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 10px 10px 16px;
  border-radius: var(--radius-md);
  background: var(--color-surface-raised);
}

.owned__category {
  font-size: 0.75rem;
  color: var(--color-text-muted);
}

.owned__remove {
  margin-left: auto;
  width: 28px;
  height: 28px;
  border: none;
  border-radius: 50%;
  background: transparent;
  color: var(--color-text-muted);
  font-size: 1.2rem;
  cursor: pointer;
}

.owned__remove:hover {
  color: var(--color-error);
}

.owned__empty {
  margin: 16px 0 0;
  color: var(--color-text-muted);
  font-size: 0.9rem;
}

.chip-enter-active,
.chip-leave-active {
  transition: all 0.2s ease;
}

.chip-enter-from,
.chip-leave-to {
  opacity: 0;
  transform: translateX(-12px);
}
</style>
