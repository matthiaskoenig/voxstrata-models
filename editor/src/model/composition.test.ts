import { describe, expect, it } from "vitest";

import { type Composition, type Inventory, type Port, SCHEMA } from "../api/types";
import {
  addInstance,
  addPhase,
  connect,
  disconnect,
  flatVolumes,
  makeExplicit,
  removeInstance,
  removePhase,
  renameJoin,
  resolveJoins,
  serialize,
  setMapping,
  suggestions,
  uniqueId,
} from "./composition";

const GLC = [{ qualifier: "BQB_IS", resource: "https://identifiers.org/CHEBI:4167" }];

function inventory(id: string, ports: Port[]): Inventory {
  return {
    id,
    name: id,
    compartments: ports
      .filter((p) => p.kind === "compartment")
      .map((p) => ({ id: p.id, size: 1, units: p.units, constant: true })),
    species: [],
    parameters: [],
    reactions: [],
    rules: [],
    ports,
  };
}

const litre = (id: string): Port => ({ id, kind: "compartment", units: "litre" });
const species = (id: string, compartment: string, annotations = GLC): Port => ({
  id,
  kind: "species",
  units: "mmole",
  compartment,
  annotations,
});

const inventories = {
  a: inventory("a", [litre("Vext"), litre("Vli"), species("glc", "Vli")]),
  b: inventory("b", [litre("Vext"), litre("Vli_nofat"), species("glucose", "Vli_nofat")]),
  glue: inventory("glue", [litre("Vext"), { id: "f", kind: "output", units: null }]),
};
const kinds = { a: "cell", b: "cell", glue: "glue" } as const;

function composition(extra: Partial<Composition> = {}): Composition {
  return {
    schema: SCHEMA,
    id: "composed",
    instances: [
      { id: "a", model: "m.a" },
      { id: "b", model: "m.b" },
      { id: "glue", model: "m.glue" },
    ],
    auto_join: "equal",
    joins: [],
    phases: [],
    mapping: {},
    ...extra,
  };
}

describe("joins", () => {
  it("joins shared ids automatically and keeps a non-glue instance", () => {
    const joins = resolveJoins(composition(), inventories, kinds);
    expect(joins).toEqual([
      {
        id: "Vext",
        members: [
          { instance: "a", element: "Vext" },
          { instance: "b", element: "Vext" },
          { instance: "glue", element: "Vext" },
        ],
        keep: "a",
        automatic: true,
        index: null,
      },
    ]);
  });

  it("connects two ports into a new join kept by the source", () => {
    const result = connect(
      composition(),
      inventories,
      kinds,
      { instance: "b", element: "Vli_nofat" },
      { instance: "a", element: "Vli" },
    );
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.composition.joins).toEqual([
      { id: "Vli_nofat", members: ["b.Vli_nofat", "a.Vli"], keep: "b" },
    ]);
    const volumes = flatVolumes(
      result.composition,
      inventories,
      resolveJoins(result.composition, inventories, kinds),
    );
    expect(volumes.map((v) => v.id).sort()).toEqual(["Vext", "Vli_nofat"]);
  });

  it("refuses to join two elements of one instance", () => {
    const result = connect(
      composition(),
      inventories,
      kinds,
      { instance: "a", element: "Vli" },
      { instance: "a", element: "Vext" },
    );
    expect(result).toEqual({ ok: false, reason: expect.stringContaining("one instance") });
  });

  it("takes a port out of an automatic join under its own id", () => {
    const next = disconnect(composition(), inventories, kinds, {
      instance: "glue",
      element: "Vext",
    });
    expect(next.joins).toEqual([
      { id: "Vext", members: ["a.Vext", "b.Vext"], keep: "a" },
      { id: "Vext_glue", members: ["glue.Vext"] },
    ]);
  });

  it("drops a join which joins nothing any more", () => {
    const joined = composition({
      joins: [{ id: "Vli_nofat", members: ["b.Vli_nofat", "a.Vli"], keep: "b" }],
    });
    const next = disconnect(joined, inventories, kinds, { instance: "a", element: "Vli" });
    expect(next.joins).toEqual([]);
  });

  it("keeps a renaming join of one member", () => {
    const joined = composition({ joins: [{ id: "Vcell", members: ["a.Vli", "b.Vli_nofat"] }] });
    const next = disconnect(joined, inventories, kinds, {
      instance: "b",
      element: "Vli_nofat",
    });
    expect(next.joins).toEqual([{ id: "Vcell", members: ["a.Vli"] }]);
  });

  it("renames a join and its mapping", () => {
    const joined = composition({
      joins: [{ id: "Vcell", members: ["a.Vli", "b.Vli_nofat"] }],
      mapping: { Vcell: "cell" },
    });
    const next = renameJoin(joined, 0, "Vtissue");
    expect(next.joins?.[0]?.id).toBe("Vtissue");
    expect(next.mapping).toEqual({ Vtissue: "cell" });
    expect(renameJoin(joined, 0, "1bad")).toBe(joined);
  });

  it("makes an automatic join explicit", () => {
    const next = makeExplicit(composition(), inventories, kinds, "Vext");
    expect(next.joins).toEqual([
      { id: "Vext", members: ["a.Vext", "b.Vext", "glue.Vext"], keep: "a" },
    ]);
  });

  it("suggests species of one substance in joined compartments", () => {
    const joined = composition({
      joins: [{ id: "Vli_nofat", members: ["b.Vli_nofat", "a.Vli"], keep: "b" }],
    });
    expect(suggestions(composition(), inventories, kinds)).toEqual([]);
    expect(suggestions(joined, inventories, kinds)).toEqual([
      {
        a: { instance: "a", element: "glc" },
        b: { instance: "b", element: "glucose" },
        resource: GLC[0]?.resource,
      },
    ]);
  });
});

