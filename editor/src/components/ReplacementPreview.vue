<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { PhX } from "@phosphor-icons/vue";
import { useEditor } from "../store/editor";
import { formatMember, joinOf, resolveJoins } from "../model/composition";
import { equationChanges, replacementRows } from "../model/replacements";
import { joinable } from "../model/ui";
import type { BuildResult, Join } from "../api/types";

const editor = useEditor();
const { id, candidate } = editor.review!;
const dialog = ref<HTMLDialogElement>();
const proposal = candidate.joins!.find((j) => j.id === id)!;
const original = resolveJoins(candidate, editor.inventories, editor.kinds);
const base = original.find((j) => j.id === id)!;
const first = base.members[0]!;
const kept = base.members.find((m) => m.instance === base.keep)?.instance ?? first.instance;
const keep = ref(kept);
const mode = ref(proposal.replacement ?? "auto");
// Opening the review also lets a draft recover from a removed member or a stale factor.
const initialFactors = Object.fromEntries(
  Object.entries(proposal.conversion_factors ?? {}).filter(
    ([key]) => key !== kept && base.members.some((m) => m.instance === key),
  ),
);
const factors = ref<Record<string, number>>({ ...initialFactors });
const members = ref([...base.members]);
const extra = computed(() => {
  const kind = editor.inventories[first.instance]?.ports.find((p) => p.id === first.element)?.kind;
  if (!kind) return [];
  return candidate.instances
    .filter((i) => !members.value.some((m) => m.instance === i.id))
    .flatMap((i) =>
      (editor.inventories[i.id]?.ports ?? [])
        .filter((p) => joinable(kind, p.kind))
        .map((p) => ({ instance: i.id, element: p.id })),
    )
    .filter((m) => !joinOf(original, m));
});
function append(event: Event) {
  const el = event.target as HTMLSelectElement;
  const item = extra.value.find((m) => formatMember(m) === el.value);
  if (item) members.value.push(item);
  el.value = "";
}
function removeExtra(instance: string) {
  members.value = members.value.filter((m) => m.instance !== instance);
  delete factors.value[instance];
  if (keep.value === instance) keep.value = kept;
}
watch(
  keep,
  (value) => {
    factors.value = value === kept ? { ...initialFactors } : {};
  },
  { flush: "sync" },
);
const draft = computed<Join>(() => ({
  id,
  members: members.value.map(formatMember),
  keep: keep.value,
  ...(mode.value !== "auto" ? { replacement: mode.value } : {}),
  ...(Object.keys(factors.value).length ? { conversion_factors: { ...factors.value } } : {}),
}));
const result = computed(() => ({
  ...candidate,
  joins: candidate.joins!.map((j) => (j.id === id ? draft.value : j)),
}));
const rows = computed(() =>
  replacementRows(
    { ...base, members: members.value, keep: keep.value },
    draft.value,
    editor.inventories,
  ),
);
const forced = computed(() =>
  ["reaction", "functionDefinition"].includes(
    editor.inventories[first.instance]?.ports.find((p) => p.id === first.element)?.kind ?? "",
  ),
);
const blocked = computed(() => rows.value.some((row) => row.blocked));
const pending = ref(false);
const report = ref<BuildResult>();
const failure = ref("");
const changes = computed(() =>
  editor.flat && report.value?.flat ? equationChanges(editor.flat, report.value.flat) : [],
);
const errors = computed(() => report.value?.messages.filter((m) => m.level === "error") ?? []);
// Other unresolved joins must not prevent repairing this one in a draft.
const independentErrors = computed(
  () =>
    errors.value.length > 0 &&
    errors.value.every(
      (m) =>
        m.target &&
        m.target !== id &&
        ["differs", "conversion-factor", "unit-mismatch"].includes(m.code),
    ),
);
const canApply = computed(
  () =>
    !blocked.value &&
    !pending.value &&
    (!!report.value?.flat || independentErrors.value) &&
    !errors.value.some((m) => m.code === "flat-sbml"),
);
watch(
  [result, blocked],
  ([doc, invalid], _, cleanup) => {
    report.value = undefined;
    failure.value = "";
    pending.value = !invalid;
    if (invalid) return;
    let live = true;
    const timer = setTimeout(async () => {
      try {
        const data = await editor.previewReplacement(doc);
        if (live) report.value = data;
      } catch (e) {
        if (live) failure.value = String(e);
      } finally {
        if (live) pending.value = false;
      }
    }, 160);
    cleanup(() => {
      live = false;
      clearTimeout(timer);
    });
  },
  { immediate: true },
);
function factor(instance: string, event: Event) {
  const input = event.target as HTMLInputElement;
  if (!input.value && !input.validity.badInput) delete factors.value[instance];
  else factors.value[instance] = input.valueAsNumber;
}
function accept() {
  if (!canApply.value) return;
  editor.apply(() => result.value, "Connect " + id);
  editor.select({ type: "join", id });
  dialog.value?.close();
}
onMounted(() => dialog.value?.showModal());
</script>
<template>
  <dialog ref="dialog" aria-labelledby="review-title" @close="editor.review = null">
    <header>
      <h2 id="review-title">Preview replacement</h2>
      <strong class="mono">{{ id }}</strong>
      <button class="btn icon" aria-label="Close preview" @click="dialog?.close()"><PhX /></button>
    </header>
    <div class="body">
      <section class="settings">
        <label
          >Definition from<select v-model="keep" class="field mono" name="join-definition">
            <option v-for="m in members" :key="m.instance" :value="m.instance">
              {{ formatMember(m) }}
            </option>
          </select></label
        >
        <label
          >SBML comp<select class="field" v-model="mode" :name="'replacement-' + id">
            <option value="auto">Auto · {{ forced ? "replacedBy" : "replacedElement" }}</option>
            <option value="replacedElement" :disabled="forced">Top replaces members</option>
            <option value="replacedBy">Member replaces top</option>
          </select></label
        >
      </section>
      <div v-for="(row, i) in rows" :key="row.ref" class="member" :class="{ kept: row.retained }">
        <div class="title">
          <b>{{ row.retained ? "Keep" : "Replace" }}</b><strong class="mono">{{ row.ref }}</strong>
          <span class="unit mono">{{ row.unit }}</span>
          <span v-if="row.status" :class="row.blocked ? 'error' : 'warn'">{{ row.status }}</span>
          <button
            class="btn icon"
            v-if="i >= base.members.length"
            :aria-label="'Remove ' + row.ref"
            @click="removeExtra(row.instance)"
          >
            <PhX />
          </button>
        </div>
        <div class="formula" v-if="row.value != null && !row.rules.some((r) => r.kind !== 'rate')">
          {{ row.initial }} · {{ row.value }}
        </div>
        <div class="formula" v-if="row.formula">
          <span>{{ row.retained ? "Keep" : "Remove" }} kinetic law</span>
          <code>{{ row.formula }}</code>
        </div>
        <div class="formula" v-for="r in row.rules" :key="r.kind">
          <span :class="{ error: !row.retained }"
            >{{ row.retained ? "Keep" : "Delete" }}
            {{ r.kind === "initial" ? "initial assignment" : r.kind + " rule" }}</span
          >
          <code>{{ r.formula }}</code>
        </div>
        <div v-if="!row.retained && row.numeric && !row.incompatible" class="factor">
          <label
            >Local value ×
            <input
              class="field mono"
              type="number"
              step="any"
              min="0"
              placeholder="1"
              :name="'factor-' + row.instance"
              :aria-label="'Conversion factor for ' + row.ref"
              :value="row.factor"
              @input="factor(row.instance, $event)"
            />
            = top value</label
          >
          <button
            class="btn"
            v-if="row.ratio != null && row.blocked"
            @click="factors[row.instance] = row.ratio"
          >
            Use {{ Number(row.ratio.toPrecision(10)) }}
          </button>
        </div>
      </div>
      <select
        v-if="extra.length"
        class="field add"
        name="extra-member"
        aria-label="Add member"
        @change="append"
      >
        <option value="">+ Add another member…</option>
        <option v-for="m in extra" :key="formatMember(m)" :value="formatMember(m)">
          {{ formatMember(m) }} ·
          {{ editor.inventories[m.instance]?.unit_profiles?.[m.element]?.label }}
        </option>
      </select>
      <section class="math" aria-live="polite">
        <h3>Flat equations</h3>
        <p v-if="blocked">Resolve the highlighted units or choose another member.</p>
        <p v-else-if="pending">Checking the proposed top model…</p>
        <p v-else-if="failure" class="error">{{ failure }}</p>
        <p v-else-if="!editor.flat || !report?.flat">
          Comparison needs two buildable models. Source definitions are shown above.
        </p>
        <p v-else-if="!changes.length">No changes to reactions, rules or initial assignments.</p>
        <template v-else>
          <div v-for="d in changes" :key="d.key" class="delta">
            <strong>{{ d.key }}</strong>
            <code v-if="d.previous !== undefined" class="old">− {{ d.previous }}</code>
            <code v-if="d.next !== undefined" class="new">+ {{ d.next }}</code>
          </div>
        </template>
        <p v-for="e in errors.slice(0, 3)" :key="e.message" role="alert" class="error">
          {{ e.message }}
        </p>
      </section>
    </div>
    <footer>
      <span class="muted"
        >{{ members.length }} {{ members.length === 1 ? "member" : "members" }} ·
        {{ changes.length }} equation {{ changes.length === 1 ? "change" : "changes" }}</span
      >
      <button class="btn" @click="dialog?.close()">Cancel</button>
      <button class="btn primary" :disabled="!canApply" @click="accept">
        {{ errors.length ? "Apply to draft" : "Apply replacement" }}
      </button>
    </footer>
  </dialog>
