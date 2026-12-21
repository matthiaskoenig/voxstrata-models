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
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";

import type { Position } from "../api/types";
import FieldNode from "../components/nodes/FieldNode.vue";
import TargetNode from "../components/nodes/TargetNode.vue";
import { bindField, placed, unbindField } from "../model/composition";
import { fieldHandle, parseHandle, targetHandle } from "../model/ui";
import { useEditor } from "../store/editor";

const editor = useEditor();
const flow = useVueFlow("fields");
const expanded = ref<Set<string>>(new Set());
const selectedEdge = ref<string | null>(null);

const FIELD_H = 92;
const TARGETS_X = 420;

function toggle(id: string): void {
  const next = new Set(expanded.value);
  if (next.has(id)) next.delete(id);
  else next.add(id);
  expanded.value = next;
}

const bound = computed(() => new Set((editor.doc?.fields ?? []).flatMap((f) => f.targets)));

function targetsHeight(instance: string): number {
  const all = editor.targets[instance] ?? [];
  const shown = expanded.value.has(instance)
    ? all.length
    : all.filter((t) => bound.value.has(t.id)).length;
  return 30 + Math.max(shown, 1) * 22 + 24;
}

const positions = computed<Record<string, Position>>(() => {
  const saved = editor.doc?.layout?.fields ?? {};
  const result: Record<string, Position> = {};
  (editor.doc?.fields ?? []).forEach(
    (f, k) => (result[`f:${f.id}`] = saved[`f:${f.id}`] ?? { x: 0, y: k * (FIELD_H + 20) }),
  );
  let y = 0;
  for (const i of editor.doc?.instances ?? []) {
    result[`t:${i.id}`] = saved[`t:${i.id}`] ?? { x: TARGETS_X, y };
    y += targetsHeight(i.id) + 28;
  }
  return result;
});

const nodes = computed<Node[]>(() => [
  ...(editor.doc?.fields ?? []).map((f) => ({
    id: `f:${f.id}`,
    type: "field",
    position: positions.value[`f:${f.id}`] ?? { x: 0, y: 0 },
    data: { field: f.id },
  })),
  ...(editor.doc?.instances ?? []).map((i) => ({
    id: `t:${i.id}`,
    type: "targets",
    position: positions.value[`t:${i.id}`] ?? { x: TARGETS_X, y: 0 },
    data: { instance: i.id, expanded: expanded.value.has(i.id), toggle: () => toggle(i.id) },
  })),
]);

/** the instance whose node shows a target */
const ownerOf = computed(() => {
  const result: Record<string, string> = {};
  for (const [instance, targets] of Object.entries(editor.targets))
    for (const t of targets) result[t.id] = instance;
  return result;
});

const edges = computed<Edge[]>(() => {
  const result: Edge[] = [];
  const selectedField = editor.selection?.type === "field" ? editor.selection.id : null;
  for (const f of editor.doc?.fields ?? []) {
    for (const target of f.targets) {
      const owner = ownerOf.value[target];
      if (!owner) continue;
      const id = `b|${f.id}|${target}`;
      const active = selectedEdge.value === id || selectedField === f.id;
      result.push({
        id,
        source: `f:${f.id}`,
        target: `t:${owner}`,
        sourceHandle: fieldHandle(f.id),
        targetHandle: targetHandle(target),
        data: { field: f.id, target },
        markerEnd: {
          type: MarkerType.ArrowClosed,
          width: 14,
          height: 14,
          color: active ? "#d2462a" : "#c4d65a",
        },
        style: {
          stroke: active ? "var(--accent)" : "var(--field)",
          strokeWidth: active ? 2.2 : 1.5,
        },
      });
    }
  }
  return result;
});

watch(
  nodes,
  async () => {
    await nextTick();
    flow.updateNodeInternals();
  },
  { flush: "post" },
);
let fitted = false;
flow.onNodesInitialized(async () => {
  if (!fitted) {
    fitted = true;
    await flow.fitView({ padding: 0.12, maxZoom: 1.1 });
  }
  flow.updateNodeInternals();
});

