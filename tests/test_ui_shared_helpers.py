"""Small shared helpers: one run per click, readable errors, search and safe exports."""
import io
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from ui import jobs
from ui.language import likely_foreign
from ui.messages import reader_message
from ui.presentation import format_time, review_csv_bytes, spreadsheet_safe, version_label


class JobTests(unittest.TestCase):
    def setUp(self):
        self.state = {}
        replacement = patch.object(jobs, "st", SimpleNamespace(session_state=self.state))
        replacement.start()
        self.addCleanup(replacement.stop)

    def test_repeated_clicks_run_the_work_once(self):
        runs = []
        jobs.request("training")
        identifier = self.state["training_request"]
        jobs.request("training")
        self.assertEqual(self.state["training_request"], identifier)
        job = jobs.run_requested("training", lambda: runs.append(1) or "saved")
        self.assertEqual((job.value, job.error, runs), ("saved", None, [1]))
        # A second click made during the work is delivered just after it ended.
        jobs.request("training")
        self.assertFalse(jobs.requested("training"))
        self.assertIsNone(jobs.run_requested("training", lambda: runs.append(2)))
        self.assertEqual(runs, [1])

    def test_interrupted_page_gets_the_finished_result_and_later_click_runs_again(self):
        runs = []
        jobs.request("training")
        request = self.state["training_request"]
        jobs.run_requested("training", lambda: runs.append(1) or len(runs))
        # The page was cut off before it could note that the request was served.
        self.state["training_request"] = request
        self.assertEqual(jobs.run_requested("training", lambda: runs.append(1) or len(runs)).value, 1)
        with patch.object(jobs.time, "monotonic", return_value=jobs.time.monotonic() + 60):
            jobs.request("training")
            self.assertEqual(jobs.run_requested("training", lambda: runs.append(1) or len(runs)).value, 2)

    def test_failure_is_returned_and_not_retried_by_the_same_click(self):
        def fail():
            raise RuntimeError("fixture")
        jobs.request("training")
        with self.assertLogs(jobs.logger, "ERROR"):
            job = jobs.run_requested("training", fail)
        self.assertIsInstance(job.error, RuntimeError)
        self.assertFalse(jobs.requested("training"))


class MessageTests(unittest.TestCase):
    def test_only_sentences_written_for_people_are_shown(self):
        self.assertEqual(reader_message(ValueError("Hãy chọn nhãn trước."), "x"), "Hãy chọn nhãn trước.")
        for error in (
            FileNotFoundError(2, "No such file", r"E:\Đồ án\users.json"),
            ValueError("could not convert string to float: 'abc'"),
            ValueError(r"Không đọc được E:\Đồ án\models\a.joblib"),
            ValueError("Lỗi [Microsoft][ODBC Driver 17] tại máy chủ"),
            UnicodeDecodeError("utf-8", b"x", 0, 1, "không đọc được"),
            KeyError("nhãn"),
        ):
            with self.subTest(error=repr(error)):
                self.assertEqual(reader_message(error, "Hãy thử lại."), "Hãy thử lại.")

    def test_saved_versions_are_named_by_time_and_score(self):
        self.assertEqual(format_time("2026-12-11T13:44:18.527000"), "20:44 11/12/2026")
        self.assertEqual(format_time("2026-12-11"), "11/12/2026")
        self.assertEqual(format_time(None), "chưa rõ thời gian")
        self.assertEqual(version_label("2026-12-11T13:44:18", 0.628, "755f534adb24", True, measure="F1"),
                         "Bản 20:44 11/12/2026 · F1 62,8% · mã 755f534a · đang dùng")


class ForeignTextTests(unittest.TestCase):
    def test_foreign_reviews_are_recognised_and_vietnamese_ones_are_not(self):
        for text in ("The product is broken", "Very good product, fast delivery", "非常好", "좋은 제품"):
            self.assertTrue(likely_foreign(text), text)
        for text in ("Hàng ok, good", "sp ok good quality nha", "sach dep, giao hang nhanh", "ok", "", None,
                     "sách chất lượng tốt 喜洋洋喜洋洋喜洋洋喜洋洋喜洋洋喜洋洋"):
            self.assertFalse(likely_foreign(text), text)


class SearchTests(unittest.TestCase):
    def test_search_ignores_spacing_case_and_missing_accents(self):
        from app import search_mask

        texts = pd.Series(["Giao hàng  nhanh", "giao hang cham", "GIAO\nHÀNG đúng hẹn", "Đóng gói đẹp", None], index=[9, 4, 7, 1, 2])
        self.assertEqual(search_mask(texts, "  giao   hang ").tolist(), [True, True, True, False, False])
        self.assertEqual(search_mask(texts, "giao hàng").tolist(), [True, False, True, False, False])
        self.assertEqual(search_mask(texts, "dong goi").tolist(), [False, False, False, True, False])
        self.assertEqual(search_mask(texts, "a.*b").tolist(), [False] * 5)
        self.assertTrue(search_mask(texts, "   ").all())
        self.assertEqual(search_mask(texts, "giao").index.tolist(), texts.index.tolist())


class ExportTests(unittest.TestCase):
    def test_customer_text_cannot_run_as_a_formula(self):
        texts = ["=HYPERLINK(\"http://x\")", "+84 gọi lại", "-1+2", "@SUM(A1)", "\t=1", "Tốt = đẹp", "-5", "+4,5", "—"]
        data = review_csv_bytes(pd.DataFrame({"comment_text_raw": texts, "rating": range(9)}))
        column = pd.read_csv(io.BytesIO(data), dtype=str, encoding="utf-8-sig", keep_default_na=False)["Nội dung nhận xét"]
        self.assertEqual(column.tolist(), ["'" + text for text in texts[:5]] + texts[5:])

    def test_numbers_and_the_original_table_stay_untouched(self):
        frame = pd.DataFrame([[-1.5, "=1", "=2"]], columns=["Số", "Tên", "Tên"])
        safe = spreadsheet_safe(frame)
        self.assertEqual(safe.iloc[0].tolist(), [-1.5, "'=1", "'=2"])
        self.assertEqual(frame.iloc[0].tolist(), [-1.5, "=1", "=2"])


if __name__ == "__main__":
    unittest.main()