"""Command line of the model composition.

python -m voxstrata_models.compose library
python -m voxstrata_models.compose inventory iri.iri_liver
python -m voxstrata_models.compose voxel pkdb.icg_liver -o out
python -m voxstrata_models.compose equations spt.spt_liver
python -m voxstrata_models.compose equations path/to/x.composition.json
python -m voxstrata_models.compose validate path/to/x.composition.json
python -m voxstrata_models.compose build path/to/x.composition.json -o out --comp
python -m voxstrata_models.compose serve --port 8765
"""

import argparse
import json
import os
import subprocess
import sys
from dataclasses import fields, replace
from pathlib import Path

import voxstrata_models
from voxstrata_models.common.voxel import UNIT_VOXEL, VOXEL
from voxstrata_models.compose.bindings import apply_bindings, split_composition
from voxstrata_models.compose.build import build, write
from voxstrata_models.compose.compute import remote_roots
from voxstrata_models.compose.equations import markdown
from voxstrata_models.compose.format import CompositionError, Level, Message, load, save
from voxstrata_models.compose.inventory import inventory
from voxstrata_models.compose.library import LIBRARY, Kind, instance_document
from voxstrata_models.compose.lobule_catalog import export_lobules
from voxstrata_models.compose.lobulus import Lobulus
from voxstrata_models.compose.runner import Simulator, run_voxels
from voxstrata_models.compose.sinusoid import Sinusoid
from voxstrata_models.compose.studies import Geometry, example, write_study
from voxstrata_models.liver.adaptation import build_voxel

#: the root of the composition files the server serves by default
PACKAGE_ROOT = Path(voxstrata_models.__file__).parent


def _print(value: object) -> None:
    """Print a value as JSON."""
    sys.stdout.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def _report(messages: list[Message]) -> int:
    """Print messages, one per line; the exit code, 1 for an error."""
    for m in messages:
        target = f" [{m.target}]" if m.target else ""
        sys.stderr.write(f"{m.level} {m.code}{target}: {m.message}\n")
    return 1 if any(m.level == Level.ERROR for m in messages) else 0


