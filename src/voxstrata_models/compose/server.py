"""HTTP server of the composition service and of the built editor.

`POST /rpc` answers JSON-RPC 2.0 requests of `service.Service`; every other
`GET` serves a file of the built editor (`editor/dist`), `index.html` for a
path which is no file. The server binds to the loopback interface by default:
it reads and writes the composition files under its root.
"""

import mimetypes
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from voxstrata_models.compose.runner import Simulator
from voxstrata_models.compose.service import Service
from voxstrata_models.compose.studio import serve_studio

#: the built editor of the repository
EDITOR_DIST = Path(__file__).parents[3] / "editor" / "dist"
#: the largest request body, in bytes
MAX_BODY = 16 * 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    """Answer the requests of the editor."""

    server_version = "voxstrata-compose"

    def __init__(self, *args: object, service: Service, static: Path | None) -> None:
        """Create a handler of a service and of the files of the editor."""
        self.service = service
        self.static = static
        super().__init__(*args)  # ty: ignore[invalid-argument-type]

    def log_message(self, format: str, *args: object) -> None:
        """Log nothing, the editor reports the errors."""

    def _send(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
        """Send a response."""
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        """Answer a JSON-RPC request on `/rpc`."""
        if self.path.split("?")[0] != "/rpc":
            self._send(HTTPStatus.NOT_FOUND, b"not found", "text/plain")
            return
        if (
            self.service.simulator
            and (
                self.service.simulator.studio
                or self.service.simulator.remotes
                or self.service.simulator.studio_web
            )
            and self.headers.get("Origin")
            and (
                self.headers.get_content_type() != "application/json"
                or self.headers.get("Sec-Fetch-Site") == "cross-site"
                or self.headers.get("Origin") != f"http://{self.headers.get('Host')}"
            )
        ):
            self._send(HTTPStatus.FORBIDDEN, b"local editor only", "text/plain")
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            self._send(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, b"too large", "text/plain")
            return
        response = self.service.handle_json(self.rfile.read(length))
        if response is None:
            self.send_response(HTTPStatus.NO_CONTENT)
            self.end_headers()
            return
        self._send(HTTPStatus.OK, response, "application/json")

    def do_HEAD(self) -> None:
        """Report file and shard sizes to Studio."""
        if self.path.startswith("/studio/"):
            serve_studio(self, self.service.simulator)
        else:
            self.send_error(404)

    def do_GET(self) -> None:
        """Serve a file of the built editor."""
        if self.path.startswith("/studio/"):
            serve_studio(self, self.service.simulator)
            return
        if self.static is None or not (self.static / "index.html").is_file():
            body = (
                b"The editor is not built: run `npm install` and `npm run build` "
                b"in editor/, or `npm run dev` there against this server."
            )
            self._send(HTTPStatus.NOT_FOUND, body, "text/plain; charset=utf-8")
            return
        root = self.static.resolve()
        relative = self.path.split("?")[0].lstrip("/") or "index.html"
        path = (root / relative).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            path = root / "index.html"
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self._send(HTTPStatus.OK, path.read_bytes(), content_type)


def create_server(
    root: Path,
    host: str = "127.0.0.1",
    port: int = 8765,
    static: Path | None = EDITOR_DIST,
    simulator: Simulator | None = None,
) -> ThreadingHTTPServer:
    """Create the server of the service on the composition files under a root.

    Args:
        root: the directory of the composition files.
        host: the interface to bind.
        port: the port, 0 for a free one.
        simulator: optional local voxel simulator for the two test grids.
        static: the directory of the built editor, None for the service only.
    """
    handler = partial(Handler, service=Service(root, simulator), static=static)
    return ThreadingHTTPServer((host, port), handler)
