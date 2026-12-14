from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from scripts import check_priority1_adjudication as checker


class PriorityOneAdjudicationCheckTests(unittest.TestCase):
    def test_user_review_cases_remain_unlabeled_and_are_reported(self):
        rows = []
        for case_uid, text in (
            ("068bca3c78d929e5", "to"),
            ("d4a13c7e67f3aea2", "sữa rửa mặt ổn, mùi hơi kho"),
        ):
            row = {
                "case_uid": case_uid,
                "source_context": "product context",
                "text": text,
                "final_status": "needs_review",
                "final_overall": "",
                "final_aspects_json": "",
            }
            for aspect in checker.ASPECTS:
                row[f"final_{aspect}_status"] = "ambiguous" if aspect == "quality" else "not_present"
                row[f"final_{aspect}_sentiment"] = ""
                row[f"final_{aspect}_evidence_positive"] = ""
                row[f"final_{aspect}_evidence_negative"] = ""
            rows.append(row)
        master = pd.DataFrame(rows)
        blind = master[["case_uid", "source_context", "text", *[
            column for column in master.columns if column not in {"case_uid", "source_context", "text"}
        ]]].copy()
        crosswalk = pd.DataFrame({
            "case_uid": [row["case_uid"] for row in rows],
            "audit_uid": ["1", "2"],
            "overlaps_test_review_id": ["False", "False"],
            "overlaps_test_product": ["False", "False"],
            "overlaps_test_text": ["False", "False"],
            "overlaps_train_review_id": ["False", "False"],
            "overlaps_train_product": ["False", "False"],
            "overlaps_train_text": ["False", "False"],
        })
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            master_path, blind_path, crosswalk_path = root / "master.csv", root / "blind.csv", root / "crosswalk.csv"
            master.to_csv(master_path, index=False)
            blind.to_csv(blind_path, index=False)
            crosswalk.to_csv(crosswalk_path, index=False)
            with (
                patch.object(checker, "MASTER_PATH", master_path),
                patch.object(checker, "BLIND_PATH", blind_path),
                patch.object(checker, "CROSSWALK_PATH", crosswalk_path),
            ):
                result = checker.validate()
        self.assertEqual(result["evidence_and_status_check"], "passed")
        self.assertEqual(len(result["user_review_required"]), 2)
        self.assertTrue(all(item["final_sentiments_and_evidence_blank"] for item in result["user_review_required"]))


if __name__ == "__main__":
    unittest.main()
