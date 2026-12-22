<script setup lang="ts">
import { Background } from "@vue-flow/background";
import { Controls } from "@vue-flow/controls";
import {
  type Edge,
  type GraphNode,
  type Node,
  type NodeDragEvent,
  type NodeMouseEvent,
  VueFlow,
  useVueFlow,
} from "@vue-flow/core";
import { computed, nextTick, ref, watch } from "vue";

import ChipNode from "../components/nodes/ChipNode.vue";
import RegionNode from "../components/nodes/RegionNode.vue";
import SourceNode from "../components/nodes/SourceNode.vue";
import { phaseValues, setMapping } from "../model/composition";
import { type ChipRow, chipHeight, chipRows } from "../model/phaseLayout";
import type { RegionData } from "../model/ui";
import { useEditor } from "../store/editor";

const editor = useEditor();
const flow = useVueFlow("containment");
/** bumped after a drop, so that a chip which lands on no region snaps back */
const revision = ref(0);
const hover = ref<string | null>(null);

const CHIP_W = 216;
const CHIP_H = 26;
const GAP = 8;
const PAD = 12;
const HEAD = 30;
const REGION_W = CHIP_W + 2 * PAD;
const COLUMNS = 3;
const FRAME_PAD = 16;
const SOURCE_X = -300;

interface Chip {
  compartment: string;
  rows: ChipRow[];
  parts?: string[];
  suggestion?: string;
  height: number;
}

interface Placed {
  id: string;
  data: RegionData;
  x: number;
  y: number;
  chips: Chip[];
}

/** the chip of a volume: its species by submodel, its parts or its suggestion */
function chipOf(compartment: string): Chip {
  const mapped = editor.doc?.mapping?.[compartment];
  const order = (editor.doc?.instances ?? []).map((i) => i.id);
  const rows = chipRows(
    editor.species[compartment] ?? [],
    order,
    editor.expandedVolumes.has(compartment),
  );
  const parts = Array.isArray(mapped) ? mapped : undefined;
  const suggested = mapped === undefined ? editor.mappingSuggestions[compartment] : undefined;
  const suggestion = Array.isArray(suggested) ? suggested.join(" + ") : suggested;
  return {
    compartment,
    rows,
    ...(parts ? { parts } : {}),
    ...(suggestion ? { suggestion } : {}),
    height: chipHeight(rows.length, parts !== undefined || suggestion !== undefined),
  };
}

function regionHeight(chips: Chip[]): number {
  const content = chips.reduce((sum, chip) => sum + chip.height + GAP, 0);
  return HEAD + Math.max(content, CHIP_H + GAP) + PAD - GAP + 6;
}

const values = computed(() => phaseValues(editor.doc?.phases ?? []));

