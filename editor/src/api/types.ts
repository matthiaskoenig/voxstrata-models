// Types of the composition format (voxstrata.model-composition/1) and of the
// JSON-RPC methods of the composition service (voxstrata_models.compose.service).

export const VOXEL = "Vvoxel";
export const SCHEMA = "voxstrata.model-composition/1";

export type Level = "error" | "warning";

export interface Message {
  level: Level;
  code: string;
  message: string;
  target?: string | null;
}

/**
 * The classes of library models: metabolism of a cell, an
 * adaptor of two specific models, a generic building block.
 */
export type Kind = "metabolism" | "adaptor" | "block";

export interface LibraryModel {
  id: string;
  package: string;
  kind: Kind;
  name: string;
  description: string;
  parameters: Record<string, string>;
  phase_keys?: string[];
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

export type PortKind =
  "compartment" | "species" | "input" | "output" | "reaction" | "functionDefinition";

export interface Annotation {
  id?: string;
  title?: string;
  qualifier: string;
  resource: string;
}

export interface Port {
  name?: string;
  id: string;
  kind: PortKind;
  units: string | null;
  compartment?: string;
  annotations?: Annotation[];
}

export interface SbmlElement {
  id: string;
  name?: string;
  sbo?: string;
  sbo_title?: string;
  annotations?: Annotation[];
  calculated?: string;
}

export interface CompartmentInfo extends SbmlElement {
  spatial_dimensions?: number | null;
  phase_key?: string;
  membrane?: "basolateral" | "apical";
  adjacent?: string[];
  size: number | null;
  units: string | null;
  constant: boolean;
}

export interface SpeciesInfo extends SbmlElement {
  compartment: string;
  units: string | null;
  /** whether the species is in amounts, not concentrations */
  only_substance?: boolean;
  initial_concentration?: number;
  initial_amount?: number;
}

export interface ParameterInfo extends SbmlElement {
  value: number | null;
  units: string | null;
  constant: boolean;
  role: "input" | "output";
}

export interface RuleInfo {
  variable: string;
  kind: "assignment" | "rate" | "initial";
  formula: string | null;
}

export interface UnitProfile {
  label: string;
  dimension: string;
  scale: number;
}

export interface Inventory {
  unit_profiles?: Record<string, UnitProfile>;
  id: string;
  name: string | null;
  model?: string;
  kind?: Kind;
  compartments: CompartmentInfo[];
  species: SpeciesInfo[];
  parameters: ParameterInfo[];
  reactions: {
    id: string;
    compartment?: string | null;
    name?: string;
    formula?: string | null;
    reactants?: string[];
    products?: string[];
  }[];
  rules: RuleInfo[];
  ports: Port[];
  comp_ports?: Record<string, string>;
  functions?: string[];
  /** Directed SBML edges, including kinetic laws and species balances. */
  dependencies?: [source: string, target: string, kind: string][];
}

export interface Instance {
  prefix?: string;
  ports?: Record<string, string>;
  deletions?: string[];
  id: string;
  model: string;
  args?: Record<string, unknown>;
}

export interface Join {
  conversion_factors?: Record<string, number>;
  replacement?: "auto" | "replacedElement" | "replacedBy";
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

export type Organ = "liver" | "kidney";
export type Scale = "tissue" | "body" | Organ;
export interface BileSettings {
  mode: "source" | "fasted" | "fed" | "meals";
  times: number[];
  duration: number;
  factor: number;
}
export interface BileSystem {
  settings: BileSettings;
  signal: string;
  pool: string;
  k_bile: number;
  fed: number | null;
  law: string;
  drains: Record<string, { reaction: string; target: string; law: string }>;
}
export interface PbpkSpec {
  bile?: Partial<BileSettings>;
  liver_tissue?: string;
  kidney_tissue?: string;
  model: string;
  liver: string;
  kidney: string;
}
export interface VesselPort {
  organ: Organ;
  tree: TreeId;
  flow: string;
  reaction: string;
  source: string;
  target: string;
  law: string;
  flux?: string;
  tissue_species?: string;
  tissue_phase?: string;
  branches?: { reaction: string; target: string }[];
}
export interface PbpkSystem {
  bile?: BileSystem | null;
  id: string;
  ports: VesselPort[];
  modules: Record<Organ | "body", { reactions: string[]; inputs: string[]; outputs: string[] }>;
  external_returns: Partial<Record<Organ, { id: string; species: string; direction: string }[]>>;
  amount_unit: string;
  time_unit: string;
  archive?: string;
}

export interface Composition {
  ports?: Record<string, string>;
  pbpk?: PbpkSpec;
  schema: typeof SCHEMA;
  id: string;
  name?: string;
  notes?: string;
  /** Total voxel volume at initialization, in litres. */
  Vvoxel?: number;
  instances: Instance[];
  auto_join?: "equal" | "first";
  joins?: Join[];
  phases?: Phase[];
  phase_source?: string | null;
  mapping?: Record<string, Mapped>;
  /** A missing domain map selects all defaults. Null tracks defaults for one domain. */
  domains?: Record<string, string[] | null>;
  domain_library?: string;
  lobulus?: Lobulus;
  sinusoid?: Sinusoid;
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

/** A null issue means the check passed. Grids are skipped after an earlier failure. */
export interface Readiness {
  sbml: string | null;
  tissue: string | null;
  grids: Record<NativeGrid, string | null> | null;
  transport?: Partial<Record<NativeGrid, { id: string; phase: string; species?: string }[]>>;
  available: NativeGrid[];
}

export interface BuildResult {
  readiness?: Readiness;
  messages: Message[];
  phases: ResolvedPhase[];
  /** the mapping suggested for the compartments which are not mapped */
  suggestions?: Record<string, string | string[]>;
  /** Unambiguous ontology matches and structural subdivisions. */
  defaults?: Record<string, Mapped>;
  flat?: Inventory;
}

export interface CatalogPhase {
  annotations?: { id: string; title: string | null }[];
  key: string;
  description: string;
  color: string;
}

export interface CompositionFile {
  pbpk?: boolean;
  path: string;
  id?: string;
  name?: string;
  error?: string;
}

export type VoxelType = "tissue" | "vascular" | "biliary";
export interface Lobulus {
  voxel_um: number;
  rings: number;
  radius_um: number;
  /** Positive for a slab, zero for a plane or a packed stack. */
  height_um: number;
  jitter?: number;
  seed?: number;
  spacing_um?: number;
  /** Positive for FCC stacking, omitted or zero otherwise. */
  layers?: number;
}

export interface Sinusoid {
  voxels: number;
  portal?: number;
  central?: number;
}

export type Geometry = "lobulus" | "channel" | "trees" | "custom";

export type TreeId = "A" | "P" | "V" | "B";
export interface DomainPreset {
  id: string;
  name: string;
  shape: "lobulus" | "cube" | "liver" | "channel";
  size: number;
  trees: TreeId[];
  edges: Partial<Record<TreeId, number>>;
  labels: string[];
  preview: boolean;
}

export interface DomainPreview {
  id: string;
  segments: Partial<Record<TreeId, [number, number, number, number, number, number][]>>;
}

export interface DomainDefinition {
  id: string;
  name: string;
  type: VoxelType;
  phase_keys: string[] | null;
}

export interface DomainResult {
  domains: {
    schema: "voxstrata.domains/1" | "voxstrata.domains/2";
    domain_library?: string;
    phase_mapping?: Record<string, Record<string, string | null>>;
    assignments: Record<string, VoxelType>;
    voxel_types: Partial<
      Record<
        VoxelType,
        {
          composition?: string;
          phases: Record<string, string | null>;
        }
      >
    >;
  };
  edge_um?: number;
  reason?: string;
  archive?: string;
  runnable?: boolean;
}

/** One little-endian Float32 grid per field, in time, z, y, x order. */
export interface VoxelRun {
  source_frames?: number;
  source_dims?: [number, number, number];
  states?: Record<string, string>;
  saved?: SavedRun;
  dims: [number, number, number];
  times: number[];
  fields: Record<string, string>;
  residual: number;
  steps: number;
}

export type NativeGrid = Exclude<Geometry, "custom">;
export interface SavedRun {
  id: string;
  geometry: NativeGrid;
  composition: string;
  created: string;
  store: string;
  studio: boolean;
  web?: boolean;
  host?: string;
  device?: string;
  threads?: number;
  grid?: { min_um: number[]; voxel_um: number; dims?: [number, number, number] };
  high_quality?: boolean;
  flow_view?: Record<string, string>;
  frames?: number;
  duration_s?: number;
  runtime_s?: number;
  lobulus?: Lobulus;
  dt_s?: number;
  split_step_s?: number;
  precision?: string;
}
export interface RunTarget {
  host: string;
  device: "cpu" | "cuda";
  threads: number;
}
export interface RunJob {
  id: string;
  status: string;
  error?: string;
  saved?: SavedRun;
}
export interface RunCatalog {
  hosts?: string[];
  active?: RunJob;
  web?: boolean;
  examples: { geometry: NativeGrid; composition: Composition }[];
  available: NativeGrid[];
  runs: SavedRun[];
}
