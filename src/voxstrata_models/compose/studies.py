"""Small native Voxstrata studies for checking transport and SPT cell coupling."""

import json
from dataclasses import replace
from enum import StrEnum
from math import isclose
from pathlib import Path
from typing import Any

from voxstrata_models.common.voxel import VOXEL
from voxstrata_models.compose.build import build, flat_xml
from voxstrata_models.compose.format import (
    Composition,
    CompositionError,
    Field,
    Instance,
    Phase,
)
from voxstrata_models.compose.library import LIBRARY
from voxstrata_models.compose.lobulus import Lobulus
from voxstrata_models.compose.lobulus import perfusion as lobulus_perfusion
from voxstrata_models.compose.sinusoid import Sinusoid
from voxstrata_models.domain_library import CHANNEL, CUBE, LABELS, LOBULUS
from voxstrata_models.domains import VoxelType, check_native_domains, domain_map
from voxstrata_models.phases import PhaseKey

SPT = "spt.spt_liver"
TUMOR = "blocks.tumor_state"


class Geometry(StrEnum):
    """Test geometries supported by the native voxel engine."""

    LOBULUS = "lobulus"
    CHANNEL = "channel"
    TREES = "trees"

    @property
    def library_id(self) -> str:
        """The domain preset identifying this native grid."""
        return {self.LOBULUS: LOBULUS, self.CHANNEL: CHANNEL, self.TREES: CUBE}[self]

    def edge(self, composition: Composition) -> float:
        """Return the requested spacing, including a customized lobule."""
        if self == self.LOBULUS and composition.lobulus:
            return composition.lobulus.voxel_um
        if self == self.CHANNEL and composition.sinusoid:
            return composition.sinusoid.voxel_um
        return self.edge_um

    @property
    def edge_um(self) -> int:
        """Edge of a cubic voxel in micrometres."""
        return {self.CHANNEL: 100, self.TREES: 2000, self.LOBULUS: Lobulus().voxel_um}[
            self
        ]

    @property
    def volume(self) -> float:
        """Geometric Vvoxel in litres, before carving lumina."""
        return self.edge_um**3 / 1e15

    @property
    def assignments(self) -> dict[str, VoxelType]:
        """Resolve the actual graph labels of the scene."""
        labels = {"tissue": VoxelType.TISSUE}
        if self == Geometry.TREES:
            labels.update(dict.fromkeys(("A", "P", "V"), VoxelType.VASCULAR))
            labels["B"] = VoxelType.BILIARY
        return labels


def example(geometry: Geometry) -> Composition:
    """A closed test budget for the simulator's blood, cells and optional bile."""
    bile = 0.004 if geometry == Geometry.TREES else 0.0
    plasma = 0.15 if geometry == Geometry.LOBULUS else 0.2
    phases = [
        Phase("plasma", "plasma", value=plasma),
        Phase(
            "hepatocyte",
            "hepatocyte",
            value=1 - plasma - bile,
            states={"necrotic": "necrosis"},
        ),
    ]
    if bile:
        phases.append(Phase("bile", "bile", value=bile))
    return Composition(
        id=f"spt_{geometry}",
        instances=(Instance(LIBRARY[SPT].name, SPT),),
        phases=tuple(phases),
        mapping={"Vplasma": "plasma", "Vcell": "hepatocyte"},
        voxel_volume=geometry.volume,
        sinusoid=Sinusoid() if geometry == Geometry.CHANNEL else None,
        lobulus=Lobulus() if geometry == Geometry.LOBULUS else None,
        domain_library=LOBULUS if geometry == Geometry.LOBULUS else None,
        layout={"view": "containment"},
    )


