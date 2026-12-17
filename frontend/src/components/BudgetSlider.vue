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
      <span class="budget__value mono">{{ formatPrice(budget) }}</span>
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
    <div class="budget__scale mono">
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
  gap: 12px;
  margin-bottom: 10px;
}

.budget__label {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--color-text-muted);
}

.budget__value {
  font-size: clamp(1.2rem, 1rem + 0.8vw, 1.5rem);
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: var(--color-accent-muted);
}

.budget__range {
  width: 100%;
  height: 28px;
  margin: 0;
  appearance: none;
  background: transparent;
  cursor: pointer;
}

.budget__range::-webkit-slider-runnable-track {
  height: 4px;
  border-radius: 2px;
  background: linear-gradient(
    to right,
    var(--color-accent) var(--fill),
    var(--color-border-strong) var(--fill)
  );
}

.budget__range::-webkit-slider-thumb {
  appearance: none;
  width: 16px;
  height: 20px;
  margin-top: -8px;
  border: 1px solid var(--color-accent);
  border-radius: var(--radius-sm);
  background: var(--color-text);
}

.budget__range::-moz-range-track {
  height: 4px;
  border-radius: 2px;
  background: linear-gradient(
    to right,
    var(--color-accent) var(--fill),
    var(--color-border-strong) var(--fill)
  );
}

.budget__range::-moz-range-thumb {
  width: 16px;
  height: 20px;
  border: 1px solid var(--color-accent);
  border-radius: var(--radius-sm);
  background: var(--color-text);
}

.budget__scale {
  display: flex;
  justify-content: space-between;
  margin-top: 4px;
  font-size: 0.78rem;
  color: var(--color-text-muted);
}
</style>
