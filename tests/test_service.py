import pytest

from quota_desk.service import QuotaError


def test_create_user_and_top_up(service):
    user = service.create_user("林晓", 10)
    assert user["id"] == "U001"
    updated = service.top_up("U001", 5)
    assert updated["balance"] == 15


def test_submit_deducts_balance(service):
    service.create_user("林晓", 10)
    job = service.submit_job("U001", 4)
    assert job["status"] == "queued"
    assert service.list_users()[0]["balance"] == 6


def test_submit_rejects_insufficient_balance(service):
    service.create_user("林晓", 3)
    with pytest.raises(QuotaError) as exc:
        service.submit_job("U001", 4)
    assert exc.value.code == "insufficient_balance"
    assert service.list_users()[0]["balance"] == 3


def test_submit_rejects_non_positive_pages(service):
    service.create_user("林晓", 10)
    with pytest.raises(QuotaError) as exc:
        service.submit_job("U001", 0)
    assert exc.value.code == "invalid_pages"


def test_cancel_refunds_queued_job(service):
    service.create_user("林晓", 10)
    job = service.submit_job("U001", 4)
    cancelled = service.cancel_job(job["id"])
    assert cancelled["status"] == "cancelled"
    assert service.list_users()[0]["balance"] == 10


def test_cannot_cancel_printed_job(service):
    service.create_user("林晓", 10)
    job = service.submit_job("U001", 4)
    service.mark_printed(job["id"])
    with pytest.raises(QuotaError) as exc:
        service.cancel_job(job["id"])
    assert exc.value.code == "invalid_status"


def test_top_up_rejects_non_positive(service):
    service.create_user("林晓", 10)
    with pytest.raises(QuotaError) as exc:
        service.top_up("U001", 0)
    assert exc.value.code == "invalid_pages"


def test_create_user_rejects_blank_name(service):
    with pytest.raises(QuotaError) as exc:
        service.create_user("  ", 5)
    assert exc.value.code == "invalid_name"


def test_list_users_returns_created_user(service):
    service.create_user("林晓", 10)
    users = service.list_users()
    assert users[0]["name"] == "林晓"
