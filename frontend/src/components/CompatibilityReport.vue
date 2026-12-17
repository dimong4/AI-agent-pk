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
        <span class="report__icon mono" aria-hidden="true">{{ STATUS_ICONS[issue.status] }}</span>
        <span class="report__text">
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
.report {
  min-width: 0;
}

.report__verdict {
  display: inline-block;
  margin: 0 0 10px;
  padding: 4px 10px;
  border: 1px solid currentcolor;
  border-radius: var(--radius-sm);
  font-weight: 700;
  font-size: 0.82rem;
}

.report__verdict.is-ok {
  background: rgb(52 211 153 / 10%);
  color: var(--color-ok);
}

.report__verdict.is-error {
  background: rgb(248 113 113 / 10%);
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
  align-items: flex-start;
  gap: 10px;
  min-width: 0;
  font-size: 0.88rem;
  line-height: 1.45;
}

.report__text {
  min-width: 0;
  overflow-wrap: break-word;
}

.report__icon {
  flex-shrink: 0;
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  margin-top: 1px;
  border-radius: var(--radius-sm);
  font-size: 0.72rem;
  font-weight: 700;
}

.is-ok .report__icon {
  background: rgb(52 211 153 / 18%);
  color: var(--color-ok);
  border: 1px solid rgb(52 211 153 / 45%);
}

.is-warning .report__icon {
  background: rgb(245 158 11 / 18%);
  color: var(--color-warning);
  border: 1px solid rgb(245 158 11 / 45%);
}

.is-error .report__icon {
  background: rgb(248 113 113 / 18%);
  color: var(--color-error);
  border: 1px solid rgb(248 113 113 / 45%);
}
</style>
