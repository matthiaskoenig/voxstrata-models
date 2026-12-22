<script setup lang="ts">
import { PhCaretDown, PhCaretRight, PhStack } from "@phosphor-icons/vue";
import { Handle, Position, useVueFlow } from "@vue-flow/core";
import { computed, nextTick, watch } from "vue";

import type { PortKind } from "../../api/types";
import { KIND_COLOR, topHandle } from "../../model/ui";
import { useEditor } from "../../store/editor";
import PortShape from "./PortShape.vue";

const props = defineProps<{
  id: string;
  data: { automatic: boolean; toggle: () => void };
}>();
const editor = useEditor();
const { updateNodeInternals } = useVueFlow();

/** the kind of port of a join, from its first member */
function kindOf(join: (typeof editor.top)[number]): PortKind {
  const m = join.members[0];
  const port = m
    ? editor.inventories[m.instance]?.ports.find((p) => p.id === m.element)
    : undefined;
  return port?.kind ?? "input";
}

// the volumes are always shown, the other automatic joins on demand
const folded = computed(() => editor.top.filter((j) => j.automatic && kindOf(j) !== "compartment"));
const automaticCount = computed(() => folded.value.length);
const rows = computed(() =>
  editor.top
    .map((j) => ({ join: j, kind: kindOf(j) }))
    .filter((r) => props.data.automatic || !r.join.automatic || r.kind === "compartment")
    .sort(
      (a, b) =>
        ["compartment", "species", "input", "output"].indexOf(a.kind) -
          ["compartment", "species", "input", "output"].indexOf(b.kind) ||
        a.join.id.localeCompare(b.join.id),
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
      <span class="sid mono muted">{{ editor.doc?.id }}</span>
    </header>
    <p class="sub muted">
      Its elements join the elements of the submodels, which are equal members.
    </p>
    <p v-if="editor.top.length === 0" class="empty muted">
      No element yet. Add a model from the library.
    </p>
    <div
      v-for="r in rows"
      :key="r.join.id"
      class="row"
      :class="{ on: selectedJoin === r.join.id, auto: r.join.automatic, own: r.join.own }"
      :title="`${r.join.id}: ${r.join.members.map((m) => `${m.instance}.${m.element}`).join(', ')}`"
      @click.stop="
        editor.select(
          r.join.own
            ? { type: 'instance', id: r.join.members[0]?.instance ?? '' }
            : { type: 'join', id: r.join.id },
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
      <span class="jid mono">{{ r.join.id }}</span>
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
      <span v-if="r.join.automatic" class="tag muted">auto</span>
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
.top {
  width: 270px;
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

.sub,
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

.row:hover {
  background: var(--control);
}

.row.on {
  background: color-mix(in srgb, var(--accent) 18%, transparent);
}

.jid {
  font-weight: 600;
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

.tag {
  font-size: 9px;
  text-transform: uppercase;
}

.top :deep(.h-top) {
  width: 8px;
  height: 8px;
  border: 1.5px solid var(--accent);
  background: var(--panel);
}
</style>
