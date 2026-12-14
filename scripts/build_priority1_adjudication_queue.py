"""Build a blinded, file-based review queue from the 2026-12-13 semantic audit.

This script only reads the audit exports and writes new files beneath the audit
directory. It does not update SQL labels, training data, or model artifacts.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import unicodedata

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
AUDIT_DIR = ROOT / "docs/full-check/2026-12-13-customer-audit"
OUTPUT_DIR = AUDIT_DIR / "priority-1-adjudication"
SOURCE = AUDIT_DIR / "semantic_issues_and_adjudication.csv"
SEED = 20261214
ASPECTS = (
    "quality",
    "price",
    "design",
    "durability",
    "packaging",
    "delivery",
    "service",
)
ACTIVE_SHARED_DIR = ROOT / "models/shared/133684a30797b2a4fe6b9f3269bf54023e5c2e5d30f3edff60dc448c6c3ac36b"
QUEUE_NAME = "adjudication_queue_blinded.csv"
BATCH_NAME = "batch_001_blinded.csv"
CROSSWALK_NAME = "case_crosswalk.csv"
MANIFEST_NAME = "manifest.json"
BLIND_COLUMNS = ("case_uid", "source_context", "text")
FORBIDDEN_BLIND_COLUMNS = {
    "rating", "website_overall_vn", "website_aspects_vn", "proposed_overall_vn",
    "proposed_aspects_vn", "errors_vn", "reason", "verdict_vn", "status",
    "absa_status", "filter", "primary_rechecked", "ledger_file",
}


def normalize_text(value: object) -> str:
    text = "" if value is None or pd.isna(value) else str(value)
    text = unicodedata.normalize("NFC", text).replace("_", " ").casefold()
    return re.sub(r"\s+", " ", text).strip()


def load_split_keys() -> dict[str, dict[str, set]]:
    result = {}
    for split, filename in (("train", "training_data.csv"), ("test", "test_data.csv")):
        path = ACTIVE_SHARED_DIR / filename
        if not path.is_file():
            raise FileNotFoundError(f"Thiếu snapshot {split}: {path}")
        frame = pd.read_csv(path, encoding="utf-8-sig", low_memory=False,
                            dtype={"platform": "string", "product_id": "string", "review_id": "string"})
        platform = frame.get("platform", pd.Series("", index=frame.index)).fillna("").astype(str).str.strip().str.casefold()
        review_id = frame.get("review_id", pd.Series("", index=frame.index)).fillna("").astype(str).str.strip()
        product_id = frame.get("product_id", pd.Series("", index=frame.index)).fillna("").astype(str).str.strip()
        text_values = set()
        for column in ("text", "comment_text_raw", "comment_text", "text_model", "comment_text_segmented"):
            if column in frame:
                text_values.update(value for value in frame[column].map(normalize_text).tolist() if value)
        result[split] = {
            "review_keys": set(zip(platform[platform.ne("") & review_id.ne("")],
                                    review_id[platform.ne("") & review_id.ne("")])),
            "product_keys": set(zip(platform[platform.ne("") & product_id.ne("")],
                                     product_id[platform.ne("") & product_id.ne("")])),
            "texts": text_values,
            "rows": len(frame),
            "path": path,
            "sha256": sha256(path),
        }
    return result


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source_file:
        for block in iter(lambda: source_file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def dataframe_sha256(frame: pd.DataFrame, columns: tuple[str, ...]) -> str:
    payload = frame.loc[:, list(columns)].to_csv(
        index=False, lineterminator="\n",
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _annotation_columns(frame: pd.DataFrame) -> list[str]:
    return [
        column for column in frame.columns
        if column.startswith(("annotator_", "final_")) and column != "final_status"
    ] + [column for column in ("adjudicator", "label_provenance", "adjudicated_at")
         if column in frame]


def _has_annotation_values(frame: pd.DataFrame) -> bool:
    columns = _annotation_columns(frame)
    has_values = bool(columns and frame[columns].fillna("").astype(str).apply(
        lambda column: column.str.strip().ne("").any()
    ).any())
    if has_values:
        return True
    if "final_status" in frame:
        status = frame["final_status"].fillna("").astype(str).str.strip()
        if status.ne("pending").any():
            return True
    return False


def _load_outputs() -> tuple[dict, dict[str, pd.DataFrame]]:
    paths = {
        QUEUE_NAME: OUTPUT_DIR / QUEUE_NAME,
        BATCH_NAME: OUTPUT_DIR / BATCH_NAME,
        CROSSWALK_NAME: OUTPUT_DIR / CROSSWALK_NAME,
    }
    manifest_path = OUTPUT_DIR / MANIFEST_NAME
    missing = [str(path) for path in (*paths.values(), manifest_path) if not path.is_file()]
    if missing:
        raise SystemExit("Thiếu tệp đầu ra cần kiểm tra: " + ", ".join(missing))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    frames = {name: pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
              for name, path in paths.items()}
    return manifest, frames


def check_outputs() -> None:
    manifest, frames = _load_outputs()
    queue, batch, crosswalk = frames[QUEUE_NAME], frames[BATCH_NAME], frames[CROSSWALK_NAME]
    if sha256(SOURCE) != manifest["source_sha256"]:
        raise SystemExit("Nguồn audit đã đổi so với manifest.")
    current_split_hashes = {name: values["sha256"] for name, values in load_split_keys().items()}
    if current_split_hashes != manifest["active_split_sha256"]:
        raise SystemExit("Snapshot train/test đã đổi so với manifest.")
    if len(queue) != manifest["queue_rows"] or len(batch) != manifest["batch_001_rows"]:
        raise SystemExit("Số hàng khác manifest. Dừng để tránh dùng nhầm snapshot.")
    if (queue["case_uid"].duplicated().any() or batch["case_uid"].duplicated().any()
            or crosswalk["case_uid"].duplicated().any() or len(crosswalk) != len(queue)):
        raise SystemExit("case_uid bị trùng trong hàng đợi hoặc batch.")
    if set(queue["case_uid"]) != set(crosswalk["case_uid"]):
        raise SystemExit("case_uid của hàng đợi và crosswalk không khớp.")
    if set(batch["case_uid"]) - set(queue["case_uid"]):
        raise SystemExit("Batch có case không tồn tại trong hàng đợi.")
    batch_crosswalk = crosswalk.loc[crosswalk["case_uid"].isin(batch["case_uid"])]
    test_overlap_columns = ("overlaps_test_review_id", "overlaps_test_product", "overlaps_test_text")
    if batch_crosswalk[list(test_overlap_columns)].astype(str).apply(
            lambda column: column.str.casefold().eq("true").any()).any():
        raise SystemExit("Lô đầu có case trùng test hiện hành.")
    if FORBIDDEN_BLIND_COLUMNS.intersection(queue.columns) or FORBIDDEN_BLIND_COLUMNS.intersection(batch.columns):
        raise SystemExit("Bản mù có cột dự đoán, đề xuất hoặc kết quả audit.")
    if dataframe_sha256(queue, BLIND_COLUMNS) != manifest["identity_sha256"][QUEUE_NAME]:
        raise SystemExit("Nội dung/định danh hàng đợi đã đổi so với snapshot.")
    if dataframe_sha256(batch, BLIND_COLUMNS) != manifest["identity_sha256"][BATCH_NAME]:
        raise SystemExit("Nội dung/định danh batch đã đổi so với snapshot.")
    if sha256(OUTPUT_DIR / CROSSWALK_NAME) != manifest["output_sha256"][CROSSWALK_NAME]:
        raise SystemExit("Crosswalk đã đổi so với snapshot.")
    full_hashes_match = all(
        sha256(OUTPUT_DIR / name) == manifest["output_sha256"][name]
        for name in (QUEUE_NAME, BATCH_NAME)
    )
    annotated = any(_has_annotation_values(frames[name]) for name in (QUEUE_NAME, BATCH_NAME))
    print(json.dumps({
        "status": "checked", "queue_rows": len(queue), "batch_001_rows": len(batch),
        "crosswalk_rows": len(crosswalk), "identity_fields_match": True,
        "full_output_hashes_match": full_hashes_match, "annotation_values_present": annotated,
        "sql_written": False,
    }, ensure_ascii=False))


def ensure_safe_to_rebuild() -> None:
    existing = [OUTPUT_DIR / name for name in
                (QUEUE_NAME, BATCH_NAME, CROSSWALK_NAME, MANIFEST_NAME)]
    if not any(path.exists() for path in existing):
        return
    manifest, frames = _load_outputs()
    if any(_has_annotation_values(frames[name]) for name in (QUEUE_NAME, BATCH_NAME)):
        raise SystemExit("Đã có giá trị gán nhãn. Không ghi đè. Hãy giữ snapshot hiện tại.")
    mismatched = [
        name for name in (QUEUE_NAME, BATCH_NAME, CROSSWALK_NAME)
        if sha256(OUTPUT_DIR / name) != manifest["output_sha256"].get(name)
    ]
    if mismatched:
        raise SystemExit("Tệp đầu ra đã được sửa. Từ chối ghi đè: " + ", ".join(mismatched))


def build_queue(source: pd.DataFrame, split_keys: dict[str, dict[str, set]]) -> tuple[pd.DataFrame, pd.DataFrame]:
    columns = [
        "case_uid",
        "source_context",
        "text",
        "schema_version",
        "queue_status",
        "annotator_1",
        "annotator_1_overall",
        "annotator_1_exclusion_reason",
        "annotator_1_aspects_json",
        "annotator_1_notes",
        "annotator_1_at",
        "annotator_2",
        "annotator_2_overall",
        "annotator_2_exclusion_reason",
        "annotator_2_aspects_json",
        "annotator_2_notes",
        "annotator_2_at",
        "adjudicator",
        "final_status",
        "final_overall",
        "final_exclusion_reason",
        "final_aspects_json",
        "final_notes",
        "adjudicated_at",
        "label_provenance",
    ]
    records = []
    audit_uid_to_row = source.set_index(source["uid"].astype(str)).to_dict("index")
    review_rows = pd.read_csv(
        AUDIT_DIR / "website_review_audit_all_20616.csv",
        encoding="utf-8-sig",
        usecols=["audit_uid", "platform", "product_id", "review_id", "product_name", "comment_text_raw"],
        dtype={"platform": "string", "product_id": "string", "review_id": "string"},
        low_memory=False,
    )
    review_rows["audit_uid"] = pd.to_numeric(review_rows["audit_uid"], errors="coerce").astype("Int64").astype("string")
    review_rows = review_rows.loc[review_rows["audit_uid"].notna()].copy()
    candidate_uids = set(audit_uid_to_row)
    review_rows = review_rows.loc[review_rows["audit_uid"].isin(candidate_uids)].copy()
    if len(review_rows) != 3707:
        raise ValueError(f"Số dòng review trong hàng đợi khác snapshot đã kiểm tra: {len(review_rows)}")
    grouped = review_rows.groupby(["audit_uid", "platform", "product_id"], dropna=False, sort=True)
    for key, group in grouped:
        audit_uid, platform, product_id = (str(value) for value in key)
        source_record = audit_uid_to_row[audit_uid]
        texts = group["comment_text_raw"].fillna("").astype(str).unique()
        if len(texts) != 1 or texts[0] != str(source_record["text"]):
            raise ValueError(f"Nguyên văn không khớp giữa hai snapshot ở audit uid {audit_uid}.")
        product_names = sorted(group["product_name"].dropna().astype(str).unique())
        context_parts = product_names[:]
        review_ids = sorted(group["review_id"].dropna().astype(str).unique())
        stable_key = "|".join((audit_uid, platform, product_id))
        case_uid = hashlib.sha256(stable_key.encode("utf-8")).hexdigest()[:16]
        record = {
            "case_uid": case_uid,
            "source_context": " | ".join(dict.fromkeys(context_parts)),
            "text": texts[0],
            "schema_version": "review_sentiment_positive_negative_mixed_v1;absa_v3_20261211",
            "queue_status": "pending",
            "annotator_1": "",
            "annotator_1_overall": "",
            "annotator_1_exclusion_reason": "",
            "annotator_1_aspects_json": "",
            "annotator_1_notes": "",
            "annotator_1_at": "",
            "annotator_2": "",
            "annotator_2_overall": "",
            "annotator_2_exclusion_reason": "",
            "annotator_2_aspects_json": "",
            "annotator_2_notes": "",
            "annotator_2_at": "",
            "adjudicator": "",
            "final_status": "pending",
            "final_overall": "",
            "final_exclusion_reason": "",
            "final_aspects_json": "",
            "final_notes": "",
            "adjudicated_at": "",
            "label_provenance": "",
        }
        for aspect in ASPECTS:
            record[f"annotator_1_{aspect}_status"] = ""
            record[f"annotator_1_{aspect}_sentiment"] = ""
            record[f"annotator_1_{aspect}_evidence_positive"] = ""
            record[f"annotator_1_{aspect}_evidence_negative"] = ""
            record[f"annotator_2_{aspect}_status"] = ""
            record[f"annotator_2_{aspect}_sentiment"] = ""
            record[f"annotator_2_{aspect}_evidence_positive"] = ""
            record[f"annotator_2_{aspect}_evidence_negative"] = ""
            record[f"final_{aspect}_status"] = ""
            record[f"final_{aspect}_sentiment"] = ""
            record[f"final_{aspect}_evidence_positive"] = ""
            record[f"final_{aspect}_evidence_negative"] = ""
        records.append(record)
    queue = pd.DataFrame.from_records(records)
    queue = queue.loc[:, columns + [column for column in queue if column not in columns]]
    crosswalk = pd.DataFrame([
        {
            "case_uid": hashlib.sha256("|".join(map(str, key)).encode("utf-8")).hexdigest()[:16],
            "audit_uid": str(key[0]),
            "source_review_ids": " | ".join(sorted(group["review_id"].dropna().astype(str).unique())),
            "source_row_count": int(len(group)),
            "source_platform": str(key[1]),
            "source_product_id": str(key[2]),
            "source_product_name": " | ".join(sorted(group["product_name"].dropna().astype(str).unique())),
            "source_category": "",
            "overlaps_train_review_id": any(
                (str(key[1]).casefold(), review_id) in split_keys["train"]["review_keys"]
                for review_id in group["review_id"].dropna().astype(str).unique()
            ),
            "overlaps_test_review_id": any(
                (str(key[1]).casefold(), review_id) in split_keys["test"]["review_keys"]
                for review_id in group["review_id"].dropna().astype(str).unique()
            ),
            "overlaps_train_product": (str(key[1]).casefold(), str(key[2])) in split_keys["train"]["product_keys"],
            "overlaps_test_product": (str(key[1]).casefold(), str(key[2])) in split_keys["test"]["product_keys"],
            "overlaps_train_text": normalize_text(group["comment_text_raw"].iloc[0]) in split_keys["train"]["texts"],
            "overlaps_test_text": normalize_text(group["comment_text_raw"].iloc[0]) in split_keys["test"]["texts"],
        }
        for key, group in grouped
    ])
    return queue, crosswalk


def build_first_batch(source: pd.DataFrame, queue: pd.DataFrame, crosswalk: pd.DataFrame) -> pd.DataFrame:
    test_overlap_columns = ["overlaps_test_review_id", "overlaps_test_product", "overlaps_test_text"]
    test_clear = crosswalk.loc[~crosswalk[test_overlap_columns].astype(bool).any(axis=1)]
    eligible_uids = set(test_clear["audit_uid"].astype(str))
    unreviewed = source.loc[
        ~source["primary_rechecked"].fillna(False).astype(bool)
        & source["uid"].astype(str).isin(eligible_uids)
    ].copy()
    error_text = unreviewed["errors_vn"].fillna("").astype(str)
    verdict = unreviewed["verdict_vn"].fillna("").astype(str)
    buckets = {
        "overall_sentiment": error_text.str.contains("Cảm xúc toàn bình luận", regex=False),
        "missing_aspect": error_text.str.contains("Thiếu khía cạnh", regex=False),
        "wrong_or_extra_aspect": error_text.str.contains("Thừa / nhầm khía cạnh", regex=False),
        "aspect_polarity": error_text.str.contains("Cảm xúc khía cạnh", regex=False),
        "eligibility": error_text.str.contains("Lọc / không đủ nội dung", regex=False),
        "needs_adjudication": verdict.eq("Cần phân xử"),
    }
    selected_uids: list[str] = []
    for index, (bucket_name, mask) in enumerate(buckets.items()):
        candidates = unreviewed.loc[mask & ~unreviewed["uid"].astype(str).isin(selected_uids)]
        take = min(2, len(candidates))
        if take:
            chosen = candidates.sample(n=take, random_state=SEED + index)
            selected_uids.extend(chosen["uid"].astype(str).tolist())
    if len(selected_uids) != 12:
        raise ValueError(f"Batch đầu cần 12 trường hợp đủ nhóm; tìm được {len(selected_uids)}.")
    candidates = queue.loc[queue["case_uid"].isin(
        test_clear.loc[test_clear["audit_uid"].isin(selected_uids), "case_uid"]
    )].copy()
    picked = []
    for index, audit_uid in enumerate(selected_uids):
        case_ids = test_clear.loc[test_clear["audit_uid"].eq(audit_uid), "case_uid"].tolist()
        available = candidates.loc[candidates["case_uid"].isin(case_ids)]
        picked.append(available.sample(n=1, random_state=SEED + 100 + index))
    return pd.concat(picked, ignore_index=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo hoặc kiểm tra hàng đợi gán nhãn mù cho Ưu tiên 1.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true",
                       help="kiểm tra snapshot hiện có mà không ghi tệp")
    modes.add_argument("--rebuild", action="store_true",
                       help="tạo lại chỉ khi đầu ra vẫn nguyên vẹn và chưa có nhãn")
    args = parser.parse_args()
    if args.check:
        check_outputs()
        return
    if args.rebuild:
        ensure_safe_to_rebuild()
    elif any((OUTPUT_DIR / name).exists() for name in
             (QUEUE_NAME, BATCH_NAME, CROSSWALK_NAME, MANIFEST_NAME)):
        raise SystemExit(
            "Đầu ra đã tồn tại. Không ghi đè mặc định. Dùng --check để xác minh, "
            "hoặc --rebuild chỉ khi tệp còn nguyên và chưa có nhãn."
        )
    if not SOURCE.is_file():
        raise SystemExit(f"Thiếu nguồn audit: {SOURCE}")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    source = pd.read_csv(SOURCE, encoding="utf-8-sig", dtype={"uid": "string"}, low_memory=False)
    required = {"uid", "ids", "contexts", "rows", "duplicate_instances", "text",
                "verdict_vn", "errors_vn", "primary_rechecked"}
    missing = required - set(source.columns)
    if missing:
        raise ValueError("Thiếu cột nguồn: " + ", ".join(sorted(missing)))
    if source["uid"].isna().any() or source["uid"].duplicated().any():
        raise ValueError("case uid nguồn bị thiếu hoặc trùng.")
    if source["text"].isna().any() or source["text"].astype(str).str.strip().eq("").any():
        raise ValueError("Hàng đợi này chỉ nhận trường hợp có nguyên văn.")

    split_keys = load_split_keys()
    queue, crosswalk = build_queue(source, split_keys)
    batch = build_first_batch(source, queue, crosswalk)
    queue_path = OUTPUT_DIR / QUEUE_NAME
    batch_path = OUTPUT_DIR / BATCH_NAME
    crosswalk_path = OUTPUT_DIR / CROSSWALK_NAME
    queue.to_csv(queue_path, index=False, encoding="utf-8-sig")
    batch.to_csv(batch_path, index=False, encoding="utf-8-sig")
    crosswalk.to_csv(crosswalk_path, index=False, encoding="utf-8-sig")

    if FORBIDDEN_BLIND_COLUMNS.intersection(queue.columns) or FORBIDDEN_BLIND_COLUMNS.intersection(batch.columns):
        raise RuntimeError("Hàng đợi bị lộ cột dự đoán, đề xuất hoặc đánh giá audit.")
    if queue["case_uid"].duplicated().any() or len(queue) != len(crosswalk):
        raise RuntimeError("Case UID bị trùng hoặc crosswalk không khớp hàng đợi.")
    if crosswalk["case_uid"].duplicated().any():
        raise RuntimeError("Case UID trong crosswalk bị trùng.")
    if len(batch) != 12 or batch["case_uid"].duplicated().any():
        raise RuntimeError("Batch đầu không đủ 12 case duy nhất.")
    if set(batch["case_uid"]) - set(queue["case_uid"]):
        raise RuntimeError("Batch đầu có case ngoài hàng đợi.")

    status_counts = source["verdict_vn"].value_counts(dropna=False).to_dict()
    queue_disk = pd.read_csv(queue_path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    batch_disk = pd.read_csv(batch_path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    manifest = {
        "created_at_local_date": "2026-12-14",
        "purpose": "Blinded human adjudication and development labels. Not an independent final test set.",
        "source_file": str(SOURCE.relative_to(ROOT)),
        "source_sha256": sha256(SOURCE),
        "source_rows": int(len(source)),
        "source_verdict_counts": {str(key): int(value) for key, value in status_counts.items()},
        "queue_rows": int(len(queue)),
        "unique_audit_uids": int(source["uid"].nunique()),
        "review_contexts": int(len(crosswalk)),
        "source_review_rows": int(crosswalk["source_row_count"].sum()),
        "active_bundle_dir": str(ACTIVE_SHARED_DIR.relative_to(ROOT)),
        "active_split_rows": {name: values["rows"] for name, values in split_keys.items()},
        "active_split_sha256": {name: values["sha256"] for name, values in split_keys.items()},
        "crosswalk_overlap_counts": {
            column: int(crosswalk[column].astype(bool).sum())
            for column in ("overlaps_train_review_id", "overlaps_test_review_id",
                           "overlaps_train_product", "overlaps_test_product",
                           "overlaps_train_text", "overlaps_test_text")
        },
        "batch_001_rows": int(len(batch)),
        "batch_selection_seed": SEED,
        "batch_selection": "2 random eligible cases per audit-error group; primary-rechecked examples excluded; no output/proposal columns exported",
        "human_labels_added_at_creation": False,
        "sql_written": False,
        "training_or_test_files_changed": False,
        "identity_sha256": {
            QUEUE_NAME: dataframe_sha256(queue_disk, BLIND_COLUMNS),
            BATCH_NAME: dataframe_sha256(batch_disk, BLIND_COLUMNS),
        },
        "output_sha256": {
            queue_path.name: sha256(queue_path),
            batch_path.name: sha256(batch_path),
            crosswalk_path.name: sha256(crosswalk_path),
        },
    }
    manifest_path = OUTPUT_DIR / MANIFEST_NAME
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "created",
        "queue_rows": len(queue),
        "batch_001_rows": len(batch),
        "crosswalk_rows": len(crosswalk),
        "source_sha256": manifest["source_sha256"],
        "queue_sha256": manifest["output_sha256"][queue_path.name],
        "batch_sha256": manifest["output_sha256"][batch_path.name],
        "sql_written": False,
        "human_labels_added": False,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
