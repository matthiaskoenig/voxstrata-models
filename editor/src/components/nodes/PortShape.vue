<script setup lang="ts">
import type { PortKind } from "../../api/types";

defineProps<{ kind: PortKind }>();
</script>

<template>
  <span class="shape" :class="kind" aria-hidden="true" />
</template>

<style scoped>
.shape {
  display: inline-block;
  flex: none;
  width: 8px;
  height: 8px;
}

.compartment {
  border: 1.5px solid var(--port-compartment);
  border-radius: 1px;
}

.species {
  border-radius: 50%;
  background: var(--port-species);
}

.input,
.output {
  width: 7px;
  height: 7px;
  transform: rotate(45deg);
}

.input {
  border: 1.5px solid var(--port-input);
}

.output {
  background: var(--port-output);
}
.reaction {
  background: #bf9cf3;
  clip-path: polygon(0 0, 100% 50%, 0 100%);
}
.functionDefinition {
  border: 1.5px solid #78bcdf;
  border-radius: 50%;
}
</style>
