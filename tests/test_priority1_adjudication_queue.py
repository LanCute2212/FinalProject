from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from scripts import build_priority1_adjudication_queue as queue_builder


class PriorityOneQueueSafetyTests(unittest.TestCase):
    def _snapshot(self, output_dir: Path):
        output_dir.mkdir(parents=True, exist_ok=True)
        for name in (queue_builder.QUEUE_NAME, queue_builder.BATCH_NAME):
            (output_dir / name).write_text(
                "case_uid,annotator_1_overall,final_status\ncase-1,,pending\n",
                encoding="utf-8",
            )
        (output_dir / queue_builder.CROSSWALK_NAME).write_text("case_uid\ncase-1\n", encoding="utf-8")
        queue = pd.DataFrame({
            "case_uid": ["case-1"], "annotator_1_overall": [""],
            "final_status": ["pending"],
        })
        frames = {
            queue_builder.QUEUE_NAME: queue,
            queue_builder.BATCH_NAME: queue.copy(),
            queue_builder.CROSSWALK_NAME: pd.DataFrame({"case_uid": ["case-1"]}),
        }
        manifest = {
            "output_sha256": {
                name: queue_builder.sha256(output_dir / name)
                for name in (queue_builder.QUEUE_NAME, queue_builder.BATCH_NAME, queue_builder.CROSSWALK_NAME)
            }
        }
        (output_dir / queue_builder.MANIFEST_NAME).write_text("{}", encoding="utf-8")
        return manifest, frames

    def test_pending_workflow_status_is_not_mistaken_for_a_label(self):
        frame = pd.DataFrame({
            "annotator_1_overall": [""], "final_status": ["pending"],
            "queue_status": ["pending"],
        })
        self.assertFalse(queue_builder._has_annotation_values(frame))
        frame.loc[0, "annotator_1_overall"] = "positive"
        self.assertTrue(queue_builder._has_annotation_values(frame))

    def test_final_status_transition_counts_as_work(self):
        frame = pd.DataFrame({
            "annotator_1_overall": [""], "final_status": ["adjudicated"],
        })
        self.assertTrue(queue_builder._has_annotation_values(frame))

    def test_rebuild_allows_only_unchanged_unannotated_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            output_dir = Path(directory)
            manifest, frames = self._snapshot(output_dir)
            with (patch.object(queue_builder, "OUTPUT_DIR", output_dir),
                  patch.object(queue_builder, "_load_outputs", return_value=(manifest, frames))):
                queue_builder.ensure_safe_to_rebuild()

    def test_rebuild_refuses_to_erase_annotations(self):
        with tempfile.TemporaryDirectory() as directory:
            output_dir = Path(directory)
            manifest, frames = self._snapshot(output_dir)
            frames[queue_builder.QUEUE_NAME].loc[0, "annotator_1_overall"] = "positive"
            with (patch.object(queue_builder, "OUTPUT_DIR", output_dir),
                  patch.object(queue_builder, "_load_outputs", return_value=(manifest, frames))):
                with self.assertRaisesRegex(SystemExit, "Không ghi đè"):
                    queue_builder.ensure_safe_to_rebuild()

    def test_rebuild_refuses_manually_changed_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output_dir = Path(directory)
            manifest, frames = self._snapshot(output_dir)
            with (patch.object(queue_builder, "OUTPUT_DIR", output_dir),
                  patch.object(queue_builder, "_load_outputs", return_value=(manifest, frames))):
                (output_dir / queue_builder.BATCH_NAME).write_text("changed", encoding="utf-8")
                with self.assertRaisesRegex(SystemExit, "đã được sửa"):
                    queue_builder.ensure_safe_to_rebuild()


if __name__ == "__main__":
    unittest.main()
