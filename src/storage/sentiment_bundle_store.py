"""Share complete, versioned sentiment datasets and model artifacts on SQL."""
from __future__ import annotations

import hashlib
import io
import json
import os
import zipfile
from uuid import uuid4
from pathlib import Path

from src.storage.sql_server_store import SQLServerStore


class SentimentBundleStore(SQLServerStore):
    def ensure_schema(self):
        super().ensure_schema()
        self.connection.cursor().execute("""
            IF OBJECT_ID(N'dbo.sentiment_model_bundles', N'U') IS NULL
            CREATE TABLE dbo.sentiment_model_bundles (
                bundle_id CHAR(64) NOT NULL PRIMARY KEY,
                archive_sha256 CHAR(64) NOT NULL,
                archive_bytes VARBINARY(MAX) NOT NULL,
                manifest_json NVARCHAR(MAX) NOT NULL CHECK (ISJSON(manifest_json)=1),
                is_active BIT NOT NULL DEFAULT 0,
                published_at DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
            )
        """)
        self.connection.commit()

    def publish(self, files: dict[str, bytes], manifest: dict):
        """Publish all files atomically; source labels remain separate from predictions."""
        payload, complete = pack_bundle(files, manifest)
        bundle_id = hashlib.sha256(payload).hexdigest()
        cursor = self.connection.cursor()
        try:
            cursor.execute("SELECT bundle_id FROM dbo.sentiment_model_bundles WITH (UPDLOCK,HOLDLOCK)").fetchall()
            cursor.execute("UPDATE dbo.sentiment_model_bundles SET is_active=0 WHERE is_active=1")
            cursor.execute("SELECT bundle_id FROM dbo.sentiment_model_bundles WHERE bundle_id=?", bundle_id)
            if cursor.fetchone():
                cursor.execute("UPDATE dbo.sentiment_model_bundles SET is_active=1 WHERE bundle_id=?", bundle_id)
            else:
                cursor.execute("INSERT INTO dbo.sentiment_model_bundles (bundle_id,archive_sha256,archive_bytes,manifest_json,is_active) VALUES (?,?,?,?,1)",
                               bundle_id, bundle_id, payload, json.dumps(complete, ensure_ascii=False))
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise
        return bundle_id

    def list_bundles(self, limit: int = 20) -> list[dict]:
        """List shared versions, newest first, without loading their files."""
        try:
            rows = self.connection.cursor().execute(
                """SELECT TOP (?) bundle_id, manifest_json, is_active, published_at
                   FROM dbo.sentiment_model_bundles ORDER BY published_at DESC, bundle_id""", int(limit)).fetchall()
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise
        return [{"bundle_id": str(row[0]), "manifest": json.loads(row[1]), "active": bool(row[2]),
                 "published_at": str(row[3])} for row in rows]

    def activate_bundle(self, bundle_id: str) -> None:
        """Switch reports to a stored version; the previous one stays available."""
        cursor = self.connection.cursor()
        try:
            cursor.execute("SELECT bundle_id FROM dbo.sentiment_model_bundles WITH (UPDLOCK,HOLDLOCK)").fetchall()
            row = cursor.execute(
                "SELECT archive_sha256,archive_bytes,manifest_json FROM dbo.sentiment_model_bundles WHERE bundle_id=?",
                bundle_id).fetchone()
            if row is None:
                raise ValueError("Bản mô hình đã chọn không còn được lưu.")
            manifest = json.loads(row[2])
            if hashlib.sha256(bytes(row[1])).hexdigest() != str(row[0]) or str(row[0]) != bundle_id:
                raise ValueError("Bản mô hình đã chọn bị hỏng nên không thể dùng.")
            if manifest.get("runtime_enabled") is not True or manifest.get("runtime_scope") != "project_dashboard":
                raise ValueError("Bản mô hình đã chọn chưa được duyệt để dùng cho báo cáo.")
            cursor.execute("UPDATE dbo.sentiment_model_bundles SET is_active=0 WHERE is_active=1")
            cursor.execute("UPDATE dbo.sentiment_model_bundles SET is_active=1 WHERE bundle_id=?", bundle_id)
            if cursor.rowcount != 1:
                raise ValueError("Bản mô hình đã chọn vừa thay đổi. Hãy tải lại trang.")
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def active_bundle(self):
        try:
            row = self.connection.cursor().execute(
                "SELECT bundle_id,archive_sha256,archive_bytes,manifest_json FROM dbo.sentiment_model_bundles WHERE is_active=1"
            ).fetchone()
            self.connection.commit()
            if row is None:
                raise ValueError("Chưa có mô hình sentiment được chọn trên SQL Server.")
            return str(row[0]), str(row[1]), bytes(row[2]), json.loads(row[3])
        except Exception:
            self.connection.rollback()
            raise