function ends(connection: Connection): { field: string; target: string } | null {
  const a = parseHandle(connection.sourceHandle);
  const b = parseHandle(connection.targetHandle);
  const field = a?.type === "field" ? a.field : b?.type === "field" ? b.field : null;
  const target = a?.type === "target" ? a.target : b?.type === "target" ? b.target : null;
  return field && target ? { field, target } : null;
}

function isValidConnection(connection: Connection): boolean {
  return ends(connection) !== null;
}

function onConnect(connection: Connection): void {
  const found = ends(connection);
  if (!found) return;
  editor.apply(
    (c) => bindField(c, found.field, found.target),
    `Set ${found.target} from field ${found.field}`,
  );
  editor.select({ type: "field", id: found.field });
}

function onNodeClick(event: NodeMouseEvent): void {
  selectedEdge.value = null;
  const data = event.node.data as { field?: string; instance?: string };
  if (data.field) editor.select({ type: "field", id: data.field });
  else if (data.instance) editor.select({ type: "instance", id: data.instance });
}

function onEdgeClick(event: EdgeMouseEvent): void {
  selectedEdge.value = event.edge.id;
  editor.select({ type: "field", id: (event.edge.data as { field: string }).field });
}

function onNodeDragStop(event: NodeDragEvent): void {
  editor.apply(
    (c) => {
      let next = c;
      for (const node of event.nodes) next = placed(next, "fields", node.id, node.position);
      return next;
    },
    event.nodes.length === 1
      ? `Move ${event.node.id.slice(2)}`
      : `Move ${event.nodes.length} nodes`,
  );
}

function onPaneClick(): void {
  selectedEdge.value = null;
  editor.select(null);
}

function onKey(event: KeyboardEvent): void {
  const target = event.target as HTMLElement | null;
  if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
  if ((event.key === "Delete" || event.key === "Backspace") && selectedEdge.value) {
    const edge = edges.value.find((e) => e.id === selectedEdge.value);
    event.preventDefault();
    selectedEdge.value = null;
    if (!edge) return;
    const { field, target: sid } = edge.data as { field: string; target: string };
    editor.apply((c) => unbindField(c, field, sid), `Unset ${sid} from field ${field}`);
  }
}

// on the document, which the event reaches before the window of the shell
onMounted(() => document.addEventListener("keydown", onKey));
onBeforeUnmount(() => document.removeEventListener("keydown", onKey));
</script>

<template>
  <div class="fields">
    <VueFlow
      id="fields"
      :nodes="nodes"
      :edges="edges"
      :connection-mode="ConnectionMode.Loose"
      :is-valid-connection="isValidConnection"
      :delete-key-code="null"
      :min-zoom="0.2"
      :max-zoom="2"
      @connect="onConnect"
      @node-click="onNodeClick"
      @edge-click="onEdgeClick"
      @node-drag-stop="onNodeDragStop"
      @pane-click="onPaneClick"
    >
      <template #node-field="props">
        <FieldNode v-bind="props" />
      </template>
      <template #node-targets="props">
        <TargetNode v-bind="props" />
      </template>
      <Background :gap="16" :size="1" pattern-color="#23262b" />
      <Controls position="bottom-left" :show-interactive="false" />
    </VueFlow>
    <div class="legend">
      <span><i class="line" /> sets at the start</span>
      <span class="muted"
        >Drag from a field to an input to let the field set it. Select an edge or a field and press
        Delete.</span
      >
    </div>
    <div v-if="(editor.doc?.fields ?? []).length === 0" class="hint">
      <p>No field yet.</p>
      <p class="muted">
        A field is external numerical information of a voxel, such as its position in the lobulus or
        the amount of a protein. Add one in the panel on the left.
      </p>
    </div>
  </div>
</template>

<style scoped>
.fields {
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
  border-top: 1.5px solid var(--field);
}

.hint {
  position: absolute;
  top: 56px;
  left: 50%;
  width: 380px;
  padding: 12px 14px;
  transform: translateX(-50%);
  border: 1px dashed color-mix(in srgb, var(--field) 60%, transparent);
  border-radius: 12px;
  background: var(--panel);
  text-align: center;
}

.hint p {
  margin: 0 0 4px;
}
</style>
