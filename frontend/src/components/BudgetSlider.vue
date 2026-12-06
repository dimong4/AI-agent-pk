<script setup lang="ts">
import { formatPrice } from '@/format'

const budget = defineModel<number>({ required: true })

const MIN = 30_000
const MAX = 500_000
const STEP = 5_000
</script>

<template>
  <section class="budget">
    <div class="budget__header">
      <label for="budget-range" class="budget__label">Бюджет</label>
      <span class="budget__value">{{ formatPrice(budget) }}</span>
    </div>
    <input
      id="budget-range"
      v-model.number="budget"
      class="budget__range"
      type="range"
      :min="MIN"
      :max="MAX"
      :step="STEP"
      :style="{ '--fill': `${((budget - MIN) / (MAX - MIN)) * 100}%` }"
    />
    <div class="budget__scale">
      <span>{{ formatPrice(MIN) }}</span>
      <span>{{ formatPrice(MAX) }}</span>
    </div>
  </section>
</template>

<style scoped>
.budget__header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 14px;
}

.budget__label {
  color: var(--color-text-muted);
}

.budget__value {
  font-size: 1.6rem;
  font-weight: 800;
  color: var(--color-accent-light);
}

.budget__range {
  width: 100%;
  height: 8px;
  appearance: none;
  border-radius: var(--radius-pill);
  background: linear-gradient(
    to right,
    var(--color-accent) var(--fill),
    var(--color-surface-raised) var(--fill)
  );
  cursor: pointer;
}

.budget__range::-webkit-slider-thumb {
  appearance: none;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--color-text);
  box-shadow: 0 0 0 4px var(--color-accent);
}

.budget__range::-moz-range-thumb {
  width: 22px;
  height: 22px;
  border: none;
  border-radius: 50%;
  background: var(--color-text);
  box-shadow: 0 0 0 4px var(--color-accent);
}

.budget__scale {
  display: flex;
  justify-content: space-between;
  margin-top: 8px;
  font-size: 0.8rem;
  color: var(--color-text-muted);
}
</style>
