<script setup lang="ts">
import { TREE_COLORS as colors } from "../model/ui";
import type { Organ } from "../api/types";
defineProps<{ organ: Organ; geometry: string }>();
</script>
<template>
  <svg viewBox="0 0 280 146" role="img" :aria-label="geometry + ' perfusion'">
    <g v-if="geometry === 'lobulus'" transform="translate(140 73)">
      <path d="M-64 0L-32 -55H32L64 0L32 55H-32Z" fill="#192528" stroke="#394a50" />
      <g v-for="i in 6" :key="i" :transform="'rotate(' + i * 60 + ')'">
        <path d="M8 0H63" stroke="#8da7b7" fill="none" stroke-width="1.5" />
        <circle
          v-for="n in 3"
          :key="n"
          :cx="n * 14 + 4"
          cy="0"
          r="4"
          fill="#344754"
          stroke="#9aafb9"
        />
        <circle cx="64" cy="-4" r="3.5" :fill="colors.A" />
        <circle cx="64" cy="4" r="3.5" :fill="colors.P" />
        <path d="M14 -3L9 0L14 3Z" :fill="colors.V" />
      </g>
      <circle r="7" :fill="colors.V" />
    </g>
    <g v-else-if="geometry === 'sinusoid' || geometry === 'capillary'">
      <path d="M15 54Q31 54 37 73" fill="none" :stroke="colors.A" stroke-width="2" />
      <path
        v-if="organ === 'liver'"
        d="M15 92Q31 92 37 73"
        fill="none"
        :stroke="colors.P"
        stroke-width="2"
      />
      <path d="M37 73H263" :stroke="colors.V" stroke-width="2" />
      <path d="M257 69L264 73L257 77Z" :fill="colors.V" />
      <g v-for="n in 8" :key="n" :transform="'translate(' + (n * 26 + 11) + ' 73)'">
        <rect
          x="-10"
          y="-13"
          width="20"
          height="26"
          rx="4"
          fill="#293943"
          :stroke="n === 8 ? colors.V : '#7895a5'"
        />
        <text text-anchor="middle" y="4" fill="#c2d5df" font-size="10">{{ n }}</text>
      </g>
    </g>
    <g v-else fill="none" stroke-width="2">
      <path d="M45 52H100L125 73" :stroke="colors.A" />
      <path v-if="organ === 'liver'" d="M45 94H100L125 73" :stroke="colors.P" />
      <path d="M165 73H235" :stroke="colors.V" />
      <path d="M228 68L236 73L228 78Z" :fill="colors.V" />
      <rect x="114" y="44" width="58" height="58" rx="14" fill="#26353e" stroke="#8ba9ba" />
      <path d="M126 72Q133 63 142 72T160 72" stroke="#8ba9ba" />
    </g>
  </svg>
</template>
<style scoped>
svg {
  display: block;
  width: 100%;
  max-height: 190px;
  background: var(--view);
  border-radius: 5px;
}
</style>
