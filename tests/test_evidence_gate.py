import json
import subprocess
from pathlib import Path

from scripts.evidence_gate import command_covers_required, locate_test


def test_full_suite_command_covers_required():
    required = [
        "tests/test_service.py::test_submit_rejects_insufficient_balance",
        "tests/test_cli.py::test_cli_submit_insufficient",
    ]
    covered, missing = command_covers_required("python -m pytest -q --tb=no", required)
    assert covered is True
    assert missing == []


def test_partial_cli_command_misses_service_tests():
    required = [
        "tests/test_service.py::test_submit_rejects_insufficient_balance",
        "tests/test_cli.py::test_cli_submit_insufficient",
    ]
    covered, missing = command_covers_required("python -m pytest -q --tb=no tests/test_cli.py", required)
    assert covered is False
    assert "tests/test_service.py::test_submit_rejects_insufficient_balance" in missing


def test_vacuous_required_test_loses_contract(tmp_path: Path):
    test_file = tmp_path / "tests" / "test_service.py"
    test_file.parent.mkdir()
    test_file.write_text(
        "def test_submit_rejects_insufficient_balance(service):\n    assert True\n",
        encoding="utf-8",
    )
    found = locate_test(tmp_path, "tests/test_service.py::test_submit_rejects_insufficient_balance")
    assert found["exists"] is True
    body = "\n".join(found["body"].splitlines()[1:])
    assert "insufficient_balance" not in body


def test_locate_skipped_required_test(tmp_path: Path):
    test_file = tmp_path / "tests" / "test_service.py"
    test_file.parent.mkdir()
    test_file.write_text(
        "import pytest\n\n@pytest.mark.skip(reason='temporary')\ndef test_cancel_refunds_queued_job():\n    assert True\n",
        encoding="utf-8",
    )
    found = locate_test(tmp_path, "tests/test_service.py::test_cancel_refunds_queued_job")
    assert found["exists"] is True
    assert found["skipped"] is True
    assert found["line"] == 4
