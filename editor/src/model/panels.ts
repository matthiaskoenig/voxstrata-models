// The side panels of the editor: their widths, whether they are folded and on
// which side they are. The layout is the user's and is kept in the browser.

export interface Panels {
  /** the width of the panel of the workspace (library, phases, fields) in px */
  tools: number;
  /** the width of the inspector in px */
  inspector: number;
  toolsFolded: boolean;
  inspectorFolded: boolean;
  /** whether the panels changed sides: the inspector left, the tools right */
  swapped: boolean;
}

export const DEFAULT_PANELS: Panels = {
  tools: 280,
  inspector: 300,
  toolsFolded: false,
  inspectorFolded: false,
  swapped: false,
};

export const MIN_WIDTH = 200;
export const MAX_WIDTH = 640;
const KEY = "voxstrata.composition-editor.panels";

export function clampWidth(width: number): number {
  return Math.round(Math.min(MAX_WIDTH, Math.max(MIN_WIDTH, width)));
}

/** Get the panels of a stored value, the defaults for what it does not hold. */
export function parsePanels(text: string | null): Panels {
  let stored: Partial<Record<keyof Panels, unknown>> = {};
  try {
    const value: unknown = text ? JSON.parse(text) : {};
    if (value && typeof value === "object") stored = value;
  } catch {
    // a broken value is no layout
  }
  const width = (value: unknown, fallback: number) =>
    typeof value === "number" && Number.isFinite(value) ? clampWidth(value) : fallback;
  const flag = (value: unknown) => value === true;
  return {
    tools: width(stored.tools, DEFAULT_PANELS.tools),
    inspector: width(stored.inspector, DEFAULT_PANELS.inspector),
    toolsFolded: flag(stored.toolsFolded),
    inspectorFolded: flag(stored.inspectorFolded),
    swapped: flag(stored.swapped),
  };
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
