// Browser preferences for the single, resizable tool dock.
export const SECTIONS = ["models", "domains", "fields", "inspector"] as const;
export type Section = (typeof SECTIONS)[number];
export interface Panels {
  width: number;
  folded: boolean;
  closed: Section[];
}

export const DEFAULT_PANELS: Panels = { width: 350, folded: false, closed: [] };
export const MIN_WIDTH = 280;
export const MAX_WIDTH = 600;
const KEY = "voxstrata.composition-editor.panels";

export function clampWidth(width: number): number {
  return Math.round(Math.min(MAX_WIDTH, Math.max(MIN_WIDTH, width)));
}

export function parsePanels(text: string | null): Panels {
  try {
    const stored = JSON.parse(text ?? "{}");
    const width = stored.width ?? Math.max(DEFAULT_PANELS.width, stored.tools ?? 0);
    return {
      width:
        typeof width === "number" && Number.isFinite(width)
          ? clampWidth(width)
          : DEFAULT_PANELS.width,
      folded: stored.folded === true,
      closed: SECTIONS.filter(
        (name) => Array.isArray(stored.closed) && stored.closed.includes(name),
      ),
    };
  } catch {
    return { ...DEFAULT_PANELS, closed: [] };
  }
}

export function loadPanels(): Panels {
  try {
    return parsePanels(window.localStorage.getItem(KEY));
  } catch {
    return { ...DEFAULT_PANELS };
  }
}

export function savePanels(panels: Panels): void {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(panels));
  } catch {
    // without storage the layout lasts for the session
  }
}
