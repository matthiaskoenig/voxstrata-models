<script setup lang="ts">
import {
  PhArrowsInSimple,
  PhArrowsOutSimple,
  PhCaretDown,
  PhCaretRight,
  PhBooks,
  PhGraph,
  PhWaveform,
  PhSlidersHorizontal,
} from "@phosphor-icons/vue";
import { computed, nextTick, reactive, ref, watch } from "vue";
import { compactPane, loadPanels, savePanels, type Section } from "../model/panels";
import { BOARD_COLORS } from "../model/ui";
import { useEditor } from "../store/editor";
import { useSpatialTools } from "../spatial";
import InspectorPanel from "./InspectorPanel.vue";
import LibraryPanel from "./LibraryPanel.vue";
import SidePanel from "./SidePanel.vue";

const spatial = useSpatialTools();
const editor = useEditor();
const panels = reactive(loadPanels());
const dock = ref<HTMLElement>();
// Maximizing is temporary. Keep the current set of folded sections untouched.
const maximized = ref<Section>();
const sections = computed(
  () =>
    [
      { id: "models", label: "Model library", icon: PhBooks, detail: editor.library.length },
      ...(spatial
        ? [
            {
              id: "domains" as const,
              label: "Domain library",
              icon: PhGraph,
              detail: editor.domainLibrary.length,
            },
            {
              id: "fields" as const,
              label: "Fields",
              icon: PhWaveform,
              detail: editor.doc?.fields?.length ?? 0,
            },
          ]
        : []),
      {
        id: "inspector",
        label: "Inspector",
        icon: PhSlidersHorizontal,
        detail: editor.selection?.id ?? editor.doc?.id,
      },
    ] as const,
);
watch(
  () => panels.width,
  () => savePanels(panels),
);

function isOpen(id: Section) {
  return maximized.value ? maximized.value === id : !panels.closed.includes(id);
}

function toggle(id: Section) {
  if (maximized.value) {
    maximized.value = undefined;
    if (!panels.closed.includes(id)) return;
  }
  panels.closed = panels.closed.includes(id)
    ? panels.closed.filter((s) => s !== id)
    : [...panels.closed, id];
}

async function reveal(id: Section, focus = false) {
  panels.folded = false;
  if (maximized.value !== id) maximized.value = undefined;
  if (panels.closed.includes(id)) toggle(id);
  await nextTick();
  const panel = dock.value?.querySelector<HTMLElement>("#dock-" + id);
  if (!panel) return;
  panel.parentElement?.scrollIntoView?.({ block: "nearest" });
  if (focus) panel.querySelector<HTMLElement>("input,select,button")?.focus();
  if (id === "inspector") panel.querySelector(".insp")?.scrollTo?.(0, 0);
}

watch(
  () => editor.selection,
  (selection, old) => {
    if (selection && (selection.type !== old?.type || selection.id !== old.id))
      void reveal("inspector");
  },
);
function fitBoard() {
  if (compactPane()) panels.folded = true;
}

defineExpose({ reveal, fitBoard });
</script>

