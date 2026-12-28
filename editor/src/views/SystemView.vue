<script setup lang="ts">
import {
  PhArrowRight,
  PhArrowLeft,
  PhDownloadSimple,
  PhGraph,
  PhCube,
  PhArrowsLeftRight,
  PhCaretRight,
} from "@phosphor-icons/vue";
import { computed, onMounted, reactive, ref, watch } from "vue";
import BileSettings from "../components/BileSettings.vue";
import type {
  BileSettings as BileOptions,
  Organ,
  PbpkSpec,
  PbpkSystem,
  VesselPort,
} from "../api/types";
import { loadPanels, savePanels } from "../model/panels";
import { TREE_COLORS } from "../model/ui";
import { useEditor } from "../store/editor";
import { useSpatialTools } from "../spatial";
import SidePanel from "../components/SidePanel.vue";
import PerfusionSketch from "../components/PerfusionSketch.vue";

const spatial = useSpatialTools();
const editor = useEditor();
const panels = reactive(loadPanels());
watch(panels, (value) => savePanels(value));
const organs: Organ[] = ["liver", "kidney"];
const titles = { body: "Whole body", liver: "Liver", kidney: "Kidney", tissue: "Tissue board" };
const abstracts = {
  liver: [
    ["lumped", "Well mixed"],
    ["lobulus", "Lobulus"],
    ["sinusoid", "1D sinusoid"],
  ],
  kidney: [
    ["lumped", "Well mixed"],
    ["capillary", "1D renal capillary"],
  ],
};
const notes: Record<string, string> = {
  lumped: "Original PBPK exchange and elimination equations.",
  lobulus: "Six equal paths. Three transit cells per path feed one common tissue compartment.",
  sinusoid:
    "Seven transit cells feed one terminal tissue compartment. Combined arterial and portal inflow.",
  capillary: "Seven transit cells feed one terminal tissue compartment with renal exchange.",
};
const vesselNames = {
  liver: { A: "Hepatic artery", P: "Portal vein", V: "Hepatic vein", B: "Biliary tree" },
  kidney: { A: "Renal artery", P: "", V: "Renal vein", B: "" },
};
const models = ref<string[]>([]);
const error = ref("");
const exporting = ref(false);
const pending = ref(false);
const result = ref<PbpkSystem>();
const selected = ref("");
const draft = ref<PbpkSpec>();
const spec = computed(() => editor.doc?.pbpk ?? draft.value);
const focused = computed(() =>
  editor.scale === "kidney" || editor.scale === "liver" ? editor.scale : null,
);
const visible = computed(() => (focused.value ? [focused.value] : organs));
const presets = (organ: Organ) =>
  editor.domainLibrary.filter(
    (p) => p.shape === "cube" || (organ === "liver" && p.shape === "liver"),
  );
