import type { Inventory, Join } from "../api/types";
import { formatMember, type Inventories, type ResolvedJoin } from "./composition";

export function replacementRows(join: ResolvedJoin, draft: Join | undefined, sources: Inventories) {
  const keep = join.members.find((m) => m.instance === join.keep) ?? join.members[0];
  const top = keep && sources[keep.instance]?.unit_profiles?.[keep.element];
  return join.members.map((m) => {
    const ref = formatMember(m);
    const source = sources[m.instance];
    const port = source?.ports.find((p) => p.id === m.element);
    const unit = source?.unit_profiles?.[m.element];
    const retained = m === keep;
    const numeric = port?.kind !== "functionDefinition";
    const incompatible = numeric && !!unit && !!top && unit.dimension !== top.dimension;
    const ratio =
      !retained && numeric && !incompatible && unit && top ? unit.scale / top.scale : undefined;
    const factor = draft?.conversion_factors?.[m.instance];
    const invalid =
      factor !== undefined && (!Number.isFinite(factor) || factor <= 0 || retained || !numeric);
    const wrongScale = ratio !== undefined && Math.abs((factor ?? 1) / ratio - 1) > 1e-10;
    const status = !port
      ? "Missing symbol"
      : incompatible
        ? "Incompatible dimensions"
        : invalid
          ? "Invalid factor"
          : wrongScale
            ? "Conversion required"
            : numeric && !unit
              ? "Unknown units"
              : "";
    const rules = source?.rules.filter((r) => r.variable === m.element) ?? [];
    const reaction = source?.reactions.find((r) => r.id === m.element);
    const species = source?.species.find((s) => s.id === m.element);
    const value =
      source?.parameters.find((p) => p.id === m.element)?.value ??
      source?.compartments.find((c) => c.id === m.element)?.size ??
      species?.initial_concentration ??
      species?.initial_amount;
    return {
      ref,
      instance: m.instance,
      unit: unit?.label ?? port?.units,
      retained,
      numeric,
      status,
      blocked: !port || invalid || incompatible || wrongScale,
      ratio,
      factor,
      incompatible,
      rules,
      formula: reaction?.formula,
      value,
      initial:
        species?.initial_amount != null
          ? "Initial amount"
          : species?.initial_concentration != null
            ? "Initial concentration"
            : "Value",
    };
  });
}

function equations(model: Inventory) {
  const byId = new Map<string, string>();
  for (const rule of model.rules) byId.set(rule.kind + " · " + rule.variable, rule.formula ?? "");
  for (const reaction of model.reactions) {
    byId.set("reaction · " + reaction.id, reaction.formula ?? "");
    if (reaction.reactants || reaction.products) {
      byId.set(
        "participants · " + reaction.id,
        "Reactants " +
          (reaction.reactants?.join(", ") || "none") +
          " / Products " +
          (reaction.products?.join(", ") || "none"),
      );
    }
  }
  return byId;
}

/** Show the actual flattened math, including automatic joins, deletions and scaling. */
export function equationChanges(before: Inventory, after: Inventory) {
  const a = equations(before),
    b = equations(after);
  return [...new Set([...a.keys(), ...b.keys()])]
    .filter((key) => a.get(key) !== b.get(key))
    .map((key) => ({ key, previous: a.get(key), next: b.get(key) }));
}
