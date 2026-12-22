<script setup lang="ts">
import { Background } from "@vue-flow/background";
import { Controls } from "@vue-flow/controls";
import {
  type Connection,
  ConnectionMode,
  type Edge,
  type EdgeMouseEvent,
  type Node,
  type NodeDragEvent,
  type NodeMouseEvent,
  VueFlow,
  useVueFlow,
} from "@vue-flow/core";
import { MiniMap } from "@vue-flow/minimap";
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";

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
} from "../model/composition";
import { MODEL_MIME, couples, joinable, parseHandle, portHandle, topHandle } from "../model/ui";
import { useEditor } from "../store/editor";

const editor = useEditor();
const flow = useVueFlow("wiring");
const expanded = ref<Set<string>>(new Set());
const notice = ref<string | null>(null);
const selectedEdge = ref<string | null>(null);
/** whether the top model shows its automatic joins and their edges */
const automatic = ref(false);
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
  return 28 + shown.length * 20 + groups * 18 + 34;
}

/**
 * The positions of the nodes: from the layout, else the top model in the middle
 * and the submodels in a column on each side of it, the models first, then the
 * adaptors and blocks.
 */
const positions = computed<Record<string, Position>>(() => {
  const saved = editor.doc?.layout?.wiring ?? {};
  const result: Record<string, Position> = {};
  const instances = editor.doc?.instances ?? [];
  const ordered = [
    ...instances.filter((i) => !couples(editor.kinds[i.id])),
    ...instances.filter((i) => couples(editor.kinds[i.id])),
  ];
  const heights = [0, 0];
  for (const i of ordered) {
    const side = heights[0]! <= heights[1]! ? 0 : 1;
    result[`i:${i.id}`] = saved[`i:${i.id}`] ?? { x: side * 2 * COLUMN, y: heights[side]! };
    heights[side]! += estimatedHeight(i.id) + 40;
  }
  // the top model between the saved submodels, or right of them if one is in the middle
  const saved_ = instances.map((i) => saved[`i:${i.id}`]).filter((p) => p !== undefined);
  if (saved.top) result.top = saved.top;
  else if (saved_.length === instances.length && saved_.length > 0) {
    const xs = saved_.map((p) => p.x);
    const mid = (Math.min(...xs) + Math.max(...xs)) / 2;
    const free = !xs.some((x) => Math.abs(x - mid) < COLUMN - 40);
    result.top = {
      x: free ? mid : Math.max(...xs) + COLUMN,
      y: Math.min(...saved_.map((p) => p.y)),
    };
  } else result.top = { x: COLUMN, y: 0 };
  return result;
});

const nodes = computed<Node[]>(() => [
  {
    id: "top",
    type: "top",
    position: positions.value.top ?? { x: COLUMN, y: 0 },
    data: { automatic: automatic.value, toggle: () => (automatic.value = !automatic.value) },
  },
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
  nodes,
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
  setTimeout(
    () => void flow.fitView({ padding: 0.12, maxZoom: 1.1, duration: grown ? 200 : 0 }),
    60,
  );
}
watch(ready, fit, { flush: "post" });
flow.onNodesInitialized(() => {
  void fit();
  flow.updateNodeInternals();
});

flow.onError((error) => console.warn(`wiring: ${error.message}`));

/**
 * Whether the view shows an element of the top model: the volumes always, so that
 * every model is seen as a member of the top model, the other automatic joins on
 * demand.
 */
function showsElement(element: TopElement): boolean {
  if (!element.automatic || automatic.value) return true;
  const m = element.members[0];
  return m !== undefined && portKind(m.instance, m.element) === "compartment";
}

const edges = computed<Edge[]>(() => {
  const result: Edge[] = [];
  const selectedJoin = editor.selection?.type === "join" ? editor.selection.id : null;
  // every member is joined to the element of the top model, none to another member
  for (const join of editor.top) {
    if (!showsElement(join)) continue;
    const source = join.keep ?? join.members[0]?.instance;
    for (const m of join.members) {
      const [sm, st] = sides(m.instance);
      const id = `j|${join.id}|${m.instance}|${m.element}`;
      const active = selectedJoin === join.id || selectedEdge.value === id;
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
          stroke: active
            ? "var(--accent)"
            : join.automatic
              ? "var(--faint)"
              : "var(--port-compartment)",
          strokeWidth: active ? 2.2 : definition && !join.own ? 1.8 : 1.2,
          strokeDasharray: join.automatic ? "4 4" : undefined,
        },
      });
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

function isValidConnection(connection: Connection): boolean {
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
  if (isMembership(connection)) return;
  const found = ends(connection);
  if (!found || !isValidConnection(connection)) return;
  const [a, b] = found;
  const result = connect(editor.doc!, editor.inventories, editor.kinds, a, b);
  if (!result.ok) {
    say(result.reason);
    return;
  }
  editor.apply(() => result.composition, `Join ${result.join}`);
  editor.select({ type: "join", id: result.join });
}

function onNodeClick(event: NodeMouseEvent): void {
  selectedEdge.value = null;
  if (event.node.type !== "instance") return;
  editor.select({ type: "instance", id: (event.node.data as { instance: string }).instance });
}

function onEdgeClick(event: EdgeMouseEvent): void {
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
      ? `Move ${event.node.id === "top" ? "the top model" : event.node.id.slice(2)}`
      : `Move ${event.nodes.length} models`,
  );
}

function onPaneClick(): void {
  selectedEdge.value = null;
  editor.select(null);
}

function removeSelectedEdge(): void {
  const edge = edges.value.find((e) => e.id === selectedEdge.value);
  if (!edge || !editor.doc) return;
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
  if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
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
  const model = event.dataTransfer?.getData(MODEL_MIME);
  if (!model) return;
  event.preventDefault();
  const at = flow.screenToFlowCoordinate({ x: event.clientX, y: event.clientY });
  let added = "";
  editor.apply((c) => {
    const result = addInstance(c, editor.inventories, model);
    added = result.id;
    return placed(result.composition, "wiring", `i:${result.id}`, at);
  }, `Add ${model}`);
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
      @node-drag-stop="onNodeDragStop"
      @pane-click="onPaneClick"
    >
      <template #node-top="props">
        <TopNode v-bind="props" />
      </template>
      <template #node-instance="props">
        <InstanceNode v-bind="props" />
      </template>
      <Background :gap="16" :size="1" pattern-color="#23262b" />
      <Controls position="bottom-left" :show-interactive="false" />
      <MiniMap
        position="bottom-right"
        :pannable="true"
        :zoomable="true"
        mask-color="rgb(11 12 14 / 70%)"
        node-color="#2a2e34"
        node-stroke-color="#3a3f47"
      />
    </VueFlow>
    <div class="legend">
      <span><i class="line solid" /> member of an element of the top model</span>
      <span><i class="line dashed" /> automatic</span>
      <span class="muted"
        >Drag between ports, or from a port to the top model, to join. Select an edge or a model and
        press Delete.</span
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
</style>
