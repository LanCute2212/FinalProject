"""Import versioned ABSA fields without replacing overall labels or source text.

The train and test imports are one transaction.  Their existing membership,
sample order and non-ABSA payload are authoritative; this is a patch, not a
dataset replacement.  CSV export versions protect a teammate's newer edits.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
import unicodedata
from typing import Any

import pandas as pd

from src.storage.annotation_store import AnnotationConflictError, AnnotationStore, _key
from src.storage.sql_server_store import _identifier, _safe_value


ASPECTS = ("quality", "price", "design", "durability", "packaging", "delivery", "service")
POLARITIES = {"positive", "negative", "mixed"}
FINAL_STATES = {"confirmed", "not_present", "no_opinion", "excluded_polarity"}
PENDING_STATES = {"needs_review", "ambiguous"}
ABSA_COLUMNS = (
    "aspect_sentiment", "absa_complete", "absa_annotation_status",
    "absa_guideline_version", "absa_annotator_id", "absa_label_source",
    "absa_annotated_at", "absa_adjudicator_id", "absa_adjudicated_at", "absa_notes",
    *(f"absa_{a}_{suffix}" for a in ASPECTS for suffix in (
        "sentiment", "evidence_positive", "evidence_negative", "status", "notes"
    )),
)
_ABSA_SET = set(ABSA_COLUMNS)
_META_COLUMNS = {"_annotation_key", "_annotation_version", "_annotation_updated_at"}
# SQL Server requires these session options for creating and writing a filtered
# unique index.  Apply to every writer of absa_model_runs, including archives
# created after a model has first been selected for runtime.
_MODEL_INDEX_SET_OPTIONS = """SET ANSI_NULLS ON;
    SET ANSI_PADDING ON;
    SET ANSI_WARNINGS ON;
    SET ARITHABORT ON;
    SET CONCAT_NULL_YIELDS_NULL ON;
    SET QUOTED_IDENTIFIER ON;
    SET NUMERIC_ROUNDABORT OFF;"""


def original_text(record: dict[str, Any]) -> str:
    """Test exports use text; train exports normally include comment_text_raw."""
    for name in ("comment_text_raw", "comment_text", "text"):
        value = record.get(name)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def _cell(value: Any) -> str:
    value = _safe_value(value)
    if value is None:
        return ""
    if isinstance(value, (dict, list, tuple)):
        raise ValueError("Các cột ABSA trong CSV phải là giá trị đơn, không phải JSON lồng.")
    return str(value)


def absa_patch(record: dict[str, Any]) -> dict[str, str]:
    """Validate and return only the 45 known fields, preserving raw evidence."""
    missing = _ABSA_SET - record.keys()
    unknown = {name for name in record if name.startswith("absa_")} - _ABSA_SET
    if missing or unknown:
        raise ValueError(f"Sai bộ cột ABSA; thiếu={sorted(missing)}, không hỗ trợ={sorted(unknown)}.")
    patch = {name: _cell(record[name]) for name in ABSA_COLUMNS}
    flag = patch["absa_complete"].strip().casefold()
    if flag not in {"true", "false"}:
        raise ValueError("absa_complete phải là true hoặc false.")
    patch["absa_complete"] = flag
    if not patch["absa_guideline_version"].strip():
        raise ValueError("Cần phiên bản quy tắc ABSA.")
    details, pending = {}, False
    raw = original_text(record)
    if not raw:
        raise ValueError("Mẫu ABSA phải giữ nguyên văn bình luận nguồn.")
    for aspect in ASPECTS:
        prefix = f"absa_{aspect}_"
        sentiment, status = patch[prefix + "sentiment"], patch[prefix + "status"]
        pos, neg = patch[prefix + "evidence_positive"], patch[prefix + "evidence_negative"]
        if status not in FINAL_STATES | PENDING_STATES:
            raise ValueError(f"Trạng thái ABSA không hợp lệ ở {aspect}: {status!r}.")
        pending |= status in PENDING_STATES
        if status == "confirmed":
            if sentiment not in POLARITIES:
                raise ValueError(f"{aspect} confirmed cần một trong ba cảm xúc.")
            details[aspect] = sentiment
        elif sentiment or pos or neg:
            raise ValueError(f"{aspect} chưa confirmed không được chứa nhãn hoặc bằng chứng cực tính.")
        if sentiment in {"positive", "mixed"} and not pos:
            raise ValueError(f"{aspect} thiếu bằng chứng tích cực.")
        if sentiment in {"negative", "mixed"} and not neg:
            raise ValueError(f"{aspect} thiếu bằng chứng tiêu cực.")
        if (sentiment == "positive" and neg) or (sentiment == "negative" and pos):
            raise ValueError(f"Bằng chứng {aspect} sai cột cực tính.")
        for evidence in (pos, neg):
            if evidence:
                if any(not span or span not in raw for span in evidence.split(" || ")):
                    raise ValueError(f"Bằng chứng {aspect} không phải chuỗi con nguyên văn.")
    summary = {}
    if patch["aspect_sentiment"]:
        for pair in patch["aspect_sentiment"].split(";"):
            match = re.fullmatch(
                r"\s*(quality|price|design|durability|packaging|delivery|service)\s*=\s*(positive|negative|mixed)\s*", pair
            )
            if match is None or match[1] in summary:
                raise ValueError("aspect_sentiment sai cú pháp hoặc lặp khía cạnh.")
            summary[match[1]] = match[2]
    if summary != details:
        raise ValueError("aspect_sentiment không khớp nhãn chi tiết.")
    expected = "needs_review" if pending else "completed"
    if (flag == "false") != pending or patch["absa_annotation_status"] != expected:
        raise ValueError("absa_complete/annotation_status không khớp các phần chưa phân xử.")
    return patch


def _version(value: Any) -> int:
    if isinstance(value, bool):
        raise ValueError("Phiên bản xuất CSV phải là số nguyên dương.")
    text = _cell(value)
    if not text.isdigit() or not 0 < int(text) < 2147483647:
        raise ValueError("Phiên bản xuất CSV phải là số nguyên dương.")
    return int(text)


@dataclass(frozen=True)
class AbsaUpdate:
    dataset: str
    annotation_key: str
    expected_version: int
    sample_order: int
    previous_payload: dict[str, Any]
    merged_payload: dict[str, Any]


def plan_absa_updates(
    current: dict[str, list[dict[str, Any]]],
    incoming: dict[str, pd.DataFrame],
    *, expected_counts: dict[str, int] | None = None,
) -> tuple[list[AbsaUpdate], dict[str, Any]]:
    """Pure planning used by the SQL importer and focused unit tests.

    Current records have `_annotation_key`, `_annotation_version`,
    `_sample_order` and all source payload fields.  No input is mutated.
    Matching ABSA patches are a no-op even when the export is now stale;
    differing patches must match the current SQL version exactly.
    """
    if set(current) != {"train", "test"} or set(incoming) != {"train", "test"}:
        raise ValueError("Cần nhập đồng thời hai tập train và test hiện có.")
    updates, stats, prepared = [], {}, {}
    for dataset in ("train", "test"):
        frame = incoming[dataset]
        if frame.empty or frame.columns.duplicated().any():
            raise ValueError(f"Tập {dataset} rỗng hoặc lặp cột.")
        if expected_counts and len(frame) != expected_counts.get(dataset, len(frame)):
            raise ValueError(f"Tập {dataset} không có số mẫu mong đợi.")
        incoming_by_key = {}
        for row in frame.to_dict("records"):
            identity = _key(row)
            if identity in incoming_by_key:
                raise ValueError(f"Tập {dataset} có mã đánh giá trùng.")
            if _identifier(row.get("_annotation_key")) != identity:
                raise ValueError("Mã chụp SQL không khớp định danh review.")
            expected_version = _version(row.get("_annotation_version"))
            if not _identifier(row.get("product_id")):
                raise ValueError("Mỗi mẫu phải có product_id.")
            patch = absa_patch(row)
            incoming_by_key[identity] = (row, expected_version, patch)
        current_by_key = {r["_annotation_key"]: r for r in current[dataset]}
        if len(current_by_key) != len(current[dataset]) or current_by_key.keys() != incoming_by_key.keys():
            raise AnnotationConflictError(f"Danh sách {dataset} đã thay đổi; không thêm, xóa hoặc chuyển mẫu khi nhập ABSA.")
        changed = 0
        for identity, (row, expected_version, patch) in incoming_by_key.items():
            old = current_by_key[identity]
            if any(_identifier(row.get(c)) != _identifier(old.get(c)) for c in ("platform", "product_id", "review_id")):
                raise AnnotationConflictError("Review đang thuộc định danh/sản phẩm khác; chưa nhập ABSA.")
            if original_text(row) != original_text(old):
                raise AnnotationConflictError("Nguyên văn nguồn đã thay đổi; chưa nhập ABSA.")
            if "text_model" in row and _cell(row["text_model"]) != _cell(old.get("text_model")):
                raise AnnotationConflictError("Nội dung mô hình đã thay đổi; chưa nhập ABSA.")
            # Unknown/non-ABSA incoming values can never overwrite SQL.  SQL
            # retains source types, label_history and overall label provenance.
            payload = {k: v for k, v in old.items() if k not in _META_COLUMNS | {"_sample_order"}}
            if all(payload.get(name) == value for name, value in patch.items()):
                continue
            sql_version = _version(old.get("_annotation_version"))
            if sql_version != expected_version:
                raise AnnotationConflictError(f"Nhãn {dataset}/{row['review_id']} đã được cập nhật; không ghi đè bản mới.")
            updates.append(AbsaUpdate(dataset, identity, sql_version, int(old["_sample_order"]), payload, {**payload, **patch}))
            changed += 1
        stats[dataset] = {
            "samples": len(frame), "updated": changed, "unchanged": len(frame) - changed,
            "completed": sum(p[2]["absa_complete"] == "true" for p in incoming_by_key.values()),
            "pending": sum(p[2]["absa_complete"] == "false" for p in incoming_by_key.values()),
            "confirmed_pairs": sum(p[2][f"absa_{a}_status"] == "confirmed" for p in incoming_by_key.values() for a in ASPECTS),
        }
        prepared[dataset] = [value[0] for value in incoming_by_key.values()]
    # Check the fixed split as well as the exact SQL identity membership.
    for columns in (("platform", "review_id"), ("platform", "product_id")):
        sets = [{tuple(_identifier(r.get(c)) for c in columns) for r in prepared[d]} for d in ("train", "test")]
        if sets[0] & sets[1]:
            raise ValueError("Train và test giao mã/sản phẩm; chưa nhập ABSA.")
    for model_text in (False, True):
        sets = []
        for dataset in ("train", "test"):
            values = set()
            for row in prepared[dataset]:
                value = _cell(row.get("text_model")) if model_text else original_text(row)
                value = re.sub(r"\s+", " ", unicodedata.normalize("NFC", value).casefold()).strip()
                if value:
                    values.add(value)
            sets.append(values)
        if sets[0] & sets[1]:
            raise ValueError("Train và test giao nội dung chuẩn hóa; chưa nhập ABSA.")
    return updates, stats


def _view_statements() -> list[str]:
    # All identifiers/JSON paths below come from a fixed module constant,
    # never from a CSV or a caller-supplied SQL identifier.
    projected = [
        "platform NVARCHAR(32) '$.platform'", "product_id NVARCHAR(128) '$.product_id'",
        "review_id NVARCHAR(128) '$.review_id'", "product_name NVARCHAR(1000) '$.product_name'",
        "comment_text_raw NVARCHAR(MAX) '$.comment_text_raw'", "comment_text NVARCHAR(MAX) '$.comment_text'",
        "[text] NVARCHAR(MAX) '$.text'", "text_model NVARCHAR(MAX) '$.text_model'",
        *(f"[{name}] NVARCHAR(MAX) '$.{name}'" for name in ABSA_COLUMNS),
    ]
    select_absa = ",\n                ".join(f"p.[{name}]" for name in ABSA_COLUMNS)
    statements = []
    for view, dataset in (("absa_training_data", "train"), ("absa_test_data", "test")):
        statements.append(f"""CREATE OR ALTER VIEW dbo.{view} AS
            SELECT a.dataset_name, a.annotation_key, a.sample_order,
                p.platform, p.product_id, p.review_id, p.product_name,
                COALESCE(NULLIF(p.comment_text_raw, N''), NULLIF(p.comment_text, N''), p.[text]) AS [text],
                p.text_model, {select_absa},
                a.annotation_version, a.updated_at, a.payload_json
            FROM dbo.annotation_samples a
            CROSS APPLY OPENJSON(a.payload_json) WITH ({', '.join(projected)}) p
            WHERE a.dataset_name = N'{dataset}' AND p.absa_guideline_version IS NOT NULL""")
    values = ",\n                ".join(
        f"(N'{a}', p.absa_{a}_sentiment, p.absa_{a}_status, p.absa_{a}_evidence_positive, p.absa_{a}_evidence_negative, p.absa_{a}_notes)"
        for a in ASPECTS
    )
    statements.append(f"""CREATE OR ALTER VIEW dbo.absa_aspect_labels AS
        SELECT p.dataset_name, p.annotation_key, p.sample_order, p.platform, p.product_id,
            p.review_id, p.product_name, p.[text], p.absa_complete, p.absa_annotation_status,
            p.absa_guideline_version, p.annotation_version, p.updated_at,
            v.aspect, v.sentiment, v.[status], v.evidence_positive, v.evidence_negative, v.notes
        FROM (SELECT * FROM dbo.absa_training_data UNION ALL SELECT * FROM dbo.absa_test_data) p
        CROSS APPLY (VALUES {values}) v(aspect, sentiment, [status], evidence_positive, evidence_negative, notes)""")
    return statements


def _model_run_id(run_id: str) -> str:
    if not isinstance(run_id, str) or re.fullmatch(r"[0-9a-f]{64}", run_id) is None:
        raise ValueError("Cần chọn đúng run_id SHA-256 của một mô hình ABSA đã lưu.")
    return run_id


def _model_record(row, *, include_bytes: bool) -> dict[str, Any]:
    metadata, report = json.loads(row[2]), json.loads(row[3])
    if not isinstance(metadata, dict) or not isinstance(report, dict):
        raise ValueError("Metadata/báo cáo mô hình ABSA đã lưu không phải JSON object.")
    result = {
        "run_id": str(row[0]).strip(), "model_sha256": str(row[1]).strip(),
        "metadata": metadata, "report": report, "runtime_enabled": bool(row[4]),
        "created_at": row[5].isoformat() if hasattr(row[5], "isoformat") else str(row[5]),
    }
    _model_run_id(result["run_id"])
    if result["run_id"] != result["model_sha256"]:
        raise ValueError("Định danh và SHA-256 mô hình ABSA đã lưu không khớp.")
    if include_bytes:
        payload = bytes(row[6])
        if hashlib.sha256(payload).hexdigest() != result["model_sha256"]:
            raise ValueError("Bytes mô hình ABSA không khớp SHA-256 đã lưu.")
        result["model_bytes"] = payload
    return result


class AbsaAnnotationStore(AnnotationStore):
    """ABSA patches share annotation versions but leave the overall task intact."""

    def ensure_schema(self):
        super().ensure_schema()
        try:
            self._ensure_absa_views()
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def _ensure_absa_views(self):
        cursor = self.connection.cursor()
        for definition in _view_statements():
            cursor.execute(definition)

    def _load_import_rows(self):
        cursor = self.connection.cursor()
        cursor.execute("""SELECT dataset_name, annotation_key, sample_order, payload_json, annotation_version
            FROM dbo.annotation_samples WITH (UPDLOCK, HOLDLOCK)
            WHERE dataset_name IN (?, ?) ORDER BY dataset_name, sample_order, annotation_key""", "train", "test")
        current = {"train": [], "test": []}
        for dataset, identity, order, payload, version in cursor.fetchall():
            record = json.loads(payload)
            record.update(_annotation_key=identity, _annotation_version=int(version), _sample_order=int(order))
            current[dataset].append(record)
        return current

    def import_absa(
        self, train_frame: pd.DataFrame, test_frame: pd.DataFrame, *, reason: str,
        expected_counts: dict[str, int] | None = None,
    ) -> dict[str, Any]:
        """Merge both annotated exports in one transaction, with pre-import backup.

        Keep `_annotation_key` and `_annotation_version` from the blank export.
        Blank ABSA annotator/source metadata are retained as blank; authorization
        to import is not evidence of an independent human annotation process.
        """
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Cần lý do nhập ABSA để lưu lịch sử.")
        try:
            self._lock_splits()
            updates, stats = plan_absa_updates(
                self._load_import_rows(), {"train": train_frame, "test": test_frame}, expected_counts=expected_counts
            )
            cursor = self.connection.cursor()
            changed_datasets = sorted({item.dataset for item in updates})
            for dataset in changed_datasets:
                cursor.execute("""INSERT INTO dbo.annotation_dataset_revisions (dataset_name, snapshot_json, reason)
                    SELECT ?, (SELECT dataset_name, annotation_key, sample_order, payload_json,
                        annotation_version, updated_at FROM dbo.annotation_samples
                        WHERE dataset_name = ? ORDER BY sample_order, annotation_key FOR JSON PATH), ?""",
                    dataset, dataset, reason.strip())
            for update in updates:
                cursor.execute("""UPDATE dbo.annotation_samples
                    SET payload_json = ?, annotation_version = annotation_version + 1,
                        updated_at = SYSUTCDATETIME()
                    WHERE dataset_name = ? AND annotation_key = ? AND annotation_version = ?""",
                    json.dumps(update.merged_payload, ensure_ascii=False, default=str),
                    update.dataset, update.annotation_key, update.expected_version)
                if cursor.rowcount != 1:
                    raise AnnotationConflictError("Nhãn đã thay đổi trong lúc nhập; hoàn tác cả train và test.")
            self._ensure_absa_views()
            self.connection.commit()
            return {"datasets": stats, "updated": len(updates), "archived_datasets": changed_datasets,
                    "source_fields_changed": False, "membership_changed": False}
        except Exception:
            self.connection.rollback()
            raise

    def load_absa_bundle(self) -> dict[str, pd.DataFrame]:
        """Read the authoritative ABSA rows, retaining optimistic-lock metadata."""
        try:
            rows = self._load_import_rows()
            frames = {}
            for dataset, records in rows.items():
                result = []
                for row in records:
                    if row.get("absa_guideline_version"):
                        record = dict(row)
                        record.pop("_sample_order", None)
                        result.append(record)
                frames[dataset] = pd.DataFrame(result)
            self.connection.commit()
            return frames
        except Exception:
            self.connection.rollback()
            raise

    def _model_table_exists(self, cursor) -> bool:
        cursor.execute("SELECT OBJECT_ID(N'dbo.absa_model_runs', N'U')")
        row = cursor.fetchone()
        return row is not None and row[0] is not None

    def list_model_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        """List saved experiments with metadata/report, without loading blobs.

        Read methods do not create tables or select an active model.  The
        caller can construct this store with initialize=False for read-only UI.
        """
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("Số mô hình ABSA cần lấy phải từ 1 đến 200.")
        try:
            cursor = self.connection.cursor()
            if not self._model_table_exists(cursor):
                self.connection.commit()
                return []
            cursor.execute("""SELECT TOP (?) run_id, model_sha256, metadata_json, report_json,
                runtime_enabled, created_at FROM dbo.absa_model_runs
                ORDER BY created_at DESC, run_id DESC""", limit)
            results = [_model_record(row, include_bytes=False) for row in cursor.fetchall()]
            self.connection.commit()
            return results
        except Exception:
            self.connection.rollback()
            raise

    def latest_model_run(self) -> dict[str, Any] | None:
        """Return metadata/report of the latest saved run; do not activate it."""
        rows = self.list_model_runs(limit=1)
        return rows[0] if rows else None

    def get_model_run(self, run_id: str) -> dict[str, Any] | None:
        """Load one exact artifact and check its bytes against the stored hash."""
        run_id = _model_run_id(run_id)
        try:
            cursor = self.connection.cursor()
            if not self._model_table_exists(cursor):
                self.connection.commit()
                return None
            cursor.execute("""SELECT run_id, model_sha256, metadata_json, report_json,
                runtime_enabled, created_at, model_bytes
                FROM dbo.absa_model_runs WHERE run_id = ?""", run_id)
            row = cursor.fetchone()
            result = None if row is None else _model_record(row, include_bytes=True)
            self.connection.commit()
            return result
        except Exception:
            self.connection.rollback()
            raise

    def active_model_run(self, *, include_model: bool = True) -> dict[str, Any] | None:
        """Load the explicitly selected runtime artifact, never latest as fallback."""
        if not isinstance(include_model, bool):
            raise ValueError("include_model phải là boolean.")
        try:
            cursor = self.connection.cursor()
            if not self._model_table_exists(cursor):
                self.connection.commit()
                return None
            blob = ", model_bytes" if include_model else ""
            cursor.execute(f"""SELECT TOP (2) run_id, model_sha256, metadata_json, report_json,
                runtime_enabled, created_at{blob} FROM dbo.absa_model_runs
                WHERE runtime_enabled = 1 ORDER BY created_at DESC, run_id DESC""")
            rows = cursor.fetchall()
            if len(rows) > 1:
                raise AnnotationConflictError("Có nhiều mô hình ABSA đang bật; không tự chọn mô hình thay thế.")
            result = _model_record(rows[0], include_bytes=include_model) if rows else None
            self.connection.commit()
            return result
        except Exception:
            self.connection.rollback()
            raise

    def _select_runtime(self, run_id: str | None, *, reason: str) -> dict[str, Any]:
        if run_id is not None:
            run_id = _model_run_id(run_id)
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Cần lý do chọn hoặc tắt mô hình ABSA để giữ lịch sử.")
        try:
            cursor = self.connection.cursor()
            if not self._model_table_exists(cursor):
                raise ValueError("Chưa có mô hình ABSA được lưu; chưa thể chọn chạy.")
            # Serialize explicit runtime choices across machines, including the
            # first selection when no enabled row exists yet.
            cursor.execute("""DECLARE @lock_result INT;
                EXEC @lock_result = sys.sp_getapplock
                    @Resource = N'customer_voice_absa_runtime_model', @LockMode = N'Exclusive',
                    @LockOwner = N'Transaction', @LockTimeout = 10000;
                SELECT @lock_result""")
            lock_result = cursor.fetchone()
            if lock_result is None or int(lock_result[0]) < 0:
                raise AnnotationConflictError("Không khóa được lựa chọn ABSA; thử tải lại sau.")
            cursor.execute("""SELECT run_id, model_sha256, metadata_json, report_json,
                runtime_enabled, created_at, model_bytes
                FROM dbo.absa_model_runs WITH (UPDLOCK, HOLDLOCK)
                WHERE run_id = ? OR runtime_enabled = 1 ORDER BY run_id""", run_id)
            records = [_model_record(row, include_bytes=True) for row in cursor.fetchall()]
            enabled = [record for record in records if record["runtime_enabled"]]
            if len(enabled) > 1:
                raise AnnotationConflictError("Có nhiều mô hình ABSA đang bật; không thay đổi trạng thái không nhất quán.")
            chosen = next((record for record in records if record["run_id"] == run_id), None)
            if run_id is not None and chosen is None:
                raise ValueError("Mô hình ABSA được chọn không tồn tại; giữ lựa chọn hiện tại.")
            previous = enabled[0]["run_id"] if enabled else None
            changed = previous != run_id
            if changed:
                cursor.execute(_MODEL_INDEX_SET_OPTIONS)
                cursor.execute("""IF OBJECT_ID(N'dbo.absa_model_selections', N'U') IS NULL
                    CREATE TABLE dbo.absa_model_selections (
                        selection_id BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
                        previous_run_id CHAR(64) NULL,
                        selected_run_id CHAR(64) NULL,
                        reason NVARCHAR(MAX) NOT NULL,
                        selected_at DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
                    )""")
                # The application lock serializes our choices; the filtered
                # unique index also enforces the invariant for other SQL writers.
                cursor.execute("""IF NOT EXISTS (SELECT 1 FROM sys.indexes
                    WHERE object_id = OBJECT_ID(N'dbo.absa_model_runs')
                        AND name = N'UX_absa_model_runs_one_active')
                    CREATE UNIQUE INDEX UX_absa_model_runs_one_active
                        ON dbo.absa_model_runs(runtime_enabled) WHERE runtime_enabled = 1""")
                cursor.execute("UPDATE dbo.absa_model_runs SET runtime_enabled = 0 WHERE runtime_enabled = 1")
                if run_id is not None:
                    cursor.execute("UPDATE dbo.absa_model_runs SET runtime_enabled = 1 WHERE run_id = ?", run_id)
                    if cursor.rowcount != 1:
                        raise AnnotationConflictError("Mô hình ABSA đã thay đổi; hoàn tác lựa chọn.")
                cursor.execute("""INSERT INTO dbo.absa_model_selections
                    (previous_run_id, selected_run_id, reason) VALUES (?, ?, ?)""",
                    previous, run_id, reason.strip())
            self.connection.commit()
            return {"run_id": run_id, "previous_run_id": previous, "changed": changed,
                    "runtime_enabled": run_id is not None}
        except Exception:
            self.connection.rollback()
            raise

    def select_active_model_run(self, run_id: str, *, reason: str) -> dict[str, Any]:
        """Select a saved run atomically; selecting an older run reverses a choice."""
        _model_run_id(run_id)
        return self._select_runtime(run_id, reason=reason)

    def disable_active_model(self, *, reason: str) -> dict[str, Any]:
        """Turn learned ABSA off explicitly, recording the previous model for reversal."""
        return self._select_runtime(None, reason=reason)

    def archive_model_run(
        self, run_id: str, model_bytes: bytes, metadata: dict[str, Any], report: dict[str, Any],
    ) -> dict[str, Any]:
        """Share an immutable baseline artifact without enabling dashboard use.

        ``run_id`` is the SHA-256 of the exact serialized model bytes.  Metadata
        and report include the caller's source fingerprints and evaluation
        masks; an existing run cannot be silently relabeled with new results.
        Only the top-level metadata creation timestamp is ignored when checking
        an otherwise identical rerun; the original SQL metadata stays intact.
        """
        if not isinstance(model_bytes, bytes) or not model_bytes:
            raise ValueError("Cần bytes của mô hình đã huấn luyện.")
        digest = hashlib.sha256(model_bytes).hexdigest()
        if not isinstance(run_id, str) or run_id != digest:
            raise ValueError("run_id phải là SHA-256 của đúng bytes mô hình.")
        if not isinstance(metadata, dict) or not isinstance(report, dict):
            raise ValueError("Metadata và báo cáo mô hình phải là JSON object.")
        safe_metadata, safe_report = _safe_value(metadata), _safe_value(report)
        metadata_json = json.dumps(safe_metadata, ensure_ascii=False, sort_keys=True, allow_nan=False)
        report_json = json.dumps(safe_report, ensure_ascii=False, sort_keys=True, allow_nan=False)
        try:
            cursor = self.connection.cursor()
            cursor.execute(_MODEL_INDEX_SET_OPTIONS)
            cursor.execute("""IF OBJECT_ID(N'dbo.absa_model_runs', N'U') IS NULL
                CREATE TABLE dbo.absa_model_runs (
                    run_id CHAR(64) NOT NULL PRIMARY KEY,
                    model_sha256 CHAR(64) NOT NULL,
                    model_bytes VARBINARY(MAX) NOT NULL,
                    metadata_json NVARCHAR(MAX) NOT NULL CHECK (ISJSON(metadata_json) = 1),
                    report_json NVARCHAR(MAX) NOT NULL CHECK (ISJSON(report_json) = 1),
                    runtime_enabled BIT NOT NULL DEFAULT 0,
                    created_at DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
                )""")
            cursor.execute("""SELECT model_sha256, metadata_json, report_json, runtime_enabled
                FROM dbo.absa_model_runs WITH (UPDLOCK, HOLDLOCK) WHERE run_id = ?""", run_id)
            existing = cursor.fetchone()
            if existing is not None:
                original_metadata = json.loads(existing[1])
                # A deterministic training rerun produces the same artifact but
                # a new wall-clock creation time.  That incidental value is not
                # part of experiment identity; every other field still is.
                comparable_metadata = {k: v for k, v in safe_metadata.items() if k != "created_at"}
                comparable_original = (
                    {k: v for k, v in original_metadata.items() if k != "created_at"}
                    if isinstance(original_metadata, dict) else None
                )
                if (str(existing[0]).strip() != digest
                        or comparable_original != comparable_metadata
                        or json.loads(existing[2]) != safe_report):
                    raise AnnotationConflictError("Lần chạy ABSA đã có kết quả khác; không ghi đè mô hình/báo cáo.")
                runtime_enabled = bool(existing[3])
                original_created_at = original_metadata.get("created_at")
                inserted = False
            else:
                cursor.execute("""INSERT INTO dbo.absa_model_runs
                    (run_id, model_sha256, model_bytes, metadata_json, report_json, runtime_enabled)
                    VALUES (?, ?, ?, ?, ?, 0)""",
                    run_id, digest, model_bytes, metadata_json, report_json)
                runtime_enabled, inserted = False, True
                original_created_at = safe_metadata.get("created_at")
            self.connection.commit()
            return {"run_id": run_id, "model_sha256": digest, "inserted": inserted,
                    "reused_existing": not inserted, "original_created_at": original_created_at,
                    "runtime_enabled": runtime_enabled}
        except Exception:
            self.connection.rollback()
            raise
