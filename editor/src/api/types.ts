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

export type Kind = "cell" | "tissue" | "glue";

export interface LibraryModel {
  id: string;
  package: string;
  kind: Kind;
  description: string;
  parameters: Record<string, string>;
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
}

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
  mapping?: Record<string, string | null>;
  fields?: Field[];
  layout?: Layout;
}

/** a phase of the composition or of its phase source */
export interface ResolvedPhase {
  id: string;
  phase_key: string | null;
  fraction: string | null;
  name: string | null;
  kind?: string;
  parent?: string | null;
}

export interface BuildResult {
  messages: Message[];
  phases: ResolvedPhase[];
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
