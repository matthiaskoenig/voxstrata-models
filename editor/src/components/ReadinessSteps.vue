<script setup lang="ts">
import { PhCircle, PhCheckCircle, PhWarning, PhXCircle } from "@phosphor-icons/vue";
import type { Step } from "../model/readiness";

defineProps<{ steps: Step[] }>();
const icons = { waiting: PhCircle, ok: PhCheckCircle, warning: PhWarning, error: PhXCircle };
</script>

<template>
  <span class="steps" role="status">
    <span v-for="(step, index) in steps" :key="index" class="step" :class="step.status">
      <component :is="icons[step.status]" :size="13" weight="fill" aria-hidden="true" />
      {{ step.label }}
    </span>
  </span>
</template>

<style scoped>
.steps,
.step {
  display: inline-flex;
  align-items: center;
}
.steps {
  gap: 12px;
  flex-wrap: wrap;
  font-size: 11px;
}
.step {
  gap: 4px;
  white-space: nowrap;
}
.waiting {
  color: var(--muted);
}
.ok {
  color: var(--ok);
}
.warning {
  color: var(--warn);
}
.error {
  color: var(--error);
}
</style>