const regions = computed<Placed[]>(() => {
  void revision.value;
  const mapping = editor.doc?.mapping ?? {};
  const byPhase = new Map<string, Chip[]>();
  const none: Chip[] = [];
  const unmapped: Chip[] = [];
  const subdivided: Chip[] = [];
  for (const volume of editor.volumes) {
    const phase = mapping[volume.id];
    const chip = chipOf(volume.id);
    if (Array.isArray(phase)) subdivided.push(chip);
    else if (
      phase === undefined ||
      (phase !== null && !editor.phases.some((p) => p.id === phase))
    ) {
      unmapped.push(chip);
    } else if (phase === null) none.push(chip);
    else byPhase.set(phase, [...(byPhase.get(phase) ?? []), chip]);
  }

  // phases in rows of COLUMNS inside the voxel frame
  const placed: Placed[] = [];
  const rowHeights: number[] = [];
  editor.phases.forEach((phase, k) => {
    const chips = byPhase.get(phase.id) ?? [];
    const row = Math.floor(k / COLUMNS);
    rowHeights[row] = Math.max(rowHeights[row] ?? 0, regionHeight(chips));
  });
  let top = HEAD + 6;
  const rowTops = rowHeights.map((h) => {
    const at = top;
    top += h + GAP * 2;
    return at;
  });
  editor.phases.forEach((phase, k) => {
    const chips = byPhase.get(phase.id) ?? [];
    const row = Math.floor(k / COLUMNS);
    const share = values.value[phase.id];
    const subtitle = [
      phase.phase_key ?? "group",
      share === undefined ? null : `${Number((share * 100).toPrecision(3))} %`,
      phase.part_of ? `of ${phase.part_of}` : null,
      phase.fraction,
    ]
      .filter(Boolean)
      .join(" · ");
    placed.push({
      id: `r:${phase.id}`,
      data: {
        kind: "phase",
        phase: phase.id,
        title: phase.id,
        subtitle,
        color: editor.colorOf(phase.phase_key),
        width: REGION_W,
        height: rowHeights[row] ?? regionHeight(chips),
        active: hover.value === `r:${phase.id}`,
      },
      x: FRAME_PAD + (k % COLUMNS) * (REGION_W + GAP * 2),
      y: rowTops[row] ?? HEAD,
      chips,
    });
  });
  const columns = Math.min(Math.max(editor.phases.length, 1), COLUMNS);
  const frameW = 2 * FRAME_PAD + columns * REGION_W + (columns - 1) * GAP * 2;
  const frameH = Math.max(top + FRAME_PAD - GAP * 2, 160);
  const voxel: Placed = {
    id: "voxel",
    data: {
      kind: "voxel",
      title: "Voxel",
      subtitle: "Vvoxel",
      width: frameW,
      height: frameH,
    },
    x: 0,
    y: 0,
    chips: [],
  };
  const below = frameH + 3 * GAP;
  const noneRegion: Placed = {
    id: "r:none",
    data: {
      kind: "none",
      title: "No phase volume",
      subtitle: "null",
      width: REGION_W,
      height: regionHeight(none),
      active: hover.value === "r:none",
    },
    x: FRAME_PAD,
    y: below,
    chips: none,
  };
  const unmappedRegion: Placed = {
    id: "r:unmapped",
    data: {
      kind: "unmapped",
      title: "Unmapped",
      subtitle: unmapped.length ? `${unmapped.length} to map` : "none",
      width: REGION_W,
      height: regionHeight(unmapped),
      active: hover.value === "r:unmapped",
    },
    x: FRAME_PAD + REGION_W + GAP * 2,
    y: below,
    chips: unmapped,
  };
  // a volume which is the sum of others is no phase itself: its parts carry them
  const partsRegion: Placed = {
    id: "r:parts",
    data: {
      kind: "parts",
      title: "Subdivided",
      subtitle: subdivided.length ? "sum of its parts" : "none",
      width: REGION_W,
      height: regionHeight(subdivided),
      active: hover.value === "r:parts",
    },
    x: FRAME_PAD + 2 * (REGION_W + GAP * 2),
    y: below,
    chips: subdivided,
  };
  return [voxel, ...placed, noneRegion, unmappedRegion, partsRegion];
});

const nodes = computed<Node[]>(() => {
  const result: Node[] = [];
  for (const region of regions.value) {
    result.push({
      id: region.id,
      type: "region",
      position: { x: region.x, y: region.y },
      data: region.data,
      draggable: false,
      selectable: region.data.kind === "phase",
      zIndex: region.id === "voxel" ? -2 : -1,
      ...(region.data.kind === "phase" ? { parentNode: "voxel" } : {}),
      style: { width: `${region.data.width}px`, height: `${region.data.height}px` },
    });
    let y = HEAD;
    for (const chip of region.chips) {
      const volume = editor.volumes.find((v) => v.id === chip.compartment);
      result.push({
        id: `c:${chip.compartment}`,
        type: "chip",
        parentNode: region.id,
        position: { x: PAD, y },
        data: { ...chip, models: volume?.members.length ?? 0 },
        zIndex: 2,
      });
      y += chip.height + GAP;
    }
  }
  const instances = editor.doc?.instances ?? [];
  instances.forEach((instance, k) => {
    result.push({
      id: `s:${instance.id}`,
      type: "source",
      position: { x: SOURCE_X, y: k * 58 },
      data: { instance: instance.id },
      draggable: false,
    });
  });
  return result;
});

// Vue Flow measures the handles of a node once: measure them again after the
// nodes change, so that the edges start and end at their ports
watch(
  nodes,
  async () => {
    await nextTick();
    flow.updateNodeInternals();
  },
  { flush: "post" },
);
// fit the view to the composition once, not to every instance added later
let fitted = false;
flow.onNodesInitialized(async () => {
  if (!fitted) {
    fitted = true;
    await flow.fitView({ padding: 0.12, maxZoom: 1.1 });
  }
  flow.updateNodeInternals();
});

