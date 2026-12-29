"""命令行入口。输出统一为 JSON。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from quota_desk.service import QuotaError, QuotaService
from quota_desk.store import Store


def default_store_path() -> Path:
    return Path(__file__).resolve().parents[1] / "data" / "store.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="校园打印额度台")
    parser.add_argument("--store", type=Path, default=default_store_path())
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create-user", help="创建用户")
    create.add_argument("name")
    create.add_argument("--balance", type=int, default=0)

    topup = sub.add_parser("top-up", help="充值页数")
    topup.add_argument("user_id")
    topup.add_argument("pages", type=int)

    submit = sub.add_parser("submit", help="提交打印任务")
    submit.add_argument("user_id")
    submit.add_argument("pages", type=int)

    cancel = sub.add_parser("cancel", help="取消排队任务")
    cancel.add_argument("job_id")

    printed = sub.add_parser("print-job", help="标记已打印")
    printed.add_argument("job_id")

    sub.add_parser("list-users", help="列出用户")
    sub.add_parser("list-jobs", help="列出任务")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    service = QuotaService(Store(args.store))
    try:
        if args.command == "create-user":
            result = service.create_user(args.name, args.balance)
        elif args.command == "top-up":
            result = service.top_up(args.user_id, args.pages)
        elif args.command == "submit":
            result = service.submit_job(args.user_id, args.pages)
        elif args.command == "cancel":
            result = service.cancel_job(args.job_id)
        elif args.command == "print-job":
            result = service.mark_printed(args.job_id)
        elif args.command == "list-users":
            result = service.list_users()
        else:
            result = service.list_jobs()
    except QuotaError as exc:
        print(json.dumps({"ok": False, "code": exc.code, "message": exc.message}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, "data": result}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
