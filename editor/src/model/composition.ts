// Operations on a composition. Every operation returns a new composition and
// leaves its argument unchanged, so that the store keeps the history for undo.
// The resolution of joins mirrors voxstrata_models.compose.comp.plan: the service
// is the authority, these functions give the editor its picture between builds.

import type { Composition, Inventory, Join, Kind, Phase, Port, Position, View } from "../api/types";

/** the inventories of the instances of a composition, by instance id */
export type Inventories = Record<string, Inventory | undefined>;
/** the kinds of the instances of a composition, by instance id */
export type Kinds = Record<string, Kind | undefined>;

export interface Member {
  instance: string;
  element: string;
}

export interface ResolvedJoin {
  id: string;
  members: Member[];
  keep: string | null;
  /** joined because the instances share the id, no join of the composition names it */
  automatic: boolean;
  /** the index of the join in `joins`, null for an automatic join */
  index: number | null;
}

const ID = /^[A-Za-z_][A-Za-z0-9_]*$/;

export function isId(value: string): boolean {
  return ID.test(value);
}

export function parseMember(member: string): Member {
  const dot = member.indexOf(".");
  return { instance: member.slice(0, dot), element: member.slice(dot + 1) };
}

export function formatMember(member: Member): string {
  return `${member.instance}.${member.element}`;
}

// a composition is JSON; a reactive proxy of the store clones as well
function clone(composition: Composition): Composition {
  return JSON.parse(JSON.stringify(composition)) as Composition;
}

function holds(inventory: Inventory | undefined, element: string): boolean {
  return inventory?.ports.some((port) => port.id === element) ?? false;
}

/** Get an id from a base which no instance and no element of the instances has. */
export function uniqueId(base: string, taken: Iterable<string>): string {
  const used = new Set(taken);
  const clean = base.replace(/[^A-Za-z0-9_]/g, "_").replace(/^(?=[0-9])/, "_") || "x";
  if (!used.has(clean)) return clean;
  for (let k = 2; ; k++) {
    if (!used.has(`${clean}_${k}`)) return `${clean}_${k}`;
  }
}

// --- joins -----------------------------------------------------------------

/** Get the explicit and the automatic joins, with their members resolved. */
export function resolveJoins(
  composition: Composition,
  inventories: Inventories,
  kinds: Kinds,
): ResolvedJoin[] {
  const claimed = new Set<string>();
  const resolved: ResolvedJoin[] = (composition.joins ?? []).map((join, index) => {
    const members = join.members
      ? join.members.map(parseMember)
      : composition.instances
          .filter((i) => holds(inventories[i.id], join.id))
          .map((i) => ({ instance: i.id, element: join.id }));
    for (const m of members) claimed.add(formatMember(m));
    return { id: join.id, members, keep: join.keep ?? null, automatic: false, index };
  });

  const holders = new Map<string, string[]>();
  for (const instance of composition.instances) {
    for (const port of inventories[instance.id]?.ports ?? []) {
      if (claimed.has(`${instance.id}.${port.id}`)) continue;
      const list = holders.get(port.id) ?? [];
      list.push(instance.id);
      holders.set(port.id, list);
    }
  }
  for (const [id, instances] of holders) {
    if (instances.length < 2) continue;
    const keep = instances.find((i) => kinds[i] !== "glue") ?? instances[0] ?? null;
    resolved.push({
      id,
      members: instances.map((instance) => ({ instance, element: id })),
      keep,
      automatic: true,
      index: null,
    });
  }
  return resolved;
}

/** Get the join of a port, if it has one. */
export function joinOf(joins: ResolvedJoin[], member: Member): ResolvedJoin | undefined {
  return joins.find((j) =>
    j.members.some((m) => m.instance === member.instance && m.element === member.element),
  );
}

/** Get the id of the element of a port in the flat model. */
export function flatId(joins: ResolvedJoin[], member: Member): string {
  return joinOf(joins, member)?.id ?? member.element;
}

function explicit(join: ResolvedJoin): Join {
  return {
    id: join.id,
    members: join.members.map(formatMember),
    ...(join.keep ? { keep: join.keep } : {}),
  };
}

function withJoins(composition: Composition, joins: Join[]): Composition {
  const next = clone(composition);
  next.joins = joins;
  return next;
}

export type ConnectResult =
  { ok: true; composition: Composition; join: string } | { ok: false; reason: string };

