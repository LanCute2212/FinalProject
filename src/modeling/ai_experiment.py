"""Locate and save the AI-assisted run selected by the training/test UI."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from src.modeling.sentiment_evaluation import train_and_save_best_model, write_evaluation_artifacts


DEFAULT_RUN = "ai_assisted_20261209_final"


def ai_experiment_paths(root: Path):
    pointer = root / "data/processed/evaluation/ai_assisted_current.json"
    run_id = json.loads(pointer.read_text(encoding="utf-8"))["run_id"] if pointer.exists() else DEFAULT_RUN
    if not isinstance(run_id, str) or not re.fullmatch(r"ai_assisted_[A-Za-z0-9_]+", run_id):
        raise ValueError("Mã lần huấn luyện AI hỗ trợ không hợp lệ.")
    output = root / "data/processed/evaluation" / run_id
    model_dir = root / "models/experiments" / run_id
    paths = {
        "training": output / "training_snapshot.csv", "evaluation": output,
        "model": model_dir / "sentiment_model.joblib",
        "metadata": model_dir / "sentiment_model_metadata.json",
        "holdout": output / ("holdout_manual_20261209" if run_id == DEFAULT_RUN else "holdout"),
    }
    if not all(paths[name].exists() for name in ("training", "model", "metadata")):
        if pointer.exists():
            raise ValueError("Lần huấn luyện đang chọn thiếu dữ liệu hoặc mô hình; hãy kiểm tra các tệp đã lưu.")
        return None
    return paths


def save_ai_training_run(root: Path, data, evaluation, audit, issues):
    """Save a new run and select it only after all artifacts are complete."""
    run_id = "ai_assisted_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_") + uuid4().hex[:8]
    output = root / "data/processed/evaluation" / run_id
    model_dir = root / "models/experiments" / run_id
    output.mkdir(parents=True, exist_ok=False)
    data.to_csv(output / "training_snapshot.csv", index=False, encoding="utf-8-sig")
    (output / "input_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    metadata = train_and_save_best_model(
        data, evaluation, model_path=model_dir / "sentiment_model.joblib",
        metadata_path=model_dir / "sentiment_model_metadata.json",
        training_dataset_fingerprint=audit["training_dataset_fingerprint"],
        audit_summary=audit, random_state=42, label_source=audit.get("label_source", "ai_assisted"),
    )
    write_evaluation_artifacts(evaluation, output_dir=output, audit_summary=audit, issues=issues)
    (output / "run_manifest.json").write_text(json.dumps({
        "run_id": run_id, "training_samples": len(data), "label_source": metadata.get("label_source", audit.get("label_source", "ai_assisted")),
        "model_sha256": metadata["model_sha256"], "test_labels_used": False,
        "test_previously_evaluated": True, "deployment_ready": False,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    pointer = root / "data/processed/evaluation/ai_assisted_current.json"
    temporary = pointer.with_name(f".{run_id}.tmp")
    temporary.write_text(json.dumps({"run_id": run_id}, indent=2), encoding="utf-8")
    os.replace(temporary, pointer)
    return metadata
