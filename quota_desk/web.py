"""本地网页入口：打印柜台。"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from quota_desk.service import QuotaError, QuotaService
from quota_desk.store import Store


ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
STORE_PATH = ROOT.parent / "data" / "store.json"


def make_handler(service: QuotaService):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A003
            return

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/":
                self._file(STATIC / "index.html", "text/html; charset=utf-8")
                return
            if parsed.path.startswith("/static/"):
                rel = parsed.path[len("/static/") :]
                target = (STATIC / rel).resolve()
                if STATIC not in target.parents and target != STATIC:
                    self._json(403, {"ok": False, "message": "禁止访问"})
                    return
                ctype = "text/plain; charset=utf-8"
                if target.suffix == ".css":
                    ctype = "text/css; charset=utf-8"
                elif target.suffix == ".js":
                    ctype = "text/javascript; charset=utf-8"
                elif target.suffix == ".html":
                    ctype = "text/html; charset=utf-8"
                self._file(target, ctype)
                return
            if parsed.path == "/api/users":
                self._json(200, {"ok": True, "data": service.list_users()})
                return
            if parsed.path == "/api/jobs":
                self._json(200, {"ok": True, "data": service.list_jobs()})
                return
            self._json(404, {"ok": False, "message": "未找到"})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            body = self._read_json()
            try:
                if parsed.path == "/api/users":
                    data = service.create_user(body.get("name", ""), int(body.get("initial_balance", 0)))
                elif parsed.path.endswith("/top-up") and parsed.path.startswith("/api/users/"):
                    user_id = parsed.path.split("/")[3]
                    data = service.top_up(user_id, int(body.get("pages", 0)))
                elif parsed.path == "/api/jobs":
                    data = service.submit_job(body.get("user_id", ""), int(body.get("pages", 0)))
                elif parsed.path.endswith("/cancel") and parsed.path.startswith("/api/jobs/"):
                    job_id = parsed.path.split("/")[3]
                    data = service.cancel_job(job_id)
                elif parsed.path.endswith("/print") and parsed.path.startswith("/api/jobs/"):
                    job_id = parsed.path.split("/")[3]
                    data = service.mark_printed(job_id)
                else:
                    self._json(404, {"ok": False, "message": "未找到"})
                    return
            except (QuotaError, ValueError, TypeError) as exc:
                if isinstance(exc, QuotaError):
                    self._json(400, {"ok": False, "code": exc.code, "message": exc.message})
                else:
                    self._json(400, {"ok": False, "code": "invalid_input", "message": "输入无效"})
                return
            self._json(200, {"ok": True, "data": data})

        def _read_json(self) -> dict:
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            if not raw:
                return {}
            return json.loads(raw.decode("utf-8"))

        def _json(self, status: int, payload: dict) -> None:
            blob = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(blob)))
            self.end_headers()
            self.wfile.write(blob)

        def _file(self, path: Path, content_type: str) -> None:
            if not path.exists() or not path.is_file():
                self._json(404, {"ok": False, "message": "文件不存在"})
                return
            blob = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(blob)))
            self.end_headers()
            self.wfile.write(blob)

    return Handler


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    service = QuotaService(Store(STORE_PATH))
    server = ThreadingHTTPServer((host, port), make_handler(service))
    print(f"打印额度台: http://{host}:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="打印额度台网页")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    serve(args.host, args.port)
