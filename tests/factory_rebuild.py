"""Compare tracked factory outputs, ignoring history dates and rounding noise."""

import difflib
import math
import re
import subprocess
from pathlib import Path

from sbmlsim.project import Project

#: the lines of the dates of the model history, which every build writes anew
DATED = ("<dcterms:W3CDTF>", "model created", "model modified")
#: the longest line a difference shows in full
LINE_LIMIT = 400
#: the characters around the first difference of a longer line
LINE_WINDOW = 70
#: the differing lines of an output a difference shows
DIFF_LINES = 5
#: a number with a fraction or an exponent, as the SBML and the antimony write
#: a double
NUMBER = re.compile(r"([-+]?(?:\d+\.\d*|\.\d+)(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+)")
#: the largest relative difference of a number of a rebuild from the package,
#: until matthiaskoenig/sbmlsim#523 is fixed: the factories write values which
#: LAPACK computes (the standard errors of the Fisher information of the adopted
#: fits, `numpy.linalg.pinv`, and the sigma of a lognormal of them), whose last
#: digits differ between machines. The difference observed between a local
#: build and a GitHub runner is 2.6e-15 relative, so the tolerance has a margin
#: of about 400; a fit whose Fisher information is much worse conditioned could
#: exceed it. Everything else of a rebuild is compared exactly
REBUILD_RTOL = 1e-12


def dateless_lines(path: Path) -> list[str] | None:
    """Get the lines of an output without the dates of its model history.

    Returns:
        The lines, an empty list for a missing file, and `None` for a file which is no
        UTF-8 text, which is compared by its bytes.
    """
    if not path.exists():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None
    return [line for line in text.splitlines() if not any(d in line for d in DATED)]


def same_but_rounding(a: list[str] | None, b: list[str] | None) -> bool:
    """Whether two outputs differ in the last digits of their numbers alone.

    An output which is no text (`None`) differs by its bytes, which
    `Project.changed_outputs` compared already.
    """
    if a is None or b is None:
        return False

    if len(a) != len(b):
        return False
    for line_a, line_b in zip(a, b, strict=True):
        if line_a == line_b:
            continue
        parts_a, parts_b = NUMBER.split(line_a), NUMBER.split(line_b)
        if len(parts_a) != len(parts_b):
            return False
        # the split puts the numbers at the odd positions
        for k, (part_a, part_b) in enumerate(zip(parts_a, parts_b, strict=True)):
            if k % 2 == 0:
                if part_a != part_b:
                    return False
            elif not math.isclose(
                float(part_a), float(part_b), rel_tol=REBUILD_RTOL, abs_tol=0.0
            ):
                return False
    return True


def line_difference(package: str, rebuild: str) -> str:
    """Get where two long lines first differ, with the text around it.

    Args:
        package: the line of the package.
        rebuild: the line of the rebuild.

    Returns:
        The position of the first difference, the length of both lines and the
        characters around the position.
    """
    first = next(
        (i for i, (a, b) in enumerate(zip(package, rebuild, strict=False)) if a != b),
        min(len(package), len(rebuild)),
    )
    lo, hi = max(0, first - LINE_WINDOW), first + LINE_WINDOW
    return (
        f"differs at character {first} of {len(package)}/{len(rebuild)}\n"
        f"    package: ...{package[lo:hi]}...\n"
        f"    rebuild: ...{rebuild[lo:hi]}..."
    )


def rebuild_diff(root: Path, out: Path, changed: list[Path]) -> str:
    """Get the lines in which a rebuild differs from the package, for a message.

    A line longer than `LINE_LIMIT` is reported by the position of its first
    difference and a short excerpt.

    Args:
        root: the root of the package.
        out: the root of the rebuild.
        changed: the outputs which differ, relative to both roots.

    Returns:
        The differences of every changed output without the lines of the dates
        of its model history, at most `DIFF_LINES` of each.
    """
    parts = []
    for path in changed:
        package, rebuild = dateless_lines(root / path), dateless_lines(out / path)
        if package is None or rebuild is None:
            parts.append(f"{path}: differs, no UTF-8 text (compared by its bytes)")
            continue
        parts.append(f"--- package/{path}\n+++ rebuild/{path}")
        if len(package) == len(rebuild):
            differing = [
                (k, a, b)
                for k, (a, b) in enumerate(zip(package, rebuild, strict=True))
                if a != b
            ]
            parts.append(f"{len(differing)} of {len(package)} lines differ")
            for k, a, b in differing[:DIFF_LINES]:
                if max(len(a), len(b)) > LINE_LIMIT:
                    parts.append(f"line {k + 1}: {line_difference(a, b)}")
                else:
                    parts.append(f"line {k + 1}:\n-{a}\n+{b}")
            continue
        parts.append(f"{len(package)} lines against {len(rebuild)} lines")
        diff = difflib.unified_diff(
            [line[:LINE_LIMIT] for line in package],
            [line[:LINE_LIMIT] for line in rebuild],
            f"package/{path}",
            f"rebuild/{path}",
            lineterm="",
        )
        parts.append("\n".join(list(diff)[:40]))
    return "\n".join(parts)


def tracked_files(root: Path) -> set[Path]:
    """Get the files of a directory which git tracks, relative to it."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--", "."],
        cwd=root,
        capture_output=True,
        check=True,
    ).stdout
    return {Path(name) for name in listed.decode("utf-8").split("\0") if name}


def rebuilt_outputs(root: Path, out: Path) -> list[Path]:
    """Get the files of a rebuild which the package tracks.

    Args:
        root: the root of the package.
        out: the root of the rebuild, with the layout of the package.

    Returns:
        The files the rebuild wrote and the package tracks, relative to both
        roots, sorted.
    """
    written = {path.relative_to(out) for path in out.rglob("*") if path.is_file()}
    return sorted(written & tracked_files(root))


def unaccounted_outputs(root: Path, out: Path) -> list[Path]:
    """Get the files of a rebuild which the package neither tracks nor ignores.

    A file the factory writes is tracked output or ignored by `.gitignore`
    (e.g. the COMBINE archive): one which is neither, e.g. a new variant
    without `git add`, is output which no test compares.

    Args:
        root: the root of the package.
        out: the root of the rebuild, with the layout of the package.

    Returns:
        The files relative to both roots, sorted.
    """
    written = {path.relative_to(out) for path in out.rglob("*") if path.is_file()}
    untracked = sorted(written - tracked_files(root))
    if not untracked:
        return []
    # exit code 1: no path is ignored
    ignored = subprocess.run(
        ["git", "check-ignore", "-z", "--no-index", "--stdin"],
        cwd=root,
        input="\0".join(path.as_posix() for path in untracked).encode("utf-8"),
        capture_output=True,
        check=False,
    )
    assert ignored.returncode in (0, 1), ignored.stderr.decode("utf-8")
    names = {Path(name) for name in ignored.stdout.decode("utf-8").split("\0") if name}
    return [path for path in untracked if path not in names]


def changed_outputs(root: Path, out: Path, outputs: list[Path]) -> list[Path]:
    """Get the outputs whose rebuild differs from the package beyond rounding.

    Args:
        root: the root of the package.
        out: the root of the rebuild, with the layout of the package.
        outputs: the outputs to compare, relative to both roots.

    Returns:
        The outputs which differ, in their order, see the module.
    """
    project = Project(name=root.name, root=root, factory_outputs=outputs)
    return [
        path
        for path in project.changed_outputs(out)
        if not same_but_rounding(
            dateless_lines(root / path), dateless_lines(out / path)
        )
    ]
