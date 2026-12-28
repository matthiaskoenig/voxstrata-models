<script setup lang="ts">
import { PhCaretDown, PhCaretRight, PhWarning } from "@phosphor-icons/vue";
import { Handle, Position, useVueFlow } from "@vue-flow/core";
import { computed, inject, nextTick, watch } from "vue";

import type { Port, PortKind } from "../../api/types";
import {
  joinOf,
  suggestPrefix,
  setPrefix as namespaceInstance,
  isId,
  flatId,
} from "../../model/composition";
import { KIND_COLOR, PORT_LABEL, comparePorts, portHandle } from "../../model/ui";
import { useEditor } from "../../store/editor";
import { traceKey } from "../variableTrace";
import { traceColors } from "../../model/dependencies";
import PortShape from "./PortShape.vue";

const props = defineProps<{
  id: string;
  data: { instance: string; expanded: boolean; toggle: () => void; automatic?: boolean };
}>();

const editor = useEditor();
const variable = inject(traceKey, undefined);
function tint(id: string) {
  const role = variable?.trace?.roles.get(id);
  return role ? traceColors[role] : undefined;
}
const { updateNodeInternals } = useVueFlow();

const instance = computed(() => editor.doc?.instances.find((i) => i.id === props.data.instance));
const kind = computed(() => editor.kinds[props.data.instance]);
const inventory = computed(() => editor.inventories[props.data.instance]);
const failure = computed(() => editor.instanceErrors[props.data.instance]);

const suggestedPorts = computed(() => {
  const ids = new Set<string>();
  for (const s of editor.suggested) {
    if (s.a.instance === props.data.instance) ids.add(s.a.element);
    if (s.b.instance === props.data.instance) ids.add(s.b.element);
  }
  return ids;
});

function joinedAs(port: Port): string | null {
  return joinOf(editor.joins, { instance: props.data.instance, element: port.id })?.id ?? null;
}

/** whether a port is in a join the view shows: an automatic one only if it shows them */
function shownJoin(port: Port): boolean {
  const join = joinOf(editor.joins, { instance: props.data.instance, element: port.id });
  return (
    join !== undefined &&
    (props.data.automatic !== false ||
      !join.automatic ||
      port.kind === "compartment" ||
      !!variable?.trace?.roles.has(join.id))
  );
}

const groups = computed(() => {
  const kinds: PortKind[] = [
    "compartment",
    "species",
    "input",
    "output",
    "reaction",
    "functionDefinition",
  ];
  const ports = inventory.value?.ports ?? [];
  return kinds
    .map((k) => {
      // in the order of the top model: by the element a port is a member of
      const all = ports
        .filter((p) => p.kind === k)
        .sort((a, b) =>
          comparePorts(
            { kind: k, id: displayId(a) },
            { kind: k, id: displayId(b) },
            editor.phaseOrder,
          ),
        );
      const shown = props.data.expanded
        ? all
        : all.filter(
            (p) =>
              k === "compartment" ||
              shownJoin(p) ||
              suggestedPorts.value.has(p.id) ||
              variable?.trace?.root === displayId(p),
          );
      return { kind: k, label: PORT_LABEL[k], all, shown };
    })
    .filter((g) => g.all.length > 0);
});

const suggestion = computed(() =>
  instance.value && editor.doc ? suggestPrefix(editor.doc, instance.value) : "",
);
function setPrefix(raw: string) {
  const prefix = raw.trim() || undefined;
  editor.apply(
    (c) => namespaceInstance(c, props.data.instance, prefix, editor.inventories, editor.kinds),
    "Set prefix of " + props.data.instance,
  );
}
function displayId(p: Port) {
  return flatId(
    editor.joins,
    { instance: props.data.instance, element: p.id },
    editor.doc ?? undefined,
  );
}
const hidden = computed(() => groups.value.reduce((n, g) => n + g.all.length - g.shown.length, 0));