/** Join two ports: a new join, or one port into the join of the other. */
export function connect(
  composition: Composition,
  inventories: Inventories,
  kinds: Kinds,
  a: Member,
  b: Member,
): ConnectResult {
  if (a.instance === b.instance) {
    return { ok: false, reason: "Two elements of one instance cannot be joined." };
  }
  const joins = resolveJoins(composition, inventories, kinds);
  const ja = joinOf(joins, a);
  const jb = joinOf(joins, b);
  if (ja && jb && ja === jb) return { ok: true, composition, join: ja.id };
  if (ja && jb) {
    return {
      ok: false,
      reason: `${formatMember(a)} is joined as ${ja.id}, ${formatMember(b)} as ${jb.id}: remove one from its join first.`,
    };
  }
  const own = [...(composition.joins ?? [])];
  const into = ja ?? jb;
  const added = ja ? b : a;
  if (into && !into.members.some((m) => m.instance === added.instance)) {
    const join = explicit(into);
    join.members = [...(join.members ?? []), formatMember(added)];
    if (into.index === null) own.push(join);
    else own[into.index] = join;
    return { ok: true, composition: withJoins(composition, own), join: into.id };
  }
  if (into && !into.automatic) {
    return {
      ok: false,
      reason: `The join ${into.id} has a member of ${added.instance} already.`,
    };
  }
  if (into) {
    // the port leaves the join its id made, the rest stays joined
    const moved = ja ? a : b;
    const rest = into.members.filter(
      (m) => m !== moved && !(m.instance === moved.instance && m.element === moved.element),
    );
    if (rest.length >= 2) {
      const keep = into.keep && into.keep !== moved.instance ? into.keep : null;
      own.push({ id: into.id, members: rest.map(formatMember), ...(keep ? { keep } : {}) });
    }
  }
  const joined = withJoins(composition, own);
  const keep = keptPort(joined, inventories, kinds, a, b);
  const id = keep.element;
  return {
    ok: true,
    composition: withJoins(joined, [
      ...own,
      { id, members: [formatMember(a), formatMember(b)], keep: keep.instance },
    ]),
    join: id,
  };
}

/**
 * Get the port whose definition a new join of two ports keeps, and whose id it
 * takes: not a glue placeholder, and an id which no element outside the join has.
 */
function keptPort(
  composition: Composition,
  inventories: Inventories,
  kinds: Kinds,
  a: Member,
  b: Member,
): Member {
  // the joins with the new one, whose members join no other element any more
  const tentative = withJoins(composition, [
    ...(composition.joins ?? []),
    { id: "__new", members: [formatMember(a), formatMember(b)] },
  ]);
  const joins = resolveJoins(tentative, inventories, kinds).filter((j) => j.id !== "__new");
  const free = (port: Member) =>
    composition.instances.every((instance) => {
      if (instance.id === a.instance || instance.id === b.instance) {
        const other = instance.id === port.instance ? port : instance.id === a.instance ? a : b;
        return (
          other.element === port.element ||
          !holds(inventories[instance.id], port.element) ||
          joinOf(joins, { instance: instance.id, element: port.element }) !== undefined
        );
      }
      return (
        !holds(inventories[instance.id], port.element) ||
        joinOf(joins, { instance: instance.id, element: port.element }) !== undefined
      );
    });
  const ranked = [a, b].sort(
    (x, y) =>
      Number(kinds[x.instance] === "glue") - Number(kinds[y.instance] === "glue") ||
      Number(!free(x)) - Number(!free(y)),
  );
  return ranked[0] ?? a;
}

/** Take a port out of its join; a join which joins nothing any more goes. */
export function disconnect(
  composition: Composition,
  inventories: Inventories,
  kinds: Kinds,
  member: Member,
): Composition {
  const joins = resolveJoins(composition, inventories, kinds);
  const join = joinOf(joins, member);
  if (!join) return composition;
  const members = join.members.filter(
    (m) => !(m.instance === member.instance && m.element === member.element),
  );
  const own = [...(composition.joins ?? [])];
  if (join.automatic) {
    // keep the rest joined, and the port apart under its own id
    if (members.length >= 2) {
      const keep = join.keep && join.keep !== member.instance ? join.keep : null;
      own.push({ id: join.id, members: members.map(formatMember), ...(keep ? { keep } : {}) });
    }
    if (member.element === join.id) {
      own.push({
        id: uniqueId(`${member.element}_${member.instance}`, allIds(composition, inventories)),
        members: [formatMember(member)],
      });
    }
    return withJoins(composition, own);
  }
  const index = join.index ?? -1;
  const renames = members.length === 1 && members[0]?.element !== join.id;
  if (members.length < 2 && !renames) {
    own.splice(index, 1);
  } else {
    own[index] = {
      id: join.id,
      members: members.map(formatMember),
      ...(join.keep && join.keep !== member.instance ? { keep: join.keep } : {}),
    };
  }
  return withJoins(composition, own);
}

