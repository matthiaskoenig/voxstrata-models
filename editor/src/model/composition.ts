// Operations on a composition. Every operation returns a new composition and
// leaves its argument unchanged, so that the store keeps the history for undo.
// The resolution of joins mirrors voxstrata_models.compose.comp.plan: the service
// is the authority, these functions give the editor its picture between builds.

import { VOXEL } from "../api/types";
import { couples } from "./ui";
import type {
  Field,
  Composition,
  Inventory,
  Instance,
  Join,
  Kind,
  LibraryModel,
  Mapped,
  Phase,
  PhaseTemplate,
  Port,
  Position,
  View,
} from "../api/types";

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

/** A compact, unique namespace. Existing unprefixed models keep automatic joins. */
export function suggestPrefix(c: Composition, i: Instance): string {
  const base = (i.model.split(".").pop() ?? i.id).replace(/_liver$/, "") || i.id;
  const taken = c.instances
    .filter((other) => other.id !== i.id)
    .flatMap((other) => [other.id, other.prefix ?? ""]);
  return uniqueId(base, [...taken, c.id, ...(c.joins ?? []).map((j) => j.id)]);
}

/** Expose all joinable SBML classes. Retain the source inventory for undo and deletion editing. */
export function activeInventory(source: Inventory, i: Instance): Inventory {
  const declared = { ...source.comp_ports, ...i.ports };
  const removed = new Set(
    i.deletions?.map((id) => (id.startsWith("port:") ? declared[id.slice(5)] : id)),
  );
  const live = (p: { id: string }) => !removed.has(p.id);
  return {
    ...source,
    compartments: source.compartments.filter(live),
    species: source.species.filter(live),
    parameters: source.parameters.filter(live),
    reactions: source.reactions.filter(live),
    rules: source.rules.filter(
      (r) =>
        !removed.has(r.variable) &&
        !removed.has((r.kind === "initial" ? "initial:" : "rule:") + r.variable),
    ),
    ports: [
      ...source.ports,
      ...source.reactions.map((r) => ({
        ...r,
        compartment: r.compartment ?? undefined,
        kind: "reaction" as const,
        units: null,
      })),
      ...(source.functions ?? []).map((id) => ({
        id,
        kind: "functionDefinition" as const,
        units: null,
      })),
    ].filter(live),
  };
}

/** Namespace private symbols without breaking connections already shown on the board. */
export function setPrefix(
  c: Composition,
  id: string,
  prefix: string | undefined,
  inventories: Inventories,
  kinds: Kinds,
): Composition {
  const preserve = prefix
    ? resolveJoins(c, inventories, kinds)
        .filter((j) => j.automatic && j.members.some((m) => m.instance === id))
        .map(explicit)
    : [];
  const next = preserve.length ? withJoins(c, [...(c.joins ?? []), ...preserve]) : c;
  return updateInstance(next, id, { prefix });
}

export function updateInstance(c: Composition, id: string, patch: Partial<Instance>): Composition {
  return { ...c, instances: c.instances.map((i) => (i.id === id ? { ...i, ...patch } : i)) };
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
    if (instance.prefix) continue;
    for (const port of inventories[instance.id]?.ports ?? []) {
      if (claimed.has(`${instance.id}.${port.id}`)) continue;
      const list = holders.get(port.id) ?? [];
      list.push(instance.id);
      holders.set(port.id, list);
    }
  }
  for (const [id, instances] of holders) {
    if (instances.length < 2) continue;
    const keep = instances.find((i) => !couples(kinds[i])) ?? instances[0] ?? null;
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
export function flatId(joins: ResolvedJoin[], member: Member, composition?: Composition): string {
  const prefix = composition?.instances.find((i) => i.id === member.instance)?.prefix;
  return joinOf(joins, member)?.id ?? (prefix ? prefix + "__" + member.element : member.element);
}

/** Factors are relative to the retained member. A different definition needs a new review. */
function withoutFactor(join: Join, instance: string): Join {
  if (!join.conversion_factors) return join;
  const { conversion_factors, ...base } = join;
  if ((join.keep ?? join.members?.[0]?.split(".")[0]) === instance) return base;
  const remaining = Object.fromEntries(
    Object.entries(conversion_factors).filter(([id]) => id !== instance),
  );
  return Object.keys(remaining).length ? { ...base, conversion_factors: remaining } : base;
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
    const join = { ...(into.index === null ? {} : own[into.index]), ...explicit(into) };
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
 * takes: not a placeholder of an adaptor or a block, and an id which no element outside the join has.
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
      Number(couples(kinds[x.instance])) - Number(couples(kinds[y.instance])) ||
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
        // a neutral id: an element of the top model is not named by a submodel
        id: uniqueId(member.element, allIds(composition, inventories)),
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
      ...withoutFactor(own[index]!, member.instance),
      keep: undefined,
      id: join.id,
      members: members.map(formatMember),
      ...(join.keep && join.keep !== member.instance ? { keep: join.keep } : {}),
    };
  }
  return withJoins(composition, own);
}

