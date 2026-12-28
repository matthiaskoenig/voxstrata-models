<script setup lang="ts">
import { Background } from "@vue-flow/background";
import { Controls } from "@vue-flow/controls";
import {
  type Connection,
  ConnectionMode,
  Handle,
  Position as HandlePosition,
  type Edge,
  type EdgeMouseEvent,
  type Node,
  type NodeDragEvent,
  type NodeMouseEvent,
  VueFlow,
  useVueFlow,
} from "@vue-flow/core";
import { PhDrop, PhGraph, PhCube } from "@phosphor-icons/vue";
import { useSpatialTools } from "../spatial";
import VariableTrace from "../components/VariableTrace.vue";
import { traceKey, useVariableTrace } from "../components/variableTrace";
import { phaseLabel, traceColors } from "../model/dependencies";

import PhasesPanel from "../components/PhasesPanel.vue";
import { MiniMap } from "@vue-flow/minimap";
import { computed, nextTick, onBeforeUnmount, onMounted, provide, ref, watch } from "vue";

import type { Position } from "../api/types";
import InstanceNode from "../components/nodes/InstanceNode.vue";
import TopNode from "../components/nodes/TopNode.vue";
import {
  type Member,
  type TopElement,
  addInstance,
  connect,
  disconnect,
  placed,
  setMapping,
} from "../model/composition";
import {
  type BoardFocus,
  BOARD_COLORS,
  MODEL_MIME,
  couples,
  joinable,
  parseHandle,
  portHandle,
  topHandle,
} from "../model/ui";
import { useEditor } from "../store/editor";

const editor = useEditor();
const flow = useVueFlow("wiring");
const spatial = useSpatialTools();
const domainBoard = spatial?.useDomainBoard();
const variable = useVariableTrace();
provide(traceKey, variable);
const tracedDomain = ref<string>();
const pinnedTree = ref<string>();
const activeDomain = computed(
  () =>
    tracedDomain.value ??
    domainBoard?.rows.value.find((r) => r.id === pinnedTree.value && r.enabled)?.id,
);
const expanded = ref<Set<string>>(new Set());
const notice = ref<string | null>(null);
const selectedEdge = ref<string | null>(null);
/** whether the top model shows its automatic joins and their edges */
const automatic = ref(editor.doc?.instances.some((i) => i.model === "blocks.tumor_state") ?? false);
let noticeTimer: ReturnType<typeof setTimeout> | undefined;

const COLUMN = 340;

function say(text: string): void {
  notice.value = text;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => (notice.value = null), 4000);
}

function toggle(id: string): void {
  const next = new Set(expanded.value);
  if (next.has(id)) next.delete(id);
  else next.add(id);
  expanded.value = next;
}

/** the height of an instance node which shows its joined ports, in px */
function estimatedHeight(instance: string): number {
  const ports = editor.inventories[instance]?.ports ?? [];
  const shown = ports.filter(
    (p) =>
      p.kind === "compartment" ||
      editor.joins.some(
        (j) =>
          showsElement({ ...j, own: false }) &&
          j.members.some((m) => m.instance === instance && m.element === p.id),
      ),
  );
  const groups = new Set(shown.map((p) => p.kind)).size;
  return 56 + shown.length * 20 + groups * 18 + 34;
}