const selected = computed(
  () => editor.selection?.type === "instance" && editor.selection.id === props.data.instance,
);

watch(
  () => [groups.value.flatMap((g) => g.shown.map((p) => p.id)).join(","), props.data.expanded],
  async () => {
    await nextTick();
    updateNodeInternals([props.id]);
  },
);
</script>

<template>
  <div
    class="node"
    :class="{ selected }"
    :style="{ '--kind': KIND_COLOR[kind ?? ''] ?? 'var(--muted)' }"
  >
    <header class="hd">
      <span class="kind" />
      <span class="title mono" :data-sbml-model="data.instance">{{ data.instance }}</span>
      <span
        v-if="instance?.model.startsWith('pkdb.')"
        class="src"
        title="A liver submodel of a PBPK model of pkdb_models"
        >PBPK</span
      >
      <span class="model mono muted">{{ instance?.model }}</span>
    </header>
    <div v-if="instance" class="namespace nodrag" @click.stop>
      <label class="muted" :for="'prefix-' + instance.id">Prefix</label>
      <input
        :id="'prefix-' + instance.id"
        :name="'prefix-' + instance.id"
        class="field mono"
        :class="{ invalid: instance.prefix && !isId(instance.prefix) }"
        :value="instance.prefix ?? ''"
        :placeholder="suggestion"
        spellcheck="false"
        :title="
          instance.prefix
            ? 'Private symbols use ' + instance.prefix + '__ID. Clear to allow automatic joins.'
            : 'No prefix. Use the suggestion to isolate private symbols.'
        "
        @change="setPrefix(($event.target as HTMLInputElement).value)"
        @keydown.enter="($event.target as HTMLInputElement).blur()"
      />
      <button
        class="toggle"
        :title="instance.prefix ? 'Clear prefix' : 'Use ' + suggestion + '__ for private symbols'"
        @click="setPrefix(instance.prefix ? '' : suggestion)"
      >
        {{ instance.prefix ? "Clear" : "Use" }}
      </button>
      <button
        class="comp"
        :aria-label="'SBML comp for ' + instance.id"
        @click="editor.compScope = instance.id"
      >
        Comp
      </button>
    </div>
    <div v-if="failure" class="failure">
      <PhWarning :size="13" /> <span>{{ failure.message }}</span>
    </div>
    <div v-else-if="!inventory" class="loading muted">Loading the inventory</div>
    <template v-else>
      <section v-for="group in groups" :key="group.kind" class="group">
        <h6 v-if="group.shown.length > 0">{{ group.label }}</h6>
        <div
          v-for="port in group.shown"
          :key="port.id"
          class="port"
          :class="{
            joined: joinedAs(port) || port.kind === 'compartment',
            suggested: suggestedPorts.has(port.id),
          }"
          :data-trace="variable?.trace?.roles.get(displayId(port))"
          :style="{ '--tone': tint(displayId(port)) }"
          :data-sbml="port.id"
          :data-sbml-instance="data.instance"
        >
          <Handle
            :id="portHandle(data.instance, port.id, 'l')"
            type="source"
            :position="Position.Left"
            :class="`h-${port.kind}`"
          />
          <PortShape :kind="port.kind" />
          <button
            class="pid mono trace-id nodrag"
            :title="'Trace ' + displayId(port)"
            :aria-label="'Trace ' + displayId(port)"
            :disabled="!variable?.graph"
            @click.stop="variable?.start(displayId(port))"
          >
            {{ port.id }}
          </button>
          <i
            v-if="Object.values({ ...inventory.comp_ports, ...instance?.ports }).includes(port.id)"
            class="port-mark"
            title="Declared SBML comp port"
          />
          <span v-if="port.name && port.name !== port.id" class="sbml-name muted">{{
            port.name
          }}</span>
          <span v-if="joinedAs(port) && joinedAs(port) !== port.id" class="as mono muted">
            as {{ joinedAs(port) }}
          </span>
          <span class="fill" />
          <Handle
            :id="portHandle(data.instance, port.id, 'r')"
            type="source"
            :position="Position.Right"
            :class="`h-${port.kind}`"
          />
        </div>
      </section>
      <button v-if="data.expanded || hidden > 0" class="more nodrag" @click.stop="data.toggle()">
        <component :is="data.expanded ? PhCaretDown : PhCaretRight" :size="11" />
        {{ data.expanded ? "Show the joined ports" : `Show all ports (${hidden} more)` }}
      </button>
    </template>
  </div>