function geometry(organ: Organ) {
  return spec.value?.[organ] ?? "lumped";
}
function preset(organ: Organ) {
  return presets(organ).find((p) => p.id === geometry(organ));
}
function label(organ: Organ) {
  return (
    preset(organ)?.name ??
    abstracts[organ].find(([id]) => id === geometry(organ))?.[1] ??
    geometry(organ)
  );
}
const ports = computed(
  () => result.value?.ports.filter((p) => visible.value.includes(p.organ)) ?? [],
);
const current = computed(
  () => ports.value.find((p) => p.reaction === selected.value) ?? ports.value[0],
);
const hasBile = computed(() => ports.value.some((p) => p.tree === "B"));
function destination(target: string) {
  return target.startsWith("Afeces_") ? "Feces" : "Duodenum";
}
function origin(p: VesselPort) {
  return p.tree === "B" && p.flux ? "B · " + (p.tissue_species ?? p.target) : p.source;
}
const drain = computed(() =>
  current.value?.tree === "B" ? result.value?.bile?.drains[current.value.target] : undefined,
);
function returning(p: VesselPort) {
  return p.tree === "V" || p.tree === "B";
}
function lanes(organ: Organ) {
  // Keep the selected substance on the connections, even in a model
  // with several metabolites sharing the same vessels.
  const pool = (p: VesselPort) =>
    (returning(p) ? p.target : p.source).replace(/^C(ar|ve|po|bile)_/, "");
  const substance = current.value && pool(current.value);
  const lanes = new Map<string, VesselPort>();
  for (const p of ports.value) {
    if (p.organ === organ && (!lanes.has(p.tree) || pool(p) === substance)) lanes.set(p.tree, p);
  }
  return [...lanes.values()];
}
function pick(p: VesselPort) {
  selected.value = p.reaction;
}
function active(p: VesselPort) {
  return current.value?.organ === p.organ && current.value?.tree === p.tree;
}
function change(key: keyof PbpkSpec, value: string | BileOptions) {
  if (!spec.value) return;
  const next = { ...spec.value, [key]: value };
  if (!value) delete next[key];
  if (key === "liver" || key === "kidney") {
    if (!presets(key).some((p) => p.id === value)) delete next[tissueKey(key)];
  }
  if (editor.doc) editor.setPbpk(next);
  else draft.value = next;
}
function tissueKey(organ: Organ) {
  return organ === "liver" ? "liver_tissue" : "kidney_tissue";
}
function reset() {
  const match = editor.doc?.instances
    .map((i) => i.model.match(/^pkdb\.(.+)_liver$/)?.[1])
    .find((id) => id && models.value.includes(id));
  const model = match ?? (models.value.includes("icg") ? "icg" : models.value[0]);
  // A generated grid is not a PBPK vessel set. Use its reduced organ model.
  const grid = editor.preset;
  const liver =
    grid?.shape === "channel"
      ? "sinusoid"
      : grid?.shape === "lobulus"
        ? "lobulus"
        : (grid?.id ?? "lumped");
  draft.value = model ? { model, liver, kidney: "lumped" } : undefined;
  selected.value = "";
}
watch(() => editor.path, reset);
onMounted(async () => {
  try {
    models.value = await editor.pbpkList();
    if (!models.value.length) {
      error.value = "No compatible bodies found. Set PKDB_MODELS to a pkdb_models checkout.";
      return;
    }
    reset();
  } catch (e) {
    error.value = String(e);
  }
});
watch(
  () => JSON.stringify([editor.path, spec.value, editor.doc]),
  async (_, _previous, cleanup) => {
    let live = true;
    cleanup(() => {
      live = false;
    });
    if (!spec.value) {
      result.value = undefined;
      pending.value = false;
      return;
    }
    error.value = "";
    pending.value = true;
    try {
      const data = await editor.pbpkBuild(spec.value);
      if (live) result.value = data;
    } catch (e) {
      if (live) {
        error.value = String(e);
        result.value = undefined;
      }
    } finally {
      if (live) pending.value = false;
    }
  },
  { immediate: true },
);
async function download() {
  if (!spec.value) return;
  const saved = spec.value;
  exporting.value = true;
  error.value = "";
  try {
    const { archive } = await editor.pbpkBuild(saved, true);
    if (!archive) throw new Error("Missing SBML archive.");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(
      new Blob([Uint8Array.from(atob(archive), (c) => c.charCodeAt(0))], {
        type: "application/zip",
      }),
    );
    link.download = [saved.model, saved.liver, saved.kidney, "zip"].join(".");
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  } catch (e) {
    error.value = String(e);
  } finally {
    exporting.value = false;
  }
}
</script>
<template>
  <SidePanel v-model:width="panels.width" v-model:folded="panels.folded" label="model controls">
    <div class="tools">
      <section>
        <h3>
          <PhGraph /> PBPK model <small class="mono muted">{{ models.length }}</small>
        </h3>
        <label
          >Whole body
          <select
            class="field"
            name="body-model"
            :value="spec?.model"
            @change="change('model', ($event.target as HTMLSelectElement).value)"
          >
            <option v-for="id in models" :key="id" :value="id">{{ id }}</option>
          </select></label
        >
        <div class="actions">
          <button
            v-if="!editor.doc?.pbpk"
            class="btn"
            :disabled="!spec || !editor.doc"
            @click="editor.setPbpk(spec)"
          >
            Attach to composition
          </button>
          <button v-else class="btn" @click="editor.setPbpk()">Detach</button>
          <button class="btn primary" :disabled="!result || pending || exporting" @click="download">
            <PhDownloadSimple />{{ exporting ? "Building…" : "Export SBML" }}
          </button>
        </div>
        <p class="muted" v-if="!editor.doc">Open or create a composition to save settings.</p>
        <p class="muted" v-else-if="!editor.doc.pbpk">
          Preview only. Changing a model attaches these settings.
        </p>
      </section>
      <section>
        <h3><PhCube /> Organ geometries</h3>
        <label v-for="organ in organs" :key="organ"
          >{{ titles[organ] }}
          <select
            :name="organ + '-geometry'"
            class="field"
            :value="geometry(organ)"
            @change="change(organ, ($event.target as HTMLSelectElement).value)"
          >
            <optgroup label="Reduced models">
              <option v-for="[id, name] in abstracts[organ]" :key="id" :value="id">
                {{ name }}
              </option>
            </optgroup>
            <option
              v-if="!preset(organ) && !abstracts[organ].some(([id]) => id === geometry(organ))"
              :value="geometry(organ)"
            >
              {{ geometry(organ) }} (Studio)
            </option>
            <optgroup v-if="presets(organ).length" label="External vessel trees">
              <option v-for="item in presets(organ)" :key="item.id" :value="item.id">
                {{ item.name }}
              </option>
            </optgroup>
          </select>
        </label>
        <template v-for="organ in organs" :key="organ">
          <label v-if="preset(organ)"
            >{{ titles[organ] }} tissue
            <select
              class="field"
              :name="tissueKey(organ)"
              :value="spec?.[tissueKey(organ)] ?? ''"
              @change="change(tissueKey(organ), ($event.target as HTMLSelectElement).value)"
            >
              <option value="">External solver only</option>
              <option v-if="editor.doc" value="@board">Current tissue board</option>
              <option
                v-for="file in editor.files.filter((f) => f.path !== editor.path)"
                :key="file.path"
                :value="file.path"
              >
                {{ file.path }}
              </option>
            </select>
          </label>
        </template>
        <p v-if="preset('liver') || preset('kidney')" class="caution">
          Tree models require an external solver. Supply return fluxes before simulation.
        </p>
      </section>
      <BileSettings
        v-if="result?.bile && focused !== 'kidney'"
        :bile="result.bile"
        :override="spec?.bile"
        :active="hasBile"
        @change="change('bile', $event)"
      />
      <section v-if="current">
        <h3><PhArrowsLeftRight /> Vessel inspector</h3>
        <label
          >Connection
          <select
            class="field"
            name="vessel"
            :value="current.reaction"
            @change="selected = ($event.target as HTMLSelectElement).value"
          >
            <option v-for="p in ports" :key="p.reaction" :value="p.reaction">
              {{ vesselNames[p.organ][p.tree] }} · {{ p.tree === "V" ? p.source : p.target }}
            </option>
          </select></label
        >
        <strong :style="{ color: TREE_COLORS[current.tree] }"
          >{{ vesselNames[current.organ][current.tree] }} · {{ current.flow }}</strong
        >
        <div class="pair mono">
          <span>{{ origin(current) }}</span><PhArrowRight /><span>{{ current.target }}</span>
        </div>
        <div v-if="current.tissue_species" class="mono">
          {{ current.tissue_phase }} · {{ current.tissue_species }}
        </div>
        <div class="law mono">{{ current.flux ?? current.law }}</div>
        <p class="muted">
          Amount rate in {{ result?.amount_unit }}/{{ result?.time_unit
          }}<template v-if="current.branches">
            · {{ current.branches.length }}
            {{ current.branches.length === 1 ? "path" : "paths" }}</template
          >
        </p>
        <template v-if="drain">
          <strong :style="{ color: TREE_COLORS.B }"
            >Gallbladder to {{ destination(drain.target).toLowerCase() }}</strong
          >
          <div class="pair mono">
            <span>{{ current.target }}</span><PhArrowRight /><span>{{ drain.target }}</span>
          </div>
          <div class="law mono">{{ drain.reaction }} = {{ drain.law }}</div>
          <details>
            <summary>Emptying law</summary>
            <div class="mono">Q_bile = {{ result?.bile?.law }}</div>
            <div class="mono">bile_food = {{ result?.bile?.signal }}</div>
          </details>
        </template>
        <details v-if="result?.external_returns[current.organ]">
          <summary>External rates</summary>
          <div class="mono" v-for="r in result.external_returns[current.organ]" :key="r.id">
            {{ r.id }} · {{ r.species }}
          </div>
        </details>
      </section>
      <section v-if="result">
        <h3>SBML modules</h3>
        <details v-for="part in ['body', 'liver', 'kidney'] as const" :key="part">
          <summary>
            {{ titles[part] }} · {{ result.modules[part].reactions.length }} reactions
          </summary>
          <div v-for="id in result.modules[part].reactions" :key="id" class="mono">{{ id }}</div>
        </details>
      </section>
    </div>
  </SidePanel>
  <main class="system">
    <div class="system-inner">
      <nav>
        <button
          class="btn ghost"
          v-for="level in ['body', 'liver', 'kidney'] as const"
          :key="level"
          :aria-pressed="editor.scale === level"
          @click="editor.scale = level"
        >
          {{ titles[level] }}
        </button>
        <button class="btn ghost back" @click="editor.scale = 'tissue'">
          <PhCube /> Tissue board <PhCaretRight />
        </button>
      </nav>
      <p v-if="error" role="alert">{{ error }}</p>
      <p class="muted" v-if="!result && !error">Reading PBPK modules…</p>
      <template v-if="result">
        <div class="diagram" :aria-busy="pending" :class="{ biliary: hasBile }">
          <div class="body-card">
            <div class="body-head">
              <div class="headline"><PhGraph :size="19" /><b>Whole body</b></div>
              <div class="mono muted">{{ result.id }}</div>
            </div>
            <div v-for="organ in visible" :key="organ" class="pools">
              <div
                v-for="p in lanes(organ)"
                :key="p.tree"
                class="pool"
                :style="{ color: TREE_COLORS[p.tree] }"
              >
                {{
                  { A: "Arterial blood", P: "Portal blood", V: "Venous blood", B: "Gallbladder" }[
                    p.tree
                  ]
                }}
                <span class="mono">{{ returning(p) ? p.target : p.source }}</span>
                <div v-if="p.tree === 'B'" class="duodenum">
                  <span>↓ {{ destination(result.bile?.drains[p.target]?.target ?? "") }}</span
                  ><span class="mono">{{ result.bile?.drains[p.target]?.target }}</span>
                </div>
              </div>
            </div>
            <span class="muted foot"
              >{{ result.modules.body.reactions.length }} body reactions</span
            >
          </div>
          <template v-for="organ in visible" :key="organ">
            <div class="links">
              <button
                v-for="p in lanes(organ)"
                :key="p.tree"
                :style="{ color: TREE_COLORS[p.tree] }"
                :aria-pressed="active(p)"
                @click="pick(p)"
              >
                <span
                  >{{ vesselNames[organ][p.tree] }} <b class="mono">{{ p.flow }}</b></span
                >
                <i
                  ><PhArrowLeft v-if="returning(p)" weight="bold" /><PhArrowRight
                    v-else
                    weight="bold"
                /></i>
              </button>
            </div>
            <article>
              <button class="headline" @click="editor.scale = organ">
                <b>{{ titles[organ] }}</b><span>{{ label(organ) }}</span
                ><PhCaretRight v-if="!focused" />
              </button>
              <component
                :is="spatial.DomainPreview"
                v-if="spatial && preset(organ)"
                :preset="preset(organ)!"
                :active-trees="
                  organ === 'kidney' ? ['A', 'V'] : hasBile ? ['A', 'P', 'V', 'B'] : ['A', 'P', 'V']
                "
              />
              <PerfusionSketch v-else :organ="organ" :geometry="geometry(organ)" />
              <p class="muted">
                {{ notes[geometry(organ)] ?? "External coupling · " + geometry(organ) }}
              </p>
            </article>
          </template>
        </div>
        <div class="bindings">
          <h3>
            Vessel connections <small class="mono muted">{{ ports.length }}</small>
          </h3>
          <button
            v-for="p in ports"
            :key="p.reaction"
            :aria-pressed="current?.reaction === p.reaction"
            @click="pick(p)"
          >
            <span :style="{ color: TREE_COLORS[p.tree] }">{{ vesselNames[p.organ][p.tree] }}</span>
            <span class="mono">{{ origin(p) }}</span><PhArrowRight
              :style="{ color: TREE_COLORS[p.tree] }"
            /><span class="mono">{{ p.target }}</span
            ><span class="mono muted">{{ p.flux ?? p.reaction }}</span>
          </button>
        </div>
      </template>
    </div>
  </main>
