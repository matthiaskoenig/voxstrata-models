<script setup lang="ts">
import { computed } from "vue";
import type { ResolvedJoin } from "../model/composition";
import { replacementRows } from "../model/replacements";
import { useEditor } from "../store/editor";
const props = defineProps<{ join: ResolvedJoin }>();
const editor = useEditor();
const draft = computed(() =>
  props.join.index === null ? undefined : editor.doc?.joins?.[props.join.index],
);
const issues = computed(() =>
  replacementRows(props.join, draft.value, editor.inventories).find((row) => row.blocked),
);
</script>
<template>
  <span v-if="!join.members.length" class="issue">No matching members</span>
  <button
    v-else
    class="btn"
    :class="{ issue: issues }"
    :aria-label="'Preview replacement ' + join.id"
    @click="editor.reviewJoin(join.id)"
  >
    {{
      issues?.status ?? (draft?.conversion_factors ? "Review conversion" : "Preview replacement")
    }}
  </button>
</template>
<style scoped>
.issue {
  color: var(--warn);
}
</style>
