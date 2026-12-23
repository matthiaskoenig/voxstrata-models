<script setup lang="ts">
import { PhX, PhTrash, PhDownloadSimple, PhPlus } from "@phosphor-icons/vue";
import { ref, computed, onMounted, watch } from "vue";
import { useEditor } from "../store/editor";
import {
  formatMember,
  isId,
  joinOf,
  parseMember,
  makeExplicit,
  setKeep,
  removeJoin,
  updateInstance,
  uniqueId,
} from "../model/composition";
import ReplacementMode from "./ReplacementMode.vue";

const editor = useEditor();
const dialog = ref<HTMLDialogElement>();
const doc = computed(() => editor.doc!);
const scope = computed(() => editor.compScope ?? "");
const instance = computed(() => doc.value.instances.find((i) => i.id === scope.value));
const tabs = ["Replacements", "Ports", "Deletions"] as const;
const tab = ref<(typeof tabs)[number]>(scope.value ? "Ports" : "Replacements");
const target = ref("");
const name = ref("");
const failure = ref("");
const exporting = ref(false);
onMounted(() => dialog.value?.showModal());
const joins = computed(() =>
  editor.joins.filter((j) => !scope.value || j.members.some((m) => m.instance === scope.value)),
);
const ports = computed(() => (instance.value ?? doc.value).ports ?? {});
const inherited = computed(() => editor.sources[scope.value]?.comp_ports ?? {});
const deletions = computed(() => instance.value?.deletions ?? []);
const candidates = computed(() => {
  const groups: { label: string; options: { id: string; label: string }[] }[] = [];
  const add = (label: string, options: { id: string; label: string }[]) => {
    if (options.length) groups.push({ label, options });
  };
  if (!scope.value && tab.value === "Ports") {
    add(
      "Top model",
      editor.joins
        .filter((j) => !Object.values(ports.value).includes(j.id))
        .map((j) => ({ id: j.id, label: j.id })),
    );
  }
  for (const i of doc.value.instances) {
    if (scope.value && scope.value !== i.id) continue;
    const source = editor.sources[i.id];
    const available = editor.inventories[i.id]?.ports ?? [];
    const exposed = { ...source?.comp_ports, ...i.ports };
    if (tab.value === "Deletions") {
      if (!scope.value) continue;
      add(
        "Port references",
        Object.entries(exposed)
          .filter(([, sid]) => available.some((p) => p.id === sid))
          .map(([id, sid]) => ({ id: "port:" + id, label: id + " · " + sid })),
      );
      add(
        "Rules and initial assignments",
        (source?.rules ?? [])
          .map((r) => ({
            id: (r.kind === "initial" ? "initial:" : "rule:") + r.variable,
            label: r.kind + " · " + r.variable,
          }))
          .filter((o) => !deletions.value.includes(o.id)),
      );
    }
    const options = available.flatMap((p) => {
      const m = { instance: i.id, element: p.id };
      const join = joinOf(editor.joins, m);
      if (tab.value === "Ports" && (scope.value ? Object.values(exposed).includes(p.id) : join))
        return [];
      if (tab.value === "Replacements" && join) return [];
      if (tab.value === "Deletions" && join && !join.automatic) return [];
      const id = tab.value === "Replacements" || !scope.value ? formatMember(m) : p.id;
      if (tab.value === "Ports" && Object.values(ports.value).includes(id)) return [];
      return [{ id, label: id + " · " + p.kind }];
    });
    add(i.id, options);
  }
  return groups;
});
watch([tab, scope], () => {
  target.value = "";
  name.value = "";
  failure.value = "";
});
watch(target, (id) => {
  if (!id) return;
  const sid = id.split(".").pop()!;
  name.value =
    tab.value === "Ports"
      ? uniqueId(sid + "_port", [...Object.keys(inherited.value), ...Object.keys(ports.value)])
      : uniqueId(
          sid,
          editor.joins.map((j) => j.id),
        );
});
const allowed = computed(
  () =>
    !!target.value &&
    (tab.value === "Deletions" ||
      (isId(name.value) &&
        (tab.value === "Ports"
          ? !Object.hasOwn(ports.value, name.value) && !Object.hasOwn(inherited.value, name.value)
          : !editor.joins.some((j) => j.id === name.value)))),
);
function changePorts(updated: Record<string, string>) {
  const patch = { ports: updated };
  editor.apply(
    (c) => (scope.value ? updateInstance(c, scope.value, patch) : { ...c, ...patch }),
    "Edit SBML ports",
  );
}
function changeDeletions(updated: string[]) {
  editor.apply(
    (c) => updateInstance(c, scope.value, { deletions: updated }),
    "Edit deletions of " + scope.value,
  );
}
function add() {
  if (!allowed.value) return;
  const id = name.value;
  const ref = target.value;
  if (tab.value === "Ports") changePorts({ ...ports.value, [id]: ref });
  else if (tab.value === "Deletions") changeDeletions([...deletions.value, ref]);
  else
    editor.apply(
      (c) => ({
        ...c,
        joins: [...(c.joins ?? []), { id, members: [ref], keep: parseMember(ref).instance }],
      }),
      "Promote " + ref,
    );
  target.value = "";
  name.value = "";
}
async function download(kind: "comp" | "flat") {
  failure.value = "";
  exporting.value = true;
  try {
    const result = await editor.exportSbml();
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([result[kind]], { type: "application/sbml+xml" }));
    link.download = doc.value.id + "_" + kind + ".xml";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  } catch (e) {
    failure.value = String(e);
  } finally {
    exporting.value = false;
  }
}
const derived = computed(() =>
  joins.value
    .flatMap((j) =>
      j.members
        .filter(
          (m) => m.instance === scope.value && m.instance !== (j.keep ?? j.members[0]?.instance),
        )
        .flatMap((m) =>
          (editor.sources[m.instance]?.rules ?? [])
            .filter((r) => r.variable === m.element)
            .map((r) => (r.kind === "initial" ? "initial:" : "rule:") + r.variable),
        ),
    )
    .filter((ref) => !deletions.value.includes(ref)),
);
function keep(id: string, instance: string) {
  editor.apply((c) => {
    const next = makeExplicit(c, editor.inventories, editor.kinds, id);
    return setKeep(next, next.joins?.findIndex((j) => j.id === id) ?? -1, instance);
  }, "Set definition of " + id);
}
function reference(m: { instance: string; element: string }) {
  const source = editor.sources[m.instance];
  const custom = doc.value.instances.find((i) => i.id === m.instance)?.ports;
  const port = Object.entries({ ...source?.comp_ports, ...custom }).find(
    ([, sid]) => sid === m.element,
  )?.[0];
  return formatMember(m) + (port ? " · " + port : "");
}
</script>
<template>
  <dialog ref="dialog" aria-labelledby="comp-title" @close="editor.compScope = null">
    <header>
      <h2 id="comp-title">SBML comp</h2>
      <select
        name="comp-scope"
        class="field mono"
        aria-label="Model scope"
        :value="scope"
        @change="editor.compScope = ($event.target as HTMLSelectElement).value"
      >
        <option value="">Top model · {{ doc.id }}</option>
        <option v-for="i in doc.instances" :key="i.id" :value="i.id">
          {{ i.id }} · {{ i.model }}
        </option>
      </select>
      <button class="btn icon" aria-label="Close connectors" @click="dialog?.close()">
        <PhX />
      </button>
    </header>
    <nav>
      <button v-for="t in tabs" :key="t" :aria-pressed="tab === t" @click="tab = t">{{ t }}</button>
    </nav>
    <p class="muted" v-if="tab === 'Replacements'">
      Promote a symbol to the top model. Drag between compatible symbols on the board to share a
      definition.
    </p>
    <p class="muted" v-else-if="tab === 'Ports'">
      {{
        scope
          ? "Declare a port for a local symbol. Connections use the port when available."
          : "Expose a top element or a nested submodel symbol through a public port."
      }}
    </p>
    <p class="muted" v-else>
      Delete a symbol, rule or initial assignment in one instance. The source model stays unchanged.
    </p>
    <template v-if="tab === 'Deletions' && !scope">
      <button class="btn" v-for="i in doc.instances" :key="i.id" @click="editor.compScope = i.id">
        {{ i.id }} · {{ i.deletions?.length ?? 0 }} explicit
      </button>
    </template>
    <template v-else>
      <form @submit.prevent="add">
        <select class="field mono" name="comp-target" aria-label="Target symbol" v-model="target">
          <option value="">Choose target…</option>
          <optgroup v-for="g in candidates" :key="g.label" :label="g.label">
            <option v-for="o in g.options" :key="o.id" :value="o.id">{{ o.label }}</option>
          </optgroup>
        </select>
        <input
          v-if="tab !== 'Deletions'"
          class="field mono"
          name="comp-name"
          aria-label="New SBML ID"
          :class="{ invalid: name && !allowed }"
          v-model.trim="name"
          :placeholder="tab === 'Ports' ? 'Port ID' : 'Top ID'"
        />
        <button class="btn primary" :disabled="!allowed">
          <PhPlus :size="13" />{{
            tab === "Ports" ? "Add port" : tab === "Deletions" ? "Add deletion" : "Promote"
          }}
        </button>
      </form>
      <div class="items">
        <template v-if="tab === 'Replacements'">
          <div v-for="j in joins" :key="j.id" class="entry">
            <div>
              <strong class="mono">{{ j.id }}</strong>
              <small class="muted">{{ j.automatic ? "Automatic" : "" }}</small>
              <div v-for="m in j.members" :key="formatMember(m)" class="mono muted">
                {{ reference(m) }}
                {{ (j.keep ?? j.members[0]?.instance) === m.instance ? " · definition" : "" }}
              </div>
            </div>
            <div class="settings">
              <select
                v-if="j.members.length > 1"
                :name="'keep-' + j.id"
                class="field mono"
                :aria-label="'Definition of ' + j.id"
                :value="j.keep ?? j.members[0]?.instance"
                @change="keep(j.id, ($event.target as HTMLSelectElement).value)"
              >
                <option v-for="m in j.members" :key="m.instance" :value="m.instance">
                  Keep {{ m.instance }}
                </option>
              </select>
              <ReplacementMode :join="j" />
            </div>
            <button
              v-if="j.index !== null"
              class="btn icon ghost"
              :aria-label="'Remove replacement ' + j.id"
              @click="editor.apply((c) => removeJoin(c, j.index!), 'Remove ' + j.id)"
            >
              <PhTrash />
            </button>
          </div>
          <p v-if="!joins.length" class="muted">No replacements in this model.</p>
        </template>
        <template v-else-if="tab === 'Ports'">
          <div v-for="(sid, key) in ports" :key="key" class="entry">
            <strong class="mono">{{ key }}</strong><span class="mono">{{ sid }}</span>
            <button
              class="btn icon ghost"
              :aria-label="'Remove port ' + key"
              @click="
                changePorts(Object.fromEntries(Object.entries(ports).filter(([id]) => id !== key)))
              "
            >
              <PhTrash />
            </button>
          </div>
          <div v-for="(sid, key) in inherited" :key="key" class="entry muted">
            <span class="mono">{{ key }}</span><span class="mono">{{ sid }}</span
            ><small>Library</small>
          </div>
          <p v-if="!Object.keys({ ...ports, ...inherited }).length" class="muted">
            No declared ports in this model.
          </p>
        </template>
        <template v-else>
          <div v-for="d in deletions" :key="d" class="entry">
            <strong class="mono">{{ d }}</strong>
            <button
              class="btn icon ghost"
              :aria-label="'Restore ' + d"
              @click="changeDeletions(deletions.filter((x) => x !== d))"
            >
              <PhTrash />
            </button>
          </div>
          <div v-for="d in derived" :key="d" class="entry muted">
            <span class="mono">{{ d }}</span>Automatic replacement
          </div>
          <p v-if="!deletions.length && !derived.length" class="muted">
            No deletions in this instance.
          </p>
        </template>
      </div>
    </template>
    <p v-if="failure" role="alert">{{ failure }}</p>
    <footer>
      <span v-if="editor.building">Validating…</span>
      <span v-else-if="editor.errors.length" role="alert">{{ editor.errors[0]?.message }}</span>
      <span v-else-if="editor.flat" class="valid">Top model valid</span>
      <button
        v-for="kind in ['comp', 'flat'] as const"
        :key="kind"
        class="btn"
        :disabled="exporting || editor.building || !editor.flat || !!editor.errors.length"
        @click="download(kind)"
      >
        <PhDownloadSimple :size="14" />{{ kind === "comp" ? "Comp SBML" : "Flat SBML" }}
      </button>
    </footer>
  </dialog>
