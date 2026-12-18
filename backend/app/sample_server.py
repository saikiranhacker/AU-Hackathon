"""Tiny stdlib server that serves the sample AU site (with ETag/Last-Modified) for tests, evals and local crawls."""
from __future__ import annotations

import hashlib
import mimetypes
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .config import SAMPLE_SITE_DIR


def make_handler(root: Path, overrides: dict[str, bytes] | None = None, prefix: str = "/site/"):
    overrides = overrides if overrides is not None else {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # quiet
            pass

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path in overrides:
                body = overrides[path]
                ctype = "text/html; charset=utf-8"
            else:
                rel = "robots.txt" if path == "/robots.txt" else path[len(prefix):] if path.startswith(prefix) else None
                f = (root / rel).resolve() if rel is not None else None
                if f is None or root.resolve() not in f.parents or not f.is_file():
                    self.send_response(404)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                body = f.read_bytes()
                ctype = (mimetypes.guess_type(str(f))[0] or "text/plain") + ("; charset=utf-8" if f.suffix in (".html", ".xml", ".txt", ".css") else "")
            etag = '"' + hashlib.md5(body).hexdigest() + '"'
            if self.headers.get("If-None-Match") == etag:
                self.send_response(304)
                self.send_header("ETag", etag)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("ETag", etag)
            self.end_headers()
            self.wfile.write(body)

    return Handler


def start_sample_server(root: Path = SAMPLE_SITE_DIR, overrides: dict[str, bytes] | None = None,
                        prefix: str = "/site/"):
    """Start on a free port; returns (server, base_url). Call server.shutdown() when done."""
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(root, overrides, prefix))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"
