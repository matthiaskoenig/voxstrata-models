<script setup lang="ts">
import { PhGraph, PhX, PhPlus, PhDownloadSimple } from "@phosphor-icons/vue";
import { ref, watch, shallowRef, nextTick } from "vue";
import type { Geometry, DomainResult, VoxelType, VoxelRun } from "../api/types";
import { useEditor } from "../store/editor";
import VoxelResults from "./VoxelResults.vue";
import PhaseIcon from "./PhaseIcon.vue";

const editor = useEditor();
const dialog = ref<HTMLDialogElement>();
const geometry = ref<Geometry | "board">("board");
const result = ref<DomainResult>();
const problem = ref("");
const custom = ref<{ label: string; type: VoxelType }[]>([
  { label: "parenchyma", type: "tissue" },
  { label: "vessel", type: "vascular" },
  { label: "duct", type: "biliary" },
]);
const visible = ref(false);
const run = shallowRef<VoxelRun>();
const running = ref(false);
const runError = ref("");

async function simulate() {
  if (geometry.value === "board" || geometry.value === "custom") return;
  const requested = result.value;
  running.value = true;
  runError.value = "";
  run.value = undefined;
  try {
    const data = await editor.simulate(geometry.value);
    if (requested === result.value) {
      run.value = data;
      await nextTick();
      if (dialog.value) dialog.value.scrollTop = dialog.value.scrollHeight;
    }
  } catch (e) {
    if (requested === result.value) runError.value = String(e);
  } finally {
    running.value = false;
  }
}

function open() {
  dialog.value?.showModal();
  visible.value = true;
}

watch(
  [visible, geometry, custom, () => editor.doc],
  async (_, __, onCleanup) => {
    if (!visible.value) return;
    let current = true;
    onCleanup(() => {
      current = false;
    });
    run.value = undefined;
    runError.value = "";
    result.value = undefined;
    problem.value = "";
    const rows = custom.value.map((row) => [row.label.trim(), row.type] as const);
    const assignments = Object.fromEntries(rows);
    if (
      geometry.value === "custom" &&
      (!rows.length ||
        rows.some(([key]) => !key) ||
        Object.keys(assignments).length !== rows.length)
    ) {
      problem.value = "Give every domain a unique, nonempty geometry label.";
      return;
    }
    try {
      const response = await editor.domains(
        geometry.value === "board" ? "custom" : geometry.value,
        geometry.value === "custom" ? assignments : undefined,
      );
      if (current) result.value = response;
    } catch (e) {
      if (current) problem.value = String(e);
    }
  },
  { deep: true },
);

