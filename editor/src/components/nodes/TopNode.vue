<script setup lang="ts">
import {
  PhCircleNotch,
  PhWarning,
  PhCaretDown,
  PhCaretRight,
  PhCheck,
  PhStack,
} from "@phosphor-icons/vue";
import { Handle, Position, useVueFlow } from "@vue-flow/core";
import { computed, inject, nextTick, watch } from "vue";

import type { PortKind } from "../../api/types";
import { KIND_COLOR, comparePorts, topHandle } from "../../model/ui";
import { useEditor } from "../../store/editor";
import PhaseSelect from "../PhaseSelect.vue";
import VoxelVolume from "../VoxelVolume.vue";
import { traceKey } from "../variableTrace";
import { traceColors } from "../../model/dependencies";
import PortShape from "./PortShape.vue";

const props = defineProps<{
  id: string;
  data: { automatic: boolean; toggle: () => void };
}>();
const editor = useEditor();
const variable = inject(traceKey, undefined);
function tint(id: string) {
  const role = variable?.trace?.roles.get(id);
  return role ? traceColors[role] : undefined;
}
const { updateNodeInternals } = useVueFlow();

/** the kind of port of a join, from its first member */
function kindOf(join: (typeof editor.top)[number]): PortKind {
  const m = join.members[0];
  const port = m
    ? editor.inventories[m.instance]?.ports.find((p) => p.id === m.element)
    : undefined;
  return volumes.value.has(join.id) ? "compartment" : (port?.kind ?? "input");
}

// the compartments are always shown, the other automatic joins on demand
const volumes = computed(() => new Set(editor.volumes.map((v) => v.id)));
const names = computed(() => new Map(editor.flat?.ports.map((p) => [p.id, p.name])));
const folded = computed(() => editor.top.filter((j) => j.automatic && kindOf(j) !== "compartment"));
const automaticCount = computed(() => folded.value.length);
const rows = computed(() =>
  editor.top
    .map((j) => ({ join: j, kind: kindOf(j) }))
    .filter(
      (r) =>
        props.data.automatic ||
        !r.join.automatic ||
        r.kind === "compartment" ||
        variable?.trace?.roles.has(r.join.id),
    )
    .sort((a, b) =>
      comparePorts(
        { kind: a.kind, id: a.join.id },
        { kind: b.kind, id: b.join.id },
        editor.phaseOrder,
      ),
    ),
);
const selectedJoin = computed(() =>
  editor.selection?.type === "join" ? editor.selection.id : null,
);

watch(
  () => [rows.value.map((r) => r.join.id).join(","), props.data.automatic],
  async () => {
    await nextTick();
    updateNodeInternals([props.id]);
  },
);
</script>

<template>
  <div class="top">
    <header class="hd">
      <PhStack :size="15" weight="fill" class="icon" />
      <span class="title">Top model</span>
      <PhCircleNotch
        v-if="editor.building || (!editor.flat && !editor.errors.length)"
        class="spin muted"
        :size="13"
        aria-label="Validating top model"
      />
      <PhWarning
        v-else-if="editor.errors.length || editor.warnings.length"
        :size="15"
        :style="{ color: editor.errors.length ? 'var(--error)' : 'var(--warn)' }"
        aria-label="Validation issues"
      />
      <PhCheck
        v-else
        weight="bold"
        :size="14"
        style="color: #67d4aa"
        aria-label="Top model valid"
      />
      <span class="sid mono muted">{{ editor.doc?.id }}</span>
      <button
        class="comp nodrag"
        title="Replacements, ports, deletions and SBML export"
        @click.stop="editor.compScope = ''"
      >
        SBML comp
      </button>
    </header>
    <section class="scaling">
      <strong>Total voxel volume</strong>
      <VoxelVolume />
    </section>
    <p v-if="editor.top.length === 0" class="empty muted">
      No element yet. Add a model from the library.
    </p>
    <div
      v-for="r in rows"
      :key="r.join.id"
      class="row"
      :class="{
        volume: volumes.has(r.join.id),
        on:
          selectedJoin === r.join.id ||
          (editor.selection?.type === 'compartment' && editor.selection.id === r.join.id),
        auto: r.join.automatic,
        own: r.join.own,
      }"
      :data-trace="variable?.trace?.roles.get(r.join.id)"
      :style="{
        '--phase-color': editor.volumePhases.get(r.join.id)?.color,
        '--tone': tint(r.join.id),
      }"
      :data-sbml="r.join.id"
      @click.stop="
        editor.select(
          r.join.own ? { type: 'compartment', id: r.join.id } : { type: 'join', id: r.join.id },
        )
      "
    >
      <Handle
        :id="topHandle(r.join.id, 'l')"
        type="source"
        :position="Position.Left"
        class="h-top"
      />
      <PortShape :kind="r.kind" />
      <button
        class="jid mono trace-id nodrag"
        :title="'Trace ' + r.join.id"
        :aria-label="'Trace ' + r.join.id"
        :disabled="!variable?.graph"
        @click="variable?.start(r.join.id)"
      >
        {{ r.join.id }}
      </button>
      <span v-if="names.get(r.join.id)" class="sbml-name muted">{{ names.get(r.join.id) }}</span>
      <span class="fill" />
      <span class="members">
        <i
          v-for="m in r.join.members"
          :key="m.instance"
          class="pip"
          :class="{ def: m.instance === (r.join.keep ?? r.join.members[0]?.instance) }"
          :style="{ background: KIND_COLOR[editor.kinds[m.instance] ?? ''] ?? 'var(--muted)' }"
          :title="`${m.instance}.${m.element}`"
        />
      </span>
      <button
        v-if="r.join.automatic"
        class="tag nodrag"
        :title="`Make ${r.join.id} manual`"
        :aria-label="`Make ${r.join.id} manual`"
        @click.stop="editor.makeManual(r.join.id)"
      >
        auto <PhCheck :size="12" />
      </button>
      <PhaseSelect v-if="volumes.has(r.join.id)" :volume="r.join.id" compact />
      <Handle
        :id="topHandle(r.join.id, 'r')"
        type="source"
        :position="Position.Right"
        class="h-top"
      />
    </div>
    <button v-if="automaticCount > 0" class="more nodrag" @click.stop="data.toggle()">
      <component :is="data.automatic ? PhCaretDown : PhCaretRight" :size="11" />
      {{
        data.automatic ? "Hide the automatic joins" : `Show the ${automaticCount} automatic joins`
      }}
    </button>
  </div>