// Keep the workflow left to right. Account for expanded ports and voxel equations.
const heights = ref<Record<string, number>>({});
flow.onNodesChange((changes) => {
  for (const change of changes) {
    if (change.type === "dimensions" && change.dimensions?.height)
      heights.value[change.id] = change.dimensions.height;
  }
});
const positions = computed<Record<string, Position>>(() => {
  const saved = editor.doc?.layout?.wiring ?? {};
  const result: Record<string, Position> = {};
  const instances = editor.doc?.instances ?? [];
  const ordered = [
    ...instances.filter((i) => !couples(editor.kinds[i.id])),
    ...instances.filter((i) => couples(editor.kinds[i.id])),
  ];
  let y = 0;
  let right = 0;
  for (const i of ordered) {
    const id = "i:" + i.id;
    const at = saved[id] ?? { x: 0, y };
    result[id] = at;
    y = Math.max(y, at.y + (heights.value[id] || estimatedHeight(i.id)) + 36);
    right = Math.max(right, at.x + COLUMN);
  }
  const top = saved.top ?? { x: Math.max(COLUMN, right), y: 0 };
  result.top = top;
  if (!spatial) {
    result.phases = saved.phases ?? { x: top.x + 450, y: top.y };
    return result;
  }
  // The graph has two inputs: models above, geometry below. Both feed the phases.
  const domains = saved.domains ?? {
    x: top.x + 24,
    y: top.y + (heights.value.top || 200) + 32,
  };
  result.domains = domains;
  result.geometry = saved.geometry ?? {
    x: top.x - COLUMN,
    y: Math.max(y, domains.y),
  };
  const lowerEdge = domains.y + (heights.value.domains || 190);
  result.phases = saved.phases ?? {
    x: Math.max(right, top.x + 450),
    y: top.y + Math.max(0, (lowerEdge - top.y - (heights.value.phases || 300)) / 2),
  };
  return result;
});

const nodes = computed<Node[]>(() => [
  {
    id: "top",
    type: "top",
    position: positions.value.top!,
    data: { automatic: automatic.value, toggle: () => (automatic.value = !automatic.value) },
  },
  ...["phases", ...(spatial ? ["domains"] : []), ...(editor.preset ? ["geometry"] : [])].map(
    (id) => ({
      id,
      type: id,
      position: positions.value[id]!,
      data: {},
      dragHandle: ".card-head",
      selectable: false,
    }),
  ),
  ...(editor.doc?.instances ?? []).map((i) => ({
    id: `i:${i.id}`,
    type: "instance",
    position: positions.value[`i:${i.id}`] ?? { x: 0, y: 0 },
    data: {
      instance: i.id,
      expanded: expanded.value.has(i.id),
      toggle: () => toggle(i.id),
      automatic: automatic.value,
    },
  })),
]);

/** the sides of a port of a submodel and of the top model which face each other */
function sides(instance: string): ["l" | "r", "l" | "r"] {
  const x = positions.value[`i:${instance}`]?.x ?? 0;
  const top = positions.value.top?.x ?? COLUMN;
  return x <= top ? ["r", "l"] : ["l", "r"];
}

// Vue Flow measures the handles of a node once: measure them again after the
// nodes change, so that the edges start and end at their ports
watch(
  [nodes, () => domainBoard?.rows.value],
  async () => {
    await nextTick();
    flow.updateNodeInternals();
  },
  { flush: "post" },
);
// fit the view to the composition once it is loaded and built, when its nodes have
// their ports and the top model its elements, and again when a model is added, so
// that a new model is in view; not when one is moved or removed
let fitted: { key: string; count: number } | null = null;
const ready = computed(
  () =>
    editor.doc !== null &&
    !editor.building &&
    editor.doc.instances.every((i) => editor.inventories[i.id] !== undefined),
);
type CanvasFocus = Exclude<BoardFocus, "fields">;
let focused: CanvasFocus = "all";
function focus(target: CanvasFocus, duration = 220) {
  focused = target;
  const ids =
    target === "all"
      ? undefined
      : target === "models"
        ? ["top", ...(editor.doc?.instances.map((i) => "i:" + i.id) ?? [])]
        : target === "phases"
          ? ["top", "phases"]
          : editor.preset
            ? ["domains", "geometry", "phases"]
            : ["domains", "phases"];
  void flow.fitView({
    nodes: ids,
    padding: { top: "48px", left: "42px", bottom: "42px", right: "32px" },
    maxZoom: target === "all" ? 1.15 : 1.35,
    duration,
  });
}
defineExpose({ focus });
let resizeTimer: ReturnType<typeof setTimeout>;
let fitTimer: ReturnType<typeof setTimeout>;
watch(
  () => [flow.dimensions.value.width, flow.dimensions.value.height],
  () => {
    if (!fitted) return;
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => focus(focused, 0), 100);
  },
);
onBeforeUnmount(() => {
  clearTimeout(resizeTimer);
  clearTimeout(noticeTimer);
  clearTimeout(fitTimer);
});

async function fit(): Promise<void> {
  if (!ready.value || !editor.doc) return;
  const key = editor.path ?? editor.doc.id;
  const count = editor.doc.instances.length;
  const grown = fitted !== null && fitted.key === key && count > fitted.count;
  if (fitted?.key === key && !grown) {
    fitted.count = count;
    return;
  }
  fitted = { key, count };
  await nextTick();
  flow.updateNodeInternals();
  clearTimeout(fitTimer);
  fitTimer = setTimeout(() => focus("all", grown ? 200 : 0), 60);
}
watch(ready, fit, { flush: "post" });
watch(
  () => editor.preset?.id,
  async (id) => {
    pinnedTree.value = undefined;
    tracedDomain.value = undefined;
    if (!id && focused !== "domains") return;
    await nextTick();
    clearTimeout(fitTimer);
    fitTimer = setTimeout(() => focus(focused === "domains" && id ? "domains" : "all"), 80);
  },
);
flow.onNodesInitialized(() => {
  void fit();
  flow.updateNodeInternals();
});

flow.onError((error) => console.warn(`wiring: ${error.message}`));

/**
 * Whether the view shows an element of the top model: the compartments always, so that
 * every model is seen as a member of the top model, the other automatic joins on
 * demand.
 */
function showsElement(element: TopElement): boolean {
  if (!element.automatic || automatic.value || variable.trace?.roles.has(element.id)) return true;
  return editor.compartments.some((c) => c.id === element.id);
}

const edges = computed<Edge[]>(() => {
  const result: Edge[] = [];
  const selectedJoin = editor.selection?.type === "join" ? editor.selection.id : null;
  const selectedVolume = editor.selection?.type === "compartment" ? editor.selection.id : null;
  const selectedPhase = editor.selection?.type === "phase" ? editor.selection.id : null;
  // every member is joined to the element of the top model, none to another member
  for (const join of editor.top) {
    if (!showsElement(join)) continue;
    const phase = editor.volumePhases.get(join.id);
    const source = join.keep ?? join.members[0]?.instance;
    for (const m of join.members) {
      const [sm, st] = sides(m.instance);
      const id = `j|${join.id}|${m.instance}|${m.element}`;
      const active =
        selectedJoin === join.id ||
        selectedEdge.value === id ||
        selectedVolume === join.id ||
        selectedPhase === phase?.id;
      const definition = m.instance === source;
      result.push({
        id,
        source: `i:${m.instance}`,
        target: "top",
        sourceHandle: portHandle(m.instance, m.element, sm),
        targetHandle: topHandle(join.id, st),
        data: { join: join.id, member: m },
        selectable: true,
        style: {
          stroke:
            phase?.color ??
            (active
              ? "var(--accent)"
              : join.automatic
                ? "var(--faint)"
                : "var(--port-compartment)"),
          strokeWidth: active ? 3 : phase || (definition && !join.own) ? 1.8 : 1.2,
          strokeDasharray: join.automatic ? "4 4" : undefined,
        },
      });
    }
  }
  for (const [id, phase] of editor.volumePhases) {
    const active = selectedVolume === id || selectedPhase === phase.id || selectedJoin === id;
    result.push({
      id: "map|" + id,
      source: "top",
      target: "phases",
      sourceHandle: topHandle(id, "r"),
      targetHandle: "phase|" + phase.id,
      data: { volume: id },
      selectable: false,
      style: { stroke: phase.color, strokeWidth: active ? 3 : 1.8 },
    });
  }
  const phase = selectedPhase ?? editor.volumePhases.get(selectedVolume ?? selectedJoin ?? "")?.id;
  for (const edge of domainBoard?.links(activeDomain.value, phase) ?? []) {
    if (edge.id === selectedEdge.value) {
      edge.style = { ...edge.style, strokeWidth: 3.3, opacity: 1, strokeDasharray: "none" };
    }
    result.push(edge);
  }
  if (variable.trace) {
    const { roles } = variable.trace;
    for (const edge of result) {
      const { join, volume, phase } = edge.data;
      // Preserve the tree colors and independent domain hover.
      if (!join && !volume && !phase) continue;
      const role = roles.get(join ?? volume ?? phaseLabel(phase));
      edge.style = {
        ...edge.style,
        ...(role ? { stroke: traceColors[role], strokeWidth: role === "focus" ? 3.5 : 2.5 } : {}),
        opacity: role ? 1 : 0.16,
      };
    }
  }
  return result;
});

function portKind(instance: string, element: string) {
  return editor.inventories[instance]?.ports.find((p) => p.id === element)?.kind;
}

/**
 * The two ports a connection joins: two ports of submodels, or a port and an
 * element of the top model, which stands for one of its members.
 */
function ends(connection: Connection): [Member, Member] | null {
  const a = parseHandle(connection.sourceHandle);
  const b = parseHandle(connection.targetHandle);
  if (!a || !b || (a.type === "top" && b.type === "top")) return null;
  const port = a.type === "port" ? a : b.type === "port" ? b : null;
  const member = (h: typeof a): Member | null => {
    if (h.type === "port") return { instance: h.instance, element: h.element };
    if (h.type === "top") {
      const join = editor.top.find((j) => j.id === h.join);
      return join?.members.find((m) => m.instance !== port?.instance) ?? null;
    }
    return null;
  };
  const x = member(a);
  const y = member(b);
  return x && y ? [x, y] : null;
}

/** whether a connection is a port and the element of the top model it is a member of */
function isMembership(connection: Connection): boolean {
  const a = parseHandle(connection.sourceHandle);
  const b = parseHandle(connection.targetHandle);
  const port = a?.type === "port" ? a : b?.type === "port" ? b : null;
  const element = a?.type === "top" ? a : b?.type === "top" ? b : null;
  if (!port || !element) return false;
  return (
    editor.top
      .find((e) => e.id === element.join)
      ?.members.some((m) => m.instance === port.instance && m.element === port.element) ?? false
  );
}

function phaseConnection(connection: Connection) {
  const reverse = connection.source === "phases";
  if (
    (reverse ? connection.target : connection.source) !== "top" ||
    (reverse ? connection.source : connection.target) !== "phases"
  )
    return;
  const handle = parseHandle(reverse ? connection.targetHandle : connection.sourceHandle);
  if (handle?.type !== "top" || !editor.volumes.some((v) => v.id === handle.join)) return;
  const target = reverse ? connection.sourceHandle : connection.targetHandle;
  const phase = editor.phases.find((p) => "phase|" + p.id === target);
  if (phase) return { volume: handle.join, phase: phase.id };
}

function isValidConnection(connection: Connection): boolean {
  if (phaseConnection(connection) || domainBoard?.connection(connection)) return true;
  if (connection.source === "geometry" && connection.target === "domains") return true;
  // Vue Flow validates the edges it is given too: a membership is one of them
  if (isMembership(connection)) return true;
  const found = ends(connection);
  if (!found) return false;
  const [a, b] = found;
  if (a.instance === b.instance) return false;
  const ka = portKind(a.instance, a.element);
  const kb = portKind(b.instance, b.element);
  return ka !== undefined && kb !== undefined && joinable(ka, kb);
}

function onConnect(connection: Connection): void {
  const domainLink = domainBoard?.connection(connection);
  if (domainLink) {
    domainBoard?.bind(domainLink.domain, domainLink.phase, true);
    editor.select({ type: "phase", id: domainLink.phase });
    return;
  }
  const link = phaseConnection(connection);
  if (link) {
    editor.apply(
      (c) => setMapping(c, link.volume, link.phase),
      `Map ${link.volume} to ${link.phase}`,
    );
    editor.select({ type: "compartment", id: link.volume });
    return;
  }
  if (isMembership(connection)) return;
  const found = ends(connection);
  if (!found || !isValidConnection(connection)) return;
  const [a, b] = found;
  const result = connect(editor.doc!, editor.inventories, editor.kinds, a, b);
  if (!result.ok) {
    say(result.reason);
    return;
  }
  editor.reviewJoin(result.join, result.composition);
}

