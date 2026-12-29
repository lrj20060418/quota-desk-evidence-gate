from pathlib import Path

import pytest

from quota_desk.service import QuotaService
from quota_desk.store import Store


@pytest.fixture
def service(tmp_path: Path) -> QuotaService:
    return QuotaService(Store(tmp_path / "store.json"))
