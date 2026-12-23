"""Synchronize the imported liver models with a checkout of pkdb_models.

python -m voxstrata_models.pkdb sync [--source PATH] [--check] [--models A,B]
python -m voxstrata_models.pkdb list

`sync` writes the models which are new or changed, removes the ones which are gone
and lists the ones without a liver to import; `list` prints the imported models
with what drains their bile in pkdb_models, and the excluded ones.
"""

import argparse
import sys
from pathlib import Path

from voxstrata_models.pkdb import ENVIRONMENT, default_source
from voxstrata_models.pkdb.importer import manifest, synchronize


def _sync(source: Path, only: list[str] | None, check: bool) -> int:
    """Synchronize and report: 1 if a model failed or, with `check`, differs."""
    try:
        result = synchronize(source, only=only, check=check)
    except (FileNotFoundError, KeyError) as err:
        print(err.args[0], file=sys.stderr)
        return 2
    verb = "would be" if check else "was"
    for label, ids in (
        ("added", result.added),
        ("updated", result.updated),
        ("removed", result.removed),
    ):
        for model_id in ids:
            print(f"{model_id} {verb} {label}")
    for model_id, reason in result.excluded.items():
        print(f"{model_id} is excluded: {reason}")
    for model_id, reason in result.failed.items():
        print(f"{model_id} failed: {reason}", file=sys.stderr)
    print(
        f"{len(result.added)} added, {len(result.updated)} updated, "
        f"{len(result.removed)} removed, {len(result.unchanged)} unchanged, "
        f"{len(result.excluded)} excluded, {len(result.failed)} failed"
    )
    return 1 if result.failed or (check and result.changed) else 0


def _list() -> int:
    """Print the imported models with the removed reactions, and the excluded ones."""
    content = manifest()
    print(f"pkdb_models at {content['revision']}")
    for entry in content["models"]:
        removed = entry["removed"]
        reactions = removed.get("reactions", [])
        note = f"  without {', '.join(reactions)}" if reactions else ""
        print(f"pkdb.{entry['id']}{note}")
    for excluded in content["excluded"]:
        print(f"excluded {excluded['id']}: {excluded['reason']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the command line of the importer."""
    parser = argparse.ArgumentParser(prog="python -m voxstrata_models.pkdb")
    commands = parser.add_subparsers(dest="command", required=True)
    sync = commands.add_parser("sync", help="synchronize with pkdb_models")
    sync.add_argument(
        "--source",
        type=Path,
        default=None,
        help=f"the checkout of pkdb_models, ${ENVIRONMENT} or ../pkdb_models by default",
    )
    sync.add_argument(
        "--check", action="store_true", help="report the changes, write nothing"
    )
    sync.add_argument("--models", default=None, help="only these ids, comma separated")
    commands.add_parser("list", help="list the imported models")
    partition = commands.add_parser(
        "split", help="export coupled body, liver and kidney SBML"
    )
    partition.add_argument("--source", type=Path, default=default_source())
    partition.add_argument("--output", type=Path, required=True)
    partition.add_argument(
        "--models", help="comma separated IDs, default all compatible bodies"
    )
    partition.add_argument("--liver", default="lumped")
    partition.add_argument("--kidney", default="lumped")
    partition.add_argument(
        "--bile-mode", choices=("source", "fasted", "fed", "meals"), default="source"
    )
    partition.add_argument(
        "--bile-factor", type=float, help="Fed to fasted emptying rate ratio"
    )
    partition.add_argument(
        "--meal-times", type=float, nargs="+", help="Meal starts in minutes"
    )
    partition.add_argument(
        "--meal-duration",
        type=float,
        help="Duration of each biliary response in minutes",
    )
    args = parser.parse_args(argv)
    if args.command == "split":
        from voxstrata_models.pkdb.bile import settings
        from voxstrata_models.pkdb.system import sources, split

        options = {
            "mode": args.bile_mode,
            "factor": args.bile_factor,
            "duration": args.meal_duration,
            "times": args.meal_times,
        }
        if args.meal_times and args.bile_mode != "meals":
            parser.error("--meal-times requires --bile-mode meals")
        try:
            bile_settings = settings(
                {k: v for k, v in options.items() if v is not None}
            )
        except ValueError as exc:
            parser.error(str(exc))

        available = sources(args.source)
        requested = (
            [s.strip() for s in args.models.split(",")]
            if args.models
            else list(available)
        )
        if not requested or set(requested) - available.keys():
            parser.error("Choose available PBPK sources from " + ", ".join(available))
        for key in requested:
            files = split(
                available[key], args.liver, args.kidney, bile_settings=bile_settings
            ).files()
            directory = args.output / key
            directory.mkdir(parents=True, exist_ok=True)
            for name, text in files.items():
                (directory / name).write_text(text, encoding="utf-8")
            print(directory)
        return 0
    if args.command == "list":
        return _list()
    only = [m.strip() for m in args.models.split(",")] if args.models else None
    return _sync(args.source or default_source(), only, args.check)


if __name__ == "__main__":
    sys.exit(main())
