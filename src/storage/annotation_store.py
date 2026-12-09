"""Shared annotation datasets, imported once and edited with optimistic locking."""

from __future__ import annotations

import hashlib
import json

import pandas as pd

from src.storage.sql_server_store import SQLServerStore, _identifier, _safe_value
from src.sentiment_schema import SENTIMENT_CHOICES, SCHEMA_ID, LEGACY_NEUTRAL


DATASETS = ("train", "test", "reference")
META_COLUMNS = ("_annotation_key", "_annotation_version")


class AnnotationConflictError(ValueError):
    pass


def clean_annotations(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.drop(columns=list(META_COLUMNS), errors="ignore").copy()


def _payload(record):
    return {key: _safe_value(value) for key, value in record.items() if key not in META_COLUMNS}


def _key(record):
    identity = [_identifier(record.get("platform")).lower(), _identifier(record.get("review_id"))]
    if not all(identity):
        raise ValueError("Nhãn cần có mã sàn và mã đánh giá.")
    return hashlib.sha256(json.dumps(identity, ensure_ascii=False).encode()).hexdigest()


def mark_legacy_neutral(record):
    record = dict(record)
    if record.get("annotation_status") != "excluded" and str(record.get("sentiment_manual", "")).strip().casefold() in LEGACY_NEUTRAL:
        record["legacy_sentiment_manual"] = record["sentiment_manual"]
        record["annotation_status"] = "needs_review"
        record["review_reason"] = "Bộ nhãn mới dùng Hỗn hợp; nhãn Trung tính cũ cần người đọc lại."
    return record


class AnnotationStore(SQLServerStore):
    def ensure_schema(self):
        super().ensure_schema()
        cursor = self.connection.cursor()
        try:
            cursor.execute("""
                IF OBJECT_ID(N'dbo.annotation_datasets', N'U') IS NULL
                CREATE TABLE dbo.annotation_datasets (
                    dataset_name NVARCHAR(32) NOT NULL PRIMARY KEY,
                    imported_at DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
                )
            """)
            cursor.execute("""
                IF OBJECT_ID(N'dbo.annotation_samples', N'U') IS NULL
                CREATE TABLE dbo.annotation_samples (
                    dataset_name NVARCHAR(32) NOT NULL,
                    annotation_key CHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
                    sample_order INT NOT NULL,
                    payload_json NVARCHAR(MAX) NOT NULL,
                    annotation_version INT NOT NULL CHECK (annotation_version > 0),
                    updated_at DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
                    CONSTRAINT PK_annotation_samples PRIMARY KEY (dataset_name, annotation_key),
                    CONSTRAINT FK_annotation_samples_dataset FOREIGN KEY (dataset_name)
                        REFERENCES dbo.annotation_datasets(dataset_name),
                    CONSTRAINT CK_annotation_samples_json CHECK (ISJSON(payload_json) = 1)
                )
            """)
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def initialize_annotations(self, frames):
        """Dataset markers prevent a teammate's stale CSV from reimporting labels."""
        cursor = self.connection.cursor()
        try:
            for name in sorted(DATASETS):
                cursor.execute("SELECT dataset_name FROM dbo.annotation_datasets WITH (UPDLOCK, HOLDLOCK) WHERE dataset_name = ?", name)
                if cursor.fetchone() is not None:
                    continue
                frame = frames.get(name, pd.DataFrame())
                cursor.execute("INSERT INTO dbo.annotation_datasets (dataset_name) VALUES (?)", name)
                seen = set()
                for position, record in enumerate(frame.to_dict("records")):
                    record = _payload(record)
                    if name in {"train", "test"}:
                        record = mark_legacy_neutral(record)
                    key = hashlib.sha256(f"reference:{position}".encode()).hexdigest() if name == "reference" else _key(record)
                    if key in seen:
                        raise ValueError(f"Tập {name} có mã đánh giá trùng. Chưa nhập dữ liệu để tránh mất nhãn.")
                    seen.add(key)
                    cursor.execute("INSERT INTO dbo.annotation_samples (dataset_name, annotation_key, sample_order, payload_json, annotation_version) VALUES (?, ?, ?, ?, 1)",
                                   (name, key, position, json.dumps(record, ensure_ascii=False, default=str)))
            from src.modeling.sentiment_holdout import _holdout_texts, blocked_holdout_rows, training_exposure
            bundle = self._load_annotations()
            if not bundle["test"].empty:
                _holdout_texts(bundle["test"])
                train = clean_annotations(bundle["train"])
                exposed = training_exposure(train, train, self.load_reviews_dataframe())
                if blocked_holdout_rows(bundle["test"], exposed).any():
                    raise ValueError("Tệp train và test giao nhau; chưa nhập dữ liệu. Giữ nguyên các tệp để xử lý việc tách tập.")
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def missing_annotation_datasets(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT dataset_name FROM dbo.annotation_datasets")
        return set(DATASETS) - {row[0] for row in cursor.fetchall()}

    def migrate_legacy_neutral_annotations(self):
        """Preserve old labels and review text; never infer mixed from neutral."""
        try:
            self._lock_splits()
            bundle = self._load_annotations()
            changed = {"train": 0, "test": 0}
            cursor = self.connection.cursor()
            for name in changed:
                for record in bundle[name].to_dict("records"):
                    updated = mark_legacy_neutral(record)
                    if updated.get("annotation_status") == "needs_review" and record.get("annotation_status") != "needs_review":
                        cursor.execute("UPDATE dbo.annotation_samples SET payload_json = ?, annotation_version = annotation_version + 1, updated_at = SYSUTCDATETIME() WHERE dataset_name = ? AND annotation_key = ? AND annotation_version = ?",
                                       (json.dumps(_payload(updated), ensure_ascii=False, default=str), name, record["_annotation_key"], record["_annotation_version"]))
                        changed[name] += 1
            self.connection.commit()
            return changed
        except Exception:
            self.connection.rollback()
            raise

    def _load_annotations(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT dataset_name, annotation_key, payload_json, annotation_version FROM dbo.annotation_samples WITH (HOLDLOCK) ORDER BY dataset_name, sample_order, annotation_key")
        rows = {name: [] for name in DATASETS}
        for name, key, payload, version in cursor.fetchall():
            record = json.loads(payload)
            record.update(_annotation_key=key, _annotation_version=int(version))
            rows[name].append(record)
        return {name: pd.DataFrame(records) for name, records in rows.items()}

    def load_annotation_bundle(self, *, include_reviews=False):
        try:
            bundle = self._load_annotations()
            if include_reviews:
                bundle["processed"] = self.load_reviews_dataframe()
            self.connection.commit()
            return bundle
        except Exception:
            self.connection.rollback()
            raise

    def _lock_splits(self):
        self.connection.cursor().execute("SELECT dataset_name FROM dbo.annotation_datasets WITH (UPDLOCK, HOLDLOCK) WHERE dataset_name IN (N'train', N'test') ORDER BY dataset_name").fetchall()

    def create_annotation_test(self, frame):
        from src.modeling.sentiment_holdout import _holdout_texts, blocked_holdout_rows, training_exposure

        frame = clean_annotations(frame)
        _holdout_texts(frame)
        try:
            self._lock_splits()
            bundle = self._load_annotations()
            if not bundle["test"].empty:
                raise AnnotationConflictError("Tập kiểm thử đã được tạo ở phiên khác. Hãy tải lại dữ liệu.")
            training = clean_annotations(bundle["train"])
            exposed = training_exposure(training, training, self.load_reviews_dataframe())
            if blocked_holdout_rows(frame, exposed).any() or blocked_holdout_rows(frame, bundle["reference"], match_products=False).any():
                raise ValueError("Mẫu kiểm thử giao nhau với train hoặc dữ liệu tham chiếu. Hãy chọn lại mẫu.")
            cursor = self.connection.cursor()
            for position, record in enumerate(frame.to_dict("records")):
                cursor.execute("INSERT INTO dbo.annotation_samples (dataset_name, annotation_key, sample_order, payload_json, annotation_version) VALUES (N'test', ?, ?, ?, 1)",
                               (_key(record), position, json.dumps(_payload(record), ensure_ascii=False, default=str)))
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def save_annotation(self, dataset, record, *, expected_version):
        from src.modeling.sentiment_holdout import blocked_holdout_rows

        if dataset not in {"train", "test"}:
            raise ValueError("Chỉ sửa nhãn train hoặc test; tập tham chiếu được giữ nguyên.")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or not 0 <= expected_version < 2147483647:
            raise ValueError("Phiên bản nhãn chưa hợp lệ. Hãy tải lại nhãn.")
        record = _payload(record)
        key = _key(record)
        try:
            self._lock_splits()
            bundle = self._load_annotations()
            frame = bundle[dataset]
            existing = frame.loc[frame["_annotation_key"].eq(key)] if not frame.empty else frame
            current = existing.iloc[0].to_dict() if not existing.empty else None
            version = int(current["_annotation_version"]) if current else 0
            if version != expected_version:
                raise AnnotationConflictError("Nhãn đã được người khác cập nhật. Bản nhập của bạn được giữ lại; hãy tải lại nhãn trước khi lưu.")
            if current and _identifier(current.get("product_id")) and _identifier(record.get("product_id")) != _identifier(current["product_id"]):
                raise ValueError("Mã đánh giá đang thuộc sản phẩm khác; không ghi đè nhãn hiện có.")
            if dataset == "test":
                if current is None:
                    raise ValueError("Chỉ được gán nhãn các mẫu kiểm thử đã giữ riêng.")
                updated = _payload(current)
                for column in ("sentiment_manual", "sentiment_source", "annotation_status", "labelled_at"):
                    updated[column] = record.get(column, "")
                record = updated
            else:
                if not _identifier(record.get("product_id")):
                    raise ValueError("Cần mã sản phẩm để kiểm tra tách tập trước khi lưu nhãn huấn luyện.")
                if blocked_holdout_rows(pd.DataFrame([record]), bundle["test"]).any():
                    raise ValueError("Bình luận thuộc sản phẩm, mã hoặc nội dung đã giữ riêng cho test; không lưu vào train.")
            if record.get("annotation_status") != "excluded":
                if record.get("sentiment_manual") not in SENTIMENT_CHOICES or record.get("sentiment_source") != "manual":
                    raise ValueError("Nhãn cần được người xác nhận: Tiêu cực, Hỗn hợp hoặc Tích cực.")
                record["annotation_status"] = "labelled"
            else:
                record["sentiment_manual"] = ""
                record["sentiment_source"] = ""
            record["label_schema"] = SCHEMA_ID
            if current:
                previous = _payload(current)
                history = list(previous.get("label_history") or [])
                history.append({**{key: previous.get(key) for key in ("sentiment_manual", "sentiment_source", "annotation_status", "label_schema", "labelled_at")}, "annotation_version": version})
                record["label_history"] = history
                if previous.get("legacy_sentiment_manual"):
                    record["legacy_sentiment_manual"] = previous["legacy_sentiment_manual"]
            payload = json.dumps(record, ensure_ascii=False, default=str)
            cursor = self.connection.cursor()
            if current:
                cursor.execute("UPDATE dbo.annotation_samples SET payload_json = ?, annotation_version = annotation_version + 1, updated_at = SYSUTCDATETIME() WHERE dataset_name = ? AND annotation_key = ? AND annotation_version = ?",
                               (payload, dataset, key, expected_version))
                if getattr(cursor, "rowcount", -1) == 0:
                    raise AnnotationConflictError("Nhãn đã thay đổi. Hãy tải lại trước khi lưu.")
            else:
                cursor.execute("INSERT INTO dbo.annotation_samples (dataset_name, annotation_key, sample_order, payload_json, annotation_version) SELECT ?, ?, COALESCE(MAX(sample_order), -1) + 1, ?, 1 FROM dbo.annotation_samples WHERE dataset_name = ?",
                               (dataset, key, payload, dataset))
            self.connection.commit()
            return {**record, "_annotation_key": key, "_annotation_version": version + 1}
        except Exception:
            self.connection.rollback()
            raise
