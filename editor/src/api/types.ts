// Types of the composition format (voxstrata.model-composition/1) and of the
// JSON-RPC methods of the composition service (voxstrata_models.compose.service).

export const SCHEMA = "voxstrata.model-composition/1";

export type Level = "error" | "warning";

export interface Message {
  level: Level;
  code: string;
  message: string;
  target?: string | null;
}

/**
 * The classes of library models: metabolism of a cell, tissue of the voxel, an
 * adaptor of two specific models, a generic building block.
 */
export type Kind = "metabolism" | "tissue" | "adaptor" | "block";

export interface LibraryModel {
  id: string;
  package: string;
  kind: Kind;
  name: string;
  description: string;
  parameters: Record<string, string>;
}

export interface Creator {
  given: string | null;
  family: string | null;
  organization: string | null;
}

/** the metadata of a library model, `library.info` */
export interface LibraryInfo extends LibraryModel {
  kind_description: string;
  sbml: {
    id: string;
    name: string | null;
    level: number;
    version: number;
    sbo: string | null;
    /** the XHTML of the notes */
    notes: string | null;
    creators: Creator[];
    created: string | null;
    modified: string[];
  };
  counts: Record<
    | "compartments"
    | "species"
    | "parameters"
    | "reactions"
    | "rules"
    | "initial_assignments"
    | "events"
    | "functions",
    number
  >;
  units: Record<"time" | "substance" | "extent" | "volume", string | null>;
}

/** an equation of the ODE overview, typeset in LaTeX with linked symbols */
export interface Equation {
  lhs: string;
  lines: string[];
  origin: string;
  /** the id of the element the equation defines, if any */
  variable: string | null;
}

export interface SymbolInfo {
  id: string;
  name: string | null;
  kind: "compartment" | "species" | "parameter" | "reaction";
  units: string | null;
  value: number | null;
  constant: boolean;
}

export type EquationSection =
  "odes" | "reactions" | "assignments" | "initial" | "algebraic" | "events" | "functions";

/** `library.equations` and `composition.equations` */
export interface Equations {
  sections: Partial<Record<EquationSection, Equation[]>>;
  unsupported: { element?: string | null; kind: string }[];
  warnings: unknown[];
  symbols: Record<string, SymbolInfo>;
}

export type PortKind = "compartment" | "species" | "input" | "output";

export interface Annotation {
  qualifier: string;
  resource: string;
}

export interface Port {
  id: string;
  kind: PortKind;
  units: string | null;
  compartment?: string;
  annotations?: Annotation[];
}

export interface CompartmentInfo {
  id: string;
  name?: string;
  size: number | null;
  units: string | null;
  constant: boolean;
  calculated?: string;
  annotations?: Annotation[];
}

export interface SpeciesInfo {
  id: string;
  name?: string;
  compartment: string;
  units: string | null;
  /** whether the species is in amounts, not concentrations */
  only_substance?: boolean;
  initial_concentration?: number;
  initial_amount?: number;
  annotations?: Annotation[];
}

export interface ParameterInfo {
  id: string;
  name?: string;
  value: number | null;
  units: string | null;
  constant: boolean;
  role: "input" | "output";
  calculated?: string;
}

export interface RuleInfo {
  variable: string;
  kind: "assignment" | "rate" | "initial";
  formula: string | null;
}

export interface Inventory {
  id: string;
  name: string | null;
  model?: string;
  kind?: Kind;
  compartments: CompartmentInfo[];
  species: SpeciesInfo[];
  parameters: ParameterInfo[];
  reactions: { id: string; name?: string }[];
  rules: RuleInfo[];
  ports: Port[];
}

export interface Instance {
  id: string;
  model: string;
  args?: Record<string, unknown>;
}

export interface Join {
  id: string;
  members?: string[];
  keep?: string;
}

export interface Phase {
  id: string;
  phase_key: string;
  fraction?: string;
  name?: string;
  /** the predefined voxel fraction, its parts included */
  value?: number;
  /** the phase this one takes its volume from */
  part_of?: string;
  /** a state of its cells onto the symbol which is the fraction of the phase in it */
  states?: Record<string, string>;
}

/** what a compartment is mapped onto: a phase, its parts, or null for no phase volume */
export type Mapped = string | string[] | null;

/** external numerical information of a voxel which sets inputs of the flat model */
export interface Field {
  id: string;
  name?: string;
  description?: string;
  /** the SBML unit id of the values */
  unit?: string;
  default?: number;
  min?: number;
  max?: number;
  /** the flat ids the field sets: constant parameters, initial values of species */
  targets: string[];
}

/** the workspaces of the editor: models (wiring), phases (containment), fields */
export type View = "wiring" | "containment" | "fields";

export interface Position {
  x: number;
  y: number;
}

export interface Layout {
  view?: View;
  /** node positions of a view, by node id */
  wiring?: Record<string, Position>;
  containment?: Record<string, Position>;
  fields?: Record<string, Position>;
  [key: string]: unknown;
}

export interface Composition {
  schema: typeof SCHEMA;
  id: string;
  name?: string;
  notes?: string;
  instances: Instance[];
  auto_join?: "equal" | "first";
  joins?: Join[];
  phases?: Phase[];
  phase_source?: string | null;
  mapping?: Record<string, Mapped>;
  fields?: Field[];
  layout?: Layout;
}

/** a phase of the composition or of its phase source */
export interface ResolvedPhase {
  id: string;
  phase_key: string | null;
  fraction: string | null;
  name: string | null;
  value?: number | null;
  part_of?: string | null;
  states?: Record<string, string>;
  kind?: string;
  parent?: string | null;
}

/** the typical phases of a tissue, `phases.templates` */
export interface PhaseTemplate {
  id: string;
  name: string;
  description: string;
  /** where the fractions come from */
  reference: string;
  phases: { id: string; phase_key: string; name: string; value: number }[];
}

/** a state of the cells of a phase other than healthy, `phases.states` */
export interface CellState {
  key: string;
  description: string;
  color: string;
}

export interface BuildResult {
  messages: Message[];
  phases: ResolvedPhase[];
  /** the mapping suggested for the compartments which are not mapped */
  suggestions?: Record<string, string | string[]>;
  flat?: Inventory;
}

export interface CatalogPhase {
  key: string;
  description: string;
  color: string;
}

export interface CompositionFile {
  path: string;
  id?: string;
  name?: string;
  error?: string;
}
