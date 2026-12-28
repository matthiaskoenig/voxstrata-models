"""Read-only delivery of the Studio web client and completed native stores."""

import mimetypes
import re
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, urlsplit

from voxstrata_models.compose.run_pages import run_page
from voxstrata_models.compose.runner import Simulator

_ASSETS = {
    "index.html",
    "coi.js",
    "element.js",
    "mesh-worker.js",
    "decode-worker.js",
    "render-worker.js",
    "run-worker.js",
    "voxstrata_studio_web.js",
    "voxstrata_studio_web_bg.wasm",
}


def _file(sim: Simulator, url: str) -> Path:
    if not sim.studio_web:
        raise ValueError
    relative = unquote(urlsplit(url).path.removeprefix("/studio/")) or "index.html"
    parts = relative.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError
    if len(parts) >= 4 and parts[0] == "runs" and parts[2] == "result.zarr":
        root = sim.store(parts[1])
        path = root.joinpath(*parts[3:])
    elif (
        len(parts) == 3
        and parts[0] == "runs"
        and parts[2] in {"study.json", "summary.json"}
    ):
        output = sim.store(parts[1]).parent
        path = (output.parent if parts[2] == "study.json" else output) / parts[2]
    elif relative in _ASSETS or parts[0] == "voxstrata":
        path = sim.studio_web.resolve() / relative
    else:
        raise ValueError
    if path.resolve() != path or not path.is_file():
        raise ValueError
    return path


def _interval(header: str, size: int) -> tuple[int, int]:
    """Parse a single HTTP range, including suffix reads of Zarr shard indices."""
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", header)
    if not match:
        raise ValueError
    start, end = match.groups()
    if not start:
        first, stop = max(0, size - int(end)), size
    else:
        first, stop = int(start), min(size, int(end) + 1) if end else size
    if first >= stop:
        raise ValueError
    return first, stop


def serve_studio(handler: BaseHTTPRequestHandler, sim: Simulator | None) -> None:
    """Stream a single file without loading a whole shard into memory."""
    try:
        if not sim or not sim.studio_web:
            raise ValueError
        page = re.fullmatch(r"/studio/runs/(?:([^/]+)/)?", urlsplit(handler.path).path)
        if page:
            body = run_page(sim, page.group(1))
            handler.send_response(200)
            handler.send_header("Content-Type", "text/html; charset=utf-8")
            handler.send_header("Content-Length", str(len(body)))
            handler.send_header("Cache-Control", "no-store")
            handler.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'",
            )
            handler.end_headers()
            if handler.command != "HEAD":
                handler.wfile.write(body)
            return
        path = _file(sim, handler.path)
        size = path.stat().st_size
    except ValueError, OSError, TypeError, KeyError:
        handler.send_error(404)
        return
    header = handler.headers.get("Range")
    try:
        first, stop = _interval(header, size) if header else (0, size)
    except ValueError:
        handler.send_response(416)
        handler.send_header("Content-Range", f"bytes */{size}")
        handler.send_header("Content-Length", "0")
        handler.end_headers()
        return
    handler.send_response(206 if header else 200)
    if header:
        handler.send_header("Content-Range", f"bytes {first}-{stop - 1}/{size}")
    handler.send_header("Accept-Ranges", "bytes")
    handler.send_header("Content-Length", str(stop - first))
    handler.send_header(
        "Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    )
    handler.send_header("Cross-Origin-Opener-Policy", "same-origin")
    handler.send_header("Cross-Origin-Embedder-Policy", "require-corp")
    handler.send_header("Cross-Origin-Resource-Policy", "same-origin")
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.end_headers()
    if handler.command == "HEAD":
        return
    try:
        with path.open("rb") as stream:
            stream.seek(first)
            while first < stop:
                block = stream.read(min(stop - first, 256 * 1024))
                if not block:
                    break
                handler.wfile.write(block)
                first += len(block)
    except BrokenPipeError, ConnectionResetError:
        pass  # The user navigated to a different slice or closed the tab.