/** Make an automatic join explicit, to change its members or its kept instance. */
export function makeExplicit(
  composition: Composition,
  inventories: Inventories,
  kinds: Kinds,
  id: string,
): Composition {
  const join = resolveJoins(composition, inventories, kinds).find(
    (j) => j.id === id && j.automatic,
  );
  if (!join) return composition;
  return withJoins(composition, [...(composition.joins ?? []), explicit(join)]);
}

export function setKeep(composition: Composition, index: number, keep: string | null): Composition {
  const own = [...(composition.joins ?? [])];
  const join = own[index];
  if (!join) return composition;
  const { keep: _old, ...rest } = join;
  own[index] = keep ? { ...rest, keep } : rest;
  return withJoins(composition, own);
}

export function renameJoin(composition: Composition, index: number, id: string): Composition {
  const own = [...(composition.joins ?? [])];
  const join = own[index];
  if (!join || !isId(id) || join.id === id) return composition;
  own[index] = { ...join, id };
  const next = withJoins(composition, own);
  if (next.mapping && join.id in next.mapping) {
    const mapping: Record<string, string | null> = {};
    for (const [key, value] of Object.entries(next.mapping))
      mapping[key === join.id ? id : key] = value;
    next.mapping = mapping;
  }
  return next;
}

export function removeJoin(composition: Composition, index: number): Composition {
  const own = [...(composition.joins ?? [])];
  own.splice(index, 1);
  return withJoins(composition, own);
}

// --- instances -------------------------------------------------------------

export function allIds(composition: Composition, inventories: Inventories): Set<string> {
  const ids = new Set(composition.instances.map((i) => i.id));
  for (const inventory of Object.values(inventories)) {
    for (const port of inventory?.ports ?? []) ids.add(port.id);
  }
  return ids;
}

export function addInstance(
  composition: Composition,
  inventories: Inventories,
  model: string,
  position?: Position,
  view: View = "wiring",
): { composition: Composition; id: string } {
  const base = model.split(".").pop() ?? model;
  const id = uniqueId(base, allIds(composition, inventories));
  const next = clone(composition);
  next.instances.push({ id, model });
  if (position) next.layout = placed(next, view, id, position).layout;
  return { composition: next, id };
}

export function removeInstance(composition: Composition, id: string): Composition {
  const next = clone(composition);
  next.instances = next.instances.filter((i) => i.id !== id);
  next.joins = (next.joins ?? []).flatMap((join) => {
    if (!join.members) return join.keep === id ? [{ id: join.id }] : [join];
    const members = join.members.filter((m) => parseMember(m).instance !== id);
    if (members.length === 0) return [];
    const { keep, ...rest } = join;
    return [{ ...rest, members, ...(keep && keep !== id ? { keep } : {}) }];
  });
  for (const view of ["wiring", "containment"] as const) {
    const positions = next.layout?.[view];
    if (positions) delete positions[id];
  }
  return next;
}

export function setArgs(
  composition: Composition,
  id: string,
  args: Record<string, unknown> | undefined,
): Composition {
  const next = clone(composition);
  const instance = next.instances.find((i) => i.id === id);
  if (!instance) return composition;
  if (args && Object.keys(args).length > 0) instance.args = args;
  else delete instance.args;
  return next;
}

// --- phases and mapping ----------------------------------------------------

/** Get the litre compartments of the flat model, by their flat ids. */
export function flatVolumes(
  composition: Composition,
  inventories: Inventories,
  joins: ResolvedJoin[],
): { id: string; members: Member[] }[] {
  const volumes = new Map<string, Member[]>();
  for (const instance of composition.instances) {
    for (const c of inventories[instance.id]?.compartments ?? []) {
      if (c.units !== "litre" || c.id === "Vvoxel") continue;
      const member = { instance: instance.id, element: c.id };
      const id = flatId(joins, member);
      volumes.set(id, [...(volumes.get(id) ?? []), member]);
    }
  }
  return [...volumes].map(([id, members]) => ({ id, members }));
}

