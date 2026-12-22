<script setup lang="ts">
import {
  PhCaretDown,
  PhCaretRight,
  PhFunction,
  PhLinkBreak,
  PhPlus,
  PhTrash,
  PhWaveform,
} from "@phosphor-icons/vue";
import { computed, ref, watch } from "vue";

import type { Composition, Field, LibraryInfo } from "../api/types";
import {
  type Target,
  addInstance,
  bindField,
  connect,
  disconnect,
  formatMember,
  isId,
  makeExplicit,
  renameJoin,
  setArgs,
  setKeep,
  phaseValues,
  setMapping,
  unbindField,
  updateField,
  updatePhase,
} from "../model/composition";
import { KINDS, KIND_COLOR } from "../model/ui";
import { sanitize } from "../model/notes";
import PortShape from "./nodes/PortShape.vue";
import { useEditor } from "../store/editor";

const editor = useEditor();
const doc = computed(() => editor.doc);
const selection = computed(() => editor.selection);

// --- composition ---------------------------------------------------------------

function setDocField(key: "id" | "name" | "notes", value: string): void {
  if (key === "id" && !isId(value)) return;
  editor.apply((c) => {
    const next: Composition = { ...c };
    if (value || key === "id") next[key] = value;
    else delete next[key];
    return next;
  }, `Set the ${key} of the composition`);
}

// --- library model ---------------------------------------------------------------

const libraryModel = computed(() =>
  selection.value?.type === "library"
    ? editor.library.find((m) => m.id === selection.value?.id)
    : undefined,
);
const libraryInfo = computed<LibraryInfo | undefined>(() => {
  const info = libraryModel.value ? editor.infos[libraryModel.value.id] : undefined;
  return info && "sbml" in info ? info : undefined;
});
const libraryError = computed(() => {
  const info = libraryModel.value ? editor.infos[libraryModel.value.id] : undefined;
  return info && !("sbml" in info) ? info.message : null;
});
const notesOpen = ref(false);
const notesHtml = computed(() => sanitize(libraryInfo.value?.sbml.notes ?? ""));
const creators = computed(() =>
  (libraryInfo.value?.sbml.creators ?? [])
    .map((c) => [c.given, c.family].filter(Boolean).join(" ") || c.organization || "")
    .filter(Boolean),
);
const COUNT_LABELS: [keyof LibraryInfo["counts"], string][] = [
  ["compartments", "Compartments"],
  ["species", "Species"],
  ["parameters", "Parameters"],
  ["reactions", "Reactions"],
  ["rules", "Rules"],
  ["initial_assignments", "Initial assignments"],
  ["events", "Events"],
  ["functions", "Functions"],
];

function date(iso: string | null | undefined): string {
  return iso ? iso.slice(0, 10) : "-";
}

function addLibraryModel(): void {
  const model = libraryModel.value;
  if (!model) return;
  let added = "";
  editor.apply((c) => {
    const result = addInstance(c, editor.inventories, model.id);
    added = result.id;
    return result.composition;
  }, `Add ${model.id}`);
  if (added) editor.select({ type: "instance", id: added });
}

// --- instance --------------------------------------------------------------------

const instance = computed(() =>
  selection.value?.type === "instance"
    ? doc.value?.instances.find((i) => i.id === selection.value?.id)
    : undefined,
);
const entry = computed(() => editor.library.find((m) => m.id === instance.value?.model));
const inventory = computed(() =>
  instance.value ? editor.inventories[instance.value.id] : undefined,
);
const portCounts = computed(() => {
  const counts: Record<string, number> = {};
  for (const p of inventory.value?.ports ?? []) counts[p.kind] = (counts[p.kind] ?? 0) + 1;
  return counts;
});
const instanceSuggestions = computed(() =>
  editor.suggested.filter(
    (s) => s.a.instance === instance.value?.id || s.b.instance === instance.value?.id,
  ),
);
const argsText = ref("");
const argsInvalid = ref(false);
watch(
  instance,
  (i) => {
    argsText.value = i?.args ? JSON.stringify(i.args, null, 2) : "{}";
    argsInvalid.value = false;
  },
  { immediate: true },
);

function applyArgs(): void {
  const i = instance.value;
  if (!i) return;
  try {
    const parsed = JSON.parse(argsText.value || "{}") as unknown;
    if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) throw new Error();
    argsInvalid.value = false;
    editor.apply(
      (c) => setArgs(c, i.id, parsed as Record<string, unknown>),
      `Set the args of ${i.id}`,
    );
  } catch {
    argsInvalid.value = true;
  }
}

function removeSelectedInstance(): void {
  editor.removeSelection();
}

function acceptSuggestion(k: number): void {
  const s = instanceSuggestions.value[k];
  if (!s || !doc.value) return;
  const result = connect(doc.value, editor.inventories, editor.kinds, s.a, s.b);
  if (result.ok) editor.apply(() => result.composition, `Join ${result.join}`);
}

