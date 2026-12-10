"""Validated opinion-pair targets, with explicit masks for unresolved ABSA labels."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import unicodedata

import numpy as np
import pandas as pd

ASPECTS = ("quality", "price", "design", "durability", "packaging", "delivery", "service")
POLARITIES = ("positive", "negative", "mixed")
GUIDELINE_VERSION = "absa_v3_20261211"
KEY_COLUMNS = ("platform", "product_id", "review_id")
ABSA_COLUMNS = (
    "aspect_sentiment", "absa_complete", "absa_annotation_status", "absa_guideline_version",
    "absa_annotator_id", "absa_label_source", "absa_annotated_at", "absa_adjudicator_id",
    "absa_adjudicated_at", "absa_notes",
) + tuple(f"absa_{a}_{suffix}" for a in ASPECTS for suffix in (
    "sentiment", "evidence_positive", "evidence_negative", "status", "notes",
))
KNOWN_EMPTY_STATES = {"not_present", "no_opinion", "excluded_polarity"}
UNRESOLVED_STATES = {"needs_review", "ambiguous"}


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def raw_texts(frame: pd.DataFrame) -> np.ndarray:
    """Both sources use the locked original text, never gold evidence or notes."""
    values = pd.Series("", index=frame.index, dtype="string")
    for column in ("comment_text_raw", "text"):
        if column in frame:
            candidates = frame[column].fillna("").astype("string")
            values = values.where(values.str.strip().ne(""), candidates)
    return values.astype(str).to_numpy(dtype=object)


def _summarize(dataset: "AbsaDataset") -> dict:
    return {
        "rows": len(dataset.frame),
        "products": len(set(dataset.products)),
        "completed_rows": int(dataset.complete.sum()),
        "incomplete_rows": int((~dataset.complete).sum()),
        "known_presence_cells": int(dataset.presence_mask.sum()),
        "unresolved_presence_cells": int((~dataset.presence_mask).sum()),
        "confirmed_pairs": int(dataset.sentiment_mask.sum()),
        "completed_empty_pair_set_rows": int((dataset.complete & (dataset.presence_y.sum(axis=1) == 0)).sum()),
        "support": {a: {s: int(((dataset.sentiment_y[:, j] == s) & dataset.sentiment_mask[:, j]).sum()) for s in POLARITIES} for j, a in enumerate(ASPECTS)},
        "annotation_sources": dataset.frame["absa_label_source"].replace("", "unspecified_in_submitted_file").value_counts().to_dict(),
        "annotators_unspecified": int(dataset.frame["absa_annotator_id"].eq("").sum()),
        "presence_definition": "An evaluative aspect-sentiment pair, not every aspect mention. no_opinion/excluded_polarity are known no-pair targets; unresolved targets are masked.",
    }


@dataclass
class AbsaDataset:
    frame: pd.DataFrame
    texts: np.ndarray
    keys: list[tuple[str, str, str]]
    products: np.ndarray
    presence_y: np.ndarray
    presence_mask: np.ndarray
    sentiment_y: np.ndarray
    sentiment_mask: np.ndarray
    complete: np.ndarray
    summary: dict
    source_path: str = ""
    source_sha256: str = ""

    def subset(self, indices) -> "AbsaDataset":
        indices = np.asarray(indices)
        if indices.dtype == bool:
            indices = np.flatnonzero(indices)
        indices = indices.astype(int)
        result = AbsaDataset(
            self.frame.iloc[indices].reset_index(drop=True).copy(), self.texts[indices].copy(),
            [self.keys[i] for i in indices], self.products[indices].copy(),
            self.presence_y[indices].copy(), self.presence_mask[indices].copy(),
            self.sentiment_y[indices].copy(), self.sentiment_mask[indices].copy(),
            self.complete[indices].copy(), {}, self.source_path, self.source_sha256,
        )
        result.summary = _summarize(result)
        return result


def validate_frame(frame: pd.DataFrame) -> dict:
    """Reject contradictory labels before any persistence, fit or scoring."""
    required = set(ABSA_COLUMNS) | set(KEY_COLUMNS)
    missing = required - set(frame)
    if missing:
        raise ValueError("Thiếu cột ABSA: " + ", ".join(sorted(missing)))
    if not {"text", "comment_text_raw"} & set(frame):
        raise ValueError("Thiếu nguyên văn bình luận.")
    if frame.duplicated(list(KEY_COLUMNS)).any():
        raise ValueError("Trùng khóa platform/product_id/review_id.")
    if frame.duplicated(["platform", "review_id"]).any():
        raise ValueError("Trùng khóa sàn/review trong SQL.")
    if frame[list(KEY_COLUMNS)].eq("").any().any():
        raise ValueError("Mã sàn, sản phẩm và review phải có giá trị.")
    if not frame["absa_guideline_version"].eq(GUIDELINE_VERSION).all():
        raise ValueError("Mọi hàng phải dùng cùng quy tắc " + GUIDELINE_VERSION)
    errors, spans = [], 0
    text_values = raw_texts(frame)
    for i, row in frame.reset_index(drop=True).iterrows():
        rid = row["review_id"]
        detail, unresolved = {}, False
        for a in ASPECTS:
            p = f"absa_{a}_"
            status, sentiment = row[p + "status"], row[p + "sentiment"]
            pos, neg = row[p + "evidence_positive"], row[p + "evidence_negative"]
            if status not in KNOWN_EMPTY_STATES | UNRESOLVED_STATES | {"confirmed"}:
                errors.append(f"{rid}/{a}: trạng thái trống hoặc không hợp lệ")
            unresolved |= status in UNRESOLVED_STATES or not status
            if status == "confirmed":
                if sentiment not in POLARITIES:
                    errors.append(f"{rid}/{a}: confirmed thiếu cảm xúc hợp lệ")
                else:
                    detail[a] = sentiment
                if sentiment in {"positive", "mixed"} and not pos:
                    errors.append(f"{rid}/{a}: thiếu evidence-positive")
                if sentiment in {"negative", "mixed"} and not neg:
                    errors.append(f"{rid}/{a}: thiếu evidence-negative")
                if sentiment == "positive" and neg or sentiment == "negative" and pos:
                    errors.append(f"{rid}/{a}: evidence trái chiều nhãn")
            elif sentiment or pos or neg:
                errors.append(f"{rid}/{a}: chưa confirmed nhưng có nhãn/evidence phân cực")
            for evidence in (pos, neg):
                if evidence:
                    for span in evidence.split(" || "):
                        spans += 1
                        if not span or span not in text_values[i]:
                            errors.append(f"{rid}/{a}: evidence không khớp nguyên văn")
        parsed = {}
        if row["aspect_sentiment"]:
            for part in row["aspect_sentiment"].split(";"):
                match = re.fullmatch(r"\s*(quality|price|design|durability|packaging|delivery|service)\s*=\s*(positive|negative|mixed)\s*", part)
                if not match or match[1] in parsed:
                    errors.append(f"{rid}: tổng hợp sai cú pháp/trùng khía cạnh")
                else:
                    parsed[match[1]] = match[2]
        if parsed != detail:
            errors.append(f"{rid}: tổng hợp không khớp chi tiết")
        flag = row["absa_complete"].strip().casefold()
        if flag not in {"true", "false"}:
            errors.append(f"{rid}: complete không hợp lệ")
        complete = flag == "true"
        expected_status = "completed" if complete else "needs_review"
        if row["absa_annotation_status"] != expected_status or complete == unresolved:
            errors.append(f"{rid}: complete/status không khớp phần chưa chốt")
    if errors:
        raise ValueError(f"Có {len(errors)} lỗi cấu trúc ABSA: " + "; ".join(errors[:20]))
    return {"rows": len(frame), "evidence_spans": spans, "structural_errors": 0}


def load_absa_csv(path: str | Path, *, original_path: str | Path | None = None, expected_rows: int | None = None) -> AbsaDataset:
    path = Path(path)
    frame = pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    validation = validate_frame(frame)
    if expected_rows is not None and len(frame) != expected_rows:
        raise ValueError(f"Số hàng không khớp {expected_rows}: {len(frame)}")
    if original_path is not None:
        original = pd.read_csv(original_path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
        if list(original) != list(frame) or not original[list(KEY_COLUMNS)].equals(frame[list(KEY_COLUMNS)]):
            raise ValueError("Cấu trúc, danh sách hoặc thứ tự mẫu khác bản xuất gốc.")
        source_columns = [c for c in original if c not in ABSA_COLUMNS]
        if not original[source_columns].equals(frame[source_columns]):
            raise ValueError("Có cột nguồn ngoài ABSA bị sửa so với bản xuất gốc.")
    return dataset_from_frame(frame, source_path=str(path.resolve()), source_sha256=sha256_file(path))


def dataset_from_frame(frame: pd.DataFrame, *, source_path: str = "", source_sha256: str = "") -> AbsaDataset:
    """Build training targets from a validated, isolated SQL/export snapshot."""
    frame = frame.copy(deep=True).fillna("").astype(str).reset_index(drop=True)
    validation = validate_frame(frame)
    n = len(frame)
    y = np.zeros((n, len(ASPECTS)), dtype=np.int8)
    presence_mask = np.zeros_like(y, dtype=bool)
    sentiments = np.full(y.shape, "", dtype=object)
    sentiment_mask = np.zeros_like(y, dtype=bool)
    for j, a in enumerate(ASPECTS):
        status = frame[f"absa_{a}_status"]
        confirmed = status.eq("confirmed").to_numpy()
        presence_mask[:, j] = ~status.isin(UNRESOLVED_STATES).to_numpy()
        y[:, j] = confirmed.astype(np.int8)
        sentiments[:, j] = frame[f"absa_{a}_sentiment"].to_numpy()
        sentiment_mask[:, j] = confirmed
    keys = list(frame[list(KEY_COLUMNS)].itertuples(index=False, name=None))
    result = AbsaDataset(
        frame, raw_texts(frame), keys,
        np.array([json.dumps(k[:2], ensure_ascii=False) for k in keys], dtype=object),
        y, presence_mask, sentiments, sentiment_mask,
        frame["absa_complete"].str.casefold().eq("true").to_numpy(), {},
        source_path, source_sha256,
    )
    result.summary = {**_summarize(result), **validation}
    return result


def validate_disjoint(train: AbsaDataset, test: AbsaDataset) -> dict:
    """A strict frozen holdout by product, identity and normalized exact content."""
    ids = set(train.keys) & set(test.keys)
    reviews = {(k[0], k[2]) for k in train.keys} & {(k[0], k[2]) for k in test.keys}
    products = set(train.products) & set(test.products)
    norm = lambda s: re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s)).casefold()).strip()
    text_overlap = {norm(s) for s in train.texts if norm(s)} & {norm(s) for s in test.texts if norm(s)}
    if ids or reviews or products or text_overlap:
        raise ValueError("Train/test giao nhau theo mã, sản phẩm hoặc nội dung chuẩn hóa; chưa huấn luyện.")
    return {"identity_overlap": 0, "review_overlap": 0, "product_overlap": 0, "normalized_exact_text_overlap": 0,
            "scope": "NFC + casefold + collapsed whitespace; no claim about every semantic near-duplicate"}


def apply_review_mask(dataset: AbsaDataset, reviews: dict[str, tuple[str, ...]]) -> tuple[AbsaDataset, dict]:
    """Derived scoring eligibility only: preserve every submitted source cell."""
    result = dataset.subset(np.arange(len(dataset.frame)))
    masked = []
    for i, key in enumerate(result.keys):
        for a in reviews.get(key[2], ()):
            if a not in ASPECTS:
                raise ValueError("Unknown audit target: " + a)
            j = ASPECTS.index(a)
            if result.presence_mask[i, j] or result.sentiment_mask[i, j]:
                masked.append({"review_id": key[2], "aspect": a, "reason": "unresolved audit review candidate; source unchanged"})
            result.presence_mask[i, j] = False
            result.sentiment_mask[i, j] = False
            result.complete[i] = False
    result.summary = _summarize(result)
    return result, {"masked_aspect_cells": masked, "source_labels_changed": False}