def _equations(model: str, args: dict[str, object]) -> int:
    """Print the ODE system of a library model or of the flat model of a composition.

    Returns:
        The exit code, 1 for a composition with an error.
    """
    if model in LIBRARY:
        document = instance_document(LIBRARY[model], args)
    else:
        path = Path(model)
        built = build(load(path), path.parent)
        if _report(built.messages):
            return 1
        document = built.flat
    sys.stdout.write(markdown(document))
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the command line."""
    parser = argparse.ArgumentParser(
        prog="python -m voxstrata_models.compose",
        description="Compose library models through SBML comp.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("library", help="list the library models")
    p = commands.add_parser("voxel", help="export a standalone liver model for a voxel")
    p.add_argument(
        "model",
        choices=sorted(
            key for key, entry in LIBRARY.items() if entry.kind == Kind.METABOLISM
        ),
        metavar="MODEL",
    )
    p.add_argument(
        "--volume",
        type=float,
        default=UNIT_VOXEL,
        help=f"total voxel volume {VOXEL} in litres (default %(default)g)",
    )
    p.add_argument("-o", "--output", type=Path, default=Path())
    p = commands.add_parser("inventory", help="the inventory of a library model")
    p.add_argument("model", choices=sorted(LIBRARY), metavar="MODEL")
    p.add_argument("--args", default="{}", help="arguments of the model, as JSON")
    p = commands.add_parser(
        "equations", help="the ODE system of a library model or a composition"
    )
    p.add_argument("model", metavar="MODEL", help="a library model or a composition")
    p.add_argument("--args", default="{}", help="arguments of the model, as JSON")
    p = commands.add_parser(
        "split", help="extract a reusable tissue and spatial bindings"
    )
    p.add_argument("path", type=Path)
    p.add_argument("-o", "--output", required=True, type=Path, help="output directory")
    p = commands.add_parser("bind", help="replace a composition's spatial bindings")
    p.add_argument("path", type=Path)
    p.add_argument("bindings", type=Path)
    p.add_argument("-o", "--output", required=True, type=Path, help="composition file")
    p = commands.add_parser("validate", help="check a composition")
    p.add_argument("path", type=Path)
    p = commands.add_parser("build", help="write the flat model of a composition")
    p.add_argument("path", type=Path)
    p.add_argument("-o", "--output", type=Path, default=Path())
    p.add_argument("--comp", action="store_true", help="also write the comp document")
    p = commands.add_parser(
        "voxel-lobules",
        help="export portable voxel editions of Voxstrata lobule studies",
    )
    p.add_argument("testdata", type=Path, help="Voxstrata testdata directory")
    p.add_argument("--voxel-um", type=int, default=10)
    p.add_argument("-o", "--output", required=True, type=Path)
    p = commands.add_parser("study", help="generate a native voxel transport study")
    p.add_argument("geometry", choices=list(Geometry), type=Geometry)
    p.add_argument(
        "--simulator",
        type=Path,
        help="run the exported study with this Voxstrata executable",
    )
    p.add_argument("--composition", type=Path, help="an edited SPT test composition")
    group = p.add_argument_group("Voxel lobulus")
    group.add_argument(
        "--high-quality",
        action="store_true",
        help="10 µm 3D lobulus, 180 s with one frame per second",
    )
    group.add_argument("--voxel-um", type=int, help="Voxel edge in µm (default 20)")
    group.add_argument("--rings", type=int, help="0 to 4 rings (1 to 61 lobules)")
    group.add_argument(
        "--radius-um", type=int, help="Hexagon radius in µm (default 300)"
    )
    group.add_argument(
        "--height-um", type=int, help="3D slab height in µm, 0 for a planar slice"
    )
    group.add_argument(
        "--layers",
        type=int,
        help="1 to 8 space-filling layers of rhombic dodecahedra (voxel only)",
    )
    group.add_argument(
        "--jitter",
        type=float,
        help="Maximum displacement as a fraction of the radius (0 to 0.25)",
    )
    group.add_argument("--seed", type=int, help="Seed for vein displacements")
    group.add_argument(
        "--spacing-um", type=int, help="Axial control point spacing in µm"
    )
    group = p.add_argument_group("1D sinusoid (channel)")
    group.add_argument(
        "--voxels", type=int, help="Number of voxels along 800 µm (2 to 128)"
    )
    group.add_argument("--portal", type=float, help="Portal protein level (0 to 1)")
    group.add_argument("--central", type=float, help="Central protein level (0 to 1)")
    p.add_argument("--vessels", type=Path, help="Cube_quad_10 directory for trees")
    p.add_argument("-o", "--output", required=True, type=Path)
    p = commands.add_parser("serve", help="serve the editor and its service")
    p.add_argument(
        "--simulator", type=Path, help="enable test runs with this Voxstrata executable"
    )
    p.add_argument("--vessels", type=Path, help="Cube_quad_10 folder for tree runs")
    p.add_argument(
        "--results", type=Path, default=Path("build/runs"), help="saved voxel runs"
    )
    p.add_argument(
        "--studio-web",
        type=Path,
        help="built Studio web directory served under /studio/",
    )
    p.add_argument(
        "--remote",
        action="append",
        default=[],
        metavar="HOST=DIR",
        help="SSH host and private directory containing the voxel executable",
    )
    p.add_argument("--studio", type=Path, help="local voxstrata-studio executable")
    p.add_argument(
        "--builder", type=Path, help="serve the built Studio builder directory"
    )
    p.add_argument("--root", type=Path, default=PACKAGE_ROOT)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)

    try:
        if args.command == "library":
            _print([entry.to_json() for entry in LIBRARY.values()])
        elif args.command == "voxel":
            built = build_voxel(args.model, volume=args.volume)
            _report(built.messages)
            sys.stdout.write(f"{write(built, args.output)}\n")
        elif args.command == "inventory":
            _print(inventory(args.model, json.loads(args.args)))
        elif args.command == "equations":
            return _equations(args.model, json.loads(args.args))
        elif args.command in {"split", "bind"}:
            try:
                model = load(args.path)
                if args.command == "split":
                    model, bindings = split_composition(model)
                    output = args.output / f"{model.id}.composition.json"
                    profile = args.output / f"{model.id}.bindings.json"
                    if args.path.resolve() == output.resolve():
                        raise ValueError(
                            "Choose a separate output directory for the two parts."
                        )
                else:
                    bindings = json.loads(args.bindings.read_text(encoding="utf-8"))
                    model = apply_bindings(model, bindings)
                    output = args.output
                if model.phase_source and not Path(model.phase_source).is_absolute():
                    relative = os.path.relpath(
                        args.path.parent / model.phase_source, output.parent
                    )
                    model = replace(model, phase_source=relative)
                output.parent.mkdir(parents=True, exist_ok=True)
                save(model, output)
                if args.command == "split":
                    profile.write_text(
                        json.dumps(bindings, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8",
                    )
                    _print({"composition": str(output), "bindings": str(profile)})
                else:
                    _print({"composition": str(output)})
            except (OSError, ValueError) as err:
                return _report([Message(Level.ERROR, args.command, str(err))])
        elif args.command == "validate":
            return _report(build(load(args.path), args.path.parent).messages)
        elif args.command == "build":
            built = build(load(args.path), args.path.parent)
            code = _report(built.messages)
            if code == 0:
                args.output.mkdir(parents=True, exist_ok=True)
                sys.stdout.write(f"{write(built, args.output, comp=args.comp)}\n")
            return code
        elif args.command == "voxel-lobules":
            try:
                count = export_lobules(args.testdata, args.output, args.voxel_um)
            except (ValueError, KeyError, OSError) as err:
                return _report([Message(Level.ERROR, "voxel-lobules", str(err))])
            _print({"studies": count, "index": str(args.output / "index.json")})
        elif args.command == "study":
            tissue = load(args.composition) if args.composition else None
            try:
                output = args.output / "run"
                if args.simulator and output.exists():
                    raise ValueError(
                        f"Results already exist at {output}. Choose a fresh output directory."
                    )
                settings = {
                    f.name: value
                    for f in fields(Lobulus)
                    if (value := getattr(args, f.name)) is not None
                }
                if args.high_quality:
                    settings.setdefault("voxel_um", 10)
                if settings:
                    if args.geometry != Geometry.LOBULUS:
                        raise ValueError(
                            "Lobulus settings require the lobulus geometry."
                        )
                    tissue = tissue or example(args.geometry)
                    spec = replace(tissue.lobulus or Lobulus(), **settings)
                    tissue = replace(
                        tissue, lobulus=spec, voxel_volume=spec.voxel_um**3 / 1e15
                    )
                profile = {
                    f.name: value
                    for f in fields(Sinusoid)
                    if (value := getattr(args, f.name)) is not None
                }
                if profile:
                    if args.geometry != Geometry.CHANNEL:
                        raise ValueError(
                            "Sinusoid settings require the channel geometry."
                        )
                    tissue = tissue or example(args.geometry)
                    sinusoid = replace(tissue.sinusoid or Sinusoid(), **profile)
                    tissue = replace(
                        tissue,
                        sinusoid=sinusoid,
                        voxel_volume=sinusoid.voxel_um**3 / 1e15,
                    )
                path = write_study(
                    args.geometry,
                    args.output,
                    tissue,
                    args.vessels,
                    high_quality=args.high_quality,
                )
                if args.simulator:
                    summary = run_voxels(args.simulator.resolve(), path, output)
                    _print({"grid": summary["grid"], "results": str(output)})
            except (ValueError, OSError, subprocess.TimeoutExpired) as err:
                return _report([Message(Level.ERROR, "study", str(err))])
            sys.stdout.write(f"{path}\n")
        elif args.command == "serve":
            from voxstrata_models.compose.server import EDITOR_DIST, create_server

            if (args.studio or args.remote or args.studio_web) and args.host not in (
                "localhost",
                "127.0.0.1",
                "::1",
            ):
                return _report(
                    [
                        Message(
                            Level.ERROR,
                            "serve",
                            "Studio and SSH runs require a loopback host.",
                        )
                    ]
                )
            try:
                remotes = remote_roots(args.remote)
                if args.builder and not (args.builder / "index.html").is_file():
                    raise ValueError(
                        "Build the Studio builder first. Missing index.html."
                    )
                if args.studio_web and not (args.studio_web / "index.html").is_file():
                    raise ValueError("Missing Studio index.html.")
            except ValueError as err:
                return _report([Message(Level.ERROR, "serve", str(err))])
            simulator = Simulator(
                args.simulator.resolve() if args.simulator else None,
                args.vessels,
                args.results,
                args.studio.resolve() if args.studio else None,
                studio_web=args.studio_web,
                remotes=remotes,
            )
            server = create_server(
                args.root,
                args.host,
                args.port,
                static=args.builder or EDITOR_DIST,
                simulator=simulator,
            )
            host, port = server.server_address[:2]
            sys.stdout.write(f"Serving {args.root} on http://{host}:{port}\n")
            sys.stdout.flush()
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                server.server_close()
    except CompositionError as err:
        return _report(err.messages)
    return 0


if __name__ == "__main__":
    sys.exit(main())