</template>
<style scoped>
dialog {
  width: min(640px, 95vw);
  max-height: 90vh;
  padding: 0;
  border: 1px solid var(--line-strong);
  border-radius: 8px;
  color: var(--text);
  background: var(--panel);
  box-shadow: var(--shadow);
}
dialog[open] {
  display: flex;
  flex-direction: column;
}
dialog::backdrop {
  background: rgb(0 0 0 / 55%);
}
header,
footer,
.title,
.factor {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
}
header,
footer {
  padding: 12px 16px;
}
header {
  border-bottom: 1px solid var(--line);
}
footer {
  border-top: 1px solid var(--line);
}
header button,
footer span {
  margin-left: auto;
}
footer span {
  margin: 0 auto 0 0;
}
h2,
h3,
p {
  margin: 0;
}
h2 {
  font-size: 15px;
}
h3 {
  font-size: 12px;
}
.body {
  padding: 14px 16px;
  overflow: auto;
}
.settings {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 12px;
}
.settings label {
  display: grid;
  gap: 6px;
  color: var(--muted);
  min-width: 0;
}
.field {
  color: var(--text);
  min-width: 0;
  max-width: 100%;
}
.member,
.add,
.math {
  margin-top: 12px;
}
.member {
  padding: 10px 12px;
  border-radius: 4px;
  background: var(--raised);
  border-left: 3px solid var(--muted);
}
.member.kept {
  border-color: var(--ok);
}
.kept b,
.new {
  color: #8ad6aa;
}
.title b,
.unit,
.formula,
.math p,
.delta code {
  font-size: 12px;
}
.unit {
  color: var(--muted);
  margin-right: auto;
}
strong,
code,
.title,
.formula,
p,
.delta {
  overflow-wrap: anywhere;
  white-space: normal;
}
.formula,
.factor,
.math p,
.delta {
  margin-top: 8px;
  line-height: 1.55;
}
.formula span {
  color: var(--muted);
  margin-right: 8px;
}
.factor input {
  width: 118px;
}
.add {
  width: 100%;
}
.delta {
  padding: 8px 10px;
  background: var(--view);
  border-radius: 4px;
}
.delta code {
  display: block;
}
.warn {
  color: var(--warn);
}
.error,
.formula .error,
.old {
  color: #ff938e;
}
</style>