/** Freeze one automatic join, or all of them, with the current members and definitions. */
export function makeExplicit(
  composition: Composition,
  inventories: Inventories,
  kinds: Kinds,
  id?: string,
): Composition {
  const matches = resolveJoins(composition, inventories, kinds).filter(
    (j) => j.automatic && (id === undefined || j.id === id),
  );
  if (!matches.length) return composition;
  return withJoins(composition, [...(composition.joins ?? []), ...matches.map(explicit)]);
}

export function setKeep(composition: Composition, index: number, keep: string | null): Composition {
  const own = [...(composition.joins ?? [])];
  const join = own[index];
  if (!join) return composition;
  const { keep: _old, conversion_factors, ...values } = join;
  const rest =
    (_old ?? null) === keep && conversion_factors ? { ...values, conversion_factors } : values;
  own[index] = keep ? { ...rest, keep } : rest;
  return withJoins(composition, own);
}

/** Move references only when their original top-level ID disappears.
 * A merge keeps the surviving compartment's assignment. A split follows
 * the member that supplied the definition, without duplicating its volume.
 */
export function reconcileJoins(
  before: Composition,
  after: Composition,
  inventories: Inventories,
  kinds: Kinds,
): Composition {
  if (
    (JSON.stringify(before.joins) === JSON.stringify(after.joins) &&
      before.instances.every((i, k) => i.prefix === after.instances[k]?.prefix)) ||
    before.instances.length !== after.instances.length
  )
    return after;
  const previous = resolveJoins(before, inventories, kinds);
  const current = resolveJoins(after, inventories, kinds);
  const surviving = new Set<string>();
  const replacements = new Map<string, string>();
  for (const { id } of before.instances) {
    for (const port of inventories[id]?.ports ?? []) {
      const member = { instance: id, element: port.id };
      const old = joinOf(previous, member);
      const target = flatId(current, member, after);
      surviving.add(target);
      if (!old || (old.keep ?? old.members[0]?.instance) === id)
        replacements.set(flatId(previous, member, before), target);
    }
  }
  for (const id of surviving) replacements.delete(id);
  return remapSymbols(after, replacements);
}

function remapSymbols(composition: Composition, replacements: Map<string, string>): Composition {
  if (!replacements.size) return composition;
  const next = clone(composition);
  const remap = (id: string) => replacements.get(id) ?? id;
  if (next.mapping) {
    const mapping: Record<string, Mapped> = {};
    for (const [id, value] of Object.entries(next.mapping)) {
      const key = remap(id);
      if (key !== id && next.mapping[key] !== undefined) continue;
      if (Array.isArray(value)) {
        const parts = [...new Set(value.map(remap))].filter((part) => part !== key);
        if (parts.length || !value.length) mapping[key] = parts;
      } else mapping[key] = value;
    }
    next.mapping = mapping;
  }
  for (const phase of next.phases ?? []) {
    if (phase.fraction) phase.fraction = remap(phase.fraction);
    if (phase.states)
      phase.states = Object.fromEntries(
        Object.entries(phase.states).map(([k, v]) => [k, remap(v)]),
      );
  }
  if (next.ports)
    next.ports = Object.fromEntries(Object.entries(next.ports).map(([k, v]) => [k, remap(v)]));
  const assigned = new Set(
    next.fields?.flatMap((f) => f.targets).filter((t) => !replacements.has(t)),
  );
  for (const field of next.fields ?? []) {
    field.targets = field.targets
      .filter((t) => !replacements.has(t) || !assigned.has(remap(t)))
      .map(remap);
  }
  return next;
}