const edges = computed<Edge[]>(() => {
  const result: Edge[] = [];
  const selected = editor.selection?.type === "instance" ? editor.selection.id : null;
  for (const volume of editor.volumes) {
    const join = editor.joins.find((j) => j.id === volume.id);
    for (const member of volume.members) {
      const kept = !join || join.keep === member.instance || join.members.length < 2;
      const kind = editor.kinds[member.instance] ?? "metabolism";
      const active = selected === member.instance;
      result.push({
        id: `e:${member.instance}:${volume.id}`,
        source: `s:${member.instance}`,
        target: `c:${volume.id}`,
        selectable: false,
        focusable: false,
        style: {
          stroke: `var(--kind-${kind})`,
          strokeWidth: active ? 2.2 : 1.2,
          strokeDasharray: kept ? undefined : "4 4",
          opacity: active ? 1 : selected ? 0.15 : 0.55,
        },
      });
    }
  }
  return result;
});

function regionAt(node: GraphNode): string | null {
  const hits = flow
    .getIntersectingNodes(node)
    .filter((n) => n.type === "region" && n.id !== "voxel");
  if (hits.length === 0) return null;
  // the region with the chip's center
  const cx = node.computedPosition.x + (node.dimensions.width || CHIP_W) / 2;
  const cy = node.computedPosition.y + (node.dimensions.height || CHIP_H) / 2;
  const inside = hits.find(
    (r) =>
      cx >= r.computedPosition.x &&
      cx <= r.computedPosition.x + r.dimensions.width &&
      cy >= r.computedPosition.y &&
      cy <= r.computedPosition.y + r.dimensions.height,
  );
  return (inside ?? hits[0])?.id ?? null;
}

function onNodeDrag(event: NodeDragEvent): void {
  const node = event.node;
  hover.value = node.type === "chip" ? regionAt(node) : null;
}

function onNodeDragStop(event: NodeDragEvent): void {
  hover.value = null;
  const node = event.node;
  if (node.type !== "chip") return;
  const compartment = (node.data as { compartment: string }).compartment;
  const region = regionAt(node);
  // a drop on "Subdivided" takes the parts the service suggests, the sum of a rule
  const suggested = editor.mappingSuggestions[compartment];
  const current = editor.doc?.mapping?.[compartment];
  const target =
    region === null
      ? undefined
      : region === "r:none"
        ? null
        : region === "r:unmapped"
          ? undefined
          : region === "r:parts"
            ? Array.isArray(suggested)
              ? suggested
              : current
            : region.slice(2);
  if (region !== null && JSON.stringify(target) !== JSON.stringify(current)) {
    const where =
      target === undefined
        ? "unmapped"
        : target === null
          ? "no phase volume"
          : Array.isArray(target)
            ? target.join(" + ")
            : target;
    editor.apply((c) => setMapping(c, compartment, target), `Map ${compartment} to ${where}`);
  }
  editor.select({ type: "compartment", id: compartment });
  revision.value++;
}

function onNodeClick(event: NodeMouseEvent): void {
  const node = event.node;
  if (node.type === "chip") editor.select({ type: "compartment", id: node.data.compartment });
  else if (node.type === "source") editor.select({ type: "instance", id: node.data.instance });
  else if (node.type === "region" && node.data.phase)
    editor.select({ type: "phase", id: node.data.phase });
}
</script>

<template>
  <div class="containment">
    <VueFlow
      id="containment"
      :nodes="nodes"
      :edges="edges"
      :nodes-connectable="false"
      :delete-key-code="null"
      :min-zoom="0.2"
      :max-zoom="2"
      :elevate-nodes-on-select="false"
      @node-drag="onNodeDrag"
      @node-drag-stop="onNodeDragStop"
      @node-click="onNodeClick"
      @pane-click="editor.select(null)"
    >
      <template #node-region="props">
        <RegionNode v-bind="props" />
      </template>
      <template #node-chip="props">
        <ChipNode v-bind="props" />
      </template>
      <template #node-source="props">
        <SourceNode v-bind="props" />
      </template>
      <Background :gap="16" :size="1" pattern-color="#23262b" />
      <Controls position="bottom-left" :show-interactive="false" />
    </VueFlow>
    <div class="legend">
      <span class="muted"
        >Drag a compartment onto the phase its volume is. Select a compartment or a phase and press
        Delete to unmap or remove it.</span
      >
    </div>
  </div>
</template>

<style scoped>
.containment {
  position: absolute;
  inset: 0;
}

.legend {
  position: absolute;
  top: 10px;
  left: 10px;
  padding: 5px 10px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: rgb(27 29 33 / 92%);
  font-size: 11px;
  pointer-events: none;
}
</style>
