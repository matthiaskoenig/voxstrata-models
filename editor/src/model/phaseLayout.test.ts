import { describe, expect, it } from "vitest";

import { CHIP_HEAD, ROW_H, chipHeight, chipRows } from "./phaseLayout";

const species = (id: string, ...instances: string[]) => ({ id, name: null, instances });

describe("phase layout", () => {
  it("groups the species of a volume by the submodels, the shared ones first", () => {
    const rows = chipRows(
      [species("b_ext", "b"), species("glc", "a", "b"), species("a2", "a"), species("a10", "a")],
      ["a", "b"],
      false,
    );
    expect(
      rows.map((r) =>
        r.type === "group" ? r.instances.join("+") : r.type === "species" ? r.id : "more",
      ),
    ).toEqual(["a+b", "glc", "a", "a2", "a10", "b", "b_ext"]);
  });

  it("folds a long group until the chip is expanded", () => {
    const many = ["s1", "s2", "s3", "s4", "s5", "s6", "s7"].map((id) => species(id, "a"));
    const folded = chipRows(many, ["a"], false);
    expect(folded.at(-1)).toEqual({ type: "more", key: "m:a", count: 3 });
    expect(folded).toHaveLength(6);
    expect(chipRows(many, ["a"], true)).toHaveLength(8);
    // one species more than the limit is shown, not hidden behind a row
    expect(chipRows(many.slice(0, 5), ["a"], false)).toHaveLength(6);
  });

  it("gives the height of a chip", () => {
    expect(chipHeight(0)).toBe(CHIP_HEAD);
    expect(chipHeight(3)).toBe(CHIP_HEAD + 3 * ROW_H + 6);
    expect(chipHeight(0, true)).toBe(CHIP_HEAD + ROW_H);
  });
});
