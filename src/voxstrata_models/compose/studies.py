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
from voxstrata_models.domain_library import LABELS, RECTANGLE
from voxstrata_models.domains import VoxelType, check_native_domains, domain_map
from voxstrata_models.phases import PhaseKey

SPT = "spt.spt_liver"
TUMOR = "blocks.tumor_state"


class Geometry(StrEnum):
    """Test geometries supported by the native voxel engine."""

    CHANNEL = "channel"
    TREES = "trees"

    @property
    def edge_um(self) -> int:
        """Edge of a cubic voxel in micrometres."""
        return 100 if self == Geometry.CHANNEL else 2000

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
    phases = [
        Phase("plasma", "plasma", value=0.2),
        Phase(
            "hepatocyte",
            "hepatocyte",
            value=0.8 - bile,
            states={"necrotic": "necrosis"},
        ),
    ]
    if bile:
        phases.append(Phase("bile", "bile", value=bile))
    return Composition(
        id=f"spt_{geometry}",
        instances=(Instance("cell", SPT),),
        phases=tuple(phases),
        mapping={"Vext": "plasma", "Vli": "hepatocyte"},
        voxel_volume=geometry.volume,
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
        domain_library=RECTANGLE if geometry == Geometry.TREES else None,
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
    if composition.voxel_volume is not None and not isclose(
        composition.voxel_volume, geometry.volume, rel_tol=1e-12
    ):
        raise ValueError(
            f"Set Vvoxel to {geometry.volume:g} L for this grid or clear it."
        )
    by_key = {p.phase_key: p for p in composition.phases}
    keys = {PhaseKey.PLASMA, PhaseKey.HEPATOCYTE}
    if geometry == Geometry.TREES:
        keys.add(PhaseKey.BILE)
    if by_key.keys() != keys or len(composition.phases) != len(keys):
        raise ValueError(
            "This test needs exactly these phases: " + ", ".join(sorted(keys))
        )
    for sid, key in (("Vext", PhaseKey.PLASMA), ("Vli", PhaseKey.HEPATOCYTE)):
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
    geometry: Geometry, composition: Composition, *, vessels: str = "Rectangle_quad_10"
) -> dict[str, str]:
    """Compile the selected tissue and its domain map to a portable native study.

    The trees fixture uses the graph directory of Voxstrata's Rectangle_quad_10.
    The channel has no external data dependencies.
    """
    check_native_domains(composition, geometry.assignments)
    phi, beta = _shares(composition, geometry)
    tissue = replace(composition, voxel_volume=geometry.volume)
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
        sid: tissue.symbol(cell, sid) for sid in ("Vext", "Vli", "S_ext", "P_ext")
    }
    for sid in symbols.values():
        if built.flat.element(sid) is None:
            raise ValueError(f"The native tissue study needs {sid}.")
    domains = domain_map(tissue, geometry.assignments)
    labels = domains["assignments"]
    trees = geometry == Geometry.TREES
    h = geometry.edge_um
    mesh: dict[str, Any] = {
        "format": "avascular",
        "voxel_um": h,
        "bounds_um": [[0, 0, 0], [8 * h, h, h]],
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
    if trees:
        mesh.update(
            format="voxels",
            path=vessels,
            terminals="trees",
            carve_lumen=True,
            terminal_ball_um=4000,
            bounds_um=[[0, 0, 0], [100000, 100000, 20000]],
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
            "diffusion": 300 if trees else 1,
            "porosity": phi,
            "advection": True,
            "boundaries": [
                {"tag": inlet, "dirichlet": concentration} for inlet in inlets
            ],
        }
        for sid, concentration in (("S", 1), ("P", 0))
    ]
    study: dict[str, Any] = {
        "version": "study/1",
        "scene": "scene.json",
        "perfusion": perfusion,
        "fields": fields,
        "time": {"dt": 0.25, "end": 20, "outputs": [0, 5, 10, 20]},
        "voxel": {"curve_dt": 1},
        "cells": {
            "model": "cell.xml",
            "solver": "batched",
            "time_unit_s": 60,
            "species": [
                {"field": f["id"], "species": symbols[f["id"] + "_ext"]} for f in fields
            ],
            "volumes": {
                "blood": symbols["Vext"],
                "cells": symbols["Vli"],
                "voxel": VOXEL,
            },
            "parameters": _parameters(tissue),
            "split_step": 1,
            "rtol": 1e-4,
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
    return {
        "domains.json": _json(domains),
        "tissue.composition.json": _json(tissue.to_json()),
        "cell.xml": flat_xml(built.flat),
        "scene.json": _json(scene),
        "study.json": _json(study),
    }


def write_study(
    geometry: Geometry,
    output: Path,
    composition: Composition | None = None,
    vessels: Path | None = None,
) -> Path:
    """Write the native input files, checking the external graph set first."""
    if geometry == Geometry.TREES:
        if not vessels or not all(
            (vessels / "graphs" / f"{tag}.arrow").is_file()
            for tag in geometry.assignments
            if tag != "tissue"
        ):
            raise ValueError(
                "Pass --vessels pointing to Voxstrata's Rectangle_quad_10 directory."
            )
    elif vessels:
        raise ValueError("The channel has no vessel graphs.")
    files = study_files(
        geometry,
        composition or example(geometry),
        vessels=str(vessels.resolve()) if vessels else "",
    )
    output.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (output / name).write_text(text, encoding="utf-8")
    return output / "study.json"
