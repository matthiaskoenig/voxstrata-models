// The rows of a compartment chip of the phases view: the species of the volume,
// grouped by the submodels they come from.

import type { VolumeSpecies } from "./composition";

export const CHIP_HEAD = 26;
export const ROW_H = 18;
/** the species of a group which are shown before the chip is expanded */
export const SHOWN = 4;

export type ChipRow =
  | { type: "group"; key: string; instances: string[]; count: number }
  | { type: "species"; key: string; id: string; name: string | null }
  | { type: "more"; key: string; count: number };

const natural = (a: string, b: string) =>
  a.localeCompare(b, "en", { numeric: true, sensitivity: "base" });

/**
 * Get the rows of a chip: per group of instances a label and its species. The
 * species which instances share are a group of their own, listed first.
 */
export function chipRows(species: VolumeSpecies[], order: string[], expanded: boolean): ChipRow[] {
  const groups = new Map<string, VolumeSpecies[]>();
  for (const s of species) {
    const key = [...s.instances].sort((a, b) => order.indexOf(a) - order.indexOf(b)).join("+");
    groups.set(key, [...(groups.get(key) ?? []), s]);
  }
  const rank = (key: string) => {
    const instances = key.split("+");
    // shared species first, then the instances in the order of the composition
    return (instances.length > 1 ? 0 : 1000) + order.indexOf(instances[0] ?? "");
  };
  const rows: ChipRow[] = [];
  for (const key of [...groups.keys()].sort((a, b) => rank(a) - rank(b))) {
    const all = (groups.get(key) ?? []).sort((a, b) => natural(a.id, b.id));
    rows.push({ type: "group", key: `g:${key}`, instances: key.split("+"), count: all.length });
    // a single hidden species is shown: its row is as long as the row which hides it
    const shown = expanded || all.length <= SHOWN + 1 ? all : all.slice(0, SHOWN);
    for (const s of shown) rows.push({ type: "species", key: `s:${s.id}`, id: s.id, name: s.name });
    if (shown.length < all.length)
      rows.push({ type: "more", key: `m:${key}`, count: all.length - shown.length });
  }
  return rows;
}

export function chipHeight(rows: number, note = false): number {
  return CHIP_HEAD + (note ? ROW_H : 0) + (rows > 0 ? rows * ROW_H + 6 : 0);
}
