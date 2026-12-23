<script setup lang="ts">
import { PhArrowCounterClockwise, PhArrowRight } from "@phosphor-icons/vue";
import { computed, ref, shallowRef, watch } from "vue";
import type { DomainPreview, DomainPreset, TreeId } from "../api/types";
import { useEditor } from "../store/editor";
import { TREE_COLORS } from "../model/ui";

const props = defineProps<{ preset: DomainPreset; activeTrees?: TreeId[]; trace?: string }>();
const emit = defineEmits<{ highlight: [tree?: TreeId] }>();
const editor = useEditor();
const data = shallowRef<DomainPreview>();
const error = ref("");
const yaw = ref(-0.45);
const pitch = ref(0.32);
const highlighted = ref<TreeId>();
const enabled = computed(
  () => props.activeTrees ?? props.preset.trees.filter((id) => id in editor.domainMap),
);
const highlight = computed(() => {
  return enabled.value.find((id) => id === (props.trace ?? highlighted.value));
});
watch(highlighted, (tree) => emit("highlight", tree));
const sampled = computed(() =>
  enabled.value.some(
    (id) => (props.preset.edges[id] ?? 0) > (data.value?.segments[id]?.length ?? 0),
  ),
);
watch(
  () => props.preset,
  async (preset, _, onCleanup) => {
    let current = true;
    onCleanup(() => {
      current = false;
    });
    data.value = undefined;
    error.value = "";
    highlighted.value = undefined;
    if (!preset.preview || preset.shape === "channel") return;
    try {
      const preview = await editor.preview(preset.id);
      if (current) data.value = preview;
    } catch (e) {
      if (current) error.value = String(e);
    }
  },
  { immediate: true },
);

function reset() {
  yaw.value = -0.45;
  pitch.value = 0.32;
  highlighted.value = undefined;
}
function rotate(event: PointerEvent) {
  const element = event.currentTarget as SVGSVGElement;
  if (!element.hasPointerCapture(event.pointerId)) return;
  yaw.value += event.movementX / 90;
  pitch.value = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, pitch.value - event.movementY / 90));
}

// Rotate the normalized 3D segments together, retaining a common scale for all trees.
const drawing = computed(() => {
  const cy = Math.cos(yaw.value),
    sy = Math.sin(yaw.value);
  const cx = Math.cos(pitch.value),
    sx = Math.sin(pitch.value);
  const project = (x: number, y: number, z: number) => {
    const u = (x - 0.5) * cy - (y - 0.5) * sy,
      v = (x - 0.5) * sy + (y - 0.5) * cy;
    return [u, v * sx - (z - 0.5) * cx] as const;
  };
  let halfWidth = 0.6,
    halfHeight = 0.42;
  const trees = (props.activeTrees ?? props.preset.trees).map((id) => {
    const edges = (data.value?.segments[id] ?? []).map(([x, y, z, a, b, c]) => [
      project(x, y, z),
      project(a, b, c),
    ]);
    for (const pair of edges)
      for (const [u, v] of pair) {
        halfWidth = Math.max(halfWidth, Math.abs(u));
        halfHeight = Math.max(halfHeight, Math.abs(v));
      }
    return { id, edges };
  });
  const scale = Math.min(137 / halfWidth, 93 / halfHeight);
  return trees.map(({ id, edges }) => ({
    id,
    path: edges
      .map(
        (pair) =>
          "M" +
          pair.map(([x, y]) => (x * scale).toFixed(2) + "," + (y * scale).toFixed(2)).join("L"),
      )
      .join(""),
    width: edges.length > 200 ? 1.05 : 1.75,
  }));
});
</script>
<template>
  <div
    v-if="preset.shape === 'channel'"
    class="preview channel"
    :class="{ inactive: !('parenchyma' in editor.domainMap) }"
  >
    <div class="pressures"><span>8 Pa</span><PhArrowRight :size="16" /><span>0 Pa</span></div>
    <div
      class="voxels"
      role="img"
      :aria-label="preset.name + ', ' + preset.size + ' voxels, 8 to 0 Pa'"
    >
      <i v-for="i in preset.size" :key="i" :title="'Voxel ' + i"></i>
    </div>
    <div class="caption muted">{{ preset.size }} × 1 × 1 · 100 µm voxels</div>
  </div>
  <div v-else class="preview">
    <div class="keys">
      <button
        v-for="tag in activeTrees ?? preset.trees"
        :key="tag"
        class="btn ghost"
        :disabled="!enabled.includes(tag)"
        :aria-pressed="highlighted === tag"
        :class="{ trace: highlight === tag }"
        :title="'Highlight ' + editor.domainCatalog.find((d) => d.id === tag)?.name"
        @click="highlighted = highlighted === tag ? undefined : tag"
      >
        <i :style="{ background: TREE_COLORS[tag] }" />{{ tag }}
      </button>
      <button
        class="btn ghost icon"
        @click="reset"
        title="Reset tree view"
        aria-label="Reset tree view"
      >
        <PhArrowCounterClockwise />
      </button>
    </div>
    <p v-if="!preset.preview" class="muted">
      Geometry reference loaded. Tree coordinates unavailable for preview.
    </p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <p v-else-if="!data" class="muted waiting">Loading trees…</p>
    <p v-else-if="!enabled.length" class="muted">Enable a tree in Tissue domains to preview it.</p>
    <template v-else>
      <svg
        viewBox="-145 -100 290 200"
        role="img"
        :aria-label="preset.name + ' tree preview'"
        @pointerdown="($event.currentTarget as SVGSVGElement).setPointerCapture($event.pointerId)"
        @pointermove="rotate"
        @dblclick="reset"
      >
        <path
          v-for="tree in drawing"
          :key="tree.id"
          :data-tree="tree.id"
          v-show="enabled.includes(tree.id)"
          :d="tree.path"
          :stroke="TREE_COLORS[tree.id]"
          :stroke-width="tree.width"
          fill="none"
          stroke-linecap="round"
          :opacity="highlight && highlight !== tree.id ? 0.1 : 0.9"
        />
      </svg>
      <div class="caption muted">
        {{ sampled ? "Sampled trees" : "All branches" }} · Drag to rotate
      </div>
    </template>
  </div>
</template>
<style scoped>
.preview {
  border-radius: 5px;
  background: var(--view);
  padding: 4px;
}
.channel {
  padding: 7px 9px 2px;
}
.pressures,
.voxels {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 2px;
}
.pressures {
  margin-bottom: 5px;
  font-size: 11px;
}
.pressures svg {
  color: var(--muted);
}
.voxels i {
  flex: 1;
  aspect-ratio: 1;
  border: 1px solid var(--type, var(--source-pkdb));
  background: color-mix(in srgb, var(--type, var(--source-pkdb)) 25%, var(--panel));
  border-radius: 3px;
}
.inactive .voxels {
  opacity: 0.3;
}
.keys {
  display: flex;
  align-items: center;
}
.keys i {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.keys button.trace {
  background: var(--control);
}
.keys button:last-child {
  margin-left: auto;
}
svg[role="img"] {
  width: 100%;
  display: block;
  cursor: grab;
  touch-action: none;
  user-select: none;
}
svg[role="img"]:active {
  cursor: grabbing;
}
.waiting {
  height: 210px;
  display: grid;
  place-items: center;
}
.caption,
p {
  font-size: 11px;
  text-align: center;
  padding: 5px;
}
</style>
