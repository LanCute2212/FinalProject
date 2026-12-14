"""Validate the adjudicated Priority 1 pilot without changing shared data."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PRIORITY_DIR = ROOT / "docs/full-check/2026-12-13-customer-audit/priority-1-adjudication"
MASTER_PATH = PRIORITY_DIR / "batch_001_adjudicated.csv"
BLIND_PATH = PRIORITY_DIR / "batch_001_blinded.csv"
CROSSWALK_PATH = PRIORITY_DIR / "case_crosswalk.csv"
REPORT_PATH = PRIORITY_DIR / "batch_001_adjudicated_check.json"
ASPECTS = ("quality", "price", "design", "durability", "packaging", "delivery", "service")
ALLOWED_OVERALL = {"positive", "negative", "mixed"}
ALLOWED_FINAL_STATUS = {"completed", "excluded", "needs_review"}
USER_REVIEW_AUDIT_UIDS = {"068bca3c78d929e5", "d4a13c7e67f3aea2"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def clean(value: object) -> str:
    return "" if pd.isna(value) else str(value).strip()


def display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def validate() -> dict:
    master = pd.read_csv(MASTER_PATH, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    blind = pd.read_csv(BLIND_PATH, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    crosswalk = pd.read_csv(CROSSWALK_PATH, encoding="utf-8-sig", dtype=str, keep_default_na=False)

    errors: list[str] = []
    if list(master.columns) != list(blind.columns):
        errors.append("Master columns differ from blinded batch schema.")
    if len(master) != len(blind) or master["case_uid"].tolist() != blind["case_uid"].tolist():
        errors.append("Master rows/UID order differ from blinded batch.")
    for column in ("case_uid", "source_context", "text"):
        if column not in master or column not in blind or master[column].tolist() != blind[column].tolist():
            errors.append(f"Identity field changed: {column}.")
    if not set(master["final_status"]).issubset(ALLOWED_FINAL_STATUS):
        errors.append("Unexpected final_status value.")

    status_counts = Counter(master["final_status"].map(clean))
    overall_counts = Counter(master["final_overall"].map(clean) if "final_overall" in master else [])
    for idx, row in master.iterrows():
        row_status = clean(row.get("final_status", ""))
        overall = clean(row.get("final_overall", ""))
        if row_status == "completed" and overall not in ALLOWED_OVERALL:
            errors.append(f"Completed case {row.get('case_uid')} has invalid overall.")
        if row_status in {"excluded", "needs_review"} and overall:
            errors.append(f"Non-final case {row.get('case_uid')} must have blank overall.")

        text_value = clean(row.get("text", ""))
        for aspect in ASPECTS:
            state = clean(row.get(f"final_{aspect}_status", ""))
            sentiment = clean(row.get(f"final_{aspect}_sentiment", ""))
            positive = clean(row.get(f"final_{aspect}_evidence_positive", ""))
            negative = clean(row.get(f"final_{aspect}_evidence_negative", ""))
            if state == "confirmed":
                if sentiment not in ALLOWED_OVERALL:
                    errors.append(f"Confirmed {aspect} has invalid sentiment for {row.get('case_uid')}.")
                if sentiment in {"positive", "mixed"} and (not positive or positive not in text_value):
                    errors.append(f"Positive evidence is missing/not a substring for {aspect} {row.get('case_uid')}.")
                if sentiment in {"negative", "mixed"} and (not negative or negative not in text_value):
                    errors.append(f"Negative evidence is missing/not a substring for {aspect} {row.get('case_uid')}.")
                if sentiment == "positive" and negative or sentiment == "negative" and positive:
                    errors.append(f"Evidence polarity conflicts with sentiment for {aspect} {row.get('case_uid')}.")
            elif any((sentiment, positive, negative)):
                errors.append(f"Non-confirmed {aspect} contains sentiment/evidence for {row.get('case_uid')}.")

    cross = crosswalk[["case_uid", "audit_uid"]].copy()
    linked = master[["case_uid", "final_status"]].merge(cross, on="case_uid", how="left", validate="one_to_one")
    user_cases = linked.loc[linked["case_uid"].isin(USER_REVIEW_AUDIT_UIDS)]
    found_user_uids = set(user_cases["case_uid"])
    if found_user_uids != USER_REVIEW_AUDIT_UIDS:
        errors.append("Expected user-review audit UIDs are missing from master/crosswalk.")
    if set(user_cases["final_status"]) != {"needs_review"}:
        errors.append("Both user-review cases must remain needs_review.")
    user_review_details = []
    for case_uid in sorted(USER_REVIEW_AUDIT_UIDS):
        rows = master.loc[master["case_uid"].eq(case_uid)]
        if len(rows) != 1:
            continue
        row = rows.iloc[0]
        final_label_fields = ["final_overall", "final_aspects_json"]
        for aspect in ASPECTS:
            final_label_fields.extend((
                f"final_{aspect}_sentiment",
                f"final_{aspect}_evidence_positive",
                f"final_{aspect}_evidence_negative",
            ))
        labels_blank = all(not clean(row.get(field, "")) for field in final_label_fields)
        if not labels_blank:
            errors.append(f"User-review case {case_uid} has final overall/aspect labels.")
        user_review_details.append({
            "case_uid": case_uid,
            "status": clean(row.get("final_status", "")),
            "final_sentiments_and_evidence_blank": labels_blank,
        })

    test_flags = crosswalk.loc[crosswalk["case_uid"].isin(master["case_uid"]),
                               ["overlaps_test_review_id", "overlaps_test_product", "overlaps_test_text"]]
    test_overlap_count = int(test_flags.apply(lambda col: col.str.lower().eq("true")).any(axis=1).sum())
    if test_overlap_count:
        errors.append(f"Master has {test_overlap_count} cases overlapping current test by ID/product/text.")

    train_flags = crosswalk.loc[crosswalk["case_uid"].isin(master["case_uid"]),
                                ["overlaps_train_review_id", "overlaps_train_product", "overlaps_train_text"]]
    overlap_report = {
        "train_review_id": int(train_flags["overlaps_train_review_id"].str.lower().eq("true").sum()),
        "train_product": int(train_flags["overlaps_train_product"].str.lower().eq("true").sum()),
        "train_text": int(train_flags["overlaps_train_text"].str.lower().eq("true").sum()),
        "test_any": test_overlap_count,
    }
    result = {
        "checked_at_local": datetime.now().astimezone().isoformat(),
        "master_file": display_path(MASTER_PATH),
        "master_sha256": sha256(MASTER_PATH),
        "blinded_source_sha256": sha256(BLIND_PATH),
        "row_count": len(master),
        "column_count": len(master.columns),
        "identity_match_with_blind": not any(error.startswith(("Master columns", "Master rows", "Identity field")) for error in errors),
        "status_counts": dict(status_counts),
        "overall_counts": dict(overall_counts),
        "user_review_required": user_review_details,
        "overlap_counts": overlap_report,
        "evidence_and_status_check": "passed" if not errors else "failed",
        "errors": errors,
        "sql_written": False,
        "train_test_files_changed": False,
    }
    if errors:
        raise ValueError(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def main() -> int:
    result = validate()
    REPORT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
