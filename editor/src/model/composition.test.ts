import { describe, expect, it } from "vitest";

import { type Composition, type Inventory, type Port, SCHEMA } from "../api/types";
import {
  FIELD_PRESETS,
  setPrefix,
  reconcileJoins,
  activeInventory,
  suggestPrefix,
  addField,
  addInstance,
  addPhase,
  bindField,
  fieldTargets,
  removeField,
  unbindField,
  updateField,
  connect,
  disconnect,
  flatCompartments,
  flatVolumes,
  makeExplicit,
  placed,
  removeInstance,
  topElements,
  removePhase,
  renameJoin,
  resolveJoins,
  serialize,
  setMapping,
  suggestions,
  uniqueId,
  updatePhase,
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
  b: inventory("b", [litre("Vext"), litre("Vcell"), species("glucose", "Vcell")]),
  glue: inventory("glue", [litre("Vext"), { id: "f", kind: "output", units: null }]),
};
const kinds = { a: "metabolism", b: "metabolism", glue: "adaptor" } as const;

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
  it("joins shared ids automatically and keeps an instance which is no adaptor", () => {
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
      { instance: "b", element: "Vcell" },
      { instance: "a", element: "Vli" },
    );
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.composition.joins).toEqual([
      { id: "Vcell", members: ["b.Vcell", "a.Vli"], keep: "b" },
    ]);
    const volumes = flatVolumes(
      result.composition,
      inventories,
      resolveJoins(result.composition, inventories, kinds),
    );
    expect(volumes.map((v) => v.id).sort()).toEqual(["Vcell", "Vext"]);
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
      // a neutral id, not the name of the submodel
      { id: "Vext_2", members: ["glue.Vext"] },
    ]);
  });

  it("drops a join which joins nothing any more", () => {
    const joined = composition({
      joins: [{ id: "Vcell", members: ["b.Vcell", "a.Vli"], keep: "b" }],
    });
    const next = disconnect(joined, inventories, kinds, { instance: "a", element: "Vli" });
    expect(next.joins).toEqual([]);
  });

  it("keeps a renaming join of one member", () => {
    const joined = composition({ joins: [{ id: "Vcell", members: ["a.Vli", "b.Vcell"] }] });
    const next = disconnect(joined, inventories, kinds, {
      instance: "b",
      element: "Vcell",
    });
    expect(next.joins).toEqual([{ id: "Vcell", members: ["a.Vli"] }]);
  });

  it("renames a join and its mapping", () => {
    const joined = composition({
      joins: [{ id: "Vcell", members: ["a.Vli", "b.Vcell"] }],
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

  it("confirms all automatic joins once, retaining existing joins and definitions", () => {
    const existing = { id: "Vcell", members: ["b.Vcell", "a.Vli"], keep: "b" };
    const before = composition({ joins: [existing] });
    const ports = {
      ...inventories,
      a: inventory("a", [litre("Vext"), litre("Vli"), { id: "f", kind: "input", units: null }]),
    };
    const manual = makeExplicit(before, ports, kinds);
    expect(manual.joins).toEqual([
      existing,
      { id: "Vext", members: ["a.Vext", "b.Vext", "glue.Vext"], keep: "a" },
      { id: "f", members: ["a.f", "glue.f"], keep: "a" },
    ]);
    expect(makeExplicit(manual, ports, kinds)).toBe(manual);
  });

  it("joins matching membranes on the board without offering them a volume phase", () => {
    const source = inventory("liver", [
      litre("Vcell"),
      { id: "Vbaso", kind: "compartment", units: "m2" },
    ]);
    Object.assign(source.compartments[1]!, { spatial_dimensions: 2, membrane: "basolateral" });
    const sources = { a: source, b: source };
    const c = composition({
      instances: [
        { id: "a", model: "m.a" },
        { id: "b", model: "m.b" },
      ],
    });
    const joins = resolveJoins(c, sources, kinds);
    const top = topElements(joins, flatCompartments(c, sources, joins));
    expect(top.find((j) => j.id === "Vbaso")?.members).toHaveLength(2);
    expect(flatVolumes(c, sources, joins).map((v) => v.id)).toEqual(["Vcell"]);
    expect(suggestions(c, sources, kinds)).toEqual([]);
    const isolated = composition({
      instances: [
        { id: "a", model: "m.a" },
        { id: "b", model: "m.b", prefix: "drug" },
      ],
    });
    const privateJoins = resolveJoins(isolated, sources, kinds);
    expect(
      topElements(privateJoins, flatCompartments(isolated, sources, privateJoins)).map((t) => t.id),
    ).toContain("drug__Vbaso");
    const [match] = suggestions(isolated, sources, kinds);
    expect(match?.resource).toBe("basolateral");
    const result = connect(isolated, sources, kinds, match!.a, match!.b);
    expect(result.ok && result.composition.joins?.[0]?.members).toEqual(["a.Vbaso", "b.Vbaso"]);
    const apical = structuredClone(source);
    apical.compartments[1]!.membrane = "apical";
    expect(suggestions(isolated, { a: source, b: apical }, kinds)).toEqual([]);
  });

  it("suggests species of one substance in joined compartments", () => {
    const joined = composition({
      joins: [{ id: "Vcell", members: ["b.Vcell", "a.Vli"], keep: "b" }],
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
        { id: "Vcell", members: ["b.Vcell", "a.Vli"], keep: "b" },
        { id: "f", keep: "glue" },
      ],
    });
    const next = removeInstance(joined, "b");
    expect(next.instances.map((i) => i.id)).toEqual(["a", "glue"]);
    // what joined with the instance joins nothing any more: it goes
    expect(next.joins).toEqual([{ id: "f", keep: "glue" }]);
    expect(removeInstance(joined, "glue").joins?.[1]).toEqual({ id: "f" });
  });

  it("cleans the top model up after an instance: its renames and its mapping", () => {
    const apart = composition({
      joins: [
        { id: "Vext", members: ["a.Vext", "b.Vext"] },
        { id: "Vext_2", members: ["glue.Vext"] },
      ],
      mapping: { Vext: "plasma", Vext_2: null, Vli: ["Vcell", "Vgone"], Vcell: "cell" },
    });
    // without a and b nothing else has Vext: glue keeps its own id again
    let next = removeInstance(apart, "a", inventories, kinds);
    expect(next.joins).toEqual([{ id: "Vext_2", members: ["glue.Vext"] }]);
    next = removeInstance(next, "b", inventories, kinds);
    expect(next.joins).toBeUndefined();
    // glue still has a Vext, under its own id again
    expect(next.mapping).toEqual({ Vext: "plasma" });
    // the volumes which stay keep their mapping, a part which is gone is dropped
    expect(removeInstance(apart, "glue", inventories, kinds).mapping).toEqual({
      Vext: "plasma",
      Vli: ["Vcell"],
      Vcell: "cell",
    });
  });

  it("removes the positions and the field targets which only the instance has", () => {
    const placedOut = composition({
      layout: { wiring: { "i:b": { x: 1, y: 2 }, "i:a": { x: 0, y: 0 } } },
      fields: [{ id: "p", targets: ["glucose", "Vext"] }],
    });
    const next = removeInstance(placedOut, "b", inventories);
    expect(next.layout?.wiring).toEqual({ "i:a": { x: 0, y: 0 } });
    // a still has Vext
    expect(next.fields?.[0]?.targets).toEqual(["Vext"]);
  });

  it("keeps a catalog phase unique after renaming its local id", () => {
    const c = composition({
      phases: [
        { id: "cell", phase_key: "hepatocyte" },
        { id: "fat", phase_key: "lipid" },
      ],
    });
    expect(addPhase(c, "hepatocyte")).toEqual({ id: "cell", composition: c });
    expect(updatePhase(c, "fat", { phase_key: "hepatocyte" })).toBe(c);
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
      { instance: "b", element: "Vcell" },
    );
    addInstance(before, inventories, "m.x");
    setMapping(before, "Vext", "plasma");
    expect(serialize(before)).toBe(text);
  });
});

