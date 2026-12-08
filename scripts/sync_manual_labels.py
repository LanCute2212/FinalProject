"""Import a workstation's human labels into SQL without overwriting conflicts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.storage.manual_labels import DEFAULT_LABELS_PATH, DEFAULT_PROCESSED_PATH, export_shared_labels, sync_labels_from_csv
from src.storage.sql_server_store import SQLServerStore


def main() -> int:
    parser = argparse.ArgumentParser(
        description=("Nhập nhãn thủ công từ CSV vào SQL Server. Chỉ thêm review mới; "
                     "báo xung đột thay vì ghi đè. Muốn đồng bộ trực tiếp giữa hai máy, "
                     "cả hai phải kết nối cùng SQLSERVER_SERVER và SQLSERVER_DATABASE; "
                     "localhost trên hai máy là hai DB riêng."),
    )
    parser.add_argument("--input", type=Path, default=DEFAULT_LABELS_PATH, help="CSV nhãn huấn luyện cần hợp nhất (không dùng file nhãn test).")
    parser.add_argument("--processed", type=Path, default=DEFAULT_PROCESSED_PATH, help="Đối chiếu nền tảng của CSV cũ thiếu platform.")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ kiểm tra, không lưu nhãn vào SQL.")
    parser.add_argument("--export", type=Path, help="Xuất ảnh chụp nhãn SQL sau khi nhập; cần đường dẫn khác file input.")
    parser.add_argument("--server", help="SQL Server dùng chung; mặc định SQLSERVER_SERVER hoặc localhost.")
    parser.add_argument("--database", help="Database dùng chung; mặc định SQLSERVER_DATABASE hoặc customer_voice_analytics.")
    args = parser.parse_args()
    if args.export is not None and args.export.resolve() == args.input.resolve():
        parser.error("--export phải khác --input để giữ bản gốc, kể cả khi có nhãn xung đột.")
    if args.dry_run and args.export is not None:
        parser.error("Không kết hợp --dry-run và --export; dry-run không ghi file nhãn.")

    def factory():
        return SQLServerStore(server=args.server, database_name=args.database)

    try:
        report = sync_labels_from_csv(args.input, processed_path=args.processed,
                                      store_factory=factory, dry_run=args.dry_run)
        if args.export is not None:
            exported = export_shared_labels(args.export, store_factory=factory)
            report["export"] = {"path": str(args.export), "rows": len(exported)}
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        print(f"Không hoàn tất đồng bộ: {exc}", file=sys.stderr)
        return 1
    return 2 if report["conflicts"] or report["invalid"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
