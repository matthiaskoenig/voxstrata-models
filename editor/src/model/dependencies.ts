import type { Field, Inventory, ResolvedPhase } from "../api/types";

type Link = NonNullable<Inventory["dependencies"]>[number];
type Direction = "upstream" | "downstream";
export type TraceRole = Direction | "focus" | "feedback";

export const traceColors: Record<TraceRole, string> = {
  upstream: "#84baff",
  downstream: "#63d9ae",
  feedback: "#d9a2ff",
  focus: "#ffca70",
};

// Separate board IDs from SBML SIds, which cannot contain spaces.
export const phaseLabel = (id: string) => "Phase · " + id;

export function dependencyGraph(
  model: Inventory,
  fields: Field[],
  phases: ResolvedPhase[],
  volumes: Map<string, { id: string }>,
) {
  const links: Link[] = [...(model.dependencies ?? [])];
  const symbols = new Set([
    ...model.compartments.map((s) => s.id),
    ...model.parameters.map((s) => s.id),
    ...model.species.map((s) => s.id),
    ...model.reactions.map((s) => s.id),
    ...(model.functions ?? []),
    ...links.flatMap(([source, target]) => [source, target]),
  ]);
  const upstream = new Map<string, Link[]>();
  const downstream = new Map<string, Link[]>();
  for (const field of fields) {
    for (const id of field.targets) {
      if (symbols.has(id)) links.push(["Field · " + field.id, id, "field input"]);
    }
  }
  for (const phase of phases) {
    if (phase.fraction && symbols.has(phase.fraction))
      links.push([phase.fraction, phaseLabel(phase.id), "fraction"]);
    for (const [state, id] of Object.entries(phase.states ?? {})) {
      if (symbols.has(id)) links.push([id, phaseLabel(phase.id), state]);
    }
  }
  for (const [id, phase] of volumes) {
    if (symbols.has(id)) links.push([id, phaseLabel(phase.id), "volume"]);
  }
  for (const link of links) {
    const [source, target] = link;
    if (!upstream.has(target)) upstream.set(target, []);
    if (!downstream.has(source)) downstream.set(source, []);
    upstream.get(target)!.push(link);
    downstream.get(source)!.push(link);
  }
  return { symbols, upstream, downstream };
}

export interface Step {
  id: string;
  depth: number;
  via: Link;
}

/** Breadth first, once per symbol per direction, even for cyclic reaction networks. */
function reach(graph: Map<string, Link[]>, root: string, direction: Direction) {
  const visited = new Map<string, Step>();
  const queue = [root];
  for (const here of queue) {
    const depth = (visited.get(here)?.depth ?? 0) + 1;
    for (const via of graph.get(here) ?? []) {
      const id = direction === "upstream" ? via[0] : via[1];
      if (id === root || visited.has(id)) continue;
      visited.set(id, { id, depth, via });
      queue.push(id);
    }
  }
  return visited;
}

export function dependencyTrace(graph: ReturnType<typeof dependencyGraph>, root: string) {
  const upstream = reach(graph.upstream, root, "upstream");
  const downstream = reach(graph.downstream, root, "downstream");
  const roles = new Map<string, TraceRole>([[root, "focus"]]);
  for (const id of upstream.keys()) roles.set(id, "upstream");
  for (const id of downstream.keys()) roles.set(id, upstream.has(id) ? "feedback" : "downstream");
  const self = graph.upstream.get(root)?.filter(([source]) => source === root) ?? [];
  function path(direction: Direction, id: string): Link[] {
    const steps = direction === "upstream" ? upstream : downstream;
    const links: Link[] = [];
    let item = steps.get(id);
    while (item) {
      links.push(item.via);
      item = steps.get(direction === "upstream" ? item.via[1] : item.via[0]);
    }
    return direction === "upstream" ? links : links.reverse();
  }
  return { root, upstream, downstream, self, roles, path };
}