export function renameJoin(
  composition: Composition,
  index: number,
  id: string,
  members?: Member[],
): Composition {
  const own = [...(composition.joins ?? [])];
  const join = own[index];
  if (!join || !isId(id) || join.id === id) return composition;
  own[index] = { ...join, id, members: join.members ?? members?.map(formatMember) };
  return remapSymbols(withJoins(composition, own), new Map([[join.id, id]]));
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
  entry: string | LibraryModel,
  position?: Position,
  view: View = "wiring",
): { composition: Composition; id: string } {
  const model = typeof entry === "string" ? entry : entry.id;
  const base =
    typeof entry !== "string" && entry.kind === "metabolism" && entry.package !== "pkdb"
      ? entry.name
      : (model.split(".").pop() ?? model);
  const id = uniqueId(base, allIds(composition, inventories));
  const next = clone(composition);
  const instance: Instance = { id, model };
  // Native and PBPK models can have different initial Vcell and Vplasma sizes.
  // Share them only through explicit joins, regardless of insertion order.
  const isolate = composition.instances.some(
    (i) =>
      i.model === model ||
      model.startsWith("pkdb.") ||
      (!i.prefix && i.model.startsWith("pkdb.") && model.endsWith("_liver")),
  );
  if (isolate) instance.prefix = suggestPrefix(composition, instance);
  next.instances.push(instance);
  if (position) next.layout = placed(next, view, id, position).layout;
  return { composition: next, id };
}

/**
 * Remove an instance, its members of joins and its positions; with the
 * inventories, also the targets of fields which only the instance has.
 */
/**
 * Remove an instance and what the top model has only for it: the joins which join
 * nothing any more, the renames which kept an element apart from one of its
 * elements, the mapping of its volumes and the targets of the fields.
 */
