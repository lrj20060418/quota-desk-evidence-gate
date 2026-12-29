import json
from http.client import HTTPConnection
from threading import Thread

from quota_desk.service import QuotaService
from quota_desk.store import Store
from quota_desk.web import ThreadingHTTPServer, make_handler


def test_web_create_user_and_reject_overdraft(tmp_path):
    service = QuotaService(Store(tmp_path / "store.json"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(service))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    conn = HTTPConnection(host, port, timeout=5)
    try:
        conn.request(
            "POST",
            "/api/users",
            body=json.dumps({"name": "林晓", "initial_balance": 3}),
            headers={"Content-Type": "application/json"},
        )
        created = json.loads(conn.getresponse().read().decode("utf-8"))
        assert created["ok"] is True
        conn.request(
            "POST",
            "/api/jobs",
            body=json.dumps({"user_id": "U001", "pages": 9}),
            headers={"Content-Type": "application/json"},
        )
        rejected = json.loads(conn.getresponse().read().decode("utf-8"))
        assert rejected["ok"] is False
        assert rejected["code"] == "insufficient_balance"
    finally:
        conn.close()
        server.shutdown()
        server.server_close()
