// Browser preferences for the single, resizable tool dock.
export const SECTIONS = ["models", "domains", "fields", "inspector"] as const;
export type Section = (typeof SECTIONS)[number];
export interface Panels {
  width: number;
  folded: boolean;
  closed: Section[];
}

export const DEFAULT_PANELS: Panels = {
  width: 350,
  folded: false,
  closed: ["domains", "fields", "inspector"],
};
export const MIN_WIDTH = 280;
export const MAX_WIDTH = 600;
const KEY = "voxstrata.composition-editor.panels";

export function clampWidth(width: number): number {
  return Math.round(Math.min(MAX_WIDTH, Math.max(MIN_WIDTH, width)));
}

export function parsePanels(text: string | null): Panels {
  // Only the width persists. Each session starts with the model library visible.
  const panels = { ...DEFAULT_PANELS, closed: [...DEFAULT_PANELS.closed] };
  try {
    const stored = JSON.parse(text ?? "{}");
    const width = stored.width ?? Math.max(DEFAULT_PANELS.width, stored.tools ?? 0);
    if (typeof width === "number" && Number.isFinite(width)) panels.width = clampWidth(width);
  } catch {
    // Ignore malformed browser preferences.
  }
  return panels;
}

// Studio can display the graph beside its study inspector in a narrow pane.
export function compactPane(): boolean {
  return window.innerWidth < 960;
}

export function loadPanels(): Panels {
  let text = null;
  try {
    text = window.localStorage.getItem(KEY);
  } catch {
    // Embedded or private sessions may have no storage.
  }
  const panels = parsePanels(text);
  panels.folded = compactPane();
  return panels;
}

export function savePanels(panels: Panels): void {
  try {
    window.localStorage.setItem(KEY, JSON.stringify({ width: panels.width }));
  } catch {
    // without storage the layout lasts for the session
  }
}
