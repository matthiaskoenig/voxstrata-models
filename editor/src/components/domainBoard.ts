import { computed } from "vue";
import type { Connection, Edge } from "@vue-flow/core";
import { BOARD_COLORS, TREE_COLORS } from "../model/ui";
import type { TreeId } from "../api/types";
import { useEditor } from "../store/editor";

/** The matrix, links and edits all use the same resolved domain bindings. */
export function useDomainBoard() {
  const editor = useEditor();
  const phases = computed(
    () => new Map(editor.phases.map((p) => [p.id, editor.colorOf(p.phase_key)])),
  );
  const rows = computed(() =>
    editor.domainCatalog
      .filter((domain) => !editor.preset || editor.preset.labels.includes(domain.id))
      .map((domain) => {
        const value = editor.domainMap[domain.id];
        const keys = domain.phase_keys;
        const defaults = editor.phases
          .filter((p) => keys === null || (p.phase_key && keys.includes(p.phase_key)))
          .map((p) => p.id);
        return {
          ...domain,
          color: TREE_COLORS[domain.id as TreeId] ?? BOARD_COLORS.domains,
          enabled: value !== undefined,
          automatic: value === null,
          ids: value === undefined ? [] : (value ?? defaults),
        };
      }),
  );

  function change(id: string, value: string[] | null | undefined) {
    const domains = { ...editor.domainMap };
    if (value === undefined) delete domains[id];
    else domains[id] = value;
    editor.apply(
      (c) => ({ ...c, domains }),
      value === undefined
        ? `Remove domain ${id}`
        : value === null
          ? `Use defaults for ${id}`
          : `Map phases to ${id}`,
    );
  }

  function bind(domain: string, phase: string, enabled: boolean) {
    const row = rows.value.find((r) => r.id === domain);
    if (!row?.enabled || !phases.value.has(phase) || row.ids.includes(phase) === enabled) return;
    change(domain, enabled ? [...row.ids, phase] : row.ids.filter((id) => id !== phase));
  }

  function connection(link: Connection) {
    const reverse = link.source === "phases";
    if (
      (reverse ? link.target : link.source) !== "domains" ||
      (reverse ? link.source : link.target) !== "phases"
    )
      return;
    const source = reverse ? link.targetHandle : link.sourceHandle;
    const target = reverse ? link.sourceHandle : link.targetHandle;
    const row = rows.value.find((r) => r.enabled && "domain|" + r.id === source);
    const phase = editor.phases.find((p) => "phase|" + p.id === target);
    if (row && phase) return { domain: row.id, phase: phase.id };
  }

  function links(activeDomain?: string, activePhase?: string): Edge[] {
    const edges: Edge[] = [];
    const tracing = Boolean(activeDomain || activePhase);
    for (const row of rows.value) {
      if (!row.enabled) continue;
      const active = activeDomain
        ? activeDomain === row.id
        : !!activePhase && row.ids.includes(activePhase);
      if (editor.preset) {
        edges.push({
          id: "geometry|" + row.id,
          source: "geometry",
          target: "domains",
          sourceHandle: "geometry",
          targetHandle: "label|" + row.id,
          selectable: false,
          focusable: false,
          deletable: false,
          data: { domain: row.id },
          style: {
            stroke: row.color,
            strokeWidth: active ? 2.8 : 1.6,
            opacity: tracing && !active ? 0.18 : 0.9,
          },
        });
      }
      for (const id of row.ids) {
        const color = phases.value.get(id);
        if (!color) continue;
        const match = activeDomain ? activeDomain === row.id : activePhase === id;
        edges.push({
          id: `domain|${row.id}|${id}`,
          source: "domains",
          target: "phases",
          sourceHandle: "domain|" + row.id,
          targetHandle: "phase|" + id,
          selectable: false,
          interactionWidth: 8,
          data: { domain: row.id, phase: id },
          style: {
            stroke: color,
            strokeWidth: match ? 2.8 : 1.5,
            opacity: tracing ? (match ? 1 : 0.12) : 0.7,
            strokeDasharray: row.automatic ? "4 3" : undefined,
          },
        });
      }
    }
    return edges;
  }
  return { rows, change, bind, connection, links };
}