// --- join ------------------------------------------------------------------------

const join = computed(() =>
  selection.value?.type === "join"
    ? editor.joins.find((j) => j.id === selection.value?.id)
    : undefined,
);
const joinName = ref("");
watch(join, (j) => (joinName.value = j?.id ?? ""), { immediate: true });

function renameSelectedJoin(): void {
  const j = join.value;
  if (!j || j.index === null || !isId(joinName.value) || joinName.value === j.id) return;
  const id = joinName.value;
  editor.apply((c) => renameJoin(c, j.index as number, id), `Rename join ${j.id} to ${id}`);
  editor.select({ type: "join", id });
}

function setJoinKeep(value: string): void {
  const j = join.value;
  if (!j) return;
  if (j.index === null) {
    editor.apply(
      (c) => {
        const next = makeExplicit(c, editor.inventories, editor.kinds, j.id);
        return setKeep(next, (next.joins?.length ?? 1) - 1, value || null);
      },
      `Keep ${value || "the first"} in ${j.id}`,
    );
  } else {
    editor.apply(
      (c) => setKeep(c, j.index as number, value || null),
      `Keep ${value || "the first"} in ${j.id}`,
    );
  }
}

function removeMember(k: number): void {
  const j = join.value;
  const member = j?.members[k];
  if (!member) return;
  editor.apply(
    (c) => disconnect(c, editor.inventories, editor.kinds, member),
    `Disconnect ${formatMember(member)} from ${j?.id}`,
  );
  if (j && j.members.length <= 2) editor.select(null);
}

function removeSelectedJoin(): void {
  editor.removeSelection();
}

// --- compartment -----------------------------------------------------------------

const compartment = computed(() =>
  selection.value?.type === "compartment"
    ? editor.volumes.find((v) => v.id === selection.value?.id)
    : undefined,
);
const compartmentInfo = computed(() =>
  editor.flat?.compartments.find((c) => c.id === compartment.value?.id),
);
const sizeText = computed(() => {
  const info = compartmentInfo.value;
  if (!info || info.size === null) return "calculated";
  return `${Number(info.size.toPrecision(4))} ${info.units ?? ""}`;
});
const mappedTo = computed({
  get: () => {
    const value = doc.value?.mapping?.[compartment.value?.id ?? ""];
    return value === undefined
      ? "__unmapped"
      : value === null
        ? "__none"
        : Array.isArray(value)
          ? "__parts"
          : value;
  },
  set: (value: string) => {
    const c = compartment.value;
    if (!c) return;
    if (value === "__parts") {
      // the parts the service suggests, the sum of a rule, or none yet
      const suggested = editor.mappingSuggestions[c.id];
      setParts(Array.isArray(suggested) ? suggested : []);
      return;
    }
    const phase = value === "__unmapped" ? undefined : value === "__none" ? null : value;
    const where = phase === undefined ? "unmapped" : phase === null ? "no phase volume" : phase;
    editor.apply((d) => setMapping(d, c.id, phase), `Map ${c.id} to ${where}`);
  },
});
/** the compartments a subdivided volume consists of */
const parts = computed(() => {
  const value = doc.value?.mapping?.[compartment.value?.id ?? ""];
  return Array.isArray(value) ? value : null;
});
const partChoices = computed(() =>
  editor.volumes.map((v) => v.id).filter((id) => id !== compartment.value?.id),
);
function setParts(next: string[]): void {
  const c = compartment.value;
  if (!c) return;
  // a volume without parts yet is subdivided once the first part is chosen
  editor.apply(
    (d) => setMapping(d, c.id, next),
    next.length ? `Subdivide ${c.id} into ${next.join(" + ")}` : `Subdivide ${c.id}`,
  );
}
function togglePart(part: string): void {
  const current = parts.value ?? [];
  setParts(current.includes(part) ? current.filter((p) => p !== part) : [...current, part]);
}
const compartmentSuggestion = computed(() => {
  const c = compartment.value;
  if (!c || doc.value?.mapping?.[c.id] !== undefined) return null;
  return editor.mappingSuggestions[c.id] ?? null;
});
function acceptMapping(): void {
  const c = compartment.value;
  const target = compartmentSuggestion.value;
  if (!c || target === null) return;
  const where = Array.isArray(target) ? target.join(" + ") : target;
  editor.apply((d) => setMapping(d, c.id, target), `Map ${c.id} to ${where}`);
}
const compartmentSpecies = computed(() => editor.species[compartment.value?.id ?? ""] ?? []);

// --- phase -----------------------------------------------------------------------

const phase = computed(() =>
  selection.value?.type === "phase"
    ? editor.phases.find((p) => p.id === selection.value?.id)
    : undefined,
);
const ownPhase = computed(() => doc.value?.phases?.find((p) => p.id === phase.value?.id));
const phaseMapped = computed(() =>
  Object.entries(doc.value?.mapping ?? {})
    .filter(([, p]) => p === phase.value?.id)
    .map(([c]) => c),
);

