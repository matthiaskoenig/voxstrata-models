<script setup lang="ts">
import { PhCircleNotch, PhFunction, PhMagnifyingGlass, PhWarning, PhX } from "@phosphor-icons/vue";
import katex from "katex";
import "katex/dist/katex.min.css";
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";

import type { Equation, EquationSection, Equations, SymbolInfo } from "../api/types";
import { KIND_COLOR } from "../model/ui";
import { type Piece, useEditor } from "../store/editor";

const editor = useEditor();
const section = ref<EquationSection | "symbols">("odes");
const query = ref("");
const hovered = ref<{ symbol: SymbolInfo; x: number; y: number } | null>(null);
const flash = ref<string | null>(null);
const body = ref<HTMLElement | null>(null);

const SECTIONS: { id: EquationSection; label: string; note: string }[] = [
  { id: "odes", label: "ODE system", note: "The states change with the rates and the rate rules." },
  { id: "reactions", label: "Rates", note: "The rates of the reactions." },
  { id: "assignments", label: "Assignment rules", note: "They hold at every time." },
  { id: "initial", label: "Initial values", note: "The values at the start." },
  { id: "algebraic", label: "Algebraic rules", note: "Constraints which hold at every time." },
  { id: "events", label: "Events", note: "Changes when a condition becomes true." },
  { id: "functions", label: "Functions", note: "The function definitions." },
];

const piece = computed(() => editor.inspected as Piece);
const result = computed(() => editor.equationsOf(piece.value));
const equations = computed<Equations | null>(() =>
  result.value && "sections" in result.value ? result.value : null,
);
const failure = computed(() =>
  result.value && !("sections" in result.value) ? result.value.message : null,
);

/** the pieces to switch between: the flat model, the instances, a library model */
const pieces = computed(() => {
  const list: { piece: Piece; label: string; sub: string; color: string }[] = [];
  if (editor.doc) {
    list.push({
      piece: { type: "flat" },
      label: "Composed model",
      sub: `${editor.doc.id} (flat)`,
      color: "var(--accent)",
    });
    for (const i of editor.doc.instances) {
      list.push({
        piece: { type: "instance", id: i.id },
        label: i.id,
        sub: i.model,
        color: KIND_COLOR[editor.kinds[i.id] ?? ""] ?? "var(--muted)",
      });
    }
  }
  const p = piece.value;
  if (
    p.type === "library" &&
    !list.some((x) => x.piece.type === "library" && x.piece.id === p.id)
  ) {
    const model = editor.library.find((m) => m.id === p.id);
    list.push({
      piece: p,
      label: model?.name ?? p.id,
      sub: `${p.id} (library)`,
      color: KIND_COLOR[model?.kind ?? ""] ?? "var(--muted)",
    });
  }
  return list;
});

function same(a: Piece, b: Piece): boolean {
  return a.type === b.type && (a.type === "flat" || (b.type !== "flat" && a.id === b.id));
}

const title = computed(() => {
  const p = piece.value;
  if (p.type === "flat") return `${editor.doc?.id ?? ""}, the composed model`;
  if (p.type === "instance")
    return `${p.id}, an instance of ${editor.doc?.instances.find((i) => i.id === p.id)?.model ?? ""}`;
  return editor.library.find((m) => m.id === p.id)?.name ?? p.id;
});

const counts = computed(() => {
  const result: Record<string, number> = {};
  for (const s of SECTIONS) result[s.id] = equations.value?.sections[s.id]?.length ?? 0;
  result.symbols = Object.keys(equations.value?.symbols ?? {}).length;
  return result;
});
const shownSections = computed(() =>
  SECTIONS.filter(
    (s) => ["odes", "reactions", "assignments", "initial"].includes(s.id) || counts.value[s.id],
  ),
);

/** the ids an equation names: its variable and the symbols of its sides */
function idsOf(eq: Equation): string[] {
  const ids = [...`${eq.lhs} ${eq.lines.join(" ")}`.matchAll(/pk=([^}]+)\}/g)].map(
    (m) => m[1] ?? "",
  );
  return eq.variable ? [eq.variable, ...ids] : ids;
}

