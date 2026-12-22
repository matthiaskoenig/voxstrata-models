"""The composition service: the JSON-RPC 2.0 methods the editor calls.

The service is independent of its transport: `server` serves it over HTTP
(`POST /rpc`), a host page such as the Studio webview forwards the same requests
through `postMessage`. Files are addressed by paths relative to the root of the
service, the package directory by default, and never leave it.

Methods:
- `library.list`: the library models.
- `library.info {model, args?}`: the class, the metadata of the SBML, the counts of
  its elements and the units of a library model.
- `library.inventory {model, args}`: the inventory of a library model.
- `library.equations {model, args?}`: the equations of a library model.
- `phases.catalog`: the phase keys of the catalog with their colors.
- `phases.templates`: the typical phases of a tissue with their voxel fractions.
- `composition.list`: the composition files under the root.
- `composition.open {path}`: a composition file.
- `composition.validate {composition, path?}`: the messages of a composition.
- `composition.build {composition, path?}`: the inventory of the flat model and the
  messages.
- `composition.equations {composition, path?}`: the equations of the flat model.
- `composition.save {path, composition}`: write a composition file; the result has
  the composition as it is written.
"""

import json
import math
import traceback
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from voxstrata_models.compose.build import build, phases
from voxstrata_models.compose.equations import equations
from voxstrata_models.compose.format import Composition, CompositionError, save
from voxstrata_models.compose.inventory import info, inventory, model_inventory
from voxstrata_models.compose.library import LIBRARY, LibraryModel, instance_document
from voxstrata_models.compose.matching import suggest_mapping
from voxstrata_models.phases import PHASES, STATES, TEMPLATES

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
        return [entry.to_json() for entry in LIBRARY.values()]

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
            {"key": str(key), "description": d.description, "color": d.color}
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
            entry: dict[str, Any] = {"path": path.relative_to(self.root).as_posix()}
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                entry.update(id=data.get("id"), name=data.get("name"))
            except (OSError, json.JSONDecodeError, AttributeError) as err:
                entry["error"] = str(err)
            listed.append(entry)
        return listed

    def composition_open(self, params: dict[str, Any]) -> dict[str, Any]:
        """Read a composition file, the JSON as it is in the file."""
        path = self._path(params.get("path"))
        if not path.is_file():
            raise RpcError(INVALID_PARAMS, f"There is no file '{params['path']}'.")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as err:
            raise RpcError(COMPOSITION_ERROR, f"The file is no JSON: {err}") from err
        return {"path": params["path"], "composition": data}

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
            result["flat"] = model_inventory(built.flat)
        return result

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
            "library.list": self.library_list,
            "library.info": self.library_info,
            "library.inventory": self.library_inventory,
            "library.equations": self.library_equations,
            "phases.catalog": self.phases_catalog,
            "phases.states": self.phases_states,
            "phases.templates": self.phases_templates,
            "composition.list": self.composition_list,
            "composition.open": self.composition_open,
            "composition.validate": self.composition_validate,
            "composition.build": self.composition_build,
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
