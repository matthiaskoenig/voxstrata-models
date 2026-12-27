<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef } from "vue";

import type { Inventory } from "../api/types";
import { formatMember, joinOf } from "../model/composition";
import { useEditor } from "../store/editor";

const editor = useEditor();
const anchor = shallowRef<HTMLElement>();
const popup = ref<HTMLElement>();
const position = ref({ left: "0px", top: "0px" });

function lookup(model: Inventory | null | undefined, id: string) {
  return (
    model?.compartments.find((c) => c.id === id) ??
    model?.species.find((s) => s.id === id) ??
    model?.parameters.find((p) => p.id === id)
  );
}

// Look up only the hovered element. A port belongs to its original model,
// whereas a compartment or a field target uses the composed SId.
const info = computed(() => {
  const { sbml: id, sbmlInstance: instance, sbmlModel: model } = anchor.value?.dataset ?? {};
  const key = anchor.value?.dataset.phaseKey;
  if (key) {
    const phase = editor.catalog.find((p) => p.key === key);
    if (!phase) return;
    return {
      kind: "Phase",
      id: key,
      name: phase.description,
      rows: [],
      annotations: (phase.annotations ?? []).map((a) => ({ ...a, qualifier: "", resource: a.id })),
    };
  }
  if (model) {
    const inventory = editor.inventories[model];
    if (!inventory) return;
    return {
      kind: "Model",
      id: inventory.id,
      name: inventory.name,
      rows: [["Instance", model]],
      annotations: [],
    };
  }
  if (!id) return;
  const join = instance
    ? joinOf(editor.joins, { instance, element: id })
    : editor.top.find((j) => j.id === id);
  const kept = join?.members.find((m) => m.instance === join.keep) ?? join?.members[0];
  const source = instance ?? kept?.instance;
  const original = instance ? id : (kept?.element ?? id);
  const inventory = source ? editor.inventories[source] : undefined;
  const local = lookup(inventory, original);
  const item = instance ? local : (lookup(editor.flat, id) ?? local);
  if (!item) return;
  const rows: [string, string][] = [];
  if (instance) {
    rows.push(["Instance", instance]);
    if (join) rows.push(["Joined as", join.id]);
  } else if (kept) {
    rows.push(["Definition", formatMember(kept)]);
    if (join && join.members.length > 1)
      rows.push(["Members", join.members.map(formatMember).join(", ")]);
  }
  if (item.sbo) rows.push(["SBO", [item.sbo, item.sbo_title].filter(Boolean).join(" · ")]);
  if ("compartment" in item) {
    rows.push(["Compartment", item.compartment]);
    if (item.units) rows.push(["Substance units", item.units]);
    if (item.initial_concentration != null)
      rows.push(["Initial concentration", String(item.initial_concentration)]);
    if (item.initial_amount != null) rows.push(["Initial amount", String(item.initial_amount)]);
  } else {
    if (item.units) rows.push(["Units", item.units]);
    const flatId = join?.id ?? id;
    const rule = editor.flat?.rules.find((r) => r.variable === flatId);
    if ("size" in item) {
      if (item.phase_key) rows.push(["Annotated phase", item.phase_key]);
      if (item.membrane) rows.push(["Membrane", item.membrane]);
      if (item.adjacent?.length) rows.push(["Adjacent pools", item.adjacent.join(" · ")]);
      const volume = editor.flat?.compartments.find((c) => c.id === flatId);
      if (instance && item.size !== null) rows.push(["Source size", String(item.size)]);
      if (volume?.size != null && (!rule || rule.kind === "initial")) {
        rows.push([
          volume.units === "litre"
            ? flatId === "Vvoxel"
              ? "Total volume (L)"
              : "In voxel (L)"
            : "Size",
          String(volume.size),
        ]);
      } else if (!volume && !instance && item.size !== null) rows.push(["Size", String(item.size)]);
      if (rule?.formula)
        rows.push([rule.kind === "initial" ? "Initial size" : "Size rule", rule.formula]);
    }
    if ("value" in item) {
      const scaled = rule?.kind === "initial" && rule.formula?.includes("Vvoxel");
      if (item.value !== null)
        rows.push([instance && scaled ? "Source value" : "Value", String(item.value)]);
      if (scaled && rule.formula) {
        const parameter = editor.flat?.parameters.find((p) => p.id === flatId);
        if (instance && parameter?.value != null)
          rows.push(["Value in voxel", String(parameter.value)]);
        rows.push(["Initial value", rule.formula]);
      }
    }
  }
  if (item.calculated) rows.push(["Set by", item.calculated.replaceAll("_", " ")]);
  const kind = "compartment" in item ? "Species" : "size" in item ? "Compartment" : "Parameter";
  return {
    kind,
    id,
    name: item.name ?? local?.name,
    rows,
    annotations: item.annotations ?? local?.annotations ?? [],
  };
});

