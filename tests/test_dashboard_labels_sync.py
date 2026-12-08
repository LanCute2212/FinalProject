import unittest
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

import app
from src.storage.sql_server_store import ManualLabelConflictError


LABELING_SCRIPT = '''
import pandas as pd
import app
view = pd.DataFrame([
    {"review_id": "r1", "platform": "tiki", "product_name": "Product A", "category": "Test", "rating": 5, "comment_text_raw": "Giao hàng nhanh, sản phẩm tốt", "is_valid_for_analysis": True},
    {"review_id": "r2", "platform": "tiki", "product_name": "Product B", "category": "Test", "rating": 1, "comment_text_raw": "Sản phẩm hỏng không sử dụng được", "is_valid_for_analysis": True},
])
app.render_research_labeling(view, {"quality": ["sản phẩm"], "delivery": ["giao hàng"]})
'''


def label(review_id="r1", revision=1):
    return {
        "review_id": review_id, "platform": "tiki", "product_name": "Product A",
        "category": "Test", "rating": 5, "text": "Giao hàng nhanh, sản phẩm tốt",
        "text_model": "giao_hàng nhanh sản_phẩm tốt", "sentiment_manual": "Tích cực",
        "aspects_manual": "quality", "sentiment_source": "manual",
        "labelled_at": "2026-12-06 09:00:00", "annotated_at": "2026-12-06 09:00:00",
        "revision": revision,
    }


class DashboardSharedLabelTests(unittest.TestCase):
    def test_rerun_fetches_labels_from_other_session(self):
        rows = []

        def load():
            return pd.DataFrame(rows, columns=app.MANUAL_LABEL_COLUMNS + ["revision"])

        with patch("app.load_manual_labels", side_effect=load):
            page = AppTest.from_string(LABELING_SCRIPT).run(timeout=30)
            self.assertFalse(page.exception)
            self.assertEqual(len(page.selectbox[0].options), 2)
            rows.append(label())
            page.run(timeout=30)
            self.assertFalse(page.exception)
            self.assertEqual(len(page.selectbox[0].options), 1)
            self.assertIn("r2", str(page.selectbox[0].value))

    def test_submit_uses_displayed_revision_after_remote_edit(self):
        rows = [label(revision=1)]

        def load():
            return pd.DataFrame(rows)

        with patch("app.load_manual_labels", side_effect=load), patch(
            "app.save_shared_label", side_effect=ManualLabelConflictError("tiki", "r1", 2)
        ) as save:
            page = AppTest.from_string(LABELING_SCRIPT).run(timeout=30)
            page.checkbox(key="show_labeled_manual_reviews").check().run(timeout=30)
            self.assertFalse(page.exception)
            self.assertEqual(page.session_state["manual_label_form_snapshot"]["revision"], 1)
            rows[0] = label(revision=2)
            submit = next(button for button in page.button if button.label == "Cập nhật nhãn")
            submit.click().run(timeout=30)
            self.assertFalse(page.exception)
            save.assert_called_once()
            self.assertEqual(save.call_args.kwargs["expected_revision"], 1)
            self.assertTrue(any("Người khác vừa" in error.value for error in page.error))
            self.assertEqual(rows[0]["revision"], 2)

    def test_database_error_does_not_show_stale_csv_as_current_labels(self):
        with patch("app.load_manual_labels", side_effect=ConnectionError("SQL unavailable")):
            page = AppTest.from_string(LABELING_SCRIPT).run(timeout=30)
            self.assertFalse(page.exception)
            self.assertTrue(any("Không tải được nhãn" in error.value for error in page.error))
            self.assertEqual(len(page.selectbox), 0)


if __name__ == "__main__":
    unittest.main()
