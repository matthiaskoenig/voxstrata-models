<script setup lang="ts">
import { Background } from "@vue-flow/background";
import { Controls } from "@vue-flow/controls";
import {
  type Connection,
  ConnectionMode,
  type Edge,
  type EdgeMouseEvent,
  MarkerType,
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
import { addInstance, connect, disconnect, placed } from "../model/composition";
import { MODEL_MIME, joinable, parseHandle, portHandle } from "../model/ui";
import { useEditor } from "../store/editor";

const editor = useEditor();
const flow = useVueFlow("wiring");
const expanded = ref<Set<string>>(new Set());
const notice = ref<string | null>(null);
const selectedEdge = ref<string | null>(null);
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
      editor.joins.some((j) =>
        j.members.some((m) => m.instance === instance && m.element === p.id),
      ),
  );
  const groups = new Set(shown.map((p) => p.kind)).size;
  return 28 + shown.length * 20 + groups * 18 + 34;
}

/** the positions of the nodes: from the layout, else in columns */
const positions = computed<Record<string, Position>>(() => {
  const saved = editor.doc?.layout?.wiring ?? {};
  const result: Record<string, Position> = {};
  const instances = editor.doc?.instances ?? [];
  const models = instances.filter((i) => editor.kinds[i.id] !== "glue");
  const glue = instances.filter((i) => editor.kinds[i.id] === "glue");
  models.forEach((i, k) => (result[`i:${i.id}`] = saved[`i:${i.id}`] ?? { x: k * COLUMN, y: 0 }));
  // glue in a column right of the models, as tall as its joined ports
  const glueX = Math.max(models.length, 1) * COLUMN;
  let glueY = 0;
  for (const i of glue) {
    result[`i:${i.id}`] = saved[`i:${i.id}`] ?? { x: glueX, y: glueY };
    glueY += estimatedHeight(i.id) + 40;
  }
  return result;
});

const nodes = computed<Node[]>(() =>
  (editor.doc?.instances ?? []).map((i) => ({
    id: `i:${i.id}`,
    type: "instance",
    position: positions.value[`i:${i.id}`] ?? { x: 0, y: 0 },
    data: { instance: i.id, expanded: expanded.value.has(i.id), toggle: () => toggle(i.id) },
  })),
);

function sides(a: string, b: string): ["l" | "r", "l" | "r"] {
  const pa = positions.value[`i:${a}`]?.x ?? 0;
  const pb = positions.value[`i:${b}`]?.x ?? 0;
  return pa <= pb ? ["r", "l"] : ["l", "r"];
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
  const selectedJoin = editor.selection?.type === "join" ? editor.selection.id : null;
  for (const join of editor.joins) {
    const kept = join.members.find((m) => m.instance === join.keep) ?? join.members[0];
    if (!kept) continue;
    for (const m of join.members) {
      if (m === kept) continue;
      const [sa, sb] = sides(kept.instance, m.instance);
      const renamed = kept.element !== join.id || m.element !== join.id;
      const id = `j|${join.id}|${m.instance}|${m.element}`;
      const active = selectedJoin === join.id || selectedEdge.value === id;
      result.push({
        id,
        source: `i:${kept.instance}`,
        target: `i:${m.instance}`,
        sourceHandle: portHandle(kept.instance, kept.element, sa),
        targetHandle: portHandle(m.instance, m.element, sb),
        data: { join: join.id, member: m },
        label: renamed ? join.id : undefined,
        selectable: true,
        animated: false,
        markerEnd: {
          type: MarkerType.ArrowClosed,
          width: 14,
          height: 14,
          color: active ? "#d2462a" : join.automatic ? "#5d636c" : "#c9ced6",
        },
        style: {
          stroke: active
            ? "var(--accent)"
            : join.automatic
              ? "var(--faint)"
              : "var(--port-compartment)",
          strokeWidth: active ? 2.2 : 1.4,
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

function isValidConnection(connection: Connection): boolean {
  const a = parseHandle(connection.sourceHandle);
  const b = parseHandle(connection.targetHandle);
  if (!a || !b || a.type !== "port" || b.type !== "port") return false;
  if (a.instance === b.instance) return false;
  const ka = portKind(a.instance, a.element);
  const kb = portKind(b.instance, b.element);
  return ka !== undefined && kb !== undefined && joinable(ka, kb);
}

function onConnect(connection: Connection): void {
  const a = parseHandle(connection.sourceHandle);
  const b = parseHandle(connection.targetHandle);
  if (!a || !b || !isValidConnection(connection)) return;
  if (a.type !== "port" || b.type !== "port") return;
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
  editor.select({ type: "instance", id: (event.node.data as { instance: string }).instance });
}

function onEdgeClick(event: EdgeMouseEvent): void {
  selectedEdge.value = event.edge.id;
  const data = event.edge.data as { join: string };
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
      ? `Move ${event.node.id.slice(2)}`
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
      <span><i class="line solid" /> join</span>
      <span><i class="line dashed" /> automatic join</span>
      <span class="muted"
        >Drag between ports to join them. Select an edge or a model and press Delete.</span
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