function download(study: boolean) {
  if (!result.value) return;
  const file =
    study && result.value.archive
      ? new Blob([Uint8Array.from(atob(result.value.archive), (c) => c.charCodeAt(0))], {
          type: "application/zip",
        })
      : new Blob([JSON.stringify(result.value.domains, null, 2) + "\n"], {
          type: "application/json",
        });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = [editor.doc?.id, geometry.value, study ? "zip" : "domains.json"].join(".");
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
</script>

<template>
  <button class="btn domains" @click="open"><PhGraph :size="15" /> Export or simulate</button>
  <dialog ref="dialog" aria-labelledby="domain-title" @close="visible = false">
    <header>
      <h2 id="domain-title">Tissue domains</h2>
      <button class="btn icon" aria-label="Close domains" @click="dialog?.close()"><PhX /></button>
    </header>
    <p>
      Preview the board mapping or select a test geometry. Only tissue runs the local model
      <strong class="mono">{{ editor.doc?.id }}</strong>.
    </p>
    <label class="picker"
      >Geometry
      <select name="geometry" class="field" v-model="geometry">
        <option value="board">Board domains</option>
        <option value="channel">Pressure channel</option>
        <option value="trees">Vascular and biliary trees</option>
        <option value="custom">Custom labels</option>
      </select>
      <span class="muted" v-if="result?.edge_um"
        >{{ geometry === "trees" ? "50 × 50 × 10" : "8 × 1 × 1" }} · {{ result.edge_um }} µm</span
      >
    </label>
    <section v-if="geometry === 'custom'">
      <div v-for="(row, i) in custom" :key="i" class="edit">
        <input
          class="field mono"
          :name="'label-' + i"
          v-model="row.label"
          :aria-label="'Domain label ' + (i + 1)"
        />
        <select
          class="field"
          :name="'voxel-type-' + i"
          v-model="row.type"
          :aria-label="'Voxel type ' + (i + 1)"
        >
          <option value="tissue">Tissue</option>
          <option value="vascular">Vascular</option>
          <option value="biliary">Biliary</option>
        </select>
        <button
          class="btn icon"
          :aria-label="'Remove domain ' + (i + 1)"
          @click="custom.splice(i, 1)"
        >
          <PhX />
        </button>
      </div>
      <button class="btn" @click="custom.push({ label: '', type: 'tissue' })">
        <PhPlus /> Add domain
      </button>
    </section>
    <p v-if="problem" role="alert" class="warn">{{ problem }}</p>
    <template v-else-if="result">
      <p v-if="geometry === 'custom'" class="muted">
        Custom labels define a separate export. They do not change the board.
      </p>
      <p v-if="!Object.keys(result.domains.assignments).length">No domains selected.</p>
      <table v-else>
        <thead>
          <tr>
            <th>Domain</th>
            <th>Voxel type</th>
            <th>Phases</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(kind, label) in result.domains.assignments" :key="label">
            <td class="mono">{{ label }}</td>
            <td>{{ kind }}</td>
            <td>
              <div class="phases">
                <span
                  v-for="(key, id) in result.domains.phase_mapping?.[label] ??
                  result.domains.voxel_types[kind]?.phases"
                  :key="id"
                  :title="key ?? id"
                >
                  <PhaseIcon
                    :phase-key="key"
                    :size="15"
                    :style="{ color: editor.colorOf(key) }"
                  />{{ id }}
                </span>
                <span
                  v-if="
                    !Object.keys(
                      result.domains.phase_mapping?.[label] ??
                        result.domains.voxel_types[kind]?.phases ??
                        {},
                    ).length
                  "
                  class="muted"
                  >No phases assigned</span
                >
              </div>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-if="geometry === 'trees'">
        A, P and V carry blood. The simulator uses a shared blood field per solute. B drains a
        separate bile tracer. Resolved lumina occupy their own volume.
      </p>
      <p v-else-if="geometry === 'channel'">
        Pressure drives flow through the tissue from left to right. There are no separate vessels.
      </p>
      <p class="muted" v-if="result.reason">Native study unavailable. {{ result.reason }}</p>
      <p v-if="result.archive">
        20 s · SPT liver · deterministic protein initialization · 1 mM substrate inlet.
        <template v-if="geometry === 'trees'"
          >For ZIP exports, place Voxstrata’s <span class="mono">Rectangle_quad_10</span> folder
          beside <span class="mono">scene.json</span>.</template
        >
      </p>
      <footer>
        <button class="btn" @click="download(false)"><PhDownloadSimple /> Domain map</button>
        <button class="btn" v-if="result.archive" @click="download(true)">
          <PhDownloadSimple /> Study ZIP
        </button>
        <button
          class="btn primary"
          v-if="result.archive && result.runnable"
          :disabled="running"
          @click="simulate"
        >
          {{ running ? "Simulating…" : "Run voxels" }}
        </button>
      </footer>
      <p class="warn" role="alert" v-if="runError">{{ runError }}</p>
      <VoxelResults v-if="run" :run="run" />
    </template>
    <p v-else class="muted" role="status">Resolving domains…</p>
  </dialog>
</template>

<style scoped>
.domains {
  align-self: flex-start;
  margin: 0;
}
dialog {
  width: min(580px, 94vw);
  max-height: 90vh;
  padding: 20px;
  border-radius: 8px;
  border: 1px solid var(--line-strong);
  color: var(--text);
  background: var(--panel);
  box-shadow: var(--shadow);
  overflow-wrap: anywhere;
}
dialog::backdrop {
  background: rgb(0 0 0 / 55%);
}
header,
footer,
.picker,
.edit,
.phases,
.phases span {
  display: flex;
  align-items: center;
  gap: 8px;
}
header {
  justify-content: space-between;
}
h2 {
  font-size: 16px;
  margin: 0;
}
p {
  line-height: 1.55;
}
.picker,
footer,
.phases {
  flex-wrap: wrap;
}
.picker .field {
  width: auto;
  max-width: 100%;
}
.edit {
  margin: 8px 0;
}
.edit .field {
  flex: 1;
  min-width: 0;
}
table {
  width: 100%;
  margin: 16px 0;
  border-spacing: 0;
  text-align: left;
}
th,
td {
  padding: 9px 10px 9px 0;
  border-bottom: 1px solid var(--line);
}
th {
  color: var(--muted);
  font-weight: 500;
  white-space: nowrap;
}
td:first-child {
  max-width: 140px;
}
td:nth-child(2) {
  text-transform: capitalize;
}
.phases span {
  gap: 4px;
  max-width: 100%;
}
footer {
  justify-content: flex-end;
  margin-top: 18px;
}
</style>
