<script setup lang="ts">
import { computed } from "vue";
import type { Join } from "../api/types";
import { makeExplicit, type ResolvedJoin } from "../model/composition";
import { useEditor } from "../store/editor";
const props = defineProps<{ join: ResolvedJoin }>();
const editor = useEditor();
const mode = computed(() =>
  props.join.index === null
    ? "auto"
    : (editor.doc?.joins?.[props.join.index]?.replacement ?? "auto"),
);
const math = computed(() => {
  const m = props.join.members[0];
  const kind = m && editor.inventories[m.instance]?.ports.find((p) => p.id === m.element)?.kind;
  return kind === "reaction" || kind === "functionDefinition";
});
function set(mode: Join["replacement"]) {
  const id = props.join.id;
  editor.apply((c) => {
    const next = makeExplicit(c, editor.inventories, editor.kinds, id);
    return {
      ...next,
      joins: next.joins?.map((j) => (j.id === id ? { ...j, replacement: mode } : j)),
    };
  }, "Set replacement of " + id);
}
</script>
<template>
  <select
    class="field"
    :name="'replacement-' + join.id"
    :aria-label="'Replacement of ' + join.id"
    :value="mode"
    @change="set(($event.target as HTMLSelectElement).value as Join['replacement'])"
  >
    <option value="auto">Auto · {{ math ? "replacedBy" : "replacedElement" }}</option>
    <option value="replacedElement" :disabled="math">Top replaces members</option>
    <option value="replacedBy">Member replaces top</option>
  </select>
</template>