def injury_example(geometry: Geometry = Geometry.CHANNEL) -> Composition:
    """Illustrative low threshold to see necrosis within the 20 second study."""
    tissue = example(geometry)
    return replace(
        tissue,
        id=f"spt_injury_{geometry}",
        domains=dict.fromkeys(
            LABELS if geometry == Geometry.TREES else ("parenchyma",)
        ),
        domain_library=CUBE if geometry == Geometry.TREES else tissue.domain_library,
        instances=(
            *tissue.instances,
            Instance("tumor_cells", TUMOR, {"initial": 0.25}),
        ),
        phases=tuple(
            replace(p, states={**p.states, "tumor": "tumor"})
            if p.phase_key == PhaseKey.HEPATOCYTE
            else p
            for p in tissue.phases
        ),
        fields=(
            Field(
                "injury_threshold",
                ("T_threshold",),
                unit="mM",
                default=0.001,
                min=0,
                name="Toxicity threshold",
            ),
        ),
    )


def _parameters(composition: Composition) -> list[dict[str, Any]]:
    """Apply uniform field defaults only to supported SBML inputs."""
    parameters = []
    cell = next(i for i in composition.instances if i.model == SPT)
    threshold = composition.symbol(cell, "T_threshold")
    units = {threshold: "mM", composition.symbol(cell, "necrosis_k"): "per_min"}
    for field in composition.fields:
        if not field.targets or field.default is None:
            raise ValueError(f"Set targets and a uniform default for {field.id}.")
        for target in field.targets:
            if target not in units or field.unit not in (None, units[target]):
                raise ValueError(
                    "Use T_threshold (mM) or necrosis_k (per_min) for this study."
                )
            if field.default < 0 or (target == threshold and field.default == 0):
                raise ValueError(
                    "Use a positive threshold and nonnegative necrosis rate."
                )
            parameters.append({"id": target, "value": field.default})
    return parameters


def _shares(composition: Composition, geometry: Geometry) -> tuple[float, float]:
    """Refuse projections which would silently change a tissue phase's volume."""
    models = [i.model for i in composition.instances]
    if sorted(models) not in ([SPT], sorted([SPT, TUMOR])):
        raise ValueError("Use one SPT liver model with an optional viable tumor block.")
    if composition.phase_source:
        raise ValueError("Use inline phases.")
    cell = next(i for i in composition.instances if i.model == SPT)
    supported = {"necrotic": composition.symbol(cell, "necrosis")}
    if TUMOR in models:
        supported["tumor"] = composition.symbol(
            next(i for i in composition.instances if i.model == TUMOR), "tumor"
        )
    for phase in composition.phases:
        if phase.states and (
            phase.phase_key != PhaseKey.HEPATOCYTE
            or not phase.states.items() <= supported.items()
        ):
            raise ValueError(
                "Map hepatocyte states to necrosis or to tumor from the tumor block."
            )
    volume = geometry.edge(composition) ** 3 / 1e15
    if composition.voxel_volume is not None and not isclose(
        composition.voxel_volume, volume, rel_tol=1e-12
    ):
        raise ValueError(f"Set Vvoxel to {volume:g} L for this grid or clear it.")
    by_key = {p.phase_key: p for p in composition.phases}
    keys = {PhaseKey.PLASMA, PhaseKey.HEPATOCYTE}
    if geometry == Geometry.TREES:
        keys.add(PhaseKey.BILE)
    if by_key.keys() != keys or len(composition.phases) != len(keys):
        raise ValueError(
            "This test needs exactly these phases: " + ", ".join(sorted(keys))
        )
    for sid, key in (("Vplasma", PhaseKey.PLASMA), ("Vcell", PhaseKey.HEPATOCYTE)):
        sid = composition.symbol(cell, sid)
        if composition.mapping.get(sid) != by_key[key].id:
            raise ValueError(f"Map {sid} to {key}.")
    if any(
        p.part_of or p.fraction or p.value is None or not 0 < p.value < 1
        for p in composition.phases
    ):
        raise ValueError("Set a positive fixed share for each independent phase.")
    fractions = {k: p.value for k, p in by_key.items() if p.value is not None}
    if not isclose(sum(fractions.values()), 1, rel_tol=1e-12):
        raise ValueError("The test phase fractions must sum to one.")
    return fractions["plasma"], fractions.get("bile", 0.0)


