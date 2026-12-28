import { describe, expect, it } from "vitest";

import { DEFAULT_PANELS, MAX_WIDTH, MIN_WIDTH, clampWidth, parsePanels } from "./panels";

describe("panels", () => {
  it("keeps a width between the limits", () => {
    expect(clampWidth(10)).toBe(MIN_WIDTH);
    expect(clampWidth(5000)).toBe(MAX_WIDTH);
    expect(clampWidth(333.4)).toBe(333);
  });

  it("restores the width and starts each session with only the library open", () => {
    expect(parsePanels(null)).toEqual(DEFAULT_PANELS);
    expect(parsePanels("not json")).toEqual(DEFAULT_PANELS);
    expect(parsePanels('{"tools": 400, "swapped": true, "inspector": "wide"}')).toEqual({
      ...DEFAULT_PANELS,
      width: 400,
    });
    expect(parsePanels('{"tools": 9999}').width).toBe(MAX_WIDTH);
    expect(parsePanels('{"width":361,"folded":true,"closed":["models","other","fields"]}')).toEqual(
      { width: 361, folded: false, closed: ["domains", "fields", "inspector"] },
    );
  });
});