const filtered = computed<Equation[]>(() => {
  if (section.value === "symbols") return [];
  const list = equations.value?.sections[section.value] ?? [];
  const q = query.value.trim().toLowerCase();
  if (!q) return list;
  return list.filter((eq) => idsOf(eq).some((id) => id.toLowerCase().includes(q)));
});

const symbols = computed(() => {
  const q = query.value.trim().toLowerCase();
  return Object.values(equations.value?.symbols ?? {})
    .filter((s) => !q || s.id.toLowerCase().includes(q) || (s.name ?? "").toLowerCase().includes(q))
    .sort((a, b) => a.kind.localeCompare(b.kind) || a.id.localeCompare(b.id));
});

const KATEX = {
  displayMode: true,
  throwOnError: false,
  strict: false,
  trust: (context: { command: string }) => context.command === "\\htmlData",
  output: "html" as const,
};

function tex(eq: Equation): string {
  const [first, ...rest] = eq.lines;
  const more = rest.map((line) => ` \\\\ &\\quad ${line}`).join("");
  const source = `\\begin{aligned} ${eq.lhs} &= ${first ?? ""}${more} \\end{aligned}`;
  return katex.renderToString(source, KATEX);
}

function symbolTex(s: SymbolInfo): string {
  return katex.renderToString(`\\htmlData{pk=${s.id}}{\\mathrm{${s.id.replace(/_/g, "\\_")}}}`, {
    ...KATEX,
    displayMode: false,
  });
}

function format(value: number | null): string {
  return value === null ? "" : String(Number(value.toPrecision(4)));
}

function originLabel(origin: string): string {
  return origin.replace(/_/g, " ");
}

/** the section and equation which define a symbol */
function definition(id: string): { section: EquationSection; index: number } | null {
  for (const s of ["odes", "assignments", "reactions", "initial", "algebraic"] as const) {
    const index = (equations.value?.sections[s] ?? []).findIndex((eq) => eq.variable === id);
    if (index >= 0) return { section: s, index };
  }
  return null;
}

async function jump(id: string): Promise<void> {
  const found = definition(id);
  if (!found) {
    section.value = "symbols";
    query.value = id;
    return;
  }
  query.value = "";
  section.value = found.section;
  await nextTick();
  const row = body.value?.querySelector(`[data-variable="${CSS.escape(id)}"]`);
  row?.scrollIntoView({ block: "center", behavior: "smooth" });
  flash.value = id;
  setTimeout(() => (flash.value = flash.value === id ? null : flash.value), 1400);
}

function symbolAt(event: MouseEvent): string | null {
  const el = (event.target as HTMLElement | null)?.closest("[data-pk]");
  return el?.getAttribute("data-pk") ?? null;
}

function onOver(event: MouseEvent): void {
  const id = symbolAt(event);
  const symbol = id ? equations.value?.symbols[id] : undefined;
  hovered.value = symbol ? { symbol, x: event.clientX, y: event.clientY } : null;
}

function onClick(event: MouseEvent): void {
  const id = symbolAt(event);
  if (id) void jump(id);
}

function onKey(event: KeyboardEvent): void {
  if (event.key === "Escape") editor.inspect(null);
}

watch(piece, () => {
  query.value = "";
  hovered.value = null;
});

onMounted(() => window.addEventListener("keydown", onKey));
onBeforeUnmount(() => window.removeEventListener("keydown", onKey));
</script>

