<script setup lang="ts">
import { PhDrop, PhGridFour, PhWaves } from "@phosphor-icons/vue";

withDefaults(defineProps<{ phaseKey: string | null | undefined; size?: number }>(), { size: 18 });
</script>

<template>
  <svg
    v-if="phaseKey === 'erythrocyte'"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    aria-hidden="true"
  >
    <g transform="rotate(-25 12 12)" fill="currentColor">
      <path
        fill-rule="evenodd"
        d="M1 12a11 8 0 1 0 22 0 11 8 0 1 0-22 0m5 0a6 3.5 0 1 1 12 0 6 3.5 0 1 1-12 0"
      />
      <ellipse cx="12" cy="12" rx="6" ry="3.5" opacity=".38" />
    </g>
  </svg>
  <svg
    v-else-if="phaseKey === 'hepatocyte' || phaseKey === 'cell'"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    aria-hidden="true"
    fill="currentColor"
  >
    <path
      d="M8 2.7Q10 1.5 13 3L20 7Q22 9 21 13L18 19Q16 22 12 21L5 19Q2 18 2 14L3 8Q4 5 8 2.7Z"
      fill-opacity=".26"
      stroke="currentColor"
      stroke-width="2"
    />
    <circle cx="11" cy="12" r="4" />
    <circle cx="16" cy="8" r="1.25" />
  </svg>
  <svg
    v-else-if="phaseKey === 'lipid'"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    aria-hidden="true"
    fill="currentColor"
  >
    <circle cx="9" cy="14" r="7" />
    <circle cx="17.5" cy="6" r="4" />
    <circle cx="19" cy="16" r="2" />
  </svg>
  <PhGridFour v-else-if="phaseKey === 'matrix'" :size="size" weight="duotone" />
  <PhWaves v-else-if="phaseKey === 'interstitial_fluid'" :size="size" weight="bold" />
  <PhDrop v-else :size="size" weight="fill" />
</template>
