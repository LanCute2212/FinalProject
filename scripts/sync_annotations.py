"""Import legacy annotation CSVs once; optionally export the current SQL snapshot."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.modeling.shared_annotations import FILENAMES, SharedAnnotations
from src.storage.annotation_store import clean_annotations


def main():
    parser = argparse.ArgumentParser(description="Nhập nhãn cũ một lần vào SQL Server; các lần sau chỉ đọc nhãn đã lưu trên SQL.")
    parser.add_argument("--export-dir", type=Path, help="Xuất bản CSV hiện tại của train/test/tham chiếu vào thư mục này.")
    parser.add_argument("--review-legacy-neutral", action="store_true", help="Giữ nhãn Trung tính cũ và đánh dấu cần người gán lại theo bộ nhãn mới.")
    args = parser.parse_args()
    repository = SharedAnnotations(ROOT)
    migration = None
    if args.review_legacy_neutral:
        with repository.open() as store:
            migration = store.migrate_legacy_neutral_annotations()
    bundle = repository.load_bundle()
    if args.export_dir:
        args.export_dir.mkdir(parents=True, exist_ok=True)
        for name, frame in bundle.items():
            clean_annotations(frame).to_csv(args.export_dir / FILENAMES[name], index=False, encoding="utf-8-sig")
    print(json.dumps({"source": "SQL Server", "datasets": {name: len(frame) for name, frame in bundle.items()},
                      "legacy_labels_marked_for_review": migration,
                      "export_dir": str(args.export_dir) if args.export_dir else None}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