describe("moving a port out of an automatic join", () => {
  const shared = {
    a: inventory("a", [litre("Vext"), litre("Vli")]),
    b: inventory("b", [litre("Vext"), litre("Vli"), litre("Vcell")]),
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
  const cells = { a: "metabolism", b: "metabolism" } as const;

  it("joins it with the other port under the id no other element has", () => {
    const result = connect(
      two,
      shared,
      cells,
      { instance: "a", element: "Vli" },
      { instance: "b", element: "Vcell" },
    );
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.composition.joins).toEqual([
      { id: "Vcell", members: ["a.Vli", "b.Vcell"], keep: "b" },
    ]);
    const joins = resolveJoins(result.composition, shared, cells);
    expect(joins.map((j) => [j.id, j.automatic])).toEqual([
      ["Vcell", false],
      ["Vext", true],
    ]);
  });

  it("prefers a model over a placeholder of an adaptor", () => {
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

describe("fields", () => {
  const withInputs = {
    ...inventories,
    a: {
      ...inventories.a,
      parameters: [
        { id: "position", value: 0.5, units: "dimensionless", constant: true, role: "input" },
        { id: "rate", value: null, units: "per_min", constant: false, role: "output" },
      ],
      species: [
        { id: "glc", compartment: "Vli", units: "mmole", initial_concentration: 5 },
        { id: "n", compartment: "Vli", units: "mmole", only_substance: true, initial_amount: 2 },
        { id: "ruled", compartment: "Vli", units: "mmole" },
      ],
      rules: [{ variable: "ruled", kind: "assignment", formula: "1" }],
    },
  } as unknown as typeof inventories;

  it("adds a field from a preset under a free id, and changes it", () => {
    const preset = FIELD_PRESETS[0]!;
    const first = addField(composition(), preset);
    const second = addField(first.composition, preset);
    expect([first.id, second.id]).toEqual(["position", "position_2"]);
    expect(first.composition.fields?.[0]).toMatchObject({
      id: "position",
      unit: "dimensionless",
      default: 0.5,
      min: 0,
      max: 1,
      targets: [],
    });
    const changed = updateField(first.composition, "position", { max: undefined, unit: "mM" });
    expect(changed.fields?.[0]?.max).toBeUndefined();
    expect(changed.fields?.[0]?.unit).toBe("mM");
    const renamed = updateField(
      placed(first.composition, "fields", "f:position", { x: 3, y: 4 }),
      "position",
      { id: "pos" },
    );
    expect(renamed.fields?.[0]?.id).toBe("pos");
    expect(renamed.layout?.fields).toEqual({ "f:pos": { x: 3, y: 4 } });
    expect(removeField(renamed, "pos").fields).toBeUndefined();
  });

  it("binds a target to one field only", () => {
    let next = addField(composition(), FIELD_PRESETS[0]!).composition;
    next = addField(next, FIELD_PRESETS[1]!).composition;
    next = bindField(next, "position", "position");
    expect(next.fields?.map((f) => f.targets)).toEqual([["position"], []]);
    next = bindField(next, "protein", "position");
    expect(next.fields?.map((f) => f.targets)).toEqual([[], ["position"]]);
    next = unbindField(next, "protein", "position");
    expect(next.fields?.map((f) => f.targets)).toEqual([[], []]);
    expect(bindField(next, "nothing", "x")).toBe(next);
  });

  it("offers the constant inputs and the species no rule sets", () => {
    const c = composition();
    const targets = fieldTargets(c, withInputs, resolveJoins(c, withInputs, kinds));
    expect(targets.a?.map((t) => [t.id, t.kind, t.value, t.units])).toEqual([
      ["position", "input", 0.5, "dimensionless"],
      ["glc", "species", 5, "mmole/litre"],
      ["n", "species", 2, "mmole"],
    ]);
  });

  it("offers a joined input once, under its flat id, at the kept instance", () => {
    const shared = {
      a: { ...withInputs.a, parameters: withInputs.a.parameters.slice(0, 1) },
      b: {
        ...withInputs.a,
        id: "b",
        species: [],
        rules: [],
        parameters: withInputs.a.parameters.slice(0, 1),
      },
      glue: inventories.glue,
    } as unknown as typeof inventories;
    const c = composition({
      joins: [{ id: "pos", members: ["a.position", "b.position"], keep: "b" }],
    });
    const targets = fieldTargets(c, shared, resolveJoins(c, shared, kinds));
    expect(targets.a?.map((t) => t.id)).toEqual(["glc", "n"]);
    expect(targets.b?.map((t) => t.id)).toEqual(["pos"]);
  });

  it("makes the volumes no join names elements of the top model", () => {
    const joins = [
      {
        id: "Vext",
        members: [{ instance: "a", element: "Vext" }],
        keep: null,
        automatic: true,
        index: null,
      },
    ];
    const volumes = [
      { id: "Vext", members: [{ instance: "a", element: "Vext" }] },
      { id: "Vli", members: [{ instance: "a", element: "Vli" }] },
    ];
    expect(topElements(joins, volumes).map((e) => [e.id, e.own])).toEqual([
      ["Vext", false],
      ["Vli", true],
    ]);
    expect(topElements([], volumes).every((e) => e.own)).toBe(true);
  });
});

describe("states of a phase", () => {
  it("keeps the states with a symbol and drops the empty ones", () => {
    const c: Composition = {
      schema: SCHEMA,
      id: "c",
      instances: [],
      phases: [{ id: "hepatocyte", phase_key: "hepatocyte" }],
    };
    const set = updatePhase(c, "hepatocyte", { states: { necrotic: "necrosis", tumor: "" } });
    expect(set.phases?.[0]?.states).toEqual({ necrotic: "necrosis" });
    const cleared = updatePhase(set, "hepatocyte", { states: { necrotic: "" } });
    expect(cleared.phases?.[0]).toEqual({ id: "hepatocyte", phase_key: "hepatocyte" });
  });
});

describe("SBML comp namespace", () => {
  it("preserves shared replacements while moving private symbols and references", () => {
    const c = composition({
      mapping: { Vext: "plasma", Vli: "cell" },
      phases: [{ id: "cell", phase_key: "hepatocyte", states: { tumor: "glc" } }],
      fields: [{ id: "input", targets: ["glc"] }],
    });
    const namespaced = setPrefix(c, "a", "zone", inventories, kinds);
    const after = reconcileJoins(c, namespaced, inventories, kinds);
    expect(after.mapping).toEqual({ Vext: "plasma", zone__Vli: "cell" });
    expect(after.fields?.[0]?.targets).toEqual(["zone__glc"]);
    expect(after.phases?.[0]?.states?.tumor).toBe("zone__glc");
    expect(after.joins?.[0]?.members).toEqual(["a.Vext", "b.Vext", "glue.Vext"]);
    expect(
      reconcileJoins(
        after,
        setPrefix(after, "a", undefined, inventories, kinds),
        inventories,
        kinds,
      ).mapping,
    ).toEqual(c.mapping);
  });
  it.each([
    ["spt.spt_liver", "pkdb.icg_liver", "icg"],
    ["pkdb.icg_liver", "spt.spt_liver", "spt"],
    ["pkdb.icg_liver", "pkdb.gdeobdtpa_liver", "gdeobdtpa"],
  ])("separates private symbols of %s and %s", (first, second, prefix) => {
    const start = composition({ instances: [], joins: [] });
    const one = addInstance(start, {}, first).composition;
    expect(one.instances[0]?.prefix).toBeUndefined();
    const two = addInstance(one, {}, second).composition;
    expect(two.instances[1]?.prefix).toBe(prefix);
  });

  it("uses the native library name for new instances and preserves the model ID", () => {
    const model = {
      id: "fat.droplets_liver",
      name: "droplets",
      kind: "metabolism" as const,
      package: "fat",
      parameters: {},
      description: "",
    };
    const first = addInstance(composition(), inventories, model);
    expect(first.composition.instances.at(-1)).toMatchObject({
      id: "droplets",
      model: "fat.droplets_liver",
    });
    expect(addInstance(first.composition, inventories, model).id).toBe("droplets_2");
  });

  it("isolates new copies while allowing an explicit replacement", () => {
    const c = composition();
    const added = addInstance(c, inventories, "m.a");
    const copy = added.composition.instances.at(-1)!;
    expect(copy.prefix).toBe(suggestPrefix(c, copy));
    expect(copy.prefix).toBe("a_2");
    const sources = { ...inventories, [copy.id]: inventories.a };
    const resolved = resolveJoins(added.composition, sources, kinds);
    expect(flatVolumes(added.composition, sources, resolved).map((v) => v.id)).toContain(
      "a_2__Vli",
    );
    expect(resolved.some((j) => j.members.some((m) => m.instance === copy.id))).toBe(false);
  });
  it("keeps deletions local to a single copy", () => {
    const source = {
      ...inventories.a,
      comp_ports: { inlet: "Vext" },
      reactions: [{ id: "transport" }],
    };
    const changed = activeInventory(source, {
      id: "a",
      model: "m.a",
      deletions: ["port:inlet", "transport"],
    });
    expect(changed.ports.map((p) => p.id)).toEqual(["Vli", "glc"]);
    expect(source.compartments).toHaveLength(2);
    expect(activeInventory(source, { id: "b", model: "m.a" }).ports.at(-1)?.kind).toBe("reaction");
  });
});
