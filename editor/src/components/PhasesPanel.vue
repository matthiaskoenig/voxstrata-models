<script setup lang="ts">
import { PhDrop, PhMagicWand, PhPlus, PhWarning } from "@phosphor-icons/vue";
import { computed } from "vue";

import type { CatalogPhase, PhaseTemplate } from "../api/types";
import {
  addPhase,
  addTemplate,
  applySuggestions,
  phaseValues,
  updatePhase,
} from "../model/composition";
import { useEditor } from "../store/editor";

const editor = useEditor();
/** the phase keys which are a part of the hepatocytes when added */
const PARTS_OF_HEPATOCYTE = new Set(["lipid", "necrotic_material"]);

const own = computed(() => new Set((editor.doc?.phases ?? []).map((p) => p.id)));
const unmapped = computed(() =>
  editor.volumes.filter((v) => editor.doc?.mapping?.[v.id] === undefined).map((v) => v.id),
);
const mappedCount = computed(() => {
  const counts: Record<string, number> = {};
  for (const phase of Object.values(editor.doc?.mapping ?? {}))
    if (typeof phase === "string") counts[phase] = (counts[phase] ?? 0) + 1;
  return counts;
});

const values = computed(() => phaseValues(editor.doc?.phases ?? []));
function share(id: string): string | null {
  const value = values.value[id];
  return value === undefined ? null : `${Number((value * 100).toPrecision(3))} %`;
}
/** the suggestions for the compartments which are not mapped */
const suggested = computed(() =>
  unmapped.value.filter((c) => editor.mappingSuggestions[c] !== undefined),
);
function mapSuggested(): void {
  editor.apply(
    (c) => applySuggestions(c, editor.mappingSuggestions),
    `Map ${suggested.value.length} compartments by name and annotation`,
  );
}
/** the phases of a template the composition does not have yet */
function missing(template: PhaseTemplate): number {
  const phases = editor.doc?.phases ?? [];
  return template.phases.filter(
    (t) => !phases.some((p) => p.id === t.id || p.phase_key === t.phase_key),
  ).length;
}
function addTypical(template: PhaseTemplate): void {
  editor.apply((c) => addTemplate(c, template), `Add the phases of the ${template.name}`);
}

function add(key: CatalogPhase): void {
  let id = "";
  editor.apply((c) => {
    const result = addPhase(
      c,
      key.key,
      editor.phases.map((p) => p.id),
    );
    id = result.id;
    // what is in the hepatocytes takes its volume from them
    const hosts = (c.phases ?? []).filter((p) => p.phase_key === "hepatocyte");
    const [host] = hosts;
    if (PARTS_OF_HEPATOCYTE.has(key.key) && hosts.length === 1 && host)
      return updatePhase(result.composition, id, { part_of: host.id });
    return result.composition;
  }, `Add phase ${key.key}`);
  editor.select({ type: "phase", id });
}
</script>