def _json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def study_files(
    geometry: Geometry,
    composition: Composition,
    *,
    vessels: str = "Cube_quad_10",
    high_quality: bool = False,
) -> dict[str, str]:
    """Compile the selected tissue and its domain map to a portable native study.

    The trees fixture uses the graph directory of Voxstrata's Cube_quad_10.
    The channel and lobulus run without external geometry files.
    """
    check_native_domains(composition, geometry.assignments, geometry.library_id)
    phi, beta = _shares(composition, geometry)
    h = geometry.edge(composition)
    tissue = replace(composition, voxel_volume=h**3 / 1e15)
    # The native cell solver has no distrib draws. Use the existing deterministic
    # SPT factory (protein_random = 0.5), leaving the editor's library intact.
    entry = replace(
        LIBRARY[SPT],
        target="voxstrata_models.liver.spt.models.spt_liver:model_spt_liver_cell",
    )
    built = build(tissue, library={SPT: entry, TUMOR: LIBRARY[TUMOR]})
    if built.errors:
        raise CompositionError(built.errors)
    cell = next(i for i in tissue.instances if i.model == SPT)
    symbols = {
        sid: tissue.symbol(cell, sid) for sid in ("Vplasma", "Vcell", "S_ext", "P_ext")
    }
    for sid in symbols.values():
        if built.flat.element(sid) is None:
            raise ValueError(f"The native tissue study needs {sid}.")
    domains = domain_map(tissue, geometry.assignments)
    labels = domains["assignments"]
    trees = geometry == Geometry.TREES
    lobulus = (tissue.lobulus or Lobulus()) if geometry == Geometry.LOBULUS else None
    sinusoid = (tissue.sinusoid or Sinusoid()) if geometry == Geometry.CHANNEL else None
    mesh: dict[str, Any] = {
        "format": "avascular",
        "voxel_um": h,
        "bounds_um": [[0, 0, 0], [Sinusoid.length_um, h, h]],
    }
    perfusion: dict[str, Any] = {
        "viscosity": 0.001,
        "k_across": 1,
        "boundaries": [
            {"tag": "x_min", "pressure": 8},
            {"tag": "x_max", "pressure": 0},
        ],
    }
    inlets = ["x_min"]
    if lobulus:
        perfusion = lobulus_perfusion()
        inlets = ["portal_wall"]
    elif trees:
        mesh.update(
            format="voxels",
            path=vessels,
            terminals="trees",
            carve_lumen=True,
            terminal_ball_um=4000,
            bounds_um=[[0, 0, 0], [116000, 116000, 116000]],
        )
        # Root tags and conductances belong to this particular vessel fixture.
        blood = [tag for tag, kind in labels.items() if kind == VoxelType.VASCULAR]
        inlets = [f"{tag}_root" for tag in blood if tag != "V"]
        perfusion = {
            "viscosity": 0.0024,
            "k_across": 2000,
            "boundaries": [{"tag": "V_root", "pressure": 540.4}],
            "terminal_conductance_total_um3_per_s_pa": {
                "A": 77710000,
                "P": 4467000000,
                "V": 12750000000,
            },
        }
    fields: list[dict[str, Any]] = [
        {
            "id": sid,
            "diffusion": 700 if lobulus else 300 if trees else 1,
            "porosity": phi,
            "advection": True,
            "boundaries": [
                {"tag": inlet, "dirichlet": concentration} for inlet in inlets
            ],
        }
        for sid, concentration in (("S", 5 if lobulus else 1), ("P", 0))
    ]
    parameters = _parameters(tissue)
    volumes = {"blood": symbols["Vplasma"], "cells": symbols["Vcell"]}
    voxel: dict[str, Any] = {"curve_dt": 1}
    # Resolve faster transit between neighbouring cells on finer 1D grids.
    if high_quality and (
        not lobulus or not (lobulus.layers or lobulus.height_um) or h != 10
    ):
        raise ValueError("High quality requires a 3D lobulus with 10 µm voxels.")
    dt = 0.0625 if lobulus else 0.25
    if high_quality:
        dt /= 2
    if sinusoid:
        # Darcy speed = (permeability / viscosity) * (pressure drop / length).
        speed = perfusion["k_across"] / perfusion["viscosity"] * 8 / sinusoid.length_um
        while speed * dt > phi * h:
            if dt <= 1 / 1024:
                raise ValueError(
                    "Increase plasma fraction or reduce sinusoid resolution."
                )
            dt /= 2
    study: dict[str, Any] = {
        "version": "study/1",
        "scene": "scene.json",
        "perfusion": perfusion,
        "fields": fields,
        "time": {
            "dt": dt,
            "end": 180 if high_quality else 20,
            "outputs": list(range(181)) if high_quality else [0, 5, 10, 20],
        },
        "cells": {
            "model": "cell.xml",
            "solver": "batched",
            "time_unit_s": 60,
            "species": [
                {"field": f["id"], "species": symbols[f["id"] + "_ext"]} for f in fields
            ],
            "volumes": volumes,
            "parameters": parameters,
            "split_step": 2 * dt if lobulus else 1,
            "rtol": 1e-6 if lobulus else 1e-4,
            "atol": 1e-9,
        },
    }
    if VoxelType.BILIARY in labels.values():
        study["bile"] = {"fraction": beta}
        fields.append(
            {
                "id": "tracer",
                "phase": "bile",
                "initial": 1,
                "advection": True,
                "diffusion": 300,
            }
        )
    scene = {
        "version": "scene/1",
        "dimension": 3,
        "units": {"length": "um"},
        "mesh": mesh,
    }
    extra = {}
    if lobulus:
        scene = lobulus.scene()
        voxel.update(voxel_um=h, precision="double")
    if lobulus or sinusoid:
        # The same SPT map applies to lobule distances and the 1D flow coordinate.
        portal, central = (
            (sinusoid.portal, sinusoid.central) if sinusoid else (0.1, 1.0)
        )
        for key, value in (
            ("pattern", 7),
            ("position", {"map": "zonation", "points": [[0, 0], [1, 1]]}),
            ("protein_ext", {"map": "zonation", "points": [[0, portal], [1, central]]}),
        ):
            symbol = tissue.symbol(cell, key)
            if built.flat.element(symbol) is None:
                raise ValueError(f"SPT zonation requires {symbol}.")
            parameters.append({"id": symbol, "value": value})
    if lobulus and not lobulus.layers:
        # Serialize the comparison before binding the voxel-only volume.
        extra["comparison.study.json"] = _json(study)
    study["voxel"] = voxel
    volumes["voxel"] = VOXEL
    return {
        **extra,
        "domains.json": _json(domains),
        "tissue.composition.json": _json(tissue.to_json()),
        "cell.xml": flat_xml(built.flat),
        "scene.json": _json(scene),
        "study.json": _json(study),
    }


