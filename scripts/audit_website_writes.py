"""Run writing workflows against an isolated SQL database and temporary workspace.

The real labels, model pointer, aspect dictionary and review notes are untouched.
Only the external marketplace response is replaced with deterministic fixtures.
"""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from uuid import uuid4

import pandas as pd
from playwright.sync_api import sync_playwright

import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.storage.annotation_store import AnnotationStore, AnnotationConflictError, clean_annotations
from src.storage.sentiment_bundle_store import SentimentBundleStore
from src.storage.sql_server_store import SQLServerStore

OUT = ROOT / "docs/ui-audit/2026-12-10-full"
OUT.mkdir(parents=True, exist_ok=True)
checks = []
RESULTS_FILE = OUT / ("write_aspects_results.json" if "--aspects-only" in sys.argv else "write_results.json")


def settle(page):
    page.wait_for_timeout(900)
    page.get_by_role("button", name="Stop", exact=True).wait_for(state="hidden", timeout=90000)
    page.wait_for_timeout(700)
    assert not page.locator('[data-testid="stException"]').count(), page.locator('[data-testid="stException"]').all_text_contents()


def check(page, name):
    settle(page)
    page.screenshot(path=str(OUT / f"write-{name}.png"))
    checks.append({"feature": name, "status": "passed", "database": "isolated"})
    RESULTS_FILE.write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8")
    print(name, "PASS", flush=True)


def select(page, name, value):
    page.get_by_role("combobox", name=name, exact=True).press("ArrowDown")
    page.get_by_role("option", name=value, exact=True).click()
    settle(page)


def nav(page, name):
    page.locator('[data-testid="stSidebar"] [data-testid="stRadioGroup"]').get_by_text(name, exact=True).click()
    settle(page)


def aspects_check(page, dictionary, temporary):
    if not page.get_by_role("checkbox", name="Mở công cụ quản trị", exact=True).is_checked():
        page.get_by_text("Mở công cụ quản trị", exact=True).click()
    page.get_by_role("combobox", name="Công cụ quản trị", exact=True).wait_for()
    settle(page)
    select(page, "Công cụ quản trị", "Từ khóa khía cạnh")
    check(page, "aspect-page")
    page.locator('[data-testid="stSlider"] input[type="range"]').first.press("Home")
    settle(page)
    check(page, "aspect-candidates")
    select(page, "Gán cụm từ vào khía cạnh:", "Chất lượng")
    page.get_by_role("button", name="Thêm từ khóa vào từ điển", exact=True).click()
    check(page, "aspect-dictionary-add")
    assert dictionary.read_bytes() != (ROOT / "data/dictionaries/aspect_keywords.json").read_bytes()
    page.get_by_role("button", name="Bỏ qua cụm từ này", exact=True).click()
    check(page, "aspect-candidate-ignore")
    assert (temporary / "data/processed/aspect_candidates_ignored.json").exists()


