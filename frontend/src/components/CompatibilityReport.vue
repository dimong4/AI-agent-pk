<script setup lang="ts">
import type { CheckStatus, CompatibilityReport } from '@/api/types'

defineProps<{ report: CompatibilityReport }>()

const STATUS_ICONS: Record<CheckStatus, string> = { ok: '✓', warning: '!', error: '✕' }
</script>

<template>
  <div class="report">
    <p class="report__verdict" :class="report.is_compatible ? 'is-ok' : 'is-error'">
      {{ report.is_compatible ? 'Совместимо' : 'Есть несовместимость' }}
    </p>
    <ul v-if="report.issues.length" class="report__issues">
      <li
        v-for="(issue, index) in report.issues"
        :key="index"
        class="report__issue"
        :class="`is-${issue.status}`"
      >
        <span class="report__icon">{{ STATUS_ICONS[issue.status] }}</span>
        <span>
          {{ issue.message }}
          <a v-if="issue.source_url" :href="issue.source_url" target="_blank" rel="noopener">
            спецификация
          </a>
        </span>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.report__verdict {
  display: inline-block;
  margin: 0 0 12px;
  padding: 6px 14px;
  border-radius: var(--radius-pill);
  font-weight: 600;
  font-size: 0.9rem;
}

.report__verdict.is-ok {
  background: rgb(61 220 151 / 15%);
  color: var(--color-ok);
}

.report__verdict.is-error {
  background: rgb(255 107 107 / 15%);
  color: var(--color-error);
}

.report__issues {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.report__issue {
  display: flex;
  gap: 10px;
  font-size: 0.9rem;
  line-height: 1.4;
}

.report__icon {
  flex-shrink: 0;
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  font-size: 0.75rem;
  font-weight: 800;
}

.is-ok .report__icon {
  background: var(--color-ok);
  color: var(--color-bg);
}

.is-warning .report__icon {
  background: var(--color-warning);
  color: var(--color-bg);
}

.is-error .report__icon {
  background: var(--color-error);
  color: var(--color-bg);
}
</style>