function patchPhase(patch: {
  id?: string;
  phase_key?: string;
  fraction?: string;
  name?: string;
  value?: number;
  part_of?: string;
  states?: Record<string, string>;
}): void {
  const p = ownPhase.value;
  if (!p) return;
  if (patch.id !== undefined && (!isId(patch.id) || editor.phases.some((x) => x.id === patch.id)))
    return;
  editor.apply((c) => updatePhase(c, p.id, patch), `Change phase ${p.id}`);
  if (patch.id) editor.select({ type: "phase", id: patch.id });
}

/** the symbols a state of the cells can be: what the flat model calculates or holds */
const stateSymbols = computed(() =>
  [
    ...(editor.flat?.parameters ?? []).map((p) => p.id),
    ...(editor.flat?.species ?? []).map((s) => s.id),
  ].sort((a, b) => a.localeCompare(b)),
);

function setState(key: string, symbol: string): void {
  const p = ownPhase.value;
  if (!p || (symbol && !isId(symbol))) return;
  patchPhase({ states: { ...p.states, [key]: symbol } });
}

const phaseParts = computed(() =>
  (doc.value?.phases ?? []).filter((p) => p.part_of === phase.value?.id).map((p) => p.id),
);
const phaseShare = computed(() => {
  const share = phaseValues(doc.value?.phases ?? [])[phase.value?.id ?? ""];
  return share === undefined ? null : `${Number((share * 100).toPrecision(3))} %`;
});

function removeSelectedPhase(): void {
  editor.removeSelection();
}

// --- field -----------------------------------------------------------------------

const field = computed(() =>
  selection.value?.type === "field"
    ? doc.value?.fields?.find((f) => f.id === selection.value?.id)
    : undefined,
);
const fieldMessages = computed(() =>
  editor.messages.filter((m) => field.value && m.target === field.value.id),
);
/** the inputs a field can set, by instance, which the field does not set yet */
const freeTargets = computed(() =>
  Object.entries(editor.targets)
    .map(([instance, targets]) => ({
      instance,
      targets: targets.filter((t) => !field.value?.targets.includes(t.id)),
    }))
    .filter((g) => g.targets.length > 0),
);
const targetInfo = computed(() => {
  const result: Record<string, Target & { instance: string }> = {};
  for (const [instance, targets] of Object.entries(editor.targets))
    for (const t of targets) result[t.id] = { ...t, instance };
  return result;
});
const units = computed(() =>
  [...new Set(Object.values(editor.targets).flatMap((ts) => ts.map((t) => t.units ?? "")))]
    .filter(Boolean)
    .sort(),
);
const boundElsewhere = computed(() => {
  const result: Record<string, string> = {};
  for (const f of doc.value?.fields ?? [])
    if (f.id !== field.value?.id) for (const t of f.targets) result[t] = f.id;
  return result;
});

function patchField(patch: Partial<Record<keyof Field, unknown>>): void {
  const f = field.value;
  if (!f) return;
  if (
    patch.id !== undefined &&
    (typeof patch.id !== "string" ||
      !isId(patch.id) ||
      (doc.value?.fields ?? []).some((x) => x.id === patch.id))
  )
    return;
  editor.apply((c) => updateField(c, f.id, patch), `Change field ${f.id}`);
  if (typeof patch.id === "string") editor.select({ type: "field", id: patch.id });
}

function numberOf(event: Event): number | undefined {
  const text = (event.target as HTMLInputElement).value.trim();
  return text === "" ? undefined : Number(text);
}

function addTarget(event: Event): void {
  const select = event.target as HTMLSelectElement;
  const target = select.value;
  const f = field.value;
  select.value = "";
  if (!f || !target) return;
  editor.apply((c) => bindField(c, f.id, target), `Set ${target} from field ${f.id}`);
}

function removeTarget(target: string): void {
  const f = field.value;
  if (!f) return;
  editor.apply((c) => unbindField(c, f.id, target), `Unset ${target} from field ${f.id}`);
}

function removeSelectedField(): void {
  editor.removeSelection();
}

const counts = computed(() => ({
  instances: doc.value?.instances.length ?? 0,
  joins: editor.joins.filter((j) => !j.automatic).length,
  automatic: editor.joins.filter((j) => j.automatic).length,
  volumes: editor.volumes.length,
  unmapped: editor.volumes.filter((v) => doc.value?.mapping?.[v.id] === undefined).length,
  phases: editor.phases.length,
  fields: doc.value?.fields?.length ?? 0,
}));
</script>

