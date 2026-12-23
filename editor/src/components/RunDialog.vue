<script setup lang="ts">
import { PhPlay, PhX, PhClockCounterClockwise } from "@phosphor-icons/vue";
import { computed, ref, shallowRef } from "vue";
import type { NativeGrid, RunCatalog, VoxelRun } from "../api/types";
import { useEditor } from "../store/editor";
import VoxelResults from "./VoxelResults.vue";

const editor = useEditor();
const dialog = ref<HTMLDialogElement>();
const catalog = ref<RunCatalog>({ examples: [], available: [], runs: [] });
const source = ref("");
const geometry = ref<NativeGrid>("channel");
const busy = ref("");
const problem = ref("");
const result = shallowRef<VoxelRun>();
const grids = { channel: "Pressure channel · 8 × 1 × 1", trees: "A/P/V/B trees · 50 × 50 × 10" };
const example = computed(() =>
  catalog.value.examples.find((e) => e.composition.id === source.value),
);
const tissue = computed(() => example.value?.composition ?? editor.doc);
const grid = computed(() => example.value?.geometry ?? geometry.value);
const enabled = computed(() => catalog.value.available.includes(grid.value));
const hasTumor = computed(() =>
  tissue.value?.instances.some((i) => i.model === "blocks.tumor_state"),
);

async function request(label: string, fn: () => Promise<void>) {
  busy.value = label;
  problem.value = "";
  try {
    await fn();
  } catch (e) {
    problem.value = e instanceof Error ? e.message : String(e);
  } finally {
    busy.value = "";
  }
}
function open() {
  dialog.value?.showModal();
  if (busy.value) return;
  void request("Loading runs…", async () => {
    catalog.value = await editor.runCatalog();
    geometry.value = editor.doc?.phases?.some((p) => p.phase_key === "bile") ? "trees" : "channel";
    const models = editor.doc?.instances.map((i) => i.model) ?? [];
    source.value =
      models.includes("spt.spt_liver") &&
      models.every((id) => id === "spt.spt_liver" || id === "blocks.tumor_state")
        ? ""
        : (catalog.value.examples[0]?.composition.id ?? "");
  });
}
function simulate() {
  const model = tissue.value;
  if (!model || !enabled.value) return;
  void request("Running on CPU…", async () => {
    const run = await editor.simulate(grid.value, model);
    result.value = run;
    if (run.saved) catalog.value.runs.unshift(run.saved);
  });
}
function reopen(event: Event) {
  const id = (event.target as HTMLSelectElement).value;
  if (!id) {
    result.value = undefined;
    return;
  }
  void request("Opening run…", async () => {
    result.value = await editor.reopen(id);
  });
}
function edit() {
  if (!example.value || editor.dirty) return;
  void editor.editExample(example.value.composition);
  dialog.value?.close();
}
</script>

<template>
  <button class="btn primary" @click="open"><PhPlay :size="13" weight="fill" /> Run</button>
  <dialog ref="dialog" aria-labelledby="run-title">
    <header>
      <h2 id="run-title">Tissue simulation</h2>
      <button class="btn icon" aria-label="Close simulations" @click="dialog?.close()">
        <PhX />
      </button>
    </header>
    <div class="row">
      <select
        class="field"
        name="run-source"
        aria-label="Simulation input"
        v-model="source"
        :disabled="!!busy"
        @change="problem = ''"
      >
        <option v-if="editor.doc" value="">Current board · {{ editor.doc.id }}</option>
        <optgroup v-for="(label, key) in grids" :key="key" :label="label">
          <option
            v-for="e in catalog.examples.filter((e) => e.geometry === key)"
            :key="e.composition.id"
            :value="e.composition.id"
          >
            {{ key === "channel" ? "Channel" : "Trees" }} ·
            {{
              e.composition.instances.length > 1 ? "SPT with necrosis and tumor" : "SPT transport"
            }}
          </option>
        </optgroup>
      </select>
      <button class="btn primary" :disabled="!!busy || !enabled || !tissue" @click="simulate">
        <PhPlay :size="13" weight="fill" /> Run 20 s
      </button>
    </div>
    <div class="row">
      <template v-if="example">
        <span>{{ grids[grid] }}</span>
        <button
          class="btn ghost"
          :disabled="!!busy || editor.dirty"
          :title="editor.dirty ? 'Save board edits first' : 'Start an editable copy'"
          @click="edit"
        >
          Edit on board
        </button>
      </template>
      <select
        v-else
        v-model="geometry"
        name="run-grid"
        class="field"
        aria-label="Study geometry"
        :disabled="!!busy"
        @change="problem = ''"
      >
        <option v-for="(label, key) in grids" :key="key" :value="key">{{ label }}</option>
      </select>
    </div>
    <p class="muted" v-if="example && hasTumor">
      Injury demo · 25% viable tumor initially · T threshold 0.001 mM · Shared necrosis rate
    </p>
    <p class="muted" v-else>SPT liver · CPU · Frames at 0, 5, 10 and 20 s</p>
    <p v-if="busy" role="status">{{ busy }}</p>
    <p v-else-if="problem" role="alert">{{ problem }}</p>
    <p v-else-if="!enabled" role="alert">
      {{
        catalog.available.length
          ? "Set --vessels to Rectangle_quad_10 for tree studies."
          : "Start the editor with --simulator pointing to the Voxstrata executable."
      }}
    </p>
    <section>
      <label class="row"
        ><PhClockCounterClockwise :size="17" /> Saved runs
        <select
          class="field"
          name="saved-run"
          aria-label="Saved runs"
          :value="result?.saved?.id ?? ''"
          :disabled="!!busy || !catalog.runs.length"
          @change="reopen"
        >
          <option value="">{{ catalog.runs.length ? "Choose a run" : "No runs yet" }}</option>
          <option v-for="run in catalog.runs" :key="run.id" :value="run.id">
            {{ run.composition }} · {{ run.geometry }} ·
            {{ new Date(run.created).toLocaleString() }}
          </option>
        </select>
      </label>
      <VoxelResults v-if="result" :key="result.saved?.id" :run="result" />
      <p v-else class="muted">
        Each run saves the tissue model, study files and Zarr results for Voxstrata Studio.
      </p>
    </section>
  </dialog>
</template>

<style scoped>
dialog {
  width: min(580px, 94vw);
  max-height: 94vh;
  padding: 18px 20px;
  border-radius: 8px;
  border: 1px solid var(--line-strong);
  color: var(--text);
  background: var(--panel);
  box-shadow: var(--shadow);
}
dialog::backdrop {
  background: rgb(0 0 0 / 55%);
}
header,
.row {
  display: flex;
  align-items: center;
  gap: 9px;
  justify-content: space-between;
}
h2 {
  font-size: 16px;
  margin: 0;
}
.row {
  margin-top: 10px;
}
.field {
  min-width: 0;
  flex: 1;
}
section {
  margin-top: 16px;
  border-top: 1px solid var(--line);
  padding-top: 4px;
}
p {
  margin: 10px 0 0;
  line-height: 1.55;
}
[role="alert"] {
  color: var(--warn);
}
</style>
