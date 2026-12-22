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
import sys
from pathlib import Path

import voxstrata_models
from voxstrata_models.compose.build import build, write
from voxstrata_models.compose.equations import markdown
from voxstrata_models.compose.format import CompositionError, Level, Message, load
from voxstrata_models.compose.inventory import inventory
from voxstrata_models.compose.library import LIBRARY, Kind, instance_document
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
        "--volume", type=float, default=1.0, help="voxel volume in litres (default 1)"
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
    p = commands.add_parser("validate", help="check a composition")
    p.add_argument("path", type=Path)
    p = commands.add_parser("build", help="write the flat model of a composition")
    p.add_argument("path", type=Path)
    p.add_argument("-o", "--output", type=Path, default=Path())
    p.add_argument("--comp", action="store_true", help="also write the comp document")
    p = commands.add_parser("serve", help="serve the editor and its service")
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
        elif args.command == "validate":
            return _report(build(load(args.path), args.path.parent).messages)
        elif args.command == "build":
            built = build(load(args.path), args.path.parent)
            code = _report(built.messages)
            if code == 0:
                args.output.mkdir(parents=True, exist_ok=True)
                sys.stdout.write(f"{write(built, args.output, comp=args.comp)}\n")
            return code
        elif args.command == "serve":
            from voxstrata_models.compose.server import create_server

            server = create_server(args.root, args.host, args.port)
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