function onNodeClick(event: NodeMouseEvent): void {
  selectedEdge.value = null;
  if (event.node.type !== "instance") return;
  editor.select({ type: "instance", id: (event.node.data as { instance: string }).instance });
}

watch(
  () => editor.selection,
  (selection) => {
    if (
      selection?.type === "phase" &&
      selectedEdge.value?.startsWith("domain|") &&
      selectedEdge.value.endsWith("|" + selection.id)
    )
      return;
    if (selection?.type !== "join" || !selectedEdge.value?.startsWith("j|" + selection.id + "|"))
      selectedEdge.value = null;
  },
);

function onEdgeClick(event: EdgeMouseEvent): void {
  if (event.edge.data?.domain) {
    const { phase } = event.edge.data;
    if (phase) {
      selectedEdge.value = event.edge.id;
      editor.select({ type: "phase", id: phase });
      say(`${event.edge.data.domain} · ${phase} · Delete to unmap`);
    } else {
      selectedEdge.value = null;
      editor.select(null);
    }
    return;
  }
  if (event.edge.data?.volume) {
    selectedEdge.value = null;
    editor.select({ type: "compartment", id: event.edge.data.volume });
    return;
  }
  const data = event.edge.data as { join: string; member: Member };
  // the edge of a volume of one instance is no join: it selects the instance
  if (!editor.joins.some((j) => j.id === data.join)) {
    selectedEdge.value = null;
    editor.select({ type: "instance", id: data.member.instance });
    return;
  }
  selectedEdge.value = event.edge.id;
  editor.select({ type: "join", id: data.join });
}

function onNodeDragStop(event: NodeDragEvent): void {
  editor.apply(
    (c) => {
      let next = c;
      for (const node of event.nodes) next = placed(next, "wiring", node.id, node.position);
      return next;
    },
    event.nodes.length === 1
      ? `Move ${event.node.id === "top" ? "the top model" : event.node.id.replace(/^i:/, "")}`
      : `Move ${event.nodes.length} cards`,
  );
}

function onPaneClick(): void {
  selectedEdge.value = null;
  editor.select(null);
}

function removeSelectedEdge(): void {
  const edge = edges.value.find((e) => e.id === selectedEdge.value);
  if (!edge || !editor.doc) return;
  if (edge.data?.domain && edge.data.phase) {
    domainBoard?.bind(edge.data.domain, edge.data.phase, false);
    selectedEdge.value = null;
    editor.select(null);
    notice.value = null;
    return;
  }
  const { member, join } = edge.data as {
    member: { instance: string; element: string };
    join: string;
  };
  editor.apply(
    (c) => disconnect(c, editor.inventories, editor.kinds, member),
    `Disconnect ${member.instance}.${member.element} from ${join}`,
  );
  selectedEdge.value = null;
  editor.select(null);
}

function onKey(event: KeyboardEvent): void {
  const target = event.target as HTMLElement | null;
  if (editor.inspected || target?.closest("dialog")) return;
  if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
  if (event.key === "Escape" && variable.open) {
    variable.close();
    return;
  }
  // an edge first; the selected instance the shell removes
  if ((event.key === "Delete" || event.key === "Backspace") && selectedEdge.value) {
    event.preventDefault();
    removeSelectedEdge();
  }
}

function onDragOver(event: DragEvent): void {
  if (event.dataTransfer?.types.includes(MODEL_MIME)) {
    event.preventDefault();
    event.dataTransfer.dropEffect = "copy";
  }
}

function onDrop(event: DragEvent): void {
  const id = event.dataTransfer?.getData(MODEL_MIME);
  const model = editor.library.find((entry) => entry.id === id);
  if (!model) return;
  event.preventDefault();
  const at = flow.screenToFlowCoordinate({ x: event.clientX, y: event.clientY });
  let added = "";
  editor.apply((c) => {
    const result = addInstance(c, editor.inventories, model);
    added = result.id;
    return placed(result.composition, "wiring", `i:${result.id}`, at);
  }, `Add ${model.id}`);
  editor.select({ type: "instance", id: added });
}