def pack_bundle(files, manifest):
    complete = {**manifest, "files": {name: hashlib.sha256(value).hexdigest() for name, value in files.items()}}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in files.items():
            if Path(name).name != name or "/" in name or "\\" in name:
                raise ValueError("Tên tệp trong mô hình dùng chung không hợp lệ.")
            archive.writestr(name, payload)
    return stream.getvalue(), complete


def materialize_bundle(root: Path, bundle):
    bundle_id, archive_hash, payload, manifest = bundle
    if hashlib.sha256(payload).hexdigest() != archive_hash or bundle_id != archive_hash:
        raise ValueError("Gói mô hình SQL không khớp mã kiểm tra.")
    target = root / "models/shared" / bundle_id
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        if set(archive.namelist()) != set(manifest["files"]):
            raise ValueError("Danh sách tệp mô hình dùng chung không khớp.")
        for name, expected in manifest["files"].items():
            if Path(name).name != name or "/" in name or "\\" in name:
                raise ValueError("Tên tệp dùng chung không hợp lệ.")
            content = archive.read(name)
            if hashlib.sha256(content).hexdigest() != expected:
                raise ValueError("Tệp mô hình/dữ liệu dùng chung không khớp mã kiểm tra.")
            output = target / name
            if not output.exists() or hashlib.sha256(output.read_bytes()).hexdigest() != expected:
                temporary = output.with_name(f".{name}.{uuid4().hex}.tmp")
                temporary.write_bytes(content)
                os.replace(temporary, output)
    approval = target / "deployment_manifest.json"
    approval_text = json.dumps(manifest, ensure_ascii=False, indent=2)
    if not approval.exists() or approval.read_text(encoding="utf-8") != approval_text:
        temporary = approval.with_name(f".approval.{uuid4().hex}.tmp")
        temporary.write_text(approval_text, encoding="utf-8")
        os.replace(temporary, approval)
    training = target / ("training_data.csv" if "training_data.csv" in manifest["files"] else "training_snapshot.csv")
    test = target / ("test_data.csv" if "test_data.csv" in manifest["files"] else "test_snapshot.csv")
    holdout = root / "data/processed/evaluation/shared" / bundle_id
    holdout.mkdir(parents=True, exist_ok=True)
    for name in ("test_snapshot.csv", "test_report.json", "test.csv"):
        result_path = holdout / name
        if not result_path.exists() and (target / name).exists():
            temporary = result_path.with_name(f".{name}.{uuid4().hex}.tmp")
            temporary.write_bytes((target / name).read_bytes())
            os.replace(temporary, result_path)
    return {"training": training, "test": test, "model_training": target / "training_snapshot.csv", "evaluation": target,
            "model": target / "sentiment_model.joblib", "metadata": target / "sentiment_model_metadata.json",
            "approval": target / "deployment_manifest.json", "holdout": holdout,
            "source_train": training, "source_test": test,
            "bundle_id": bundle_id, "human_confirmed": manifest.get("human_confirmed") is True}
