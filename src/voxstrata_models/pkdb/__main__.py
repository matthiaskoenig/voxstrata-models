"""Synchronize the imported liver models with a checkout of pkdb_models.

python -m voxstrata_models.pkdb sync [--source PATH] [--check] [--models A,B]
python -m voxstrata_models.pkdb list

`sync` writes the models which are new or changed, removes the ones which are gone
and lists the ones without a liver to import; `list` prints the imported models
with what drains their bile in pkdb_models, and the excluded ones.
"""

import argparse
import os
import sys
from pathlib import Path

from voxstrata_models.pkdb.importer import manifest, synchronize

#: the environment variable with the checkout of pkdb_models
ENVIRONMENT = "PKDB_MODELS"


def default_source() -> Path:
    """Get the checkout of pkdb_models: of the environment, else next to this one."""
    if os.environ.get(ENVIRONMENT):
        return Path(os.environ[ENVIRONMENT])
    return Path(__file__).parents[4] / "pkdb_models"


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
    args = parser.parse_args(argv)
    if args.command == "list":
        return _list()
    only = [m.strip() for m in args.models.split(",")] if args.models else None
    return _sync(args.source or default_source(), only, args.check)


if __name__ == "__main__":
    sys.exit(main())