// on the document, which the event reaches before the window of the shell
onMounted(() => document.addEventListener("keydown", onKey));
onBeforeUnmount(() => document.removeEventListener("keydown", onKey));
</script>

<template>
  <div class="wiring" @dragover="onDragOver" @drop="onDrop">
    <VueFlow
      id="wiring"
      :nodes="nodes"
      :edges="edges"
      :connection-mode="ConnectionMode.Loose"
      :is-valid-connection="isValidConnection"
      :delete-key-code="null"
      :min-zoom="0.2"
      :max-zoom="2"
      :default-edge-options="{ type: 'default' }"
      @connect="onConnect"
      @node-click="onNodeClick"
      @edge-click="onEdgeClick"
      @edge-mouse-enter="tracedDomain = $event.edge.data?.domain"
      @edge-mouse-leave="tracedDomain = undefined"
      @node-drag-stop="onNodeDragStop"
      @pane-click="onPaneClick"
    >
      <template #node-top="props">
        <TopNode v-bind="props" />
      </template>
      <template #node-instance="props">
        <InstanceNode v-bind="props" />
      </template>
      <template #node-phases>
        <section class="card phases">
          <header class="card-head"><PhDrop weight="fill" :size="16" />Voxel phases</header>
          <div class="nodrag">
            <PhasesPanel>
              <template #handle="{ phase }">
                <Handle
                  type="target"
                  :position="HandlePosition.Left"
                  :id="'phase|' + phase.id"
                  class="phase-handle"
                  :style="{ background: editor.colorOf(phase.phase_key) }"
                />
              </template>
            </PhasesPanel>
          </div>
        </section>
      </template>
      <template #node-domains>
        <section v-if="spatial" class="card domains">
          <header class="card-head">
            <PhGraph weight="bold" :size="16" />Tissue domains
            <span
              class="source"
              :title="editor.preset?.id ?? 'Load a geometry from the domain library'"
            >
              {{ editor.preset?.name ?? "No geometry" }}
            </span>
          </header>
          <div class="nodrag">
            <component
              :is="spatial.BoardDomains"
              :active="activeDomain"
              @trace="tracedDomain = $event"
            >
              <template #ports="{ row }">
                <Handle
                  v-if="editor.preset"
                  :id="'label|' + row.id"
                  type="target"
                  :position="HandlePosition.Left"
                  :connectable="false"
                  class="domain-handle"
                  :style="{ background: row.color }"
                />
                <Handle
                  :id="'domain|' + row.id"
                  type="source"
                  :position="HandlePosition.Right"
                  class="domain-handle"
                  :style="{ background: row.color }"
                  :title="'Drag to bind a phase to ' + row.name"
                />
              </template>
            </component>
          </div>
        </section>
      </template>
      <template #node-geometry>
        <section v-if="spatial && editor.preset" class="card geometry">
          <header class="card-head">
            <PhCube weight="bold" :size="16" />Geometry
            <span class="source" :title="editor.preset.id">{{ editor.preset.name }}</span>
          </header>
          <Handle
            id="geometry"
            type="source"
            :position="HandlePosition.Right"
            :connectable="false"
            class="domain-handle"
          />
          <div class="nodrag">
            <component
              :is="spatial.DomainPreview"
              :preset="editor.preset"
              :trace="tracedDomain"
              @highlight="pinnedTree = $event"
            />
          </div>
        </section>
      </template>
      <Background :gap="16" :size="1" pattern-color="#23262b" />
      <Controls position="bottom-left" :show-interactive="false" />
      <MiniMap
        v-if="nodes.length > 9"
        position="bottom-right"
        :pannable="true"
        :zoomable="true"
        mask-color="rgb(11 12 14 / 70%)"
        node-color="#2a2e34"
        node-stroke-color="#3a3f47"
      />
    </VueFlow>
    <VariableTrace v-if="variable.open" />
    <div class="legend">
      <button
        class="trace-button"
        :aria-pressed="variable.open"
        :disabled="!variable.open && !variable.graph"
        @click="variable.open ? variable.close() : variable.start()"
      >
        <PhGraph :size="13" />Trace variable
      </button>
      <span><i class="line solid" />Model join</span>
      <span><i class="line dashed" />Automatic</span>
      <span><i class="line phase" />Phase mapping</span>
      <span v-if="spatial"><i class="line domain" />Geometry</span>
      <span class="muted"
        >Drag to connect<template v-if="spatial"> · Hover domains to trace</template></span
      >
    </div>
    <Transition name="fade">
      <div v-if="notice" class="notice" role="status">{{ notice }}</div>
    </Transition>
  </div>