describe("instances, phases and mapping", () => {
  it("adds an instance under an id no element has", () => {
    const { composition: next, id } = addInstance(composition(), inventories, "pkg.Vext", {
      x: 10.4,
      y: 20.6,
    });
    expect(id).toBe("Vext_2");
    expect(next.instances.at(-1)).toEqual({ id: "Vext_2", model: "pkg.Vext" });
    expect(next.layout?.wiring?.Vext_2).toEqual({ x: 10, y: 21 });
    expect(uniqueId("9 lives", [])).toBe("_9_lives");
  });

  it("removes an instance from its joins", () => {
    const joined = composition({
      joins: [
        { id: "Vli_nofat", members: ["b.Vli_nofat", "a.Vli"], keep: "b" },
        { id: "f", keep: "glue" },
      ],
    });
    const next = removeInstance(joined, "b");
    expect(next.instances.map((i) => i.id)).toEqual(["a", "glue"]);
    expect(next.joins).toEqual([
      { id: "Vli_nofat", members: ["a.Vli"] },
      { id: "f", keep: "glue" },
    ]);
    expect(removeInstance(joined, "glue").joins?.[1]).toEqual({ id: "f" });
  });

  it("maps compartments and forgets the mapping of a removed phase", () => {
    let next = addPhase(composition(), "plasma").composition;
    next = setMapping(next, "Vext", "plasma");
    next = setMapping(next, "Vli", null);
    expect(next.mapping).toEqual({ Vext: "plasma", Vli: null });
    next = removePhase(next, "plasma");
    expect(next.phases).toEqual([]);
    expect(next.mapping).toEqual({ Vli: null });
    expect(setMapping(next, "Vli", undefined).mapping).toEqual({});
  });

  it("leaves its argument unchanged", () => {
    const before = composition();
    const text = serialize(before);
    connect(
      before,
      inventories,
      kinds,
      { instance: "a", element: "Vli" },
      { instance: "b", element: "Vli_nofat" },
    );
    addInstance(before, inventories, "m.x");
    setMapping(before, "Vext", "plasma");
    expect(serialize(before)).toBe(text);
  });
});

describe("moving a port out of an automatic join", () => {
  const shared = {
    a: inventory("a", [litre("Vext"), litre("Vli")]),
    b: inventory("b", [litre("Vext"), litre("Vli"), litre("Vli_nofat")]),
  };
  const two: Composition = {
    schema: SCHEMA,
    id: "c",
    instances: [
      { id: "a", model: "m.a" },
      { id: "b", model: "m.b" },
    ],
    mapping: {},
  };
  const cells = { a: "cell", b: "cell" } as const;

  it("joins it with the other port under the id no other element has", () => {
    const result = connect(
      two,
      shared,
      cells,
      { instance: "a", element: "Vli" },
      { instance: "b", element: "Vli_nofat" },
    );
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.composition.joins).toEqual([
      { id: "Vli_nofat", members: ["a.Vli", "b.Vli_nofat"], keep: "b" },
    ]);
    const joins = resolveJoins(result.composition, shared, cells);
    expect(joins.map((j) => [j.id, j.automatic])).toEqual([
      ["Vli_nofat", false],
      ["Vext", true],
    ]);
  });

  it("prefers a model over a glue placeholder", () => {
    const result = connect(
      composition(),
      inventories,
      kinds,
      { instance: "glue", element: "f" },
      { instance: "a", element: "Vli" },
    );
    expect(result.ok && result.composition.joins?.[0]?.keep).toBe("a");
  });
});