// Group synonymous cross-references without losing their qualifier or ID.
const groups = computed(() => {
  const grouped = new Map<string, { title?: string | null; qualifier: string; ids: string[] }>();
  for (const a of info.value?.annotations ?? []) {
    const id = a.id ?? a.resource.replace(/^https?:\/\/identifiers\.org\//, "");
    const key = [a.qualifier, a.title ?? id].join("/");
    const group = grouped.get(key) ?? {
      title: a.title,
      qualifier: a.qualifier,
      ids: [] as string[],
    };
    group.ids.push(id);
    grouped.set(key, group);
  }
  return [...grouped.values()];
});

let timer: ReturnType<typeof setTimeout> | undefined;
function hide() {
  clearTimeout(timer);
  anchor.value = undefined;
}

function show(event: MouseEvent | FocusEvent) {
  if (event instanceof MouseEvent && event.buttons) return;
  const target =
    event.target instanceof Element
      ? event.target.closest<HTMLElement>("[data-sbml],[data-sbml-model],[data-phase-key]")
      : null;
  if (!target || target === anchor.value) return;
  hide();
  const bounds = target.getBoundingClientRect();
  const x = event instanceof MouseEvent ? event.clientX : bounds.left;
  const y = event instanceof MouseEvent ? event.clientY : bounds.bottom;
  timer = setTimeout(async () => {
    if (!target.isConnected) return;
    anchor.value = target;
    await nextTick();
    if (!popup.value) return;
    const { width, height } = popup.value.getBoundingClientRect();
    position.value = {
      left: Math.max(8, Math.min(x + 14, window.innerWidth - width - 8)) + "px",
      top: Math.max(8, y + height + 22 > window.innerHeight ? y - height - 14 : y + 14) + "px",
    };
  }, 220);
}

const events = new AbortController();
onMounted(() => {
  const { signal } = events;
  document.addEventListener("mouseover", show, { signal });
  document.addEventListener("focusin", show, { signal });
  for (const type of ["mouseout", "focusout", "pointerdown", "dragstart", "scroll", "keydown"]) {
    document.addEventListener(type, hide, { signal, capture: true });
  }
  window.addEventListener("blur", hide, { signal });
});
onBeforeUnmount(() => {
  hide();
  events.abort();
});
</script>

<template>
  <Teleport to="body">
    <div v-if="info" ref="popup" role="tooltip" class="sbml-tip" :style="position">
      <header>
        <span>{{ info.kind }}</span><span class="muted">{{
          info.kind === "Phase" ? "Key" : "SId"
        }}</span>
        <b class="mono">{{ info.id }}</b>
      </header>
      <div v-if="info.name" class="name">{{ info.name }}</div>
      <dl v-if="info.rows.length">
        <template v-for="[key, value] in info.rows" :key="key">
          <dt>{{ key }}</dt>
          <dd class="mono">{{ value }}</dd>
        </template>
      </dl>
      <template v-if="info.annotations.length">
        <h5 class="section-title">Annotations</h5>
        <div v-for="(a, i) in groups" :key="i" class="annotation">
          <div class="term">
            <span v-if="a.title" class="term-name">{{ a.title }}</span>
            <span class="mono" :class="{ muted: a.title }">{{ a.ids.join(" · ") }}</span>
          </div>
          <span v-if="a.qualifier" class="muted">{{ a.qualifier }}</span>
        </div>
      </template>
    </div>
  </Teleport>
</template>

<style scoped>
.sbml-tip {
  position: fixed;
  z-index: 1000;
  pointer-events: none;
  width: max-content;
  max-width: min(400px, 100vw - 16px);
  padding: 10px 12px;
  overflow-wrap: anywhere;
  border: 1px solid var(--line-strong);
  border-radius: 7px;
  box-shadow: var(--shadow);
  background: var(--raised);
  color: var(--text);
  font-size: 11px;
}
header,
.annotation {
  display: flex;
  align-items: baseline;
  gap: 8px;
}
header > :first-child {
  color: var(--ok);
  font-weight: 600;
}
header b {
  font-size: 12px;
}
.name {
  margin-top: 4px;
  font-size: 12px;
  font-weight: 600;
}
dl {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 3px 12px;
  margin: 7px 0 0;
}
dt {
  color: var(--muted);
}
dd {
  margin: 0;
}
.section-title {
  border-top: 1px solid var(--line-strong);
  padding-top: 6px;
  margin: 7px 0 4px;
}
.annotation {
  justify-content: space-between;
  padding: 2px 0;
}
.term {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 7px;
  align-items: baseline;
  min-width: 0;
}
.term-name {
  font-weight: 550;
}
.annotation > .muted {
  white-space: nowrap;
}
.annotation .muted {
  font-size: 10px;
}
</style>
