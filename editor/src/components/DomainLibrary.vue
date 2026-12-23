<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { PhPlus, PhX, PhCheck } from "@phosphor-icons/vue";
import { useEditor } from "../store/editor";

const editor = useEditor();
const selected = ref("");
const options = computed(() =>
  ["cube", "liver", "rectangle", "channel"]
    .map((shape) => ({
      shape,
      entries: editor.domainLibrary.filter((item) => item.shape === shape),
    }))
    .filter((group) => group.entries.length),
);
const loaded = computed(() => !!editor.preset && selected.value === editor.preset.id);
const choice = computed(() => editor.domainLibrary.find((item) => item.id === selected.value));
watch(
  [() => editor.preset, () => editor.path, () => editor.domainLibrary],
  () => {
    selected.value = editor.preset?.id ?? editor.domainLibrary[0]?.id ?? "";
  },
  { immediate: true },
);
</script>

<template>
  <div class="picker">
    <select class="field" name="domain-library" aria-label="Domain geometry" v-model="selected">
      <optgroup v-for="group in options" :key="group.shape" :label="group.shape">
        <option v-for="entry in group.entries" :key="entry.id" :value="entry.id">
          {{ entry.name }} ·
          {{ entry.shape === "channel" ? entry.size + " × 1 × 1" : entry.trees.join("/")
          }}{{ entry.preview ? "" : " · metadata only" }}
        </option>
      </optgroup>
    </select>
    <button
      class="btn"
      :class="{ loaded }"
      :disabled="!editor.doc || !choice || loaded"
      @click="editor.loadPreset(selected)"
    >
      <component :is="loaded ? PhCheck : PhPlus" :size="13" />{{ loaded ? "Loaded" : "Load" }}
    </button>
    <button
      v-if="editor.preset"
      class="btn icon ghost"
      title="Detach geometry and keep phase bindings"
      aria-label="Detach geometry"
      @click="editor.loadPreset('')"
    >
      <PhX :size="13" />
    </button>
  </div>
  <div v-if="editor.preset && !loaded" class="info">
    <span class="muted">On board</span> <strong>{{ editor.preset.name }}</strong>
  </div>
  <div v-else-if="choice" class="info muted" :title="choice.id">
    <template v-if="choice.shape === 'channel'">
      <span>Parenchyma</span><span>{{ choice.size }} voxels · 100 µm each</span>
    </template>
    <template v-else>
      <span
        >{{ choice.labels.includes("parenchyma") ? "Parenchyma · " : ""
        }}{{ choice.trees.length }} trees</span
      >
      <span v-if="choice.edges.A">{{ choice.edges.A.toLocaleString("en") }} edges per tree</span>
    </template>
  </div>
</template>

<style scoped>
.picker,
.info {
  display: flex;
  align-items: center;
  gap: 6px;
}
.field {
  min-width: 0;
}
.btn {
  flex: none;
}
.btn.loaded {
  background: color-mix(in srgb, var(--section) 9%, transparent);
  color: var(--section);
  border-color: color-mix(in srgb, var(--section) 30%, transparent);
}
.info strong {
  color: var(--section);
  font-weight: 500;
}
.info {
  justify-content: space-between;
  font-size: 11px;
  margin-top: 5px;
}
</style>