</template>
<style scoped>
.tools {
  overflow: auto;
  min-height: 0;
  flex: 1;
}
section {
  padding: 14px;
  display: grid;
  gap: 10px;
  border-bottom: 1px solid var(--line);
  grid-template-columns: minmax(0, 1fr);
}
h3,
.headline,
.actions,
.pair,
nav {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
}
h3 {
  font-size: 12px;
  font-weight: 600;
}
h3 svg {
  color: var(--muted);
  font-size: 15px;
}
small,
.back {
  margin-left: auto;
}
label {
  display: grid;
  grid-template-columns: 86px minmax(0, 1fr);
  align-items: center;
  gap: 8px;
  color: var(--muted);
}
.field {
  width: 100%;
  color: var(--text);
}
.actions {
  flex-wrap: wrap;
}
p {
  margin: 0;
  line-height: 1.55;
}
p[role="alert"],
.caution {
  color: var(--warn);
}
summary {
  cursor: pointer;
}
details div {
  margin-top: 5px;
  overflow-wrap: anywhere;
  color: var(--muted);
}
.law {
  background: var(--view);
  padding: 10px;
  overflow-wrap: anywhere;
  border-radius: 4px;
  line-height: 1.7;
}
.pair {
  flex-wrap: wrap;
  overflow-wrap: anywhere;
}
.system {
  flex: 1;
  min-width: 0;
  background:
    radial-gradient(var(--grid) 0.85px, transparent 1px) 0 0 / 18px 18px,
    var(--view);
  overflow: auto;
}
.system-inner {
  max-width: 980px;
  min-width: 655px;
  margin: 0 auto;
  padding: 24px;
  display: grid;
  gap: 22px;
}
nav,
.body-card,
article,
.bindings {
  border-radius: 7px;
  background: var(--panel);
  border: 1px solid var(--line-strong);
  box-shadow: var(--shadow);
}
nav {
  padding: 5px;
  gap: 4px;
}
nav button[aria-pressed="true"],
.bindings button[aria-pressed="true"] {
  background: var(--control-hover);
  color: var(--text);
}
.diagram {
  display: grid;
  grid-template-columns: minmax(150px, 1fr) minmax(190px, 1.3fr) minmax(245px, 1.6fr);
  align-items: center;
  row-gap: 20px;
}
.body-card {
  grid-column: 1;
  min-width: 0;
  grid-row: 1 / span 2;
  position: relative;
  display: grid;
  grid-template-rows: subgrid;
  border-top: 3px solid var(--source-pkdb);
  align-self: stretch;
  overflow-wrap: anywhere;
}
.diagram.biliary {
  grid-template-rows: minmax(330px, auto) auto;
}
.diagram.biliary:has(article:only-of-type) {
  grid-template-rows: minmax(390px, auto);
}
.duodenum {
  position: absolute;
  left: 0;
  right: 0;
  top: calc(100% + 6px);
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 0 10px 0 6px;
}
.duodenum .mono {
  max-width: 65%;
  font-size: 10px;
}
.duodenum span:first-child {
  color: inherit;
  max-width: none;
  margin: 0;
}
.diagram:has(article:only-of-type) .body-card {
  grid-row: 1;
}
.diagram:has(article:only-of-type) {
  grid-auto-rows: minmax(290px, auto);
}
.body-head,
.foot {
  position: absolute;
  left: 14px;
  right: 10px;
}
.body-head {
  top: 12px;
}
.foot {
  bottom: 12px;
}
.pools {
  display: grid;
  align-self: center;
  gap: 12px;
  padding: 14px 0 0 12px;
}
.pool {
  position: relative;
  min-width: 0;
  display: flex;
  align-items: center;
  height: 40.8px;
  background: var(--raised);
  gap: 6px;
  padding: 0 12px 0 8px;
  border-left: 2px solid;
}
.pool span {
  color: var(--muted);
  margin-left: auto;
  max-width: 48%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.pool:after,
.links i:after {
  content: "";
  position: absolute;
  right: -4px;
  width: 7px;
  height: 7px;
  border-radius: 100%;
  background: currentColor;
  top: calc(50% - 3.5px);
}
.headline {
  font-size: 14px;
}
article {
  padding: 12px;
  display: grid;
  gap: 9px;
  min-width: 0;
}
article .headline {
  color: var(--text);
  border: none;
  background: none;
  cursor: pointer;
  padding: 0;
  text-align: left;
}
.headline span {
  font-size: 12px;
  color: var(--muted);
  margin-left: auto;
}
article p {
  font-size: 11px;
}
article :deep(svg[role="img"]) {
  max-height: 170px;
}
.links {
  display: grid;
  gap: 12px;
}
.links button {
  cursor: pointer;
  background: transparent;
  border: none;
  position: relative;
  padding: 4px 0;
  opacity: 0.76;
}
.links button:hover,
.links button[aria-pressed="true"] {
  opacity: 1;
}
.links i {
  position: relative;
  display: block;
  margin: 7px 0;
  height: 2px;
  background: currentColor;
}
.links i svg {
  position: absolute;
  top: -7px;
  font-size: 16px;
  right: calc(50% - 8px);
  background: var(--view);
}
.links button[aria-pressed="true"] i {
  box-shadow: 0 0 7px currentColor;
}
.bindings {
  overflow: hidden;
  padding-bottom: 5px;
}
.bindings h3 {
  padding: 12px;
}
.bindings button {
  display: grid;
  width: 100%;
  grid-template-columns: 1fr 1.15fr 18px 1.15fr 1.6fr;
  text-align: left;
  gap: 6px;
  align-items: center;
  padding: 7px 12px;
  border: 0;
  border-top: 1px solid var(--line);
  background: transparent;
  cursor: pointer;
  overflow-wrap: anywhere;
}
.bindings button:hover {
  background: var(--raised);
}
</style>
