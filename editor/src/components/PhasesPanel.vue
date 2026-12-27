<script setup lang="ts">
import { PhMagicWand, PhPlus, PhWarning } from "@phosphor-icons/vue";
import { computed, ref } from "vue";

import { type CatalogPhase } from "../api/types";
import { addPhase, applySuggestions, phaseValues, updatePhase } from "../model/composition";
import { useEditor } from "../store/editor";
import PhaseIcon from "./PhaseIcon.vue";

const editor = useEditor();
const adding = ref(false);
const unusedPhases = computed(() => editor.catalog.filter((p) => !editor.hasPhaseKey(p.key)));

const names = computed(() => new Map(editor.flat?.compartments.map((c) => [c.id, c.name])));
const own = computed(() => new Set((editor.doc?.phases ?? []).map((p) => p.id)));
const assignments = computed(() =>
  editor.volumes.map(({ id }) => {
    const target = editor.doc?.mapping?.[id];
    const phase = editor.phases.find((p) => p.id === target);
    const label =
      phase?.id ??
      (target === null
        ? "No phase volume"
        : Array.isArray(target)
          ? target.join(" + ")
          : "Unmapped");
    return {
      id,
      label,
      phase: phase?.id,
      color: editor.colorOf(phase?.phase_key),
      missing: !phase && target !== null && !Array.isArray(target),
    };
  }),
);
const membranes = computed(() =>
  (editor.flat?.compartments ?? [])
    .filter((c) => c.membrane)
    .map((c) => ({
      id: c.id,
      side: c.membrane,
      pools: [
        ...new Set(
          c.adjacent?.map((id) => {
            const phase = editor.doc?.mapping?.[id];
            return typeof phase === "string" ? phase : id;
          }),
        ),
      ].join(" / "),
    })),
);
const unmapped = computed(() => assignments.value.filter((a) => a.missing).map((a) => a.id));
const mapped = computed(() => {
  const volumes = new Map<string, string[]>();
  for (const { id, phase } of assignments.value) {
    if (phase) volumes.set(phase, [...(volumes.get(phase) ?? []), id]);
  }
  return volumes;
});

const values = computed(() => phaseValues(editor.doc?.phases ?? []));
const shares = computed(() => Object.values(values.value));
const total = computed(() => shares.value.reduce((sum, value) => sum + value, 0));
const invalid = computed(() => total.value > 1 + 1e-9 || shares.value.some((v) => v < 0));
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
    (c) =>
      applySuggestions(
        c,
        Object.fromEntries(suggested.value.map((id) => [id, editor.mappingSuggestions[id]!])),
      ),
    `Map ${suggested.value.length} compartments by name and annotation`,
  );
}
function add(key: CatalogPhase): void {
  if (!editor.doc || editor.hasPhaseKey(key.key)) return;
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
    if (key.key === "lipid" && hosts.length === 1 && host)
      return updatePhase(result.composition, id, { part_of: host.id });
    return result.composition;
  }, `Add phase ${key.key}`);
  adding.value = false;
  editor.select({ type: "phase", id });
}
</script>