def main():
    database = "customer_voice_ui_audit_" + uuid4().hex[:10]
    with AnnotationStore() as source:
        source_bundle = source.load_annotation_bundle()
    with SentimentBundleStore() as source:
        bundle_id, _, archive, manifest = source.active_bundle()
    train = source_bundle["train"].groupby("sentiment_manual", group_keys=False).head(3)
    test = source_bundle["test"].query("annotation_status == 'labelled'").groupby("sentiment_manual", group_keys=False).head(1)
    with tempfile.TemporaryDirectory(prefix="ui_fullcheck_") as temporary:
        temporary = Path(temporary)
        for folder in ("data/processed", "models", "data/dictionaries", "data/raw"):
            (temporary / folder).mkdir(parents=True, exist_ok=True)
        dictionary = temporary / "data/dictionaries/aspect_keywords.json"
        dictionary.write_bytes((ROOT / "data/dictionaries/aspect_keywords.json").read_bytes())
        with AnnotationStore(database_name=database) as store:
            store.initialize_annotations({"train": clean_annotations(train), "test": clean_annotations(test), "reference": pd.DataFrame()})
            store.upsert_product({"platform": "tiki", "product_id": "audit_product", "product_name": "Sản phẩm kiểm tra UI", "category": "Kiểm tra"})
            store.upsert_reviews([{"platform": "tiki", "product_id": "audit_product", "review_id": f"audit_review_{i}",
                                   "product_name": "Sản phẩm kiểm tra UI", "category": "Kiểm tra", "rating": 5,
                                   "created_at": "2026-12-10", "comment_text": text, "comment_text_raw": text,
                                   "comment_text_clean": text, "comment_text_segmented": text,
                                   "is_valid_for_analysis": True, "is_valid_for_text_analysis": True, "filter_status": "VALID"}
                                  for i, text in enumerate(("Sản phẩm dùng rất tốt, đóng gói cẩn thận, bề mặt nhám chống trượt", "Sản phẩm hỏng, giao hàng quá chậm", "Dùng tốt nhưng hộp bị móp"))])
        with SentimentBundleStore(database_name=database) as store:
            cursor = store.connection.cursor()
            cursor.execute("INSERT INTO dbo.sentiment_model_bundles (bundle_id,archive_sha256,archive_bytes,manifest_json,is_active) VALUES (?,?,?,?,1)",
                           bundle_id, bundle_id, archive, json.dumps(manifest, ensure_ascii=False))
            store.connection.commit()

        script = temporary / "audit_app.py"
        script.write_text(f'''
import sys
sys.path.insert(0, {str(ROOT)!r})
from pathlib import Path
from unittest.mock import patch
import app
from src.crawler.base_crawler import BaseCrawler

app.ROOT = Path({str(temporary)!r})
app.DEFAULT_DATA = app.ROOT / "data/processed/reviews_processed.csv"
app.ASPECT_DATA = app.ROOT / "data/dictionaries/aspect_keywords.json"
app.ASPECT_CANDIDATES_IGNORED_PATH = app.ROOT / "data/processed/aspect_candidates_ignored.json"

class FixtureCrawler(BaseCrawler):
    def __init__(self):
        super().__init__(platform_name="tiki")
    def fetch_product_reviews(self, *, product_id, shop_id, product_name, category, max_reviews):
        self.product_info = {{"platform":"tiki", "product_id":product_id, "product_name":"Thu thập kiểm tra UI", "category":"Kiểm tra"}}
        self.reviews = [{{**self.product_info, "review_id":"collected_"+str(i), "rating":rating,
                         "created_at":"2026-12-10", "comment_text":text}}
                        for i,(rating,text) in enumerate([(5,"Sản phẩm dùng rất tốt, đóng gói cẩn thận"),
                                                        (5,"Hàng bị lỗi, giao hàng quá chậm")])]

original_worker = app._crawl_worker
def fixture_worker(**kwargs):
    with patch("src.crawler.tiki_crawler.TikiCrawler", FixtureCrawler):
        return original_worker(**kwargs)
app._crawl_worker = fixture_worker
app.main()
''', encoding="utf-8")
        env = {**os.environ, "SQLSERVER_DATABASE": database, "PYTHONIOENCODING": "utf-8"}
        log = (OUT / "isolated_server.log").open("w", encoding="utf-8")
        process = subprocess.Popen([str(ROOT / ".venv/Scripts/python.exe"), "-m", "streamlit", "run", str(script),
                                    "--server.port=8502", "--server.headless=true", "--server.runOnSave=false"],
                                   cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(channel="msedge", headless=True)
                page = browser.new_page(viewport={"width":1440,"height":1000})
                page.set_default_timeout(30000)
                for _ in range(20):
                    try:
                        page.goto("http://localhost:8502")
                        break
                    except Exception:
                        time.sleep(.5)
                page.locator(".js-plotly-plot").first.wait_for(timeout=90000)
                settle(page)
                if "--aspects-only" in sys.argv:
                    aspects_check(page, dictionary, temporary)
                    browser.close()
                    return
                nav(page, "Tất cả đánh giá")
                check(page, "initial-review-list")
                page.get_by_text("Xem dạng bảng", exact=True).click()
                settle(page)
                page.get_by_text("Chọn đánh giá từ danh sách", exact=True).click()
                page.get_by_role("combobox", name="Chọn đánh giá để đọc đầy đủ và theo dõi").press("ArrowDown")
                print("review options", page.get_by_role("option").all_text_contents(), flush=True)
                page.get_by_role("option").nth(1).click()
                settle(page)
                check(page, "review-detail-form")
                page.get_by_role("dialog").get_by_role("combobox", name="Trạng thái đọc", exact=True).press("ArrowDown")
                page.get_by_role("option", name="Cần theo dõi", exact=True).click()
                settle(page)
                page.get_by_role("textbox", name="Ghi chú nội bộ").fill("Kiểm tra lưu SQL từ trình duyệt")
                page.get_by_role("button", name="Lưu theo dõi", exact=True).click()
                check(page, "followup-save")
                with SQLServerStore(database_name=database) as store:
                    followups = store.load_review_followups()
                    assert len(followups) == 1 and followups.iloc[0].followup_note == "Kiểm tra lưu SQL từ trình duyệt"
                second = browser.new_page()
                second.goto("http://localhost:8502")
                second.locator(".js-plotly-plot").first.wait_for(timeout=60000)
                nav(second, "Tất cả đánh giá")
                select(second, "Trạng thái đọc", "Cần theo dõi")
                check(second, "followup-second-session")
                assert "1–1 / 1 đánh giá" in second.locator('[data-testid="stMain"]').inner_text()

                page.get_by_text("Mở công cụ quản trị", exact=True).click()
                settle(page)
                select(page, "Cảm xúc trong nội dung:", "Hỗn hợp")
                page.get_by_role("button", name="Lưu nhãn đánh giá này", exact=True).click()
                check(page, "training-label-save")
                with AnnotationStore(database_name=database) as store:
                    actual = store.load_annotation_bundle()
                    assert len(actual["train"]) == 10
                    labelled = actual["train"].query("review_id.str.startswith('audit_review_')", engine="python").iloc[0]
                    assert labelled.sentiment_manual == "Hỗn hợp"
                    stale = labelled.to_dict()
                    version = int(stale["_annotation_version"])
                    store.save_annotation("train", stale, expected_version=version)
                with AnnotationStore(database_name=database) as store:
                    try:
                        store.save_annotation("train", stale, expected_version=version)
                        raise AssertionError("Stale labels overwrote newer labels")
                    except AnnotationConflictError:
                        checks.append({"feature":"concurrent-label-conflict", "status":"passed", "database":"isolated"})
                select(page, "Công cụ quản trị", "Huấn luyện / kiểm thử")
                page.get_by_text("Cấu hình huấn luyện", exact=True).click()
                check(page, "training-controls")
                # Real training on a small isolated dataset, never on the real test set.
                page.get_by_role("button", name="Đánh giá và huấn luyện mô hình tốt nhất", exact=True).click()
                page.get_by_text("Đã huấn luyện mô hình từ 10 mẫu", exact=False).wait_for(timeout=120000)
                check(page, "training-real-small-dataset")
                assert (temporary / "data/processed/evaluation/ai_assisted_current.json").exists()
                page.get_by_text("Tập kiểm thử", exact=True).click()
                settle(page)
                page.get_by_role("button", name="Chấm điểm bằng nhãn chuẩn kiểm thử", exact=True).click()
                check(page, "new-training-candidate-is-tested")
                assert "Chưa chạy được kiểm thử" not in page.locator('[data-testid="stMain"]').inner_text()
                page.get_by_text("Gán nhãn chuẩn kiểm thử để đối chiếu kết quả", exact=True).click()
                page.get_by_text("Hiện cả mẫu đã gán hoặc đã loại", exact=True).click()
                settle(page)
                select(page, "Nhãn chuẩn kiểm thử", "Tích cực")
                page.get_by_role("button", name="Lưu nhãn kiểm thử", exact=True).click()
                check(page, "test-label-save")
                with AnnotationStore(database_name=database) as store:
                    bundle = store.load_annotation_bundle()
                    assert any(int(v) > 1 for v in bundle["test"]["_annotation_version"])
                nav(page, "Thêm đánh giá")
                page.get_by_role("textbox", name="Liên kết sản phẩm Tiki hoặc Shopee").fill("https://tiki.vn/test-p123456789.html")
                page.get_by_role("button", name="Kiểm tra liên kết", exact=True).click()
                settle(page)
                page.get_by_role("button", name="Xác nhận và bắt đầu thu thập", exact=True).click()
                page.get_by_role("button", name="Mở sản phẩm vừa thêm", exact=True).wait_for(timeout=90000)
                check(page, "collection-preprocess-predict-persist")
                with SQLServerStore(database_name=database) as store:
                    rows = store.load_reviews_dataframe()
                    collected = rows[rows.review_id.astype(str).str.startswith("collected_")]
                    assert len(collected) == 2
                    assert collected.sentiment_source.eq("trained_model").all()
                    assert collected.sentiment_predicted.isin(("positive", "negative", "mixed")).all()
                page.get_by_role("button", name="Mở sản phẩm vừa thêm", exact=True).click()
                check(page, "collected-product-report")
                browser.close()
        finally:
            process.terminate()
            process.wait(timeout=15)
            log.close()
            # Remove only the freshly created audit database, identified above.
            with SQLServerStore() as store:
                store.connection.autocommit = True
                store.connection.cursor().execute(f"ALTER DATABASE [{database}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE")
                store.connection.cursor().execute(f"DROP DATABASE [{database}]")
            RESULTS_FILE.write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
