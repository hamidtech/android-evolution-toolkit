"""Read-only, loopback dashboard for registered projects and historical reports."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import re
from urllib.parse import urlsplit

from aet.audit import history
from aet.rendering import page, text
from aet.storage import AetError, Registry, encoded

_ID = r"[a-z0-9][a-z0-9_-]{0,63}"
_PROJECT = re.compile(rf"/(?:api/v1/)?projects/({_ID})(?:/runs)?$")
_REPORT = re.compile(rf"/projects/({_ID})/runs/([a-f0-9]{{32}})$")


def handler(registry: Registry):
    class Dashboard(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def response(self, body: bytes, content_type: str, status: int = 200) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            expected = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get_all("Host") != [expected] or self.headers.get("Sec-Fetch-Site") == "cross-site":
                self.send_error(403)
                return
            path = urlsplit(self.path).path
            try:
                body, content_type = self.route(path)
            except (AetError, OSError, ValueError, KeyError):
                self.send_error(404)
                return
            self.response(body, content_type)

        def route(self, path: str) -> tuple[bytes, str]:
            html = "text/html; charset=utf-8"
            json_type = "application/json; charset=utf-8"
            if path == "/":
                cards = "".join(f'<article><a href="/projects/{text(key)}">{text(key)}</a></article>'
                                for key in sorted(registry.entries()))
                return page("Projects", cards or "<p>No projects are registered.</p>").encode(), html
            if path == "/api/v1/projects":
                return encoded({"projects": sorted(registry.entries())}), json_type
            if route := _PROJECT.fullmatch(path):
                project = registry.open(route[1])
                runs = history(project)
                if path.startswith("/api/"):
                    return encoded({"runs": runs}), json_type
                cards = ""
                for run in runs:
                    title = text(run["started_at"])
                    href = f'/projects/{text(project.id)}/runs/{text(run["id"])}'
                    label = f'<a href="{href}">{title}</a>' if run["state"] in {"succeeded", "partial"} else title
                    cards += f'<article data-searchable>{label} · {text(run["state"])}</article>'
                body = '<p><label for="filter">Filter runs</label> <input type="search" id="filter" data-filter></p>'
                return page(project.id, body + (cards or "<p>No audits have been run.</p>")).encode(), html
            if route := _REPORT.fullmatch(path):
                project = registry.open(route[1])
                return project.path(f"history/{route[2]}/report.html").read_bytes(), html
            raise AetError("Unknown route.")
    return Dashboard


def server(registry: Registry, port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), handler(registry))


def serve(registry: Registry, port: int) -> None:
    with server(registry, port) as httpd:
        print(f"http://127.0.0.1:{httpd.server_port}", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
