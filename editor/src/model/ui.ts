// Ids of the nodes and handles of the views, and the drag data of the library.

import type { PortKind } from "../api/types";

/** the drag data of a library model */
export const MODEL_MIME = "application/x-voxstrata-model";

export type Side = "l" | "r";

export interface PortHandle {
  type: "port";
  instance: string;
  element: string;
  side: Side;
}

export interface PhaseHandle {
  type: "phase";
  phase: string;
}

export function portHandle(instance: string, element: string, side: Side): string {
  return `port|${instance}|${element}|${side}`;
}

export function phaseHandle(phase: string): string {
  return `phase|${phase}`;
}

export function parseHandle(handle: string | null | undefined): PortHandle | PhaseHandle | null {
  const parts = (handle ?? "").split("|");
  if (parts[0] === "port" && parts.length === 4) {
    return {
      type: "port",
      instance: parts[1] ?? "",
      element: parts[2] ?? "",
      side: parts[3] === "l" ? "l" : "r",
    };
  }
  if (parts[0] === "phase" && parts.length === 2) return { type: "phase", phase: parts[1] ?? "" };
  return null;
}

/** the kinds of ports which can be joined with each other */
export function joinable(a: PortKind, b: PortKind): boolean {
  const group = (k: PortKind) => (k === "input" || k === "output" ? "parameter" : k);
  return group(a) === group(b);
}

export const KIND_COLOR: Record<string, string> = {
  cell: "var(--kind-cell)",
  tissue: "var(--kind-tissue)",
  glue: "var(--kind-glue)",
};

export const PORT_LABEL: Record<PortKind, string> = {
  compartment: "Compartments",
  species: "Species",
  input: "Inputs",
  output: "Outputs",
};

/** a region of the containment view: the voxel, a phase, or the volumes on none */
export interface RegionData {
  kind: "voxel" | "phase" | "none" | "unmapped";
  phase?: string;
  title: string;
  subtitle?: string;
  color?: string;
  width: number;
  height: number;
  active?: boolean;
}