<template>
  <div class="overlay" role="dialog" aria-label="Equations" @click.self="editor.inspect(null)">
    <div class="sheet">
      <aside class="pieces">
        <h5 class="section-title">Pieces</h5>
        <button
          v-for="p in pieces"
          :key="`${p.piece.type}:${'id' in p.piece ? p.piece.id : ''}`"
          class="piece"
          :class="{ on: same(p.piece, piece) }"
          :style="{ '--tone': p.color }"
          @click="editor.inspect(p.piece)"
        >
          <span class="name mono">{{ p.label }}</span>
          <span class="sub mono muted">{{ p.sub }}</span>
        </button>
      </aside>
      <section class="main">
        <header class="head">
          <PhFunction :size="16" weight="bold" class="fx" />
          <span class="title">{{ title }}</span>
          <span class="fill" />
          <label class="search">
            <PhMagnifyingGlass :size="13" class="muted" />
            <input v-model="query" placeholder="Filter by id" aria-label="Filter by id" />
          </label>
          <button class="btn icon ghost" title="Close (Esc)" @click="editor.inspect(null)">
            <PhX :size="14" />
          </button>
        </header>
        <nav class="tabs" role="tablist">
          <button
            v-for="s in shownSections"
            :key="s.id"
            role="tab"
            :class="{ on: section === s.id }"
            :aria-selected="section === s.id"
            @click="section = s.id"
          >
            {{ s.label }} <span class="count mono">{{ counts[s.id] }}</span>
          </button>
          <button
            role="tab"
            :class="{ on: section === 'symbols' }"
            :aria-selected="section === 'symbols'"
            @click="section = 'symbols'"
          >
            Symbols <span class="count mono">{{ counts.symbols }}</span>
          </button>
        </nav>
        <div
          ref="body"
          class="body"
          @mouseover="onOver"
          @mouseleave="hovered = null"
          @click="onClick"
        >
          <p v-if="failure" class="error-text">{{ failure }}</p>
          <p v-else-if="!equations" class="muted loading">
            <PhCircleNotch :size="14" class="spin" /> Typesetting the equations
          </p>
          <template v-else>
            <p v-for="(u, k) in equations.unsupported" :key="`u${k}`" class="unsupported">
              <PhWarning :size="13" /> The ODE system does not express the {{ u.kind
              }}{{ u.element ? ` of ${u.element}` : "" }}.
            </p>
            <template v-if="section === 'symbols'">
              <table class="symbols">
                <thead>
                  <tr>
                    <th>Symbol</th>
                    <th>Id</th>
                    <th>Name</th>
                    <th>Kind</th>
                    <th class="num">Value</th>
                    <th>Unit</th>
                    <th>Constant</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="s in symbols" :key="s.id">
                    <td v-html="symbolTex(s)" />
                    <td class="mono">{{ s.id }}</td>
                    <td>{{ s.name ?? "" }}</td>
                    <td class="muted">{{ s.kind }}</td>
                    <td class="mono num">{{ format(s.value) }}</td>
                    <td class="mono muted">{{ s.units ?? "" }}</td>
                    <td class="muted">{{ s.constant ? "yes" : "" }}</td>
                  </tr>
                </tbody>
              </table>
            </template>
            <template v-else>
              <p class="note muted">{{ SECTIONS.find((s) => s.id === section)?.note }}</p>
              <p v-if="filtered.length === 0" class="muted">No equation.</p>
              <div
                v-for="(eq, k) in filtered"
                :key="`${section}${k}`"
                class="eq"
                :class="{ flash: eq.variable !== null && flash === eq.variable }"
                :data-variable="eq.variable ?? undefined"
              >
                <div class="tex" v-html="tex(eq)" />
                <span class="origin muted">{{ originLabel(eq.origin) }}</span>
              </div>
            </template>
          </template>
        </div>
        <footer class="foot muted">
          Hover a symbol for its id, name and unit. Click it to go to the equation which defines it.
        </footer>
      </section>
    </div>
    <div
      v-if="hovered"
      class="tip"
      :style="{ left: `${hovered.x + 12}px`, top: `${hovered.y + 14}px` }"
    >
      <b class="mono">{{ hovered.symbol.id }}</b>
      <span class="muted">{{ hovered.symbol.kind }}</span>
      <span v-if="hovered.symbol.name">{{ hovered.symbol.name }}</span>
      <span class="mono">
        {{ format(hovered.symbol.value) }} {{ hovered.symbol.units ?? "" }}
      </span>
    </div>
  </div>
