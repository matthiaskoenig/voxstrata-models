"""The composition service: the JSON-RPC 2.0 methods the editor calls.

The service is independent of its transport: `server` serves it over HTTP
(`POST /rpc`), a host page such as the Studio webview forwards the same requests
through `postMessage`. Files are addressed by paths relative to the root of the
service, the package directory by default, and never leave it.

Methods:
- `pbpk.list`: names of compatible whole-body models.
- `pbpk.build`: organ interfaces and optional SBML archive.
- `library.list`: the library models.
- `library.info {model, args?}`: the class, the metadata of the SBML, the counts of
  its elements and the units of a library model.
- `library.inventory {model, args}`: the inventory of a library model.
- `library.equations {model, args?}`: the equations of a library model.
- `phases.catalog`: the phase keys of the catalog with their colors.
- `phases.templates`: the typical phases of a tissue with their voxel fractions.
- `composition.list`: the composition files under the root.
- `composition.open {path}`: a composition file.
- `composition.split {composition}`: reusable tissue graph and spatial bindings.
- `composition.bind {composition, bindings}`: replace spatial bindings.
- `composition.validate {composition, path?}`: the messages of a composition.
- `composition.build {composition, path?}`: the inventory of the flat model and the
  messages.
- `domains.library {}`: vessel sets, sizes and available labels.
- `domains.preview {id}`: normalized preview segments per tree.
- `domains.catalog {}`: selectable domains and default phase keys.
- `composition.domains {composition, path?, geometry, assignments?}`: voxel types
  per domain and a native study archive for supported test geometries.
- `composition.simulate {composition, geometry}`: run and save a voxel simulation.
- `runs.list {}`: return small examples, available grids and saved runs.
- `runs.open {id, field?, time?, depth?}`: return saved grids or launch Studio.
- `composition.equations {composition, path?}`: the equations of the flat model.
- `composition.save {path, composition}`: write a composition file; the result has
  the composition as it is written.
"""

import base64
import io
import json
import math
import subprocess
import traceback
import zipfile
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from voxstrata_models.common.document import ids
from voxstrata_models.common.ontology import title
from voxstrata_models.compose.bindings import apply_bindings, split_composition
from voxstrata_models.compose.build import build, flat_xml, phases
from voxstrata_models.compose.equations import equations
from voxstrata_models.compose.format import (
    Composition,
    CompositionError,
    pbpk_spec,
    save,
)
from voxstrata_models.compose.inventory import (
    info,
    inventory,
    library_phase_keys,
    model_inventory,
)
from voxstrata_models.compose.library import LIBRARY, LibraryModel, instance_document
from voxstrata_models.compose.matching import default_mapping, suggest_mapping
from voxstrata_models.compose.readiness import readiness
from voxstrata_models.compose.runner import Simulator
from voxstrata_models.compose.studies import (
    Geometry,
    example,
    injury_example,
    study_files,
)
from voxstrata_models.domain_library import (
    canonical_library,
    domain_library,
    domain_preview,
)
from voxstrata_models.domains import (
    VoxelType,
    board_domains,
    domain_catalog,
    domain_map,
)
from voxstrata_models.phases import PHASES, STATES, TEMPLATES
from voxstrata_models.pkdb import default_source, system

#: the suffix of a composition file
SUFFIX = ".composition.json"

#: JSON-RPC 2.0 error codes
PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
#: a composition which cannot be read or built, its messages are the data
COMPOSITION_ERROR = 1


class RpcError(Exception):
    """An error of a JSON-RPC method, with its code and data."""

    def __init__(self, code: int, message: str, data: object = None) -> None:
        """Create an error."""
        super().__init__(message)
        self.code = code
        self.data = data