export function removeInstance(
  composition: Composition,
  id: string,
  inventories?: Inventories,
  kinds: Kinds = {},
): Composition {
  const next = clone(composition);
  next.instances = next.instances.filter((i) => i.id !== id);
  if (next.ports)
    next.ports = Object.fromEntries(
      Object.entries(next.ports).filter(([, v]) => !v.startsWith(id + ".")),
    );
  /** whether an instance which stays has an element, apart from one instance */
  const has = (element: string, apart: string) =>
    next.instances.some(
      (i) => i.id !== apart && inventories?.[i.id]?.ports.some((p) => p.id === element),
    );
  next.joins = (next.joins ?? []).flatMap((join) => {
    if (!join.members) {
      // a join by id needs two instances with the element
      const holders = inventories
        ? next.instances.filter((i) => inventories[i.id]?.ports.some((p) => p.id === join.id))
        : null;
      if (holders && holders.length < 2) return [];
      return join.keep === id ? [{ id: join.id }] : [withoutFactor(join, id)];
    }
    const before = join.members.map(parseMember);
    const members = before.filter((m) => m.instance !== id);
    if (members.length === 0) return [];
    if (members.length === 1) {
      const [only] = members;
      // what joined with the instance joins nothing any more
      if (before.length > 1) return [];
      // a rename which kept the element apart: needed while another has its id
      if (only && inventories && !has(only.element, only.instance)) return [];
    }
    const { keep, ...rest } = withoutFactor(join, id);
    return [
      { ...rest, members: members.map(formatMember), ...(keep && keep !== id ? { keep } : {}) },
    ];
  });
  if (next.joins.length === 0) delete next.joins;
  if (inventories && next.mapping) {
    // the mapping of the volumes which are gone with the instance
    const volumes = new Set(
      flatVolumes(next, inventories, resolveJoins(next, inventories, kinds)).map((v) => v.id),
    );
    const mapping: Record<string, Mapped> = {};
    for (const [key, value] of Object.entries(next.mapping)) {
      if (!volumes.has(key)) continue;
      if (!Array.isArray(value)) mapping[key] = value;
      else {
        const parts = value.filter((part) => volumes.has(part));
        if (parts.length > 0) mapping[key] = parts;
      }
    }
    next.mapping = mapping;
  }
  for (const view of ["wiring", "containment", "fields"] as const) {
    const positions = next.layout?.[view];
    if (positions) {
      delete positions[`i:${id}`];
      delete positions[`s:${id}`];
      delete positions[`t:${id}`];
    }
  }
  // the targets which only the removed instance has
  if (inventories && next.fields) {
    const gone = new Set(
      (inventories[id]?.ports ?? [])
        .map((p) => p.id)
        .filter((sid) => {
          return !next.instances.some((i) => inventories[i.id]?.ports.some((p) => p.id === sid));
        }),
    );
    next.fields = next.fields.map((f) => ({
      ...f,
      targets: f.targets.filter((t) => !gone.has(t)),
    }));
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

/** an element of the top model: a join, or a compartment of one instance */
export interface TopElement extends ResolvedJoin {
  /** the compartment of a single instance, which no join names: it is its own element */
  own: boolean;
}

/**
 * Get the elements of the top model: the joins and the unjoined compartments,
 * so that every instance with a compartment is a member of the top model.
 */
export function topElements(
  joins: ResolvedJoin[],
  compartments: { id: string; members: Member[] }[],
): TopElement[] {
  const joined = new Set(joins.map((j) => j.id));
  return [
    ...joins.map((j) => ({ ...j, own: false })),
    ...compartments
      .filter((v) => !joined.has(v.id))
      .map((v) => ({
        id: v.id,
        members: v.members,
        keep: null,
        automatic: false,
        index: null,
        own: true,
      })),
  ];
}

// --- phases and mapping ----------------------------------------------------

/** Show membranes and volume compartments on the wiring board. Only litres take phases. */
export function flatCompartments(
  composition: Composition,
  inventories: Inventories,
  joins: ResolvedJoin[],
) {
  const groups = new Map<string, { id: string; members: Member[]; volume: boolean }>();
  for (const instance of composition.instances) {
    for (const c of inventories[instance.id]?.compartments ?? []) {
      if (c.id === VOXEL) continue;
      const volume =
        c.units === "litre" && (c.spatial_dimensions == null || c.spatial_dimensions === 3);
      if (!volume && c.spatial_dimensions !== 2) continue;
      const member = { instance: instance.id, element: c.id };
      const id = flatId(joins, member, composition);
      const group = groups.get(id) ?? { id, members: [], volume };
      group.volume &&= volume;
      group.members.push(member);
      groups.set(id, group);
    }
  }
  return [...groups.values()];
}

export function flatVolumes(
  composition: Composition,
  inventories: Inventories,
  joins: ResolvedJoin[],
) {
  return flatCompartments(composition, inventories, joins).filter((c) => c.volume);
}

export function setMapping(
  composition: Composition,
  compartment: string,
  phase: Mapped | undefined,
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
  const existing = composition.phases?.find((p) => p.phase_key === phaseKey);
  if (existing) return { composition, id: existing.id };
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
  if (
    patch.phase_key &&
    composition.phases?.some((p) => p.id !== id && p.phase_key === patch.phase_key)
  )
    return composition;
  const next = clone(composition);
  next.phases = (next.phases ?? []).map((p) => {
    if (p.id !== id) return p;
    const updated: Phase = { ...p, ...patch };
    if (!updated.fraction) delete updated.fraction;
    if (!updated.name) delete updated.name;
    if (updated.value === undefined || Number.isNaN(updated.value)) delete updated.value;
    if (!updated.part_of) delete updated.part_of;
    if (updated.states) {
      const states = Object.fromEntries(Object.entries(updated.states).filter(([, s]) => s));
      if (Object.keys(states).length) updated.states = states;
      else delete updated.states;
    }
    return updated;
  });
  if (patch.id && patch.id !== id && next.mapping) {
    for (const [key, value] of Object.entries(next.mapping)) {
      if (value === id) next.mapping[key] = patch.id;
    }
  }
  if (patch.id && patch.id !== id) {
    for (const [domain, phases] of Object.entries(next.domains ?? {})) {
      if (phases) next.domains![domain] = phases.map((phase) => (phase === id ? patch.id! : phase));
    }
    next.phases = next.phases.map((p) => (p.part_of === id ? { ...p, part_of: patch.id } : p));
  }
  return next;
}

export function removePhase(composition: Composition, id: string): Composition {
  const next = clone(composition);
  next.phases = (next.phases ?? [])
    .filter((p) => p.id !== id)
    .map((p) => {
      if (p.part_of !== id) return p;
      const { part_of: _parent, ...rest } = p;
      return rest;
    });
  for (const [domain, phases] of Object.entries(next.domains ?? {})) {
    if (phases) next.domains![domain] = phases.filter((phase) => phase !== id);
  }
  const mapping: Record<string, Mapped> = {};
  for (const [key, value] of Object.entries(next.mapping ?? {})) {
    if (value !== id) mapping[key] = value;
  }
  next.mapping = mapping;
  return next;
}

/** Add the phases of a template which the composition does not have yet. */
export function addTemplate(composition: Composition, template: PhaseTemplate): Composition {
  const next = clone(composition);
  const phases = [...(next.phases ?? [])];
  for (const phase of template.phases) {
    if (phases.some((p) => p.id === phase.id || p.phase_key === phase.phase_key)) continue;
    phases.push({ ...phase });
  }
  next.phases = phases;
  return next;
}

/** Supply only the missing annotated pools of a newly inserted liver model.
 * Leave a full or symbolic fraction budget alone. The server resolves mappings
 * against the updated phases, including structural sums and broader matches. */
export function addLiverPools(
  composition: Composition,
  template: PhaseTemplate | undefined,
  keys: Set<string>,
): Composition {
  if (!template || composition.phase_source || !keys.size) return composition;
  const phases = composition.phases ?? [];
  const missing = template.phases.filter(
    (p) =>
      keys.has(p.phase_key) && !phases.some((a) => a.phase_key === p.phase_key || a.id === p.id),
  );
  if (!missing.length) return composition;
  const used = Object.values(phaseValues(phases)).reduce((total, x) => total + x, 0);
  const sized =
    phases.every((p) => p.value !== undefined && !p.fraction) &&
    used + missing.reduce((total, p) => total + p.value, 0) <= 1 + 1e-9;
  return {
    ...composition,
    phases: [
      ...phases,
      ...missing.map(({ id, phase_key, name, value }) => ({
        id,
        phase_key,
        name,
        ...(sized ? { value } : {}),
      })),
    ],
  };
}

/** Map the compartments as suggested, those which are mapped already keep theirs. */
export function applySuggestions(
  composition: Composition,
  suggestions: Record<string, Mapped>,
): Composition {
  const next = clone(composition);
  const mapping = { ...(next.mapping ?? {}) };
  for (const [compartment, target] of Object.entries(suggestions)) {
    if (mapping[compartment] === undefined) mapping[compartment] = target;
  }
  next.mapping = mapping;
  return next;
}

/** the voxel fractions of the phases with a value, without their parts */
export function phaseValues(phases: Phase[]): Record<string, number> {
  const own: Record<string, number> = {};
  for (const p of phases) if (p.value !== undefined) own[p.id] = p.value;
  for (const p of phases) {
    if (p.value !== undefined && p.part_of && p.part_of in own)
      own[p.part_of] = (own[p.part_of] ?? 0) - p.value;
  }
  return own;
}

/** a species of a volume of the flat model and the instances it comes from */
export interface VolumeSpecies {
  id: string;
  name: string | null;
  instances: string[];
}

/**
 * Get the species of the volumes of the flat model, by the flat id of the volume:
 * what is in a phase. A species which instances join is listed once, with all of
 * them.
 */
export function volumeSpecies(
  composition: Composition,
  inventories: Inventories,
  joins: ResolvedJoin[],
): Record<string, VolumeSpecies[]> {
  const result: Record<string, Map<string, VolumeSpecies>> = {};
  for (const instance of composition.instances) {
    for (const s of inventories[instance.id]?.species ?? []) {
      const volume = flatId(joins, { instance: instance.id, element: s.compartment }, composition);
      const id = flatId(joins, { instance: instance.id, element: s.id }, composition);
      const species = (result[volume] ??= new Map<string, VolumeSpecies>());
      const known = species.get(id);
      if (known) known.instances.push(instance.id);
      else species.set(id, { id, name: s.name ?? null, instances: [instance.id] });
    }
  }
  return Object.fromEntries(Object.entries(result).map(([k, v]) => [k, [...v.values()]]));
}

// --- fields ----------------------------------------------------------------

/** a field to start from: a name, a unit and a range */
export interface FieldPreset {
  id: string;
  name: string;
  description: string;
  unit?: string;
  default?: number;
  min?: number;
  max?: number;
}

export const FIELD_PRESETS: FieldPreset[] = [
  {
    id: "position",
    name: "lobular position",
    description: "Position of the voxel in the lobulus, from periportal (0) to perivenous (1).",
    unit: "dimensionless",
    default: 0.5,
    min: 0,
    max: 1,
  },
  {
    id: "protein",
    name: "protein amount",
    description: "Relative amount of a protein in the voxel, for example from a staining.",
    unit: "dimensionless",
    default: 0.5,
    min: 0,
    max: 1,
  },
  {
    id: "concentration",
    name: "initial concentration",
    description: "Initial concentration of a species, for example from an image.",
    unit: "mM",
    default: 0,
    min: 0,
  },
  {
    id: "value",
    name: "value",
    description: "A number of the voxel which a study supplies.",
  },
];

export function addField(
  composition: Composition,
  preset: FieldPreset,
  taken: Iterable<string> = [],
): { composition: Composition; id: string } {
  const next = clone(composition);
  const fields = [...(next.fields ?? [])];
  const id = uniqueId(preset.id, [...fields.map((f) => f.id), ...taken]);
  const field: Field = { id, name: preset.name, description: preset.description, targets: [] };
  if (preset.unit !== undefined) field.unit = preset.unit;
  if (preset.default !== undefined) field.default = preset.default;
  if (preset.min !== undefined) field.min = preset.min;
  if (preset.max !== undefined) field.max = preset.max;
  fields.push(field);
  next.fields = fields;
  return { composition: next, id };
}

/** Change a field; an undefined or empty value of the patch removes the key. */
export function updateField(
  composition: Composition,
  id: string,
  patch: Partial<Record<keyof Field, unknown>>,
): Composition {
  const next = clone(composition);
  next.fields = (next.fields ?? []).map((f) => {
    if (f.id !== id) return f;
    const updated = { ...f } as Record<string, unknown>;
    for (const [key, value] of Object.entries(patch)) {
      if (value === undefined || value === "" || (typeof value === "number" && isNaN(value)))
        delete updated[key];
      else updated[key] = value;
    }
    return updated as unknown as Field;
  });
  if (patch.id && patch.id !== id) {
    const positions = next.layout?.fields;
    if (positions?.[`f:${id}`]) {
      positions[`f:${patch.id as string}`] = positions[`f:${id}`]!;
      delete positions[`f:${id}`];
    }
  }
  return next;
}

export function removeField(composition: Composition, id: string): Composition {
  const next = clone(composition);
  next.fields = (next.fields ?? []).filter((f) => f.id !== id);
  if (next.fields.length === 0) delete next.fields;
  delete next.layout?.fields?.[`f:${id}`];
  return next;
}

/** Let a field set a target, which no other field sets then. */
export function bindField(composition: Composition, id: string, target: string): Composition {
  if (!(composition.fields ?? []).some((f) => f.id === id)) return composition;
  const next = clone(composition);
  next.fields = (next.fields ?? []).map((f) =>
    f.id === id
      ? { ...f, targets: f.targets.includes(target) ? f.targets : [...f.targets, target] }
      : { ...f, targets: f.targets.filter((t) => t !== target) },
  );
  return next;
}

export function unbindField(composition: Composition, id: string, target: string): Composition {
  const next = clone(composition);
  next.fields = (next.fields ?? []).map((f) =>
    f.id === id ? { ...f, targets: f.targets.filter((t) => t !== target) } : f,
  );
  return next;
}

/** an input of the flat model which a field can set */
export interface Target {
  /** the flat id */
  id: string;
  kind: "input" | "species";
  units: string | null;
  name?: string;
  /** the value in the model: of a parameter, or the initial value of a species */
  value: number | null;
}

/**
 * Get the inputs of each instance which a field can set, by their flat ids: its
 * constant parameters and its species which no rule sets. A joined element is an
 * input of the instance whose definition the join keeps.
 */
export function fieldTargets(
  composition: Composition,
  inventories: Inventories,
  joins: ResolvedJoin[],
): Record<string, Target[]> {
  const result: Record<string, Target[]> = {};
  const seen = new Set<string>();
  for (const instance of composition.instances) {
    const inventory = inventories[instance.id];
    if (!inventory) continue;
    const ruled = new Set(inventory.rules.map((r) => r.variable));
    const targets: Target[] = [];
    const add = (element: string, target: Omit<Target, "id">) => {
      const member = { instance: instance.id, element };
      const join = joinOf(joins, member);
      if (join && (join.keep ?? join.members[0]?.instance) !== instance.id) return;
      const id = flatId(joins, member, composition);
      if (seen.has(id)) return;
      seen.add(id);
      targets.push({ id, ...target });
    };
    for (const p of inventory.parameters) {
      if (p.role !== "input") continue;
      add(p.id, {
        kind: "input",
        units: p.units,
        value: p.value,
        ...(p.name ? { name: p.name } : {}),
      });
    }
    for (const sp of inventory.species) {
      if (ruled.has(sp.id)) continue;
      // a field sets the initial concentration of a species in concentrations
      const volume = inventory.compartments.find((c) => c.id === sp.compartment)?.units;
      add(sp.id, {
        kind: "species",
        units: sp.only_substance || !sp.units || !volume ? sp.units : `${sp.units}/${volume}`,
        value: sp.initial_concentration ?? sp.initial_amount ?? null,
        ...(sp.name ? { name: sp.name } : {}),
      });
    }
    result[instance.id] = targets;
  }
  return result;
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
 * Suggest corresponding membranes and species of the same substance in shared
 * compartments. Namespaced models keep separate compartments until accepted.
 */
export function suggestions(
  composition: Composition,
  inventories: Inventories,
  kinds: Kinds,
): Suggestion[] {
  const joins = resolveJoins(composition, inventories, kinds);
  const found: Suggestion[] = [];
  const surfaces = composition.instances.flatMap(({ id }) =>
    (inventories[id]?.compartments ?? []).flatMap((c) => {
      const member = { instance: id, element: c.id };
      return c.membrane && !joinOf(joins, member) ? [{ member, side: c.membrane }] : [];
    }),
  );
  for (const [k, x] of surfaces.entries()) {
    for (const y of surfaces.slice(k + 1)) {
      if (x.member.instance !== y.member.instance && x.side === y.side) {
        found.push({ a: x.member, b: y.member, resource: x.side });
      }
    }
  }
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
      const cx = flatId(
        joins,
        { instance: x.instance, element: x.port.compartment ?? "" },
        composition,
      );
      const cy = flatId(
        joins,
        { instance: y.instance, element: y.port.compartment ?? "" },
        composition,
      );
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
