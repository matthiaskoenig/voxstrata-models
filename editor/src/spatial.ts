import { inject, type Component, type ComputedRef, type InjectionKey } from "vue";
import type { Connection, Edge } from "@vue-flow/core";
import type { Transport } from "./api/transport";
import type { DomainDefinition, DomainPreset } from "./api/types";
import type { useEditor } from "./store/editor";
import type { Step } from "./model/readiness";

export interface SpatialTools {
  catalog(transport: Transport): Promise<[DomainDefinition[], DomainPreset[]]>;
  DomainLibrary: Component;
  DomainPreview: Component;
  BoardDomains: Component;
  BoardFields: Component;
  BranchInspector: Component;
  FieldInspector: Component;
  FieldsView: Component;
  RunDialog: Component;
  report(editor: ReturnType<typeof useEditor>): { steps: Step[]; reason: string | null };
  useDomainBoard(): {
    rows: ComputedRef<{ id: string; enabled: boolean }[]>;
    links(domain?: string, phase?: string): Edge[];
    connection(link: Connection): { domain: string; phase: string } | undefined;
    bind(domain: string, phase: string, enabled: boolean): void;
  };
}

export const spatialKey: InjectionKey<SpatialTools> = Symbol("Studio spatial tools");
export const useSpatialTools = () => inject(spatialKey, null);
