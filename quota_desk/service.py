"""打印额度业务规则。提交任务前会核对页数和余额。"""

from __future__ import annotations

from typing import Any

from quota_desk.store import Store


class QuotaError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class QuotaService:
    def __init__(self, store: Store) -> None:
        self.store = store

    def list_users(self) -> list[dict[str, Any]]:
        data = self.store.load()
        return sorted(data["users"].values(), key=lambda item: item["id"])

    def list_jobs(self) -> list[dict[str, Any]]:
        data = self.store.load()
        return sorted(data["jobs"].values(), key=lambda item: item["id"])

    def create_user(self, name: str, initial_balance: int = 0) -> dict[str, Any]:
        name = (name or "").strip()
        if not name:
            raise QuotaError("invalid_name", "姓名不能为空")
        if not isinstance(initial_balance, int) or initial_balance < 0:
            raise QuotaError("invalid_balance", "初始额度必须是非负整数")
        data = self.store.load()
        user_id = f"U{data['next_user']:03d}"
        data["next_user"] += 1
        user = {"id": user_id, "name": name, "balance": initial_balance}
        data["users"][user_id] = user
        self.store.save(data)
        return user

    def top_up(self, user_id: str, pages: int) -> dict[str, Any]:
        if not isinstance(pages, int) or pages <= 0:
            raise QuotaError("invalid_pages", "充值页数必须为正整数")
        data = self.store.load()
        user = self._require_user(data, user_id)
        user["balance"] += pages
        self.store.save(data)
        return user

    def submit_job(self, user_id: str, pages: int) -> dict[str, Any]:
        if not isinstance(pages, int) or pages <= 0:
            raise QuotaError("invalid_pages", "打印页数必须为正整数")
        data = self.store.load()
        user = self._require_user(data, user_id)
        if user["balance"] < pages:
            raise QuotaError("insufficient_balance", "余额不足")
        user["balance"] -= pages
        job_id = f"J{data['next_job']:03d}"
        data["next_job"] += 1
        job = {
            "id": job_id,
            "user_id": user_id,
            "pages": pages,
            "status": "queued",
        }
        data["jobs"][job_id] = job
        self.store.save(data)
        return job

    def cancel_job(self, job_id: str) -> dict[str, Any]:
        data = self.store.load()
        job = self._require_job(data, job_id)
        if job["status"] != "queued":
            raise QuotaError("invalid_status", "只能取消排队中的任务")
        job["status"] = "cancelled"
        user = self._require_user(data, job["user_id"])
        user["balance"] += job["pages"]
        self.store.save(data)
        return job

    def mark_printed(self, job_id: str) -> dict[str, Any]:
        data = self.store.load()
        job = self._require_job(data, job_id)
        if job["status"] != "queued":
            raise QuotaError("invalid_status", "只能打印排队中的任务")
        job["status"] = "printed"
        self.store.save(data)
        return job

    def _require_user(self, data: dict[str, Any], user_id: str) -> dict[str, Any]:
        user = data["users"].get(user_id)
        if user is None:
            raise QuotaError("user_not_found", f"用户不存在: {user_id}")
        return user

    def _require_job(self, data: dict[str, Any], job_id: str) -> dict[str, Any]:
        job = data["jobs"].get(job_id)
        if job is None:
            raise QuotaError("job_not_found", f"任务不存在: {job_id}")
        return job
