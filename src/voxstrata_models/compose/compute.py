"""Server-owned SSH destinations for self-contained voxel studies."""

import re
import shlex
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

SSH = [
    "ssh",
    "-oBatchMode=yes",
    "-oConnectTimeout=12",
    "-oServerAliveInterval=30",
    "-oServerAliveCountMax=4",
]


def remote_roots(entries: list[str]) -> dict[str, Path]:
    """Accept only known aliases and absolute, shell-safe installation directories."""
    roots = {}
    for entry in entries:
        host, _, root = entry.partition("=")
        if (
            host not in ("hu-hpc", "hu-gpu")
            or host in roots
            or not re.fullmatch(r"/[a-zA-Z0-9._/-]+", root)
            or ".." in Path(root).parts
            or Path(root) == Path("/")
        ):
            raise ValueError(
                "Use --remote hu-gpu=/absolute/path or hu-hpc=/absolute/path once per host."
            )
        roots[host] = Path(root)
    return roots


@dataclass(frozen=True)
class Target:
    """Resource request. A browser cannot supply a command or a destination path."""

    host: str = "local"
    device: str = "cpu"
    threads: int = 2

    @classmethod
    def parse(cls, raw: object, roots: dict[str, Path]) -> Target:
        """Validate all request fields before scheduling."""
        if raw is None:
            return cls()
        if not isinstance(raw, dict) or set(raw) != {"host", "device", "threads"}:
            raise ValueError("Expected host, device and threads.")
        host, device, threads = raw["host"], raw["device"], raw["threads"]
        if host not in ("local", *roots):
            raise ValueError("Unknown compute host.")
        if device not in ("cpu", "cuda") or (host == "local" and device != "cpu"):
            raise ValueError("Unsupported device for this host.")
        if type(threads) is not int or not 1 <= threads <= 32:
            raise ValueError("Choose 1 to 32 CPU threads.")
        return cls(host, device, threads)

    def command(self, binary: Path, study: Path, output: Path) -> list[str]:
        """Run the voxel engine directly or in a Slurm allocation."""
        command = [
            str(binary),
            "run",
            str(study),
            "--engine",
            "voxel",
            "--device",
            self.device,
            "--threads",
            str(self.threads),
            "--out",
            str(output),
        ]
        if self.host == "hu-hpc":
            options = (
                ["--partition=gpu", "--gres=gpu:1"]
                if self.device == "cuda"
                else ["--partition=standard"]
            )
            return [
                "srun",
                "--job-name=voxstrata",
                "--nodes=1",
                "--ntasks=1",
                f"--cpus-per-task={self.threads}",
                "--time=04:00:00",
                "--mem=8G",
                *options,
                *command,
            ]
        return command


def execute(command: list[str]) -> None:
    """Surface solver, scheduler and transfer failures with their diagnostics."""
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        reason = (result.stderr or result.stdout).strip()[-1000:]
        if "radius of curvature" in reason:
            reason += " Increase axial spacing or reduce the random shift."
        raise ValueError(
            reason or f"{command[0]} exited with code {result.returncode}."
        )


def remote_run(
    root: Path,
    target: Target,
    study: Path,
    output: Path,
    progress: Callable[[str], None],
) -> None:
    """Stage only the generated study, retrieve full native results and clear scratch."""
    host = target.host
    work = root / ("job-" + uuid4().hex)
    ssh = [*SSH, host]
    sync = ["rsync", "-r", "-e", shlex.join(SSH)]
    progress(f"Sending study to {host}")
    execute([*ssh, f"umask 077 && mkdir {work}"])
    retain = False
    try:
        execute([*sync, f"{study.parent}/", f"{host}:{work}/"])
        command = target.command(root / "voxstrata", Path(study.name), Path("run"))
        device = "GPU" if target.device == "cuda" else "CPU"
        phase = "Queued or running" if host == "hu-hpc" else "Running"
        progress(f"{phase} on {host} · {device}")
        execute([*ssh, f"cd {work} && exec {shlex.join(command)}"])
        progress(f"Retrieving results from {host}")
        try:
            execute([*sync, f"{host}:{work}/run/", f"{output}/"])
        except (OSError, ValueError) as err:
            retain = True
            raise ValueError(f"{err} Results retained at {host}:{work}/run") from err
    finally:
        if not retain:
            # Only the private, freshly created UUID directory belongs to this job.
            subprocess.run([*ssh, f"rm -rf -- {work}"], capture_output=True)