<template>
  <aside class="insp">
    <!-- library model -->
    <template v-if="libraryModel">
      <h5 class="section-title">Library model</h5>
      <div class="head">
        <span class="dot" :style="{ background: KIND_COLOR[libraryModel.kind] }" />
        <b>{{ libraryModel.name }}</b>
        <span class="badge" :style="{ color: KIND_COLOR[libraryModel.kind] }">{{
          libraryModel.kind
        }}</span>
      </div>
      <p class="desc mono muted">{{ libraryModel.id }}</p>
      <p class="desc">{{ libraryModel.description }}</p>
      <p class="desc muted">
        {{ KINDS.find((k) => k.id === libraryModel?.kind)?.description }}
      </p>
      <div class="actions">
        <button class="btn primary" :disabled="!editor.doc" @click="addLibraryModel">
          <PhPlus :size="13" /> Add
        </button>
        <button class="btn" @click="editor.inspect({ type: 'library', id: libraryModel.id })">
          <PhFunction :size="13" weight="bold" /> Equations
        </button>
      </div>
      <p v-if="libraryError" class="warn-text desc">{{ libraryError }}</p>
      <p v-else-if="!libraryInfo" class="desc muted">Loading the model information</p>
      <template v-else>
        <h5 class="section-title">SBML</h5>
        <div class="kv">
          <span>Id</span><span class="mono">{{ libraryInfo.sbml.id }}</span>
        </div>
        <div v-if="libraryInfo.sbml.name" class="kv">
          <span>Name</span><span class="value">{{ libraryInfo.sbml.name }}</span>
        </div>
        <div class="kv">
          <span>Level</span
          ><span class="mono">L{{ libraryInfo.sbml.level }}V{{ libraryInfo.sbml.version }}</span>
        </div>
        <div v-if="creators.length" class="kv">
          <span>Creators</span><span class="value">{{ creators.join(", ") }}</span>
        </div>
        <div class="kv">
          <span>Created</span><span class="mono">{{ date(libraryInfo.sbml.created) }}</span>
        </div>
        <div class="kv">
          <span>Units</span
          ><span class="mono"
            >{{ libraryInfo.units.time ?? "-" }} · {{ libraryInfo.units.substance ?? "-" }} ·
            {{ libraryInfo.units.volume ?? "-" }}</span
          >
        </div>
        <h5 class="section-title">Content</h5>
        <div class="counts">
          <div v-for="[key, label] in COUNT_LABELS" :key="key" class="cell">
            <b class="mono">{{ libraryInfo.counts[key] }}</b>
            <span class="muted">{{ label }}</span>
          </div>
        </div>
        <template v-if="Object.keys(libraryModel.parameters).length > 0">
          <h5 class="section-title">Arguments</h5>
          <p v-for="(text, name) in libraryModel.parameters" :key="name" class="desc muted">
            <span class="mono">{{ name }}</span>: {{ text }}
          </p>
        </template>
        <template v-if="notesHtml">
          <button class="section-title toggle" @click="notesOpen = !notesOpen">
            <component :is="notesOpen ? PhCaretDown : PhCaretRight" :size="11" /> Notes
          </button>
          <div v-if="notesOpen" class="notes-html" v-html="notesHtml" />
        </template>
      </template>
    </template>

    <!-- instance -->
    <template v-else-if="instance">
      <h5 class="section-title">Instance</h5>
      <div class="head">
        <span class="dot" :style="{ background: KIND_COLOR[entry?.kind ?? ''] }" />
        <b class="mono">{{ instance.id }}</b>
        <span class="badge">{{ entry?.kind ?? "unknown" }}</span>
      </div>
      <p class="desc muted">{{ entry?.description ?? "The model is not in the library." }}</p>
      <div class="kv">
        <span>Model</span><span class="mono">{{ instance.model }}</span>
      </div>
      <div class="kv">
        <span>Compartments</span><span class="mono">{{ portCounts.compartment ?? 0 }}</span>
      </div>
      <div class="kv">
        <span>Species</span><span class="mono">{{ portCounts.species ?? 0 }}</span>
      </div>
      <div class="kv">
        <span>Inputs</span><span class="mono">{{ portCounts.input ?? 0 }}</span>
      </div>
      <div class="kv">
        <span>Outputs</span><span class="mono">{{ portCounts.output ?? 0 }}</span>
      </div>
      <p v-if="editor.instanceErrors[instance.id]" class="warn-text">
        {{ editor.instanceErrors[instance.id]?.message }}
      </p>
      <template v-if="entry && Object.keys(entry.parameters).length > 0">
        <h5 class="section-title">Arguments</h5>
        <p v-for="(text, name) in entry.parameters" :key="name" class="desc muted">
          <span class="mono">{{ name }}</span>: {{ text }}
        </p>
        <textarea
          v-model="argsText"
          class="field mono"
          :class="{ invalid: argsInvalid }"
          spellcheck="false"
          aria-label="Arguments as JSON"
          @blur="applyArgs"
        />
      </template>
      <template v-if="instanceSuggestions.length > 0">
        <h5 class="section-title">Suggested joins</h5>
        <div v-for="(s, k) in instanceSuggestions" :key="k" class="suggestion">
          <span class="mono">{{ formatMember(s.a) }} = {{ formatMember(s.b) }}</span>
          <button class="btn icon ghost" title="Join" @click="acceptSuggestion(k)">
            <PhPlus :size="12" />
          </button>
        </div>
      </template>
      <h5 class="section-title">Comp</h5>
      <p class="desc muted">
        A <span class="mono">ModelDefinition {{ instance.id }}__model</span> and a
        <span class="mono">Submodel {{ instance.id }}</span
        >; the elements it does not join keep their ids in the flat model.
      </p>
      <button class="btn wide" @click="editor.inspect({ type: 'instance', id: instance.id })">
        <PhFunction :size="13" weight="bold" /> Equations
      </button>
      <button class="btn danger wide" @click="removeSelectedInstance">
        <PhTrash :size="13" /> Remove the instance <kbd>Del</kbd>
      </button>
    </template>

    <!-- join -->
    <template v-else-if="join">
      <h5 class="section-title">{{ join.automatic ? "Automatic join" : "Join" }}</h5>
      <label class="row">
        <span class="muted">Id in the flat model</span>
        <input
          v-model="joinName"
          class="field mono"
          :class="{ invalid: !isId(joinName) }"
          :disabled="join.automatic"
          @change="renameSelectedJoin"
        />
      </label>
      <label class="row">
        <span class="muted">Definition from</span>
        <select
          class="field mono"
          :value="join.keep ?? ''"
          @change="setJoinKeep(($event.target as HTMLSelectElement).value)"
        >
          <option value="">first instance</option>
          <option v-for="m in join.members" :key="m.instance" :value="m.instance">
            {{ m.instance }}
          </option>
        </select>
      </label>
      <h5 class="section-title">Members</h5>
      <div v-for="(m, k) in join.members" :key="formatMember(m)" class="member">
        <span class="dot" :style="{ background: KIND_COLOR[editor.kinds[m.instance] ?? ''] }" />
        <span class="mono">{{ formatMember(m) }}</span>
        <span v-if="m.instance === (join.keep ?? join.members[0]?.instance)" class="badge"
          >definition</span
        >
        <span class="fill" />
        <button class="btn icon ghost" title="Take out of the join" @click="removeMember(k)">
          <PhLinkBreak :size="12" />
        </button>
      </div>
      <h5 class="section-title">Comp</h5>
      <p class="desc muted">
        An element <span class="mono">{{ join.id }}</span> of the composed model,
        <span class="mono">replacedBy {{ join.keep ?? join.members[0]?.instance }}</span
        >; <span class="mono">replacedElement</span> of the other members, whose rules and initial
        assignments of the element are <span class="mono">deletion</span>s.
      </p>
      <p v-if="join.automatic" class="desc muted">
        No join of the composition names it: the instances share the id. Changing the kept
        definition makes it explicit.
      </p>
      <button v-else class="btn danger wide" @click="removeSelectedJoin">
        <PhTrash :size="13" /> Remove the join
      </button>
    </template>

    <!-- compartment -->
    <template v-else-if="compartment">
      <h5 class="section-title">Compartment</h5>
      <div class="head">
        <b class="mono">{{ compartment.id }}</b>
      </div>
      <div class="kv">
        <span>Size</span><span class="mono">{{ sizeText }}</span>
      </div>
      <div v-if="compartmentInfo?.calculated" class="kv">
        <span>Set by</span><span class="mono">{{ compartmentInfo.calculated }}</span>
      </div>
      <label class="row">
        <span class="muted">Phase</span>
        <select v-model="mappedTo" class="field mono">
          <option value="__unmapped">unmapped</option>
          <option value="__none">no phase volume (null)</option>
          <option value="__parts">subdivided into parts</option>
          <option v-for="p in editor.phases" :key="p.id" :value="p.id">
            {{ p.id }} ({{ p.phase_key ?? "group" }})
          </option>
        </select>
      </label>
      <p v-if="compartmentSuggestion" class="desc muted">
        Its name and annotations suggest
        <span class="mono">{{
          Array.isArray(compartmentSuggestion)
            ? compartmentSuggestion.join(" + ")
            : compartmentSuggestion
        }}</span>.
        <button class="btn ghost" @click="acceptMapping">Map</button>
      </p>
      <template v-if="parts">
        <h5 class="section-title">Parts</h5>
        <p class="desc muted">
          The volume is the sum of its parts, which carry the phases: it is no phase volume itself.
        </p>
        <label v-for="id in partChoices" :key="id" class="check">
          <input type="checkbox" :checked="parts.includes(id)" @change="togglePart(id)" />
          <span class="mono">{{ id }}</span>
        </label>
      </template>
      <h5 class="section-title">From</h5>
      <div v-for="m in compartment.members" :key="formatMember(m)" class="member">
        <span class="dot" :style="{ background: KIND_COLOR[editor.kinds[m.instance] ?? ''] }" />
        <span class="mono">{{ formatMember(m) }}</span>
      </div>
      <h5 class="section-title">Species</h5>
      <p v-if="compartmentSpecies.length === 0" class="desc muted">No species is in it.</p>
      <div
        v-for="s in compartmentSpecies"
        :key="s.id"
        class="member"
        :title="`from ${s.instances.join(', ')}`"
      >
        <span
          v-for="i in s.instances"
          :key="i"
          class="dot"
          :style="{ background: KIND_COLOR[editor.kinds[i] ?? ''] }"
        />
        <span class="mono">{{ s.id }}</span>
        <span v-if="s.name" class="muted sname">{{ s.name }}</span>
      </div>
    </template>

    <!-- phase -->
    <template v-else-if="phase">
      <h5 class="section-title">Phase</h5>
      <div class="head">
        <span class="swatch" :style="{ background: editor.colorOf(phase.phase_key) }" />
        <b class="mono">{{ phase.id }}</b>
        <span v-if="!ownPhase" class="badge">from the source</span>
      </div>
      <template v-if="ownPhase">
        <label class="row">
          <span class="muted">Id</span>
          <input
            class="field mono"
            :value="ownPhase.id"
            @change="patchPhase({ id: ($event.target as HTMLInputElement).value })"
          />
        </label>
        <label class="row">
          <span class="muted">Phase key</span>
          <select
            class="field mono"
            :value="ownPhase.phase_key"
            @change="patchPhase({ phase_key: ($event.target as HTMLSelectElement).value })"
          >
            <option v-for="k in editor.catalog" :key="k.key" :value="k.key">{{ k.key }}</option>
            <option
              v-if="!editor.catalog.some((k) => k.key === ownPhase?.phase_key)"
              :value="ownPhase.phase_key"
            >
              {{ ownPhase.phase_key }}
            </option>
          </select>
        </label>
        <label class="row">
          <span class="muted" title="The predefined fraction of the voxel, its parts included"
            >Voxel fraction</span
          >
          <input
            class="field mono"
            type="number"
            min="0"
            max="1"
            step="0.01"
            :value="ownPhase.value ?? ''"
            placeholder="from the model"
            @change="
              patchPhase({
                value:
                  ($event.target as HTMLInputElement).value === ''
                    ? Number.NaN
                    : Number(($event.target as HTMLInputElement).value),
              })
            "
          />
        </label>
        <label class="row">
          <span class="muted" title="The phase this one takes its volume from">Part of</span>
          <select
            class="field mono"
            :value="ownPhase.part_of ?? ''"
            @change="patchPhase({ part_of: ($event.target as HTMLSelectElement).value })"
          >
            <option value="">no other phase</option>
            <option
              v-for="p in (doc?.phases ?? []).filter((x) => x.id !== ownPhase?.id)"
              :key="p.id"
              :value="p.id"
            >
              {{ p.id }}
            </option>
          </select>
        </label>
        <p v-if="phaseShare !== null" class="desc muted">
          {{ phaseShare }} of the voxel<template v-if="phaseParts.length">
            without its parts {{ phaseParts.join(", ") }}</template
          >.
        </p>
        <label class="row">
          <span class="muted">Fraction symbol</span>
          <input
            class="field mono"
            :value="ownPhase.fraction ?? ''"
            placeholder="f_voxel_..."
            @change="patchPhase({ fraction: ($event.target as HTMLInputElement).value })"
          />
        </label>
        <label class="row">
          <span class="muted">Name</span>
          <input
            class="field"
            :value="ownPhase.name ?? ''"
            @change="patchPhase({ name: ($event.target as HTMLInputElement).value })"
          />
        </label>
        <h5 class="section-title">States of the cells</h5>
        <p class="desc muted">
          The symbol of the model which is the fraction of the phase in a state, between 0 and 1.
          What is in no state is healthy.
        </p>
        <label v-for="s in editor.cellStates" :key="s.key" class="row" :title="s.description">
          <span class="muted state"><i :style="{ background: s.color }" />{{ s.key }}</span>
          <input
            class="field mono"
            list="state-symbols"
            :value="ownPhase.states?.[s.key] ?? ''"
            placeholder="no symbol"
            @change="setState(s.key, ($event.target as HTMLInputElement).value.trim())"
          />
        </label>
        <datalist id="state-symbols">
          <option v-for="id in stateSymbols" :key="id" :value="id" />
        </datalist>
      </template>
      <template v-else>
        <div class="kv">
          <span>Phase key</span><span class="mono">{{ phase.phase_key ?? "group" }}</span>
        </div>
        <div class="kv">
          <span>Fraction</span><span class="mono">{{ phase.fraction ?? "-" }}</span>
        </div>
        <div v-if="phase.parent" class="kv">
          <span>In</span><span class="mono">{{ phase.parent }}</span>
        </div>
        <div v-for="(symbol, key) in phase.states ?? {}" :key="key" class="kv">
          <span>{{ key }}</span><span class="mono">{{ symbol }}</span>
        </div>
        <p class="desc muted">
          A pool of <span class="mono">{{ doc?.phase_source }}</span>.
        </p>
      </template>
      <p class="desc muted">
        {{ editor.catalog.find((k) => k.key === phase?.phase_key)?.description }}
      </p>
      <h5 class="section-title">Compartments</h5>
      <p v-if="phaseMapped.length === 0" class="desc muted">No compartment is mapped onto it.</p>
      <div v-for="c in phaseMapped" :key="c" class="member">
        <span class="mono">{{ c }}</span>
      </div>
      <button v-if="ownPhase" class="btn danger wide" @click="removeSelectedPhase">
        <PhTrash :size="13" /> Remove the phase
      </button>
    </template>

    <!-- field -->
    <template v-else-if="field">
      <h5 class="section-title">Field</h5>
      <div class="head">
        <PhWaveform :size="14" weight="bold" class="field-icon" />
        <b class="mono">{{ field.id }}</b>
        <span v-if="field.unit" class="badge mono unit">{{ field.unit }}</span>
      </div>
      <p class="desc muted">
        External numerical information of the voxel, which a study supplies for every voxel. It sets
        its inputs once, at the start of a simulation.
      </p>
      <label class="row">
        <span class="muted">Id</span>
        <input
          class="field mono"
          :value="field.id"
          @change="patchField({ id: ($event.target as HTMLInputElement).value })"
        />
      </label>
      <label class="row">
        <span class="muted">Name</span>
        <input
          class="field"
          :value="field.name ?? ''"
          @change="patchField({ name: ($event.target as HTMLInputElement).value })"
        />
      </label>
      <label class="row">
        <span class="muted">Description</span>
        <textarea
          class="field"
          :value="field.description ?? ''"
          @change="patchField({ description: ($event.target as HTMLTextAreaElement).value })"
        />
      </label>
      <label class="row">
        <span class="muted">Unit (SBML unit id)</span>
        <input
          class="field mono"
          list="field-units"
          :value="field.unit ?? ''"
          @change="patchField({ unit: ($event.target as HTMLInputElement).value.trim() })"
        />
        <datalist id="field-units">
          <option v-for="u in units" :key="u" :value="u" />
        </datalist>
      </label>
      <div class="numbers">
        <label class="row">
          <span class="muted">Min</span>
          <input
            class="field mono"
            type="number"
            step="any"
            :value="field.min ?? ''"
            @change="patchField({ min: numberOf($event) })"
          />
        </label>
        <label class="row">
          <span class="muted">Default</span>
          <input
            class="field mono"
            type="number"
            step="any"
            :value="field.default ?? ''"
            @change="patchField({ default: numberOf($event) })"
          />
        </label>
        <label class="row">
          <span class="muted">Max</span>
          <input
            class="field mono"
            type="number"
            step="any"
            :value="field.max ?? ''"
            @change="patchField({ max: numberOf($event) })"
          />
        </label>
      </div>
      <p v-for="m in fieldMessages" :key="m.code + m.message" :class="`${m.level}-text desc`">
        {{ m.message }}
      </p>
      <h5 class="section-title">Sets</h5>
      <p v-if="field.targets.length === 0" class="desc muted">
        No input yet. Drag from the field to an input, or pick one below.
      </p>
      <div v-for="t in field.targets" :key="t" class="member">
        <PortShape v-if="targetInfo[t]" :kind="targetInfo[t]!.kind" />
        <span class="mono">{{ t }}</span>
        <span class="muted mono small">{{ targetInfo[t]?.instance ?? "not in the model" }}</span>
        <span class="fill" />
        <span class="muted mono small">{{ targetInfo[t]?.units ?? "" }}</span>
        <button class="btn icon ghost" :title="`Unset ${t}`" @click="removeTarget(t)">
          <PhLinkBreak :size="12" />
        </button>
      </div>
      <select class="field mono add-target" aria-label="Add an input" @change="addTarget">
        <option value="">add an input...</option>
        <optgroup v-for="g in freeTargets" :key="g.instance" :label="g.instance">
          <option v-for="t in g.targets" :key="t.id" :value="t.id">
            {{ t.id }}{{ t.units ? ` [${t.units}]` : ""
            }}{{ boundElsewhere[t.id] ? ` (from ${boundElsewhere[t.id]})` : "" }}
          </option>
        </optgroup>
      </select>
      <button class="btn danger wide" @click="removeSelectedField">
        <PhTrash :size="13" /> Remove the field
      </button>
    </template>

    <!-- composition -->
    <template v-else-if="doc">
      <h5 class="section-title">Composition</h5>
      <label class="row">
        <span class="muted">Id</span>
        <input
          class="field mono"
          :value="doc.id"
          @change="setDocField('id', ($event.target as HTMLInputElement).value)"
        />
      </label>
      <label class="row">
        <span class="muted">Name</span>
        <input
          class="field"
          :value="doc.name ?? ''"
          @change="setDocField('name', ($event.target as HTMLInputElement).value)"
        />
      </label>
      <label class="row">
        <span class="muted">Automatic joins</span>
        <select
          class="field"
          :value="doc.auto_join ?? 'equal'"
          @change="
            editor.apply(
              (c) => ({
                ...c,
                auto_join: ($event.target as HTMLSelectElement).value as 'equal' | 'first',
              }),
              'Change the automatic joins',
            )
          "
        >
          <option value="equal">equal definitions only</option>
          <option value="first">keep the first definition</option>
        </select>
      </label>
      <div class="kv">
        <span>Instances</span><span class="mono">{{ counts.instances }}</span>
      </div>
      <div class="kv">
        <span>Joins</span
        ><span class="mono">{{ counts.joins }} + {{ counts.automatic }} automatic</span>
      </div>
      <div class="kv">
        <span>Volumes</span><span class="mono">{{ counts.volumes }}</span>
      </div>
      <div class="kv">
        <span>Unmapped</span
        ><span class="mono" :class="{ 'warn-text': counts.unmapped }">{{ counts.unmapped }}</span>
      </div>
      <div class="kv">
        <span>Phases</span><span class="mono">{{ counts.phases }}</span>
      </div>
      <div class="kv">
        <span>Fields</span><span class="mono">{{ counts.fields }}</span>
      </div>
      <div v-if="doc.phase_source" class="kv">
        <span>Phase source</span><span class="mono">{{ doc.phase_source }}</span>
      </div>
      <h5 class="section-title">Notes</h5>
      <textarea
        class="field notes"
        :value="doc.notes ?? ''"
        @change="setDocField('notes', ($event.target as HTMLTextAreaElement).value)"
      />
    </template>
  </aside>
