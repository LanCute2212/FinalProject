"""Exercise the running local dashboard with Edge; retain screenshots and results.

Run after starting Streamlit. Browser checks preserve human labels and notes.
Requires Playwright as a development tool and installed Microsoft Edge.
"""
import json
import re
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "docs/ui-audit/2026-12-10-full"
OUT.mkdir(parents=True, exist_ok=True)
results = []


def settle(page):
    page.wait_for_timeout(1000)
    page.get_by_role("button", name="Stop", exact=True).wait_for(state="hidden", timeout=90000)
    page.wait_for_timeout(700)
    errors = page.locator('[data-testid="stException"]').all_text_contents()
    assert not errors, errors


def record(page, name, assertion=None):
    settle(page)
    if assertion:
        assertion()
    main = page.locator('[data-testid="stMain"]')
    text = main.inner_text()
    main.evaluate("e => e.scrollTop = 0")
    page.screenshot(path=str(OUT / f"{name}.png"))
    (OUT / f"{name}.txt").write_text(text, encoding="utf-8")
    results.append({"feature": name, "status": "passed"})
    (OUT / "browser_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(name, "PASS", flush=True)


def select(page, label, value):
    page.get_by_role("combobox", name=label, exact=True).click()
    page.get_by_role("option", name=value, exact=True).click()
    settle(page)


def nav(page, name):
    page.locator('[data-testid="stSidebar"] [data-testid="stRadioGroup"]').get_by_text(name, exact=True).click()
    settle(page)


def admin(page, name):
    if not page.get_by_role("combobox", name="Công cụ quản trị", exact=True).count():
        page.get_by_text("Mở công cụ quản trị", exact=True).click()
        settle(page)
    select(page, "Công cụ quản trị", name)


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, accept_downloads=True)
        page.set_default_timeout(30000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        start = time.perf_counter()
        page.goto("http://localhost:8501")
        page.locator(".js-plotly-plot").first.wait_for(timeout=90000)
        record(page, "10-overview")
        results[-1]["initial_load_seconds"] = round(time.perf_counter() - start, 2)
        counts = page.locator(".js-plotly-plot").first.evaluate("e => e.data[0].y")
        assert len(counts) == 3 and all(n > 0 for n in counts), counts
        page.locator(".js-plotly-plot").first.locator(".point").first.hover(force=True)
        page.wait_for_timeout(300)
        assert page.locator(".hoverlayer").first.text_content()
        record(page, "11-overview-chart-hover")
        for title in ("Xu hướng theo thời gian", "Thông tin dữ liệu đang xem", "So sánh theo ngành hàng và sàn"):
            page.get_by_text(title, exact=True).click()
            settle(page)
        record(page, "12-overview-expanded")
        dims = page.locator(".js-plotly-plot").evaluate_all("els=>els.filter(e=>e.clientWidth>0).map(e=>({width:e.clientWidth,height:e.clientHeight}))")
        assert max(d["height"] for d in dims) < 1100, dims
        page.get_by_role("tab", name="Theo sàn", exact=True).click()
        record(page, "13-overview-platform")
        with page.expect_download() as download:
            # Downloads are checked on the review page below.
            page.get_by_role("tab", name="Theo ngành hàng", exact=True).click()
            page.get_by_role("button", name=re.compile(r"Xem [\d.]+ đánh giá liên quan")).first.click()
            settle(page)
            page.get_by_role("button", name="Tải danh sách đang xem", exact=True).click()
        downloaded = download.value
        downloaded.save_as(str(OUT / "sentiment_evidence_download.csv"))
        record(page, "14-sentiment-evidence-and-download")
        page.get_by_role("button", name="Quay lại màn hình trước", exact=True).click()
        record(page, "15-evidence-return")
        nav(page, "Sản phẩm")
        record(page, "16-product-requires-selection")
        page.get_by_role("button", name="Bộ lọc đánh giá", exact=False).click()
        combo = page.get_by_role("combobox", name="Sản phẩm", exact=True)
        combo.click()
        option = page.get_by_role("option").nth(1)
        product_name = option.inner_text()
        option.click()
        page.get_by_role("button", name="Áp dụng", exact=True).click()
        settle(page)
        page.keyboard.press("Escape")
        record(page, "17-product-selected")
        assert page.locator(".js-plotly-plot").count() >= 1
        nav(page, "Tất cả đánh giá")
        record(page, "18-reviews-preserve-product-filter")
        page.get_by_role("button", name="Bộ lọc đánh giá", exact=False).click()
        page.get_by_role("button", name="Đặt lại", exact=True).click()
        settle(page)
        page.keyboard.press("Escape")
        record(page, "19-filter-reset")
        select(page, "Số đánh giá mỗi trang", "50")
        page.get_by_role("button", name="Trang sau", exact=True).click()
        page.wait_for_function("document.querySelector('input[aria-label=\"Trang\"]').value === '2'", timeout=30000)
        record(page, "20-pagination-next")
        assert page.get_by_role("spinbutton", name="Trang", exact=True).input_value() == "2"
        page.get_by_role("button", name="Trang trước", exact=True).click()
        page.get_by_text("Xem dạng bảng", exact=True).click()
        settle(page)
        page.get_by_text("Chọn đánh giá từ danh sách", exact=True).click()
        page.get_by_role("combobox", name="Chọn đánh giá để đọc đầy đủ và theo dõi").click()
        page.get_by_role("option").nth(1).click()
        record(page, "21-review-detail")
        assert page.get_by_role("link", name="Mở sản phẩm trên sàn", exact=True).get_attribute("href").startswith("https://")
        page.get_by_role("button", name="Xem báo cáo sản phẩm", exact=True).click()
        record(page, "22-detail-open-product")
        page.get_by_role("button", name="Quay lại danh sách đánh giá", exact=True).click()
        record(page, "23-product-return")
        select(page, "Sắp xếp theo:", "Ít sao nhất")
        record(page, "24-sort-lowest")
        select(page, "Sắp xếp theo:", "Nhiều sao nhất")
        select(page, "Sắp xếp theo:", "Nhiều lượt thích nhất")
        select(page, "Sắp xếp theo:", "Mới nhất")
        page.get_by_role("textbox", name="Tìm trong nhận xét:").fill("__audit_no_matching_review__")
        page.get_by_role("textbox", name="Tìm trong nhận xét:").press("Enter")
        record(page, "25-empty-search")
        assert page.get_by_text("Không tìm thấy nhận xét phù hợp.", exact=False).count()
        page.get_by_role("textbox", name="Tìm trong nhận xét:").fill("giao hàng")
        page.get_by_role("textbox", name="Tìm trong nhận xét:").press("Enter")
        record(page, "26-text-search")
        nav(page, "Đánh giá cần chú ý")
        record(page, "27-attention")
        select(page, "Lý do cần xem:", "Có ý tiêu cực")
        record(page, "28-attention-model-negative")
        select(page, "Lý do cần xem:", "Số sao khác nội dung")
        record(page, "29-attention-mismatch")
        page.get_by_text("Gợi ý kiểm tra thêm", exact=True).click()
        record(page, "30-risk-alerts")
        nav(page, "Thêm đánh giá")
        record(page, "31-collection")
        page.get_by_role("textbox", name="Liên kết sản phẩm Tiki hoặc Shopee").fill("https://example.com/product")
        page.get_by_role("button", name="Kiểm tra liên kết", exact=True).click()
        record(page, "32-collection-invalid-url")
        assert page.locator('[data-testid="stAlert"]').count()
        page.get_by_role("textbox", name="Liên kết sản phẩm Tiki hoặc Shopee").fill("https://tiki.vn/san-pham-p185076264.html")
        page.get_by_role("button", name="Kiểm tra liên kết", exact=True).click()
        record(page, "33-collection-confirm-tiki")
        assert page.get_by_role("button", name="Xác nhận và bắt đầu thu thập", exact=True).is_enabled()
        page.get_by_role("textbox", name="Liên kết sản phẩm Tiki hoặc Shopee").fill("https://shopee.vn/product/12345/67890")
        page.get_by_role("button", name="Kiểm tra liên kết", exact=True).click()
        record(page, "34-collection-confirm-shopee")
        page.get_by_text("Lịch sử thu thập dùng chung", exact=True).click()
        page.get_by_role("button", name="Tải lại lịch sử gần đây", exact=True).click()
        record(page, "35-collection-history")
        admin(page, "Gán nhãn")
        record(page, "36-annotation")
        page.get_by_text("Hướng dẫn gán nhãn", exact=True).click()
        record(page, "37-annotation-guidance")
        admin(page, "Huấn luyện / kiểm thử")
        record(page, "38-training")
        with page.expect_download() as download:
            page.get_by_role("button", name="Tải bộ train đang dùng (.csv)", exact=True).click()
        download.value.save_as(str(OUT / "training_download.csv"))
        page.get_by_text("So sánh mô hình, ma trận nhầm lẫn và chi tiết kiểm định", exact=True).click()
        record(page, "39-training-details")
        page.get_by_text("Tập kiểm thử", exact=True).click()
        record(page, "40-test")
        with page.expect_download() as download:
            page.get_by_role("button", name="Tải tập kiểm thử (.csv)", exact=True).click()
        download.value.save_as(str(OUT / "test_download.csv"))
        page.get_by_role("button", name="Chấm điểm bằng nhãn chuẩn kiểm thử", exact=True).click()
        record(page, "41-test-score")
        assert page.get_by_text("Độ chính xác:", exact=False).count()
        page.get_by_text("Chỉ số từng lớp và ma trận nhầm lẫn", exact=True).click()
        record(page, "42-test-matrix")
        admin(page, "Từ khóa khía cạnh")
        record(page, "43-aspect-discovery")
        admin(page, "Thử phân tích")
        record(page, "44-simulator")
        page.get_by_role("button", name="Phân tích đánh giá ngay", exact=True).click()
        record(page, "45-simulator-empty")
        for example in ("Tích cực", "Tiêu cực", "Hỗn hợp", "Tiếng lóng", "Nội dung rác"):
            select(page, "Ví dụ", example)
            page.get_by_role("button", name="Phân tích đánh giá ngay", exact=True).click()
            record(page, "46-simulator-" + str(len(results)))
        admin(page, "Báo cáo đề tài")
        record(page, "47-project-report")
        nav(page, "Tổng quan")
        for width, height in ((1024, 768), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_timeout(800)
            record(page, f"48-responsive-{width}")
            assert page.locator('[data-testid="stMain"]').evaluate("e=>e.scrollWidth <= e.clientWidth + 2")
        assert not errors, errors
        results.append({"browser_errors": errors, "status": "passed"})
        (OUT / "browser_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        browser.close()


if __name__ == "__main__":
    run()
