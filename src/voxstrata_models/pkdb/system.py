"""Reversible partition of a flat PBPK model into circulation, liver and kidney."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from sbmlsim_core import sbml

from voxstrata_models.compose.comp import Plan, ResolvedJoin, comp_document, flatten
from voxstrata_models.compose.format import Composition, Instance, pbpk_spec
from voxstrata_models.domain_library import SETS
from voxstrata_models.pkdb import bile, body, importer
from voxstrata_models.pkdb.perfusion import (
    PATHS,
    boundary_driver,
    boundary_value,
    distribute,
)
from voxstrata_models.pkdb.transport import localize

PARTS = ("body", "liver", "kidney")
# The shunts bypass tissue. Keep their direct arterial/portal to venous fluxes.
VESSELS = {
    "LI__J_in_ar_": ("liver", "A", "Qha"),
    "LI__J_in_po_": ("liver", "P", "Qpo"),
    "LI__J_out_": ("liver", "V", "Qh"),
    "KI__J_in_ar_": ("kidney", "A", "Qki"),
    "KI__J_out_": ("kidney", "V", "Qki"),
}


@lru_cache(maxsize=256)
def _supports(path: Path, mtime: int) -> bool:
    data = path.read_bytes()
    return all(f'id="{prefix}'.encode() in data for prefix in VESSELS)


def sources(root: Path) -> dict[str, Path]:
    """Only sources with both organs of the PBPK library have these interfaces."""
    return {
        path.stem.removesuffix(importer.BODY_SUFFIX): path
        for path in importer.body_paths(root)
        if _supports(path, path.stat().st_mtime_ns)
    }


def _owner(sid: str) -> str:
    if sid.startswith("LI__J_shunt_"):
        return "body"
    if sid.startswith(("LI__", "Cout_li_")):
        return "liver"
    if sid.startswith(("KI__", "Cout_ki_")):
        return "kidney"
    return "body"


@dataclass
class System:
    """Standalone modules with boundary inputs, joined by SBML comp replacements."""

    plan: Plan
    ports: list[dict[str, Any]]
    geometries: dict[str, str]
    returns: dict[str, list[dict[str, str]]]
    references: dict[str, sbml.CompDocument]
    biliary: dict[str, Any] | None

    def describe(self) -> dict[str, Any]:
        """List the directional connections and the equations owned by each part."""
        return {
            "id": self.plan.composition.id,
            "ports": self.ports,
            "bile": self.biliary,
            "geometries": self.geometries,
            "external_returns": self.returns,
            "time_unit": self.plan.documents["body"].model_attribute("timeUnits"),
            "amount_unit": self.plan.documents["body"].model_attribute("extentUnits"),
            "modules": {
                part: {
                    "reactions": [e.id for e in doc.elements() if e.kind == "reaction"],
                    "inputs": [
                        j.id
                        for j in self.plan.joins
                        if part in j.members and j.keep != part
                    ],
                    "outputs": [j.id for j in self.plan.joins if j.keep == part],
                }
                for part, doc in self.plan.documents.items()
            },
        }

    def files(self) -> dict[str, str]:
        """Build the SBML hierarchy and verify that it flattens."""
        coupled = comp_document(self.plan)
        flat = flatten(coupled, list(PARTS))
        return {
            **{
                f"{part}.xml": doc.to_xml() for part, doc in self.plan.documents.items()
            },
            **{
                f"{part}_reference.xml": doc.to_xml()
                for part, doc in self.references.items()
            },
            "system.xml": coupled.to_xml(),
            "flat.xml": flat.to_xml(),
            "interface.json": json.dumps(self.describe(), indent=2) + "\n",
        }


def split(
    path: Path,
    liver: str = "lumped",
    kidney: str = "lumped",
    *,
    bile_settings: dict[str, Any] | None = None,
) -> System:
    """Each equation has one owner. Foreign symbols become boundary inputs."""
    geometries = {"liver": liver, "kidney": kidney}
    pbpk_spec({"model": path.stem.removesuffix(importer.BODY_SUFFIX), **geometries})
    source = importer._read(path)
    localize(source)
    name = source.model_attribute("id") or path.stem
    biliary = bile.connect(
        source, bile.settings({} if bile_settings is None else bile_settings)
    )
    index = body._Body(source)
    kinds = index.kinds
    dependencies = {sid: index.dependencies(sid) for sid in kinds}
    owners = {sid: _owner(sid) for sid in kinds}
    # Flux readouts such as Rurine reference a reaction, not a state. Keep
    # their defining equation with its reaction, and share the readout.
    for sid, refs in dependencies.items():
        rates = {owners[r] for r in refs if kinds[r] == "reaction"}
        if rates and kinds[sid] == "parameter" and len(rates) == 1:
            owners[sid] = next(iter(rates))

    formulas = {r["id"]: r["math"] for r in sbml.inspect(source.to_xml())["reactions"]}
    ports = []
    for prefix, (part, tag, flow) in VESSELS.items():
        reactions = [
            r for r in kinds if kinds[r] == "reaction" and r.startswith(prefix)
        ]
        if not reactions:
            raise ValueError(f"{name} has no {prefix} vessel interface.")
        for reaction in reactions:
            endpoints = {p.role: p.species for p in source.participants(reaction)}
            start, end = endpoints["reactant"], endpoints["product"]
            if flow not in dependencies[reaction] or (owners[start], owners[end]) != (
                (part, "body") if tag == "V" else ("body", part)
            ):
                raise ValueError(f"Unsupported vessel flux {reaction}.")
            ports.append(
                {
                    "organ": part,
                    "tree": tag,
                    "flow": flow,
                    "reaction": reaction,
                    "source": start,
                    "target": end,
                    "law": formulas[reaction],
                    "inputs": sorted(source.formula_ids(reaction)),
                }
            )

    if biliary:
        ports.extend(bile.outlets(source, biliary, formulas))
    values = importer.initial_values(source.to_xml(), name)
    documents = {}
    members: dict[str, dict[str, str]] = {}
    for part in PARTS:
        owned = {s for s in kinds if owners[s] == part}
        needed = {ref for s in owned for ref in dependencies[s]} - owned
        needed.update(
            index.compartment[s] for s in list(needed) if kinds[s] == "species"
        )
        needed -= owned
        doc = source.copy()
        for sid in sorted(needed):
            kind = kinds[sid]
            if kind not in {"parameter", "species", "compartment"}:
                raise ValueError(f"Unsupported {kind} input {sid} in {part}.")
            for rule in index.rules.get(sid, []):
                doc.remove_element(sid, by=body.BY[rule])
            boundary_value(doc, sid, kind, values)
            members.setdefault(sid, {owners[sid]: sid})[part] = sid
        for sid in sorted(kinds.keys() - owned - needed):
            for rule in index.rules.get(sid, []):
                doc.remove_element(sid, by=body.BY[rule])
            doc.remove_element(sid)
        if {e.id for e in doc.elements() if e.id in kinds} != owned | needed:
            raise ValueError(f"Unresolved dependencies in {part} of {name}.")
        doc.set_model_attribute("id", f"{name}_{part}")
        doc.set_model_attribute("name", f"{name} - {part}")
        geometry = geometries.get(part)
        if geometry in PATHS:
            distribute(doc, [p for p in ports if p["organ"] == part], geometry)
        documents[part] = doc

    returns = {}
    references = {}
    for part, geometry in geometries.items():
        if geometry not in SETS:
            continue
        references[part] = documents[part].copy()
        shared = {sid for sid, refs in members.items() if part in refs}
        returns[part] = boundary_driver(
            documents[part],
            shared,
            {sid for sid in shared if owners[sid] != part},
            [p for p in ports if p["organ"] == part],
            values,
        )

    plan = Plan(
        Composition(name, tuple(Instance(p, p) for p in PARTS)),
        documents,
        [ResolvedJoin(s, refs, owners[s]) for s, refs in sorted(members.items())],
        submodels={p: p for p in PARTS},
    )
    return System(plan, ports, geometries, returns, references, biliary)