<template>
  <aside class="panel">
    <div class="overview">
      <div class="thead">
        <b>{{ editor.phases.length }} {{ editor.phases.length === 1 ? "phase" : "phases" }}</b>
        <span class="muted"
          >{{ editor.volumes.length - unmapped.length }} / {{ editor.volumes.length }} compartments
          mapped</span
        >
      </div>
      <template v-if="shares.length">
        <div v-if="!invalid" class="bar budget">
          <button
            v-for="p in editor.phases.filter((p) => values[p.id])"
            :key="p.id"
            type="button"
            :style="{
              width: (values[p.id] ?? 0) * 100 + '%',
              background: editor.colorOf(p.phase_key),
            }"
            :title="p.id + ' ' + share(p.id)"
            :aria-label="p.id + ' ' + share(p.id)"
            @click="editor.select({ type: 'phase', id: p.id })"
          />
        </div>
        <div class="muted" :class="{ warn: invalid }">
          {{ Number((total * 100).toPrecision(4)) }} % predefined{{
            invalid ? " · Check fractions" : ""
          }}
        </div>
      </template>
      <div v-else-if="assignments.length" class="assignments">
        <button
          v-for="a in assignments"
          :key="a.id"
          class="mono"
          :aria-label="a.id + ' · ' + a.label"
          :data-sbml="a.id"
          :style="{ '--tone': a.missing ? 'var(--warn)' : a.color }"
          @click="editor.select({ type: 'compartment', id: a.id })"
        >
          {{ a.id }}
        </button>
      </div>
      <div v-else-if="editor.phases.length" class="muted">No predefined voxel fractions</div>
      <div v-for="face in membranes" :key="face.id" class="surface" :data-sbml="face.id">
        <span class="mono">{{ face.id }}</span> · {{ face.side }}
        <div v-if="face.pools" class="muted">{{ face.pools }}</div>
      </div>
    </div>

    <ul class="list">
      <li
        v-for="p in editor.phases"
        :key="p.id"
        class="phase"
        :class="{ on: editor.selection?.type === 'phase' && editor.selection.id === p.id }"
        :style="{ '--tone': editor.colorOf(p.phase_key) }"
        @click="editor.select({ type: 'phase', id: p.id })"
      >
        <slot name="handle" :phase="p" />
        <PhaseIcon :phase-key="p.phase_key" class="drop" />
        <span class="name">
          <span class="mono" :data-phase-key="p.phase_key">{{ p.id }}</span>
          <span v-if="p.name && p.name !== p.id" class="muted key" :data-phase-key="p.phase_key">{{
            p.name
          }}</span>
          <span v-if="p.id !== p.phase_key" class="muted key mono">{{
            p.phase_key ?? "group"
          }}</span>
          <span v-if="mapped.has(p.id)" class="muted key mono">
            <template v-for="(id, index) in mapped.get(p.id)" :key="id"
              >{{ index ? ", " : ""
              }}<span :data-sbml="id"
                >{{ id
                }}<span v-if="names.get(id)" class="sbml-name"> · {{ names.get(id) }}</span></span
              ></template
            >
          </span>
          <span v-else class="muted key">No compartment</span>
          <span v-for="(symbol, state) in p.states" :key="state" class="key" :data-sbml="symbol"
            >{{ state }} · {{ symbol }}</span
          >
        </span>
        <span v-if="!own.has(p.id)" class="badge" title="A pool of the phase source">source</span>
        <span v-if="share(p.id)" class="share mono muted" title="Fraction of the voxel">{{
          share(p.id)
        }}</span>
        <span v-else-if="p.fraction" class="share mono muted" :data-sbml="p.fraction">{{
          p.fraction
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
          :data-sbml="c"
          @click="editor.select({ type: 'compartment', id: c })"
        >
          {{ c }} <span v-if="names.get(c)" class="sbml-name muted">{{ names.get(c) }}</span>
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
    <template v-if="unusedPhases.length">
      <button class="btn ghost add-phase" :aria-expanded="adding" @click="adding = !adding">
        <PhPlus :size="13" /> Add a phase <span class="muted">{{ unusedPhases.length }}</span>
      </button>
      <ul v-if="adding" class="list catalog">
        <li v-for="k in unusedPhases" :key="k.key">
          <button
            type="button"
            class="key-item"
            :disabled="!editor.doc"
            :data-phase-key="k.key"
            :style="{ '--tone': k.color }"
            @click="add(k)"
          >
            <PhaseIcon :phase-key="k.key" class="drop" />
            <span class="name">
              <span class="mono">{{ k.key }}</span>
              <span class="muted desc">{{ k.description }}</span>
            </span>
            <PhPlus :size="12" class="plus" />
          </button>
        </li>
      </ul>
    </template>
  </aside>
</template>

<style scoped>
.panel {
  display: flex;
  flex-direction: column;
  width: 100%;
  min-height: 0;
  padding: 0;
  overflow: visible;
  background: var(--panel);
}

.overview {
  margin-bottom: 8px;
  padding: 8px;
  font-size: 11px;
  border-radius: var(--radius);
  background: var(--raised);
}

.surface {
  margin-top: 6px;
  overflow-wrap: anywhere;
  line-height: 1.4;
}

.assignments {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
  margin-top: 6px;
}

.assignments button {
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  padding: 3px 6px;
  border: none;
  border-bottom: 2px solid var(--tone);
  border-radius: 3px;
  background: color-mix(in srgb, var(--tone) 18%, var(--panel));
  cursor: pointer;
}

.assignments button:hover {
  background: var(--control-hover);
}

.overview .thead {
  gap: 5px;
  flex-wrap: wrap;
  margin-bottom: 4px;
}

.budget {
  background: repeating-linear-gradient(-45deg, var(--line) 0 3px, var(--line-strong) 3px 6px);
}

.budget button {
  border: none;
  padding: 0;
  cursor: pointer;
}

.warn {
  color: var(--warn);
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

.share {
  max-width: 42%;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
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
  position: relative;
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
  width: 100%;
  border: 0;
  background: transparent;
  text-align: left;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 6px;
  border-radius: var(--radius);
  cursor: pointer;
}

.key-item:disabled {
  filter: grayscale(1);
  opacity: 0.55;
  cursor: default;
}

.key-item:enabled:hover {
  background: var(--raised);
}

.plus {
  visibility: hidden;
  color: var(--muted);
}

.key-item:is(:hover, :focus-visible) .plus {
  visibility: visible;
}

.none {
  padding: 6px 4px;
}

.add-phase {
  width: 100%;
  justify-content: flex-start;
  margin-top: 3px;
}
.add-phase span {
  margin-left: auto;
}
.add-phase[aria-expanded="true"] svg {
  transform: rotate(45deg);
}
.catalog {
  margin-top: 4px;
}
</style>