</template>

<style scoped>
.namespace {
  display: flex;
  align-items: center;
  padding: 4px 8px;
  gap: 6px;
  border-bottom: 1px solid var(--line);
  font-size: 10px;
}
.namespace input {
  flex: 1;
  min-width: 0;
  height: 21px;
  font-size: 11px;
  padding: 2px 6px;
}
.namespace button {
  color: #91b8ff;
  font-size: 10px;
  cursor: pointer;
  background: none;
  border: none;
  padding: 3px;
}
.namespace button:hover {
  color: var(--text);
}
.namespace .comp {
  background: #81aaf11a;
  border-radius: 4px;
  padding: 3px 6px;
}
.port-mark {
  width: 5px;
  height: 5px;
  flex: none;
  border-radius: 50%;
  background: #91b8ff;
}
.node {
  width: 260px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--raised);
  box-shadow: var(--shadow);
}

.node.selected {
  outline: 1.5px solid var(--accent);
  outline-offset: 1px;
}

.hd {
  display: flex;
  align-items: center;
  gap: 7px;
  height: 28px;
  padding: 0 9px;
  border-bottom: 1px solid var(--line);
  border-top: 2px solid var(--kind);
  border-radius: var(--radius) var(--radius) 0 0;
}

.kind {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--kind);
  flex: none;
}

.title {
  font-weight: 600;
  font-size: 12px;
  color: var(--text);
}

.src {
  padding: 0 4px;
  border: 1px solid color-mix(in srgb, var(--source-pkdb) 60%, transparent);
  border-radius: 3px;
  color: var(--source-pkdb);
  font-family: var(--font-mono);
  font-size: 9px;
  font-weight: 600;
  line-height: 13px;
  letter-spacing: 0.04em;
  flex: none;
}

.model {
  margin-left: auto;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.group h6 {
  margin: 6px 10px 2px;
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--faint);
}

.port {
  position: relative;
  display: flex;
  align-items: center;
  gap: 7px;
  height: 20px;
  padding: 0 12px;
}

.port:hover {
  background: var(--control);
}

.pid {
  flex-shrink: 0;
  max-width: 55%;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.port.suggested .pid {
  text-decoration: underline dotted var(--port-species);
  text-underline-offset: 3px;
}

.as {
  font-size: 10px;
  white-space: nowrap;
}

.fill {
  flex: 1;
}

.more {
  display: flex;
  align-items: center;
  gap: 4px;
  width: 100%;
  height: 22px;
  margin-top: 4px;
  padding: 0 10px;
  border: 0;
  border-top: 1px solid var(--line);
  background: transparent;
  color: var(--muted);
  font-size: 11px;
  cursor: pointer;
}

.more:hover {
  color: var(--text);
}

.failure,
.loading {
  display: flex;
  gap: 6px;
  padding: 8px 10px;
  font-size: 11px;
}

.failure {
  color: var(--warn);
}

.port :deep(.vue-flow__handle) {
  opacity: 0;
  transition: opacity 0.1s;
}

.port:hover :deep(.vue-flow__handle),
.port.joined :deep(.vue-flow__handle),
:global(.vue-flow__container.connecting) .port :deep(.vue-flow__handle) {
  opacity: 1;
}

.port :deep(.h-species) {
  background: var(--port-species);
}

.port :deep(.h-input) {
  background: var(--port-input);
}

.port :deep(.h-output) {
  background: var(--port-output);
}
</style>
