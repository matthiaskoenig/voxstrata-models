// Ids of the nodes and handles of the views, and the drag data of the library.

import type { Kind, PortKind } from "../api/types";

/** the drag data of a library model */
export const MODEL_MIME = "application/x-voxstrata-model";

/** the color of the fields, apart from the kinds of models and the phase keys */
export const FIELD_COLOR = "var(--field)";

export type Side = "l" | "r";

export interface PortHandle {
  type: "port";
  instance: string;
  element: string;
  side: Side;
}

/** the handle of a field of the fields view */
export interface FieldHandle {
  type: "field";
  field: string;
}

/** the handle of an input of the flat model which a field can set */
export interface TargetHandle {
  type: "target";
  target: string;
}

/** the handle of an element of the top model, which joins elements of the submodels */
export interface TopHandle {
  type: "top";
  join: string;
  side: Side;
}

export type AnyHandle = PortHandle | FieldHandle | TargetHandle | TopHandle;

export function portHandle(instance: string, element: string, side: Side): string {
  return `port|${instance}|${element}|${side}`;
}

export function topHandle(join: string, side: Side): string {
  return `top|${join}|${side}`;
}

export function fieldHandle(field: string): string {
  return `field|${field}`;
}

export function targetHandle(target: string): string {
  return `target|${target}`;
}

export function parseHandle(handle: string | null | undefined): AnyHandle | null {
  const parts = (handle ?? "").split("|");
  if (parts[0] === "port" && parts.length === 4) {
    return {
      type: "port",
      instance: parts[1] ?? "",
      element: parts[2] ?? "",
      side: parts[3] === "l" ? "l" : "r",
    };
  }
  if (parts[0] === "top" && parts.length === 3)
    return { type: "top", join: parts[1] ?? "", side: parts[2] === "l" ? "l" : "r" };
  if (parts[0] === "field" && parts.length === 2) return { type: "field", field: parts[1] ?? "" };
  if (parts[0] === "target" && parts.length === 2)
    return { type: "target", target: parts[1] ?? "" };
  return null;
}

/** the kinds of ports which can be joined with each other */
export function joinable(a: PortKind, b: PortKind): boolean {
  const group = (k: PortKind) => (k === "input" || k === "output" ? "parameter" : k);
  return group(a) === group(b);
}

export const KIND_COLOR: Record<string, string> = {
  metabolism: "var(--kind-metabolism)",
  tissue: "var(--kind-tissue)",
  adaptor: "var(--kind-adaptor)",
  block: "var(--kind-block)",
};

/** the classes of library models, in the order of the library */
export const KINDS: { id: Kind; label: string; description: string }[] = [
  {
    id: "metabolism",
    label: "Metabolism",
    description: "Biochemistry and transport of substances in a cell.",
  },
  {
    id: "tissue",
    label: "Tissue",
    description: "Populations, growth and volume fractions of the voxel.",
  },
  {
    id: "adaptor",
    label: "Adaptors",
    description: "Couple two specific models where a join cannot.",
  },
  {
    id: "block",
    label: "Building blocks",
    description: "Generic, reusable pieces, set up by the ids they join.",
  },
];

/**
 * Whether a model of the class couples other models: its copies of their
 * elements are placeholders, which never win an automatic join.
 */
export function couples(kind: Kind | undefined): boolean {
  return kind === "adaptor" || kind === "block";
}

export const PORT_LABEL: Record<PortKind, string> = {
  compartment: "Compartments",
  species: "Species",
  input: "Inputs",
  output: "Outputs",
};

/** a region of the containment view: the voxel, a phase, or the volumes on none */
export interface RegionData {
  kind: "voxel" | "phase" | "none" | "unmapped" | "parts";
  phase?: string;
  title: string;
  subtitle?: string;
  color?: string;
  width: number;
  height: number;
  active?: boolean;
}

/** where a library model comes from */
export type Source = "package" | "pkdb";

export const SOURCES: { id: Source; label: string; badge: string; description: string }[] = [
  {
    id: "package",
    label: "Tissue models",
    badge: "TPM",
    description: "The models of the package: the cell, tissue and coupling models.",
  },
  {
    id: "pkdb",
    label: "PBPK liver models",
    badge: "PBPK",
    description:
      "The liver submodels of the PBPK models of pkdb_models: the metabolism and the " +
      "transporters of a substance, without the feces and the intestinal lumen.",
  },
];

export function sourceOf(model: { package: string }): Source {
  return model.package === "pkdb" ? "pkdb" : "package";
}

const PORT_ORDER: PortKind[] = ["compartment", "species", "input", "output"];

/**
 * Compare two ports for the order they are listed in: by kind, then by the id of
 * the element of the top model they are a member of. The instances and the top
 * model list by the same order, so that the edges between them cross least.
 */
export function comparePorts(
  a: { kind: PortKind; id: string },
  b: { kind: PortKind; id: string },
): number {
  return (
    PORT_ORDER.indexOf(a.kind) - PORT_ORDER.indexOf(b.kind) ||
    a.id.localeCompare(b.id, "en", { numeric: true, sensitivity: "base" }) ||
    (a.id < b.id ? -1 : a.id > b.id ? 1 : 0)
  );
}