</template>

<style scoped>
.wiring {
  position: absolute;
  inset: 0;
  container-type: inline-size;
  display: flex;
  flex-direction: column;
}
.wiring > .vue-flow {
  flex: 1;
  min-height: 0;
}
.wiring :deep([data-trace]) {
  box-shadow: inset 3px 0 var(--tone);
  background: color-mix(in srgb, var(--tone) 12%, transparent);
}
.wiring :deep([data-trace] .trace-id) {
  color: var(--tone);
}
.wiring :deep(.trace-id),
.trace-button {
  border: none;
  padding: 0;
  background: none;
  text-align: left;
  cursor: pointer;
}
.wiring :deep(.trace-id:not(:disabled):hover) {
  text-decoration: underline;
  text-underline-offset: 2px;
}
.wiring :deep(.trace-id:disabled),
.trace-button:disabled {
  cursor: default;
}
.trace-button {
  display: flex;
  align-items: center;
  gap: 5px;
  pointer-events: auto;
  color: #90bdf8;
  white-space: nowrap;
}
.trace-button[aria-pressed="true"],
.trace-button:hover {
  color: var(--text);
}
.trace-button:disabled {
  color: var(--muted);
}

.card {
  width: 310px;
  padding: 0 10px 10px;
  --type: v-bind("BOARD_COLORS.domains");
  border: 1px solid color-mix(in srgb, var(--type) 35%, var(--line));
  border-radius: 8px;
  box-shadow: var(--shadow);
  background: var(--panel);
}
.card.domains {
  width: 302px;
  padding-bottom: 7px;
}
.card.geometry {
  width: 260px;
}
.card.phases {
  --type: v-bind("BOARD_COLORS.phases");
}
.card-head {
  height: 32px;
  margin: 0 -10px 6px;
  padding: 0 10px;
  background: color-mix(in srgb, var(--type) 8%, var(--panel));
  border-radius: 7px 7px 0 0;
  display: flex;
  align-items: center;
  gap: 7px;
  cursor: grab;
  font-weight: 700;
}
.card-head svg {
  color: var(--type);
}
.source {
  margin-left: auto;
  font-size: 11px;
  font-weight: 500;
  color: var(--type);
}
.card :deep(.domain-handle) {
  width: 11px;
  height: 11px;
  border: 2px solid var(--panel);
  background: var(--type);
}
.line.domain {
  border-color: v-bind("BOARD_COLORS.domains");
}
.card :deep(.phase-handle) {
  width: 12px;
  height: 12px;
  left: -12px;
  border: 2px solid var(--panel);
}
.line.phase {
  border-image: linear-gradient(to right, #e88375, #75b9e6, #879a34) 1;
}
.legend {
  position: absolute;
  top: 10px;
  left: 10px;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 5px 10px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: rgb(27 29 33 / 92%);
  max-width: calc(100% - 20px);
  flex-wrap: wrap;
  font-size: 11px;
  pointer-events: none;
}

.legend span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.line {
  display: inline-block;
  width: 18px;
  height: 0;
  border-top: 1.5px solid var(--port-compartment);
}

.line.dashed {
  border-top: 1.5px dashed var(--faint);
}

.notice {
  position: absolute;
  top: 46px;
  left: 50%;
  transform: translateX(-50%);
  max-width: 520px;
  padding: 7px 12px;
  border: 1px solid var(--warn);
  border-radius: var(--radius);
  background: var(--panel);
  color: var(--text);
  box-shadow: var(--shadow);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
@container (max-width: 740px) {
  .legend span.muted {
    display: none;
  }
}
@container (max-width: 500px) {
  .legend span {
    display: none;
  }
}
</style>