@dataclass
class Service:
    """The composition service on the files of a root directory."""

    root: Path
    simulator: Simulator | None = None

    def __post_init__(self) -> None:
        """Resolve the root."""
        self.root = Path(self.root).resolve()

    # --- files ---------------------------------------------------------------

    def _path(self, path: object, suffix: str = SUFFIX) -> Path:
        """Get the absolute path of a file under the root.

        Raises:
            RpcError: for a path which is no string, leaves the root or is no
                composition file.
        """
        if not isinstance(path, str) or not path:
            raise RpcError(INVALID_PARAMS, "'path' is a path relative to the root.")
        resolved = (self.root / path).resolve()
        if not resolved.is_relative_to(self.root):
            raise RpcError(INVALID_PARAMS, f"The path '{path}' leaves the root.")
        if self.simulator and resolved.is_relative_to(self.simulator.results):
            raise RpcError(INVALID_PARAMS, "Run snapshots are read-only.")
        if not resolved.name.endswith(suffix):
            raise RpcError(INVALID_PARAMS, f"The path '{path}' is no '{suffix}' file.")
        return resolved

    def _composition(self, params: dict[str, Any]) -> tuple[Composition, Path]:
        """Get the composition of the parameters and the directory it is in."""
        try:
            composition = Composition.from_json(params.get("composition"))
        except CompositionError as err:
            raise RpcError(
                COMPOSITION_ERROR,
                str(err),
                [m.to_json() for m in err.messages],
            ) from err
        path = params.get("path")
        base = self._path(path).parent if path is not None else self.root
        return composition, base

    # --- methods -------------------------------------------------------------

    def library_list(self, _params: dict[str, Any]) -> list[dict[str, Any]]:
        """List the library models."""
        return [
            {**entry.to_json(), "phase_keys": list(library_phase_keys(entry.id))}
            for entry in LIBRARY.values()
        ]

    def _library(
        self,
        params: dict[str, Any],
        get: Callable[[LibraryModel, Any], dict[str, Any]],
    ) -> dict[str, Any]:
        """Get a result of the library model of the parameters and its arguments.

        Raises:
            RpcError: for an unknown model, or arguments it cannot be built from.
        """
        model = params.get("model")
        if not isinstance(model, str) or model not in LIBRARY:
            raise RpcError(INVALID_PARAMS, f"There is no library model '{model}'.")
        try:
            return get(LIBRARY[model], params.get("args"))
        except (TypeError, ValueError) as err:
            raise RpcError(INVALID_PARAMS, str(err)) from err

    def library_info(self, params: dict[str, Any]) -> dict[str, Any]:
        """Get the information of a library model: its class, metadata and counts."""
        return self._library(params, info)

    def library_inventory(self, params: dict[str, Any]) -> dict[str, Any]:
        """Get the inventory of a library model."""
        return self._library(params, inventory)

    def library_equations(self, params: dict[str, Any]) -> dict[str, Any]:
        """Get the equations of a library model, before voxel scaling."""
        return self._library(
            params, lambda entry, args: equations(instance_document(entry, args))
        )

    def phases_catalog(self, _params: dict[str, Any]) -> list[dict[str, Any]]:
        """List the phase keys of the catalog."""
        return [
            {
                "key": str(key),
                "description": d.description,
                "color": d.color,
                "annotations": [{"id": t, "title": title(t)} for t in d.annotations],
            }
            for key, d in PHASES.items()
        ]

    def phases_states(self, _params: dict[str, Any]) -> list[dict[str, Any]]:
        """List the states of the cells of a phase of the catalog."""
        return [
            {"key": key, "description": d.description, "color": d.color}
            for key, d in STATES.items()
        ]

    def phases_templates(self, _params: dict[str, Any]) -> list[dict[str, Any]]:
        """List the templates of the catalog: the typical phases of a tissue."""
        return [
            {
                "id": key,
                "name": t.name,
                "description": t.description,
                "reference": t.reference,
                "phases": [asdict(phase) for phase in t.phases],
            }
            for key, t in TEMPLATES.items()
        ]

    def composition_list(self, _params: dict[str, Any]) -> list[dict[str, Any]]:
        """List the composition files under the root."""
        listed = []
        for path in sorted(self.root.rglob(f"*{SUFFIX}")):
            if self.simulator and path.resolve().is_relative_to(self.simulator.results):
                continue
            entry: dict[str, Any] = {"path": path.relative_to(self.root).as_posix()}
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                entry.update(id=data.get("id"), name=data.get("name"))
                if data.get("pbpk"):
                    entry["pbpk"] = True
            except (OSError, json.JSONDecodeError, AttributeError) as err:
                entry["error"] = str(err)
            listed.append(entry)
        return listed

    def composition_open(self, params: dict[str, Any]) -> dict[str, Any]:
        """Read a board, migrating retired geometry IDs without changing the file."""
        path = self._path(params.get("path"))
        if not path.is_file():
            raise RpcError(INVALID_PARAMS, f"There is no file '{params['path']}'.")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as err:
            raise RpcError(COMPOSITION_ERROR, f"The file is no JSON: {err}") from err
        if isinstance(data, dict):
            if isinstance(identifier := data.get("domain_library"), str):
                data["domain_library"] = canonical_library(identifier)
            if isinstance(pbpk := data.get("pbpk"), dict):
                for organ in ("liver", "kidney"):
                    if isinstance(identifier := pbpk.get(organ), str):
                        pbpk[organ] = canonical_library(identifier)
        return {"path": params["path"], "composition": data}

    def composition_split(self, params: dict[str, Any]) -> dict[str, Any]:
        """Get the reusable parts of a board without writing a file."""
        model, _ = self._composition(params)
        tissue, bindings = split_composition(model)
        return {"composition": tissue.to_json(), "bindings": bindings}

    def composition_bind(self, params: dict[str, Any]) -> dict[str, Any]:
        """Apply a spatial profile to the current draft. The editor rebuilds it."""
        model, _ = self._composition(params)
        try:
            bound = apply_bindings(model, params.get("bindings"))
        except CompositionError as err:
            raise RpcError(COMPOSITION_ERROR, str(err)) from err
        return {"composition": bound.to_json()}

    def composition_export(self, params: dict[str, Any]) -> dict[str, str]:
        """Validate the current board and export hierarchical and flat SBML."""
        composition, base = self._composition(params)
        try:
            built = build(composition, base)
            if built.errors:
                raise CompositionError(built.errors)
            return {"comp": built.comp.to_xml(indent=2), "flat": flat_xml(built.flat)}
        except ValueError as err:
            raise RpcError(COMPOSITION_ERROR, str(err)) from err

    def composition_validate(self, params: dict[str, Any]) -> dict[str, Any]:
        """Get the messages of a composition: errors and warnings."""
        return self._build(params, flat=False)

    def composition_build(self, params: dict[str, Any]) -> dict[str, Any]:
        """Build a composition: the inventory of its flat model and its messages."""
        return self._build(params, flat=True)

    def _build(self, params: dict[str, Any], flat: bool) -> dict[str, Any]:
        """Build a composition and report its messages."""
        composition, base = self._composition(params)
        result: dict[str, Any] = {}
        try:
            built = build(composition, base)
        except CompositionError as err:
            result["messages"] = [m.to_json() for m in err.messages]
            # the phases of a composition which does not build yet, e.g. of a draft
            try:
                result["phases"] = list(phases(composition, base).values())
            except CompositionError:
                result["phases"] = []
            return result
        result["messages"] = [m.to_json() for m in built.messages]
        known = phases(composition, base)
        result["phases"] = list(known.values())
        result["suggestions"] = suggest_mapping(composition, built.flat, known)
        if flat:
            result["defaults"] = default_mapping(composition, built.flat, known)
            result["flat"] = model_inventory(built.flat)
            if params.get("readiness"):
                result["readiness"] = readiness(
                    built, base, self.simulator, spatial=params["readiness"] != "model"
                )
        return result

    def _tissue_files(
        self, params: dict[str, Any], spec: dict[str, Any], result: system.System
    ) -> dict[str, str]:
        """Resolve local tissue SBML and the blood species at each vessel root."""
        files = {}
        for organ, prefix in (("liver", "LI__"), ("kidney", "KI__")):
            ref = spec.get(f"{organ}_tissue")
            if not ref:
                continue
            data = params if ref == "@board" else self.composition_open({"path": ref})
            composition, base = self._composition(data)
            if composition.domain_library and composition.domain_library != spec[organ]:
                raise ValueError(
                    f"{organ} and its tissue board use different vessel sets."
                )
            required = {"A", "V", "parenchyma"}
            if organ == "liver":
                required.add("P")
                if any(p["tree"] == "B" for p in result.ports):
                    required.add("B")
            selected = composition.domains
            if selected is not None and not required <= selected.keys():
                raise ValueError(
                    f"Enable {', '.join(sorted(required))} on the {organ} tissue board."
                )
            labels = required | (
                {"B"}
                if organ == "liver" and (selected is None or "B" in selected)
                else set()
            )
            tissue = replace(
                composition,
                pbpk=None,
                domain_library=spec[organ],
                domains={tag: (selected or {}).get(tag) for tag in sorted(labels)},
            )
            if tissue.phase_source and not (
                base / tissue.phase_source
            ).resolve().is_relative_to(self.root):
                raise ValueError("The tissue phase source leaves the editor root.")
            built = build(tissue, base)
            if built.errors:
                raise CompositionError(built.errors)
            model = built.flat
            domains = board_domains(tissue, base)
            species = set(ids(model, "species"))
            for port in result.ports:
                if port["organ"] != organ:
                    continue
                sid = port["source" if port["tree"] == "V" else "target"].removeprefix(
                    prefix
                )
                if sid not in species:
                    raise ValueError(
                        f"{organ} tissue '{composition.id}' needs species '{sid}' for tree {port['tree']}."
                    )
                volume = model.attribute(sid, "compartment") or ""
                phase = tissue.mapping.get(volume)
                if (
                    not isinstance(phase, str)
                    or phase not in domains["phase_mapping"][port["tree"]]
                ):
                    raise ValueError(
                        f"Map {volume} of {sid} to a phase present on tree {port['tree']}."
                    )
                if (
                    port["tree"] == "B"
                    and domains["phase_mapping"]["B"][phase] != "bile"
                ):
                    raise ValueError(f"Map {volume} to a bile phase on tree B.")
                port["tissue_species"] = sid
                port["tissue_phase"] = phase
            files[f"tissues/{organ}/model.xml"] = flat_xml(model)
            files[f"tissues/{organ}/domains.json"] = json.dumps(domains, indent=2)
            files[f"tissues/{organ}/composition.json"] = json.dumps(
                tissue.to_json(), indent=2
            )
        return files

    def pbpk_build(self, params: dict[str, Any]) -> dict[str, Any]:
        """Resolve a known source and optionally export the assembled model."""
        try:
            spec = pbpk_spec(params.get("pbpk"))
            path = system.sources(default_source()).get(spec["model"])
            if not path:
                raise ValueError("PBPK source unavailable. Check PKDB_MODELS.")
            result = system.split(
                path, spec["liver"], spec["kidney"], bile_settings=spec.get("bile")
            )
            tissue_files = self._tissue_files(params, spec, result)
            response = result.describe()
            if params.get("archive"):
                files = result.files() | tissue_files
                archive = io.BytesIO()
                with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
                    for name, text in files.items():
                        bundle.writestr(name, text)
                response["archive"] = base64.b64encode(archive.getvalue()).decode()
            return response
        except (ValueError, OSError) as err:
            raise RpcError(INVALID_PARAMS, str(err)) from err

    def domains_preview(self, params: dict[str, Any]) -> dict[str, Any]:
        """Get a bounded preview of a known vessel set."""
        try:
            return domain_preview(params.get("id", ""))
        except ValueError as err:
            raise RpcError(INVALID_PARAMS, str(err)) from err

    def composition_domains(self, params: dict[str, Any]) -> dict[str, Any]:
        """Resolve domain labels and offer a study for compatible native inputs."""
        composition, base = self._composition(params)
        try:
            if params.get("geometry") == "custom":
                if "assignments" not in params:
                    return {"domains": board_domains(composition, base)}
                labels = params.get("assignments")
                if not isinstance(labels, dict):
                    raise ValueError("Provide the assignments of geometry labels.")
                assignments = {tag: VoxelType(kind) for tag, kind in labels.items()}
                return {"domains": domain_map(composition, assignments, base)}
            geometry = Geometry(params.get("geometry"))
            domains = domain_map(composition, geometry.assignments, base)
        except ValueError as err:
            raise RpcError(INVALID_PARAMS, str(err)) from err
        result = {
            "domains": domains,
            "edge_um": geometry.edge(composition),
            "runnable": bool(self.simulator and self.simulator.available(geometry)),
        }
        try:
            files = study_files(
                geometry, composition, high_quality=params.get("high_quality") is True
            )
        except ValueError as err:
            return {**result, "runnable": False, "reason": str(err)}
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
            for name, text in files.items():
                bundle.writestr(name, text)
        return {**result, "archive": base64.b64encode(archive.getvalue()).decode()}

    def runs_list(self, _params: dict[str, Any]) -> dict[str, Any]:
        """Built-in tissue examples and completed simulations."""
        return {
            "available": [
                g for g in Geometry if self.simulator and self.simulator.available(g)
            ],
            "examples": [
                {
                    "geometry": g,
                    "composition": replace(
                        factory(g),
                        domain_library=g.library_id,
                    ).to_json(),
                }
                for g in Geometry
                for factory in (example, injury_example)
            ],
            "hosts": ["local", *self.simulator.remotes] if self.simulator else [],
            "active": self.simulator.status() or None if self.simulator else None,
            "web": bool(self.simulator and self.simulator.studio_web),
            "runs": self.simulator.history() if self.simulator else [],
        }

    def runs_status(self, params: dict[str, Any]) -> dict[str, Any]:
        """Poll the active or most recently completed simulation."""
        if not self.simulator:
            raise RpcError(COMPOSITION_ERROR, "Configure the local simulator.")
        try:
            return self.simulator.status(params.get("id"))
        except ValueError as err:
            raise RpcError(COMPOSITION_ERROR, str(err)) from err

    def runs_open(self, params: dict[str, Any]) -> dict[str, Any]:
        """Read a saved simulation or open its field in Studio."""
        if not self.simulator:
            raise RpcError(COMPOSITION_ERROR, "Configure the local simulator.")
        try:
            if "field" in params:
                self.simulator.launch(
                    params.get("id"),
                    params["field"],
                    params.get("time"),
                    params.get("depth"),
                )
                return {"launched": True}
            return self.simulator.reopen(params.get("id"))
        except (ValueError, KeyError, TypeError, OSError) as err:
            raise RpcError(COMPOSITION_ERROR, str(err)) from err

    def composition_simulate(self, params: dict[str, Any]) -> dict[str, Any]:
        """Run a server-configured voxel test with the current composition."""
        composition, _ = self._composition(params)
        try:
            geometry = Geometry(params.get("geometry"))
            if not self.simulator or not self.simulator.available(geometry):
                raise ValueError(
                    "Configure the local voxel simulator for this geometry."
                )
            return self.simulator.simulate(
                geometry,
                composition,
                target=params.get("target"),
                background=params.get("background") is True,
                high_quality=params.get("high_quality") is True,
            )
        except (ValueError, OSError, subprocess.TimeoutExpired) as err:
            raise RpcError(COMPOSITION_ERROR, str(err)) from err

    def composition_equations(self, params: dict[str, Any]) -> dict[str, Any]:
        """Get the equations of the flat model of a composition.

        Raises:
            RpcError: for a composition which cannot be built, its messages are the
                data.
        """
        composition, base = self._composition(params)
        try:
            built = build(composition, base)
        except CompositionError as err:
            raise RpcError(
                COMPOSITION_ERROR,
                str(err),
                [m.to_json() for m in err.messages],
            ) from err
        return equations(built.flat)

    def composition_save(self, params: dict[str, Any]) -> dict[str, Any]:
        """Write a composition file, which must be a composition."""
        path = self._path(params.get("path"))
        composition, _ = self._composition(params)
        path.parent.mkdir(parents=True, exist_ok=True)
        save(composition, path)
        return {"path": params["path"], "composition": composition.to_json()}

    # --- dispatch ------------------------------------------------------------

    @property
    def methods(self) -> dict[str, Callable[[dict[str, Any]], Any]]:
        """Get the methods by their JSON-RPC names."""
        return {
            "pbpk.list": lambda _: list(system.sources(default_source())),
            "pbpk.build": self.pbpk_build,
            "library.list": self.library_list,
            "library.info": self.library_info,
            "library.inventory": self.library_inventory,
            "library.equations": self.library_equations,
            "domains.library": lambda _: domain_library(),
            "domains.preview": self.domains_preview,
            "domains.catalog": lambda _: domain_catalog(),
            "phases.catalog": self.phases_catalog,
            "phases.states": self.phases_states,
            "phases.templates": self.phases_templates,
            "composition.list": self.composition_list,
            "composition.open": self.composition_open,
            "composition.split": self.composition_split,
            "composition.bind": self.composition_bind,
            "composition.export": self.composition_export,
            "composition.validate": self.composition_validate,
            "composition.build": self.composition_build,
            "composition.domains": self.composition_domains,
            "composition.simulate": self.composition_simulate,
            "runs.list": self.runs_list,
            "runs.open": self.runs_open,
            "runs.status": self.runs_status,
            "composition.equations": self.composition_equations,
            "composition.save": self.composition_save,
        }

    def handle(self, request: object) -> dict[str, Any] | None:
        """Answer one JSON-RPC 2.0 request; None for a notification."""
        if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
            return _error(None, INVALID_REQUEST, "A request is a JSON-RPC 2.0 object.")
        rid = request.get("id")
        method = self.methods.get(str(request.get("method")))
        if method is None:
            return _error(
                rid, METHOD_NOT_FOUND, f"There is no method '{request.get('method')}'."
            )
        params = request.get("params") or {}
        if not isinstance(params, dict):
            return _error(rid, INVALID_PARAMS, "The params are a JSON object.")
        try:
            result = method(params)
        except RpcError as err:
            response = _error(rid, err.code, str(err), err.data)
        except Exception as err:
            response = _error(
                rid,
                INTERNAL_ERROR,
                f"{type(err).__name__}: {err}",
                traceback.format_exc(limit=5),
            )
        else:
            response = {"jsonrpc": "2.0", "id": rid, "result": result}
        return response if "id" in request else None

    def handle_json(self, body: bytes) -> bytes | None:
        """Answer a request or a batch in JSON; None for notifications only."""
        try:
            request = json.loads(body)
        except json.JSONDecodeError as err:
            return _dump(_error(None, PARSE_ERROR, f"The request is no JSON: {err}"))
        if isinstance(request, list):
            if not request:
                return _dump(_error(None, INVALID_REQUEST, "The batch is empty."))
            responses = [r for r in map(self.handle, request) if r is not None]
            return _dump(responses) if responses else None
        response = self.handle(request)
        return _dump(response) if response is not None else None


def _error(rid: object, code: int, message: str, data: object = None) -> dict[str, Any]:
    """Get a JSON-RPC error response."""
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": rid, "error": err}


def _finite(value: object) -> object:
    """Get a value with null for every float which is not finite, which JSON lacks."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {k: _finite(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_finite(v) for v in value]
    return value


def _dump(value: object) -> bytes:
    """Get the JSON of a response: strict JSON, a NaN of SBML is null."""
    return json.dumps(_finite(value), ensure_ascii=False, allow_nan=False).encode(
        "utf-8"
    )
