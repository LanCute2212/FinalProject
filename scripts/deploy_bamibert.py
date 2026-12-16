"""Create and verify the local BamiBERT production deployment manifest."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_bamibert import FILES, MODEL_ID, REVISION, WEIGHTS_SHA256


MODEL_DIR = ROOT / "models" / "bamibert"
RUN_DIR = ROOT / "checkpoints" / "priority3" / "bami_v1"
MANIFEST = MODEL_DIR / "deployment_manifest.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    run = json.loads((RUN_DIR / "run.json").read_text(encoding="utf8"))
    previous = {}
    if MANIFEST.is_file():
        previous = json.loads(MANIFEST.read_text(encoding="utf8"))
    if run.get("activated") is not False or run.get("validation_replay") is not True:
        raise ValueError("Checkpoint P3 không ở trạng thái đã kiểm tra.")
    if sha(MODEL_DIR / "model.safetensors") != WEIGHTS_SHA256:
        raise ValueError("Encoder BamiBERT không khớp SHA-256 đã ghim.")
    return {
        "schema_version": 1,
        "model_type": "bamibert_review_network",
        "run": "bami_v1",
        "runtime_scope": "project_dashboard",
        "deployment_ready": True,
        "runtime_enabled": True,
        "activated_at": previous.get("activated_at") or datetime.now(timezone.utc).isoformat(),
        "rollback": "BAMIBERT_ENABLED=false restores the selected SQL baseline bundle",
        "base_model_id": MODEL_ID,
        "base_revision": REVISION,
        "base_files": {name: sha(MODEL_DIR / name) for name in FILES},
        "checkpoint_sha256": sha(RUN_DIR / "best.pt"),
        "settings": run["settings"],
        "best": run["best"],
        "labels": run["labels"],
        "aspects": run["aspects"],
        "input": "raw_review",
        "validation_replay": True,
        "source_run_sha256": sha(RUN_DIR / "run.json"),
        "p3_summary_sha256": sha(ROOT / "docs/full-check/2026-12-15-priority-3/results/summary.json"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Write the approved local manifest")
    args = parser.parse_args()
    manifest = build()
    encoded = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf8")
    if args.write:
        MANIFEST.write_bytes(encoded)
        print("Wrote", MANIFEST)
    elif not MANIFEST.is_file() or MANIFEST.read_bytes() != encoded:
        raise SystemExit("Manifest absent or different. Run with --write after reviewing the checkpoint.")
    print(json.dumps({k: manifest[k] for k in ("run", "deployment_ready", "runtime_enabled", "checkpoint_sha256")}, indent=2))


if __name__ == "__main__":
    main()
