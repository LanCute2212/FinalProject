"""Replay the P5 checks with the approved BamiBERT deployment enabled."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["BAMIBERT_ENABLED"] = "1"
os.environ["P5_MODEL_VARIANT"] = "C"

from scripts import check_priority5 as p5


OUT = ROOT / "docs/full-check/2026-12-16-priority-5-bamibert"


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--write", action="store_true")
    modes.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs, report = p5.build()
    report = dict(report, model="bamibert_v1", deployment_ready=True,
                  runtime_enabled=True, independent_acceptance=False, used_for_training=False)
    outputs = dict(outputs)
    outputs["summary.json"] = (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        path = OUT / name
        if args.write:
            if not path.exists():
                path.write_bytes(content)
        elif not path.is_file() or path.read_bytes() != content:
            raise SystemExit(f"Missing or different BamiBERT P5 artifact: {path}")
    print("BamiBERT P5 replay", report["audit"]["matched_keys"], "reviews,", len(outputs), "artifacts")
    print("diagnostic", report["diagnostic"])
    print("audit", report["audit"])
    print("independent_acceptance", report["independent_acceptance"])


if __name__ == "__main__":
    main()