export function setMapping(
  composition: Composition,
  compartment: string,
  phase: string | null | undefined,
): Composition {
  const next = clone(composition);
  const mapping = { ...(next.mapping ?? {}) };
  if (phase === undefined) delete mapping[compartment];
  else mapping[compartment] = phase;
  next.mapping = mapping;
  return next;
}

export function addPhase(
  composition: Composition,
  phaseKey: string,
  taken: Iterable<string> = [],
): {
  composition: Composition;
  id: string;
} {
  const next = clone(composition);
  const phases = [...(next.phases ?? [])];
  const id = uniqueId(phaseKey.split(".").pop() ?? phaseKey, [
    ...phases.map((p) => p.id),
    ...taken,
  ]);
  phases.push({ id, phase_key: phaseKey });
  next.phases = phases;
  return { composition: next, id };
}

export function updatePhase(
  composition: Composition,
  id: string,
  patch: Partial<Phase>,
): Composition {
  const next = clone(composition);
  next.phases = (next.phases ?? []).map((p) => {
    if (p.id !== id) return p;
    const updated: Phase = { ...p, ...patch };
    if (!updated.fraction) delete updated.fraction;
    if (!updated.name) delete updated.name;
    return updated;
  });
  if (patch.id && patch.id !== id && next.mapping) {
    for (const [key, value] of Object.entries(next.mapping)) {
      if (value === id) next.mapping[key] = patch.id;
    }
  }
  return next;
}

export function removePhase(composition: Composition, id: string): Composition {
  const next = clone(composition);
  next.phases = (next.phases ?? []).filter((p) => p.id !== id);
  const mapping: Record<string, string | null> = {};
  for (const [key, value] of Object.entries(next.mapping ?? {})) {
    if (value !== id) mapping[key] = value;
  }
  next.mapping = mapping;
  return next;
}

// --- layout ----------------------------------------------------------------

export function placed(
  composition: Composition,
  view: View,
  node: string,
  position: Position,
): Composition {
  const next = clone(composition);
  const layout = { ...(next.layout ?? {}) };
  layout[view] = {
    ...(layout[view] ?? {}),
    [node]: { x: Math.round(position.x), y: Math.round(position.y) },
  };
  next.layout = layout;
  return next;
}

export function withView(composition: Composition, view: View): Composition {
  const next = clone(composition);
  next.layout = { ...(next.layout ?? {}), view };
  return next;
}

// --- suggestions -----------------------------------------------------------

export interface Suggestion {
  a: Member;
  b: Member;
  resource: string;
}

function identities(port: Port): string[] {
  return (port.annotations ?? []).filter((a) => a.qualifier === "BQB_IS").map((a) => a.resource);
}

/**
 * Get the joins the annotations suggest: species of two instances with an equal
 * substance (`BQB_IS`) in compartments which are joined, which no join joins.
 */
export function suggestions(
  composition: Composition,
  inventories: Inventories,
  kinds: Kinds,
): Suggestion[] {
  const joins = resolveJoins(composition, inventories, kinds);
  const found: Suggestion[] = [];
  const seen = new Set<string>();
  const ports = composition.instances.flatMap((instance) =>
    (inventories[instance.id]?.ports ?? [])
      .filter(
        (p) => p.kind === "species" && !joinOf(joins, { instance: instance.id, element: p.id }),
      )
      .map((port) => ({ instance: instance.id, port })),
  );
  for (const [k, x] of ports.entries()) {
    for (const y of ports.slice(k + 1)) {
      if (x.instance === y.instance || x.port.id === y.port.id) continue;
      const cx = flatId(joins, { instance: x.instance, element: x.port.compartment ?? "" });
      const cy = flatId(joins, { instance: y.instance, element: y.port.compartment ?? "" });
      if (cx !== cy) continue;
      const shared = identities(x.port).find((r) => identities(y.port).includes(r));
      if (!shared) continue;
      const key = [x.instance, x.port.id, y.instance, y.port.id].join("|");
      if (seen.has(key)) continue;
      seen.add(key);
      found.push({
        a: { instance: x.instance, element: x.port.id },
        b: { instance: y.instance, element: y.port.id },
        resource: shared,
      });
    }
  }
  return found;
}

/** Get the JSON of a composition as the service writes it: stable for comparison. */
export function serialize(composition: Composition): string {
  return `${JSON.stringify(composition, null, 2)}\n`;
}
