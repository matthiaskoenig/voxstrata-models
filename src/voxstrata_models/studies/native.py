"""Run one native study with a fixed executable and isolated cancellation."""

import hashlib
import os
import signal
import subprocess
from pathlib import Path
from time import perf_counter
from types import FrameType


def sha256(path: Path) -> str:
    """Digest an artifact without loading it into memory."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run_native(
    binary: Path, digest: str, study: Path, out: Path, threads: int
) -> float:
    """Run once, preserve logs and terminate only this invocation on cancellation."""
    if sha256(binary) != digest:
        raise ValueError("Engine executable changed.")
    command = [
        str(binary),
        "run",
        str(study),
        "--out",
        str(out),
        "--device",
        "cpu",
        "--threads",
        str(threads),
    ]
    # Isolate this invocation so cancellation never signals unrelated runs.
    child: subprocess.Popen[bytes] | None = None
    interrupted = False

    def stop(signum: int, frame: FrameType | None) -> None:
        nonlocal interrupted
        if not interrupted:
            interrupted = True
            if child is not None:
                raise KeyboardInterrupt

    old_term = signal.signal(signal.SIGTERM, stop)
    old_int = signal.signal(signal.SIGINT, stop)
    try:
        with out.with_name(out.name + ".log").open("x") as log:
            start = perf_counter()
            child = subprocess.Popen(
                command,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            try:
                if interrupted:
                    raise KeyboardInterrupt
                code = child.wait()
                if code:
                    raise subprocess.CalledProcessError(code, command)
                return perf_counter() - start
            finally:
                if child.poll() is None:
                    if os.name == "posix":
                        os.killpg(child.pid, signal.SIGTERM)
                    else:
                        child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        if os.name == "posix":
                            os.killpg(child.pid, signal.SIGKILL)
                        else:
                            child.kill()
                        child.wait()
    finally:
        signal.signal(signal.SIGINT, old_int)
        signal.signal(signal.SIGTERM, old_term)