<template>
  <aside class="panel">
    <h5 class="section-title">Phases of the voxel</h5>
    <ul class="list">
      <li
        v-for="p in editor.phases"
        :key="p.id"
        class="phase"
        :class="{ on: editor.selection?.type === 'phase' && editor.selection.id === p.id }"
        :style="{ '--tone': editor.colorOf(p.phase_key) }"
        @click="editor.select({ type: 'phase', id: p.id })"
      >
        <PhDrop :size="13" weight="fill" class="drop" />
        <span class="name">
          <span class="mono">{{ p.id }}</span>
          <span class="muted key mono">{{ p.phase_key ?? "group" }}</span>
        </span>
        <span v-if="!own.has(p.id)" class="badge" title="A pool of the phase source">source</span>
        <span v-if="share(p.id)" class="share mono muted" title="Fraction of the voxel">{{
          share(p.id)
        }}</span>
        <span class="count mono muted" title="Compartments on the phase">{{
          mappedCount[p.id] ?? 0
        }}</span>
      </li>
      <li v-if="editor.phases.length === 0" class="none muted">No phase yet.</li>
    </ul>
    <template v-if="unmapped.length > 0">
      <h5 class="section-title warn"><PhWarning :size="12" /> Unmapped compartments</h5>
      <button
        v-if="suggested.length > 0"
        class="btn wide"
        title="Map the compartments onto the phases their names and annotations match"
        @click="mapSuggested"
      >
        <PhMagicWand :size="13" /> Map {{ suggested.length }} by name and annotation
      </button>
      <ul class="list">
        <li
          v-for="c in unmapped"
          :key="c"
          class="chip mono"
          @click="editor.select({ type: 'compartment', id: c })"
        >
          {{ c }}
          <span v-if="editor.mappingSuggestions[c]" class="muted to"
            >&rarr;
            {{
              Array.isArray(editor.mappingSuggestions[c])
                ? (editor.mappingSuggestions[c] as string[]).join(" + ")
                : editor.mappingSuggestions[c]
            }}</span
          >
        </li>
      </ul>
    </template>
    <template v-for="t in editor.templates" :key="t.id">
      <h5 class="section-title">Typical composition</h5>
      <div class="template" :title="t.description">
        <div class="thead">
          <b>{{ t.name }}</b>
          <button
            class="btn ghost"
            :disabled="!editor.doc || missing(t) === 0"
            @click="addTypical(t)"
          >
            <PhPlus :size="12" /> {{ missing(t) === 0 ? "added" : "Add" }}
          </button>
        </div>
        <div class="bar">
          <i
            v-for="p in t.phases"
            :key="p.id"
            :style="{ flex: p.value, background: editor.colorOf(p.phase_key) }"
            :title="`${p.id}: ${Number((p.value * 100).toPrecision(3))} %`"
          />
        </div>
        <ul class="tlist">
          <li v-for="p in t.phases" :key="p.id">
            <span class="swatch" :style="{ background: editor.colorOf(p.phase_key) }" />
            <span class="mono">{{ p.id }}</span>
            <span class="fill" />
            <span class="mono muted">{{ Number((p.value * 100).toPrecision(3)) }} %</span>
          </li>
        </ul>
        <p class="hint muted">
          Further phases such as lipid are parts of the hepatocytes and take their volume from them.
        </p>
        <p class="hint muted reference">{{ t.reference }}</p>
      </div>
    </template>
    <h5 class="section-title">Add a phase</h5>
    <ul class="list catalog">
      <li
        v-for="k in editor.catalog"
        :key="k.key"
        class="key-item"
        :title="k.description"
        :style="{ '--tone': k.color }"
        @click="add(k)"
      >
        <span class="swatch" />
        <span class="name">
          <span class="mono">{{ k.key }}</span>
          <span class="muted desc">{{ k.description }}</span>
        </span>
        <PhPlus :size="12" class="plus" />
      </li>
    </ul>
    <p class="hint muted">
      A phase is a material of the voxel. Drag the compartments of the models onto their phase.
    </p>
  </aside>
</template>

<style scoped>
.panel {
  display: flex;
  flex-direction: column;
  width: 240px;
  min-height: 0;
  padding: 0 8px 8px;
  overflow-y: auto;
  background: var(--panel);
}

.template {
  padding: 8px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--raised);
}

.thead {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.bar {
  display: flex;
  height: 8px;
  margin: 6px 0;
  overflow: hidden;
  border-radius: 4px;
}

.bar i {
  min-width: 3px;
}

.tlist {
  margin: 0;
  padding: 0;
  list-style: none;
  font-size: 11px;
}

.tlist li {
  display: flex;
  align-items: center;
  gap: 6px;
  height: 18px;
}

.tlist .swatch {
  width: 8px;
  height: 8px;
  border-radius: 2px;
}

.tlist .fill {
  flex: 1;
}

.share {
  font-size: 10px;
}

.to {
  margin-left: 4px;
  font-size: 10px;
}

.btn.wide {
  justify-content: center;
  width: 100%;
  margin-bottom: 6px;
}

.list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.phase {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
  padding: 5px 8px;
  border: 1px solid color-mix(in srgb, var(--tone) 55%, transparent);
  border-radius: 12px;
  background: color-mix(in srgb, var(--tone) 14%, transparent);
  cursor: pointer;
}

.phase:hover,
.phase.on {
  background: color-mix(in srgb, var(--tone) 26%, transparent);
}

.phase.on {
  border-color: var(--accent);
}

.drop {
  color: var(--tone);
  flex: none;
}

.name {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
}

.name > span {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.key,
.desc {
  font-size: 10px;
}

.count {
  font-size: 11px;
}

.chip {
  margin-bottom: 3px;
  padding: 3px 8px;
  border: 1px dashed var(--warn);
  border-radius: var(--radius);
  font-size: 11px;
  cursor: pointer;
}

.chip:hover {
  background: var(--raised);
}

.section-title.warn {
  display: flex;
  align-items: center;
  gap: 5px;
  color: var(--warn);
}

.key-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 6px;
  border-radius: var(--radius);
  cursor: pointer;
}

.key-item:hover {
  background: var(--raised);
}

.swatch {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--tone);
  flex: none;
}

.plus {
  visibility: hidden;
  color: var(--muted);
}

.key-item:hover .plus {
  visibility: visible;
}

.none {
  padding: 6px 4px;
}

.hint {
  margin: 10px 2px 0;
  font-size: 11px;
}
</style>