</template>

<style scoped>
.overlay {
  position: absolute;
  inset: 0;
  z-index: 20;
  display: grid;
  place-items: stretch;
  padding: 18px;
  background: rgb(5 6 8 / 62%);
}

.sheet {
  display: flex;
  min-height: 0;
  border: 1px solid var(--line-strong);
  border-radius: 6px;
  background: var(--panel);
  box-shadow: var(--shadow);
  overflow: hidden;
}

.pieces {
  display: flex;
  flex-direction: column;
  gap: 3px;
  width: 230px;
  padding: 0 8px 8px;
  overflow-y: auto;
  border-right: 1px solid var(--line);
}

.piece {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  padding: 6px 8px;
  border: 0;
  border-left: 3px solid var(--tone);
  border-radius: var(--radius);
  background: transparent;
  color: var(--text);
  text-align: left;
  cursor: pointer;
}

.piece:hover {
  background: var(--raised);
}

.piece.on {
  background: var(--control);
}

.piece .sub {
  max-width: 100%;
  overflow: hidden;
  font-size: 10px;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.main {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}

.head {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 40px;
  padding: 0 10px 0 14px;
  border-bottom: 1px solid var(--line);
}

.fx {
  color: var(--accent);
}

.title {
  font-weight: 600;
}

.fill {
  flex: 1;
}

.search {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 200px;
  height: 26px;
  padding: 0 8px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--control);
}

.search input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
}

.tabs {
  display: flex;
  gap: 2px;
  padding: 6px 10px 0;
  border-bottom: 1px solid var(--line);
}

.tabs button {
  height: 28px;
  padding: 0 12px;
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  color: var(--muted);
  cursor: pointer;
}

.tabs button.on {
  border-bottom-color: var(--accent);
  color: var(--text);
}

.count {
  margin-left: 4px;
  font-size: 10px;
  color: var(--faint);
}

.body {
  flex: 1;
  min-height: 0;
  padding: 8px 18px 18px;
  overflow: auto;
}

.note {
  margin: 4px 0 10px;
  font-size: 11px;
}

.loading {
  display: flex;
  align-items: center;
  gap: 8px;
}

.unsupported {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 6px 0;
  color: var(--warn);
  font-size: 11px;
}

.eq {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 2px 8px;
  border-bottom: 1px solid var(--line);
  border-radius: 3px;
  transition: background 0.4s;
}

.eq:hover {
  background: rgb(255 255 255 / 2.5%);
}

.eq.flash {
  background: color-mix(in srgb, var(--accent) 22%, transparent);
}

.tex {
  flex: 1;
  min-width: 0;
  overflow-x: auto;
  color: var(--text);
  font-size: 15px;
}

.tex :deep(.katex-display) {
  margin: 6px 0;
  text-align: left;
}

.tex :deep(.katex-display > .katex) {
  text-align: left;
}

.body :deep([data-pk]) {
  border-radius: 2px;
  cursor: pointer;
}

.body :deep([data-pk]:hover) {
  background: color-mix(in srgb, var(--accent) 30%, transparent);
}

.origin {
  flex: none;
  width: 110px;
  font-size: 10px;
  text-align: right;
}

.symbols {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
}

.symbols th {
  position: sticky;
  top: 0;
  padding: 6px 8px;
  background: var(--panel);
  color: var(--muted);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-align: left;
  text-transform: uppercase;
}

.symbols td {
  padding: 3px 8px;
  border-bottom: 1px solid var(--line);
}

.num {
  text-align: right;
}

.foot {
  padding: 6px 14px;
  border-top: 1px solid var(--line);
  font-size: 11px;
}

.tip {
  position: fixed;
  z-index: 30;
  display: flex;
  flex-direction: column;
  gap: 2px;
  max-width: 320px;
  padding: 6px 9px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  background: var(--raised);
  box-shadow: var(--shadow);
  font-size: 11px;
  pointer-events: none;
}

.spin {
  animation: spin 0.9s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.error-text {
  color: var(--error);
}
</style>
