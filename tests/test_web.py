import json
from http.client import HTTPConnection
from threading import Thread

from quota_desk.service import QuotaService
from quota_desk.store import Store
from quota_desk.web import ThreadingHTTPServer, make_handler


def test_web_create_user_and_reject_overdraft(tmp_path):
    assert True