</template>

<style scoped>
.insp {
  width: 300px;
  padding: 0 10px 12px;
  overflow-y: auto;
  background: var(--panel);
}

.head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 2px 2px 6px;
}

.head b {
  font-size: 13px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex: none;
}

.desc {
  margin: 4px 2px 8px;
  font-size: 11px;
}

.row {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin: 8px 2px;
}

.state {
  display: flex;
  align-items: center;
  gap: 6px;
}

.state i {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex: none;
}

.member,
.suggestion {
  display: flex;
  align-items: center;
  gap: 7px;
  min-height: 26px;
  padding: 0 4px;
  border-bottom: 1px solid var(--line);
}

.member.clickable {
  cursor: pointer;
}

.member.clickable:hover {
  background: var(--raised);
}

.suggestion span {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.fill {
  flex: 1;
}

.wide {
  width: 100%;
  justify-content: center;
  margin-top: 14px;
}

.warn-text {
  color: var(--warn);
}

.actions {
  display: flex;
  gap: 6px;
  margin: 8px 2px;
}

.kv .value {
  max-width: 180px;
  overflow: hidden;
  text-align: right;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.counts {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 4px;
}

.counts .cell {
  display: flex;
  align-items: baseline;
  gap: 6px;
  padding: 4px 6px;
  border-radius: var(--radius);
  background: var(--raised);
  font-size: 11px;
}

.counts .cell b {
  font-size: 13px;
}

.toggle {
  display: flex;
  align-items: center;
  gap: 4px;
  width: 100%;
  border: 0;
  background: transparent;
  cursor: pointer;
}

.notes-html {
  max-height: 420px;
  padding: 6px 8px;
  overflow-y: auto;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  font-size: 11px;
  line-height: 1.45;
}

.notes-html :deep(h1),
.notes-html :deep(h2),
.notes-html :deep(h3) {
  margin: 8px 0 4px;
  font-size: 12px;
}

.notes-html :deep(p) {
  margin: 4px 0;
}

.notes-html :deep(ul) {
  padding-left: 16px;
}

.notes-html :deep(code) {
  font-family: var(--font-mono);
}

.notes-html :deep(a) {
  color: var(--port-species);
}

.numbers {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 6px;
}

.numbers .row {
  margin: 4px 2px;
}

.badge.unit {
  text-transform: none;
}

.field-icon {
  color: var(--field);
}

.small {
  font-size: 10px;
}

.add-target {
  width: 100%;
  margin-top: 8px;
}

.error-text {
  color: var(--error);
}

.notes {
  min-height: 140px;
}

.check {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 2px 0;
  cursor: pointer;
}

.sname {
  overflow: hidden;
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