</template>

<style scoped>
.comp {
  border: 1px solid #81aaf144;
  border-radius: 4px;
  background: #81aaf111;
  color: #98bfff;
  font-size: 10px;
  padding: 3px 6px;
  white-space: nowrap;
  cursor: pointer;
}
.comp:hover {
  background: #81aaf12a;
}
.top {
  width: 350px;
  border: 1.5px solid color-mix(in srgb, var(--accent) 55%, var(--line-strong));
  border-radius: 8px;
  background:
    linear-gradient(180deg, color-mix(in srgb, var(--accent) 9%, transparent), transparent 60px),
    var(--panel);
  box-shadow: var(--shadow);
  padding-bottom: 6px;
}

.hd {
  display: flex;
  align-items: center;
  gap: 7px;
  height: 32px;
  padding: 0 11px;
}

.icon {
  color: var(--accent);
}

.title {
  font-weight: 700;
  letter-spacing: 0.02em;
}

.sid {
  margin-left: auto;
  overflow: hidden;
  font-size: 10px;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.scaling {
  padding: 7px 11px 9px;
  margin-bottom: 6px;
  background: var(--raised);
  font-size: 11px;
}
.empty {
  margin: -4px 11px 6px;
  font-size: 10px;
}

.row {
  position: relative;
  display: flex;
  align-items: center;
  gap: 7px;
  height: 22px;
  padding: 0 13px;
  cursor: pointer;
}

.row.volume {
  height: 28px;
}
.jid {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex-shrink: 0;
  max-width: 46%;
  font-weight: 600;
}
.row:hover {
  background: var(--control);
}

.row.on {
  background: color-mix(in srgb, var(--accent) 18%, transparent);
}

.volume .jid {
  max-width: 26%;
}
.row.own .jid {
  font-weight: 400;
}

.row.auto .jid {
  font-weight: 400;
  color: var(--muted);
}

.fill {
  flex: 1;
}

.members {
  display: inline-flex;
  gap: 3px;
}

.pip {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  opacity: 0.8;
}

.pip.def {
  box-shadow: 0 0 0 1.5px var(--text);
  opacity: 1;
}

.more {
  display: flex;
  align-items: center;
  gap: 4px;
  width: 100%;
  height: 22px;
  margin-top: 4px;
  padding: 0 11px;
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

.tag:hover,
.tag:focus-visible {
  color: var(--text);
  background: var(--control-hover);
}
.tag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px 4px;
  color: var(--muted);
  border: 1px solid var(--line-strong);
  border-radius: 4px;
  background: transparent;
  cursor: pointer;
  font-size: 9px;
  text-transform: uppercase;
}

.top :deep(.h-top) {
  width: 8px;
  height: 8px;
  border: 1.5px solid var(--phase-color, var(--accent));
  background: var(--panel);
}
</style>