<template>
  <SidePanel v-model:width="panels.width" v-model:folded="panels.folded" label="tool dock">
    <div
      ref="dock"
      class="dock"
      :class="{ selected: editor.selection }"
      @keydown.esc="maximized = undefined"
    >
      <section
        v-for="group in sections"
        :key="group.id"
        :class="[group.id, { closed: !isOpen(group.id), maximized: maximized === group.id }]"
        :style="{ '--section': BOARD_COLORS[group.id] }"
        :aria-labelledby="'dock-title-' + group.id"
      >
        <header>
          <button
            class="heading"
            :aria-expanded="isOpen(group.id)"
            :aria-controls="'dock-' + group.id"
            @click="toggle(group.id)"
          >
            <component :is="isOpen(group.id) ? PhCaretDown : PhCaretRight" :size="11" />
            <component :is="group.icon" :size="15" weight="bold" class="symbol" />
            <span :id="'dock-title-' + group.id">{{ group.label }}</span>
            <span
              v-if="group.detail != null"
              class="detail mono"
              :data-selection="group.id === 'inspector' ? editor.selection?.type : undefined"
              :title="String(group.detail)"
              >{{ group.detail }}</span
            >
          </button>
          <button
            v-if="isOpen(group.id) && group.id !== 'domains'"
            class="maximize"
            :title="maximized ? 'Restore dock' : 'Maximize ' + group.label"
            :aria-label="maximized ? 'Restore dock' : 'Maximize ' + group.label"
            @click="maximized = maximized ? undefined : group.id"
          >
            <component :is="maximized ? PhArrowsInSimple : PhArrowsOutSimple" :size="14" />
          </button>
        </header>
        <div :id="'dock-' + group.id" v-show="isOpen(group.id)" class="body">
          <LibraryPanel v-if="group.id === 'models'" />
          <component :is="spatial.DomainLibrary" v-else-if="spatial && group.id === 'domains'" />
          <component
            :is="spatial.BoardFields"
            v-else-if="spatial && group.id === 'fields' && editor.doc"
          />
          <span v-else-if="group.id === 'fields'" class="muted"
            >Open a composition to add fields.</span
          >
          <InspectorPanel v-else />
        </div>
      </section>
    </div>
  </SidePanel>
</template>
<style scoped>
.dock {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 6px;
  min-height: 0;
  background: var(--bg);
  overflow-y: auto;
}
section {
  display: flex;
  flex-direction: column;
  flex: none;
  background: var(--panel);
  border: 1px solid var(--line-strong);
  border-radius: 6px;
  overflow: hidden;
}
header {
  flex: none;
  display: flex;
  height: 32px;
  background: color-mix(in srgb, var(--section) 9%, var(--panel));
  border-left: 3px solid var(--section);
}
section:not(.closed) header {
  border-bottom: 1px solid color-mix(in srgb, var(--section) 22%, var(--panel));
}
.closed header {
  background: var(--raised);
}
header button {
  display: flex;
  align-items: center;
  background: transparent;
  border: 0;
  cursor: pointer;
}
header button:hover {
  background: rgb(255 255 255 / 5%);
}
header button:focus-visible {
  outline-color: var(--section);
  outline-offset: -2px;
}
.heading {
  min-width: 0;
  flex: 1;
  gap: 7px;
  font-weight: 600;
  white-space: nowrap;
  padding: 0 8px;
}
.heading svg,
.maximize {
  flex: none;
  color: #b2b8c2;
}
.maximize {
  justify-content: center;
  width: 30px;
}
.maximize:hover,
.heading .symbol {
  color: var(--section);
}
.detail {
  --detail: var(--section);
  margin-left: auto;
  font-size: 10px;
  line-height: 17px;
  padding: 0 6px;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  border-radius: 4px;
  color: color-mix(in srgb, var(--detail) 78%, white);
  background: color-mix(in srgb, var(--detail) 11%, var(--panel));
}
.detail[data-selection="phase"] {
  --detail: v-bind("BOARD_COLORS.phases");
}
.detail[data-selection="field"] {
  --detail: var(--field);
}
.detail:is(
  [data-selection="instance"],
  [data-selection="library"],
  [data-selection="join"],
  [data-selection="compartment"]
) {
  --detail: v-bind("BOARD_COLORS.models");
}
.body {
  min-height: 0;
  overflow: auto;
}
.models:not(.closed),
.inspector:not(.closed),
.fields.maximized {
  flex: 1 1 0;
  min-height: 172px;
}
.selected .inspector:not(.closed) {
  flex-grow: 1.55;
}
.models .body,
.inspector .body {
  flex: 1;
  overflow: hidden;
}
.models .body {
  padding-top: 7px;
}
.domains .body,
.fields .body {
  padding: 8px;
}
.fields:not(.maximized) .body {
  max-height: min(210px, 23vh);
}
.inspector :deep(.section-title) {
  color: color-mix(in srgb, var(--section) 60%, var(--muted));
}
</style>