</template>
<style scoped>
dialog {
  width: min(670px, 94vw);
  max-height: 92vh;
  padding: 18px;
  border-radius: 9px;
  color: var(--text);
  background: var(--panel);
  box-shadow: var(--shadow);
  border: 1px solid var(--line-strong);
  overflow-wrap: anywhere;
}
dialog::backdrop {
  background: rgb(0 0 0 / 55%);
}
header,
footer,
form,
nav,
.entry {
  display: flex;
  align-items: center;
  gap: 10px;
}
h2 {
  font-size: 16px;
  margin: 0;
  white-space: nowrap;
}
nav {
  margin: 16px 0 10px;
  border-bottom: 1px solid var(--line);
}
nav button {
  background: none;
  color: var(--muted);
  padding: 7px 10px;
  cursor: pointer;
  border: none;
  border-bottom: 2px solid transparent;
}
nav button[aria-pressed="true"] {
  color: #98bfff;
  border-color: #81aaf1;
}
p {
  line-height: 1.55;
}
form,
footer {
  margin-top: 14px;
}
form input {
  max-width: 170px;
}
.field {
  flex: 1;
  min-width: 0;
}
.items {
  margin-top: 14px;
  max-height: 42vh;
  overflow: auto;
}
.entry {
  border-top: 1px solid var(--line);
  padding: 7px 3px;
  justify-content: space-between;
}
.entry > :first-child {
  flex: 1;
  min-width: 0;
}
.settings {
  display: grid;
  gap: 4px;
  width: 200px;
  max-width: 45%;
}
.entry .field {
  max-width: 200px;
}
.entry small {
  margin-left: 6px;
  white-space: nowrap;
}
footer {
  padding-top: 12px;
  border-top: 1px solid var(--line);
}
footer span {
  flex: 1;
  max-height: 76px;
  overflow: auto;
}
[role="alert"] {
  color: var(--error);
}
.valid {
  color: #69d3ac;
}
</style>