def cube_available(vessels: Path | None) -> bool:
    """Reject the retired slab fixture even though it also contains four graphs."""
    return (
        vessels is not None
        and vessels.resolve().name != "Rectangle_quad_10"
        and all((vessels / "graphs" / f"{tag}.arrow").is_file() for tag in "APVB")
    )


def write_study(
    geometry: Geometry,
    output: Path,
    composition: Composition | None = None,
    vessels: Path | None = None,
    *,
    portable: bool = False,
    high_quality: bool = False,
) -> Path:
    """Write the native input files, checking the external graph set first."""
    if geometry == Geometry.TREES:
        if not cube_available(vessels):
            raise ValueError(
                "Pass --vessels pointing to Voxstrata's Cube_quad_10 directory."
            )
    elif vessels:
        raise ValueError("This geometry has no vessel graphs.")
    files = study_files(
        geometry,
        composition or example(geometry),
        high_quality=high_quality,
        vessels="Cube_quad_10"
        if portable
        else str(vessels.resolve())
        if vessels
        else "",
    )
    output.mkdir(parents=True, exist_ok=True)
    if portable and vessels:
        graphs = output / "Cube_quad_10/graphs"
        graphs.mkdir(parents=True)
        for tag in "APVB":
            source = vessels / "graphs" / f"{tag}.arrow"
            (graphs / source.name).write_bytes(source.read_bytes())
    for name, text in files.items():
        (output / name).write_text(text, encoding="utf-8")
    return output / "study.json"
