"""Exercise the website in Edge on the dedicated read-only Streamlit process only."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import re
import sys

from playwright.sync_api import sync_playwright
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_priority5 import AUDIT, OUT, P3, compact, read, require, simulator_frame
from scripts.evaluate_priority2 import RESULT, infer
from scripts.priority3_runtime import aspects, locked_p2
from src.sentiment_schema import LABEL_MAP, LABEL_NAMES
from ui.reporting import ASPECT_LABELS_VN

WORK = ROOT / 'scratch/p5_verified'
URL = 'http://127.0.0.1:8516'


def samples():
    cases = [dict(id=r['id'], text=r['text'], cohort='diagnostic') for r in read(OUT / 'diagnostic_inputs.csv')]
    cases.extend(dict(id='audit-' + r['uid'], text=r['text'], cohort='audit')
                 for r in read(AUDIT / 'confirmed_examples.csv'))
    cases.extend(dict(id=r['id'], text=r['text'], cohort=r['dataset'])
                 for r in read(P3 / 'comparison_501.csv') if r['dataset'] in ('regression', 'challenge'))
    cases.extend(dict(id='pilot-' + r['case_uid'], text=r['text'], cohort='pilot')
                 for r in read(AUDIT / 'priority-1-adjudication/batch_001_adjudicated.csv'))
    require(len({r['id'] for r in cases}) == len(cases), 'Duplicate browser key')
    return cases


def simulation_output(kpi, alerts, rows):
    if kpi:
        require(len(kpi) == 1, 'Unexpected extra KPI')
        label = LABEL_MAP[kpi[0]]
    elif 'Cần người nhận định' in alerts:
        label = 'needs_review'
    elif 'Đã loại khỏi phân tích' in alerts:
        label = 'excluded'
    else:
        require('Chưa thể dự đoán' in alerts, 'Simulator did not display a result')
        label = 'not_eligible'
    values = {name + LABEL_NAMES[sign]: (a, sign) for a, name in ASPECT_LABELS_VN.items() for sign in LABEL_NAMES}
    pairs = {}
    if rows:
        require(rows[0] == 'Khía cạnhCảm xúc dự đoán' and len(rows) > 1, 'Missing table header or rows')
        for text in rows[1:]:
            aspect, sign = values[text]
            require(aspect not in pairs, 'Repeated aspect on screen')
            pairs[aspect] = sign
    return label, compact(pairs)


class Edge:
    def __init__(self, browser):
        self.page = browser.new_page(viewport={'width': 1440, 'height': 1000}, accept_downloads=True)
        self.page.set_default_timeout(45000)
        self.errors = []
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))
        self.main = self.page.locator('[data-testid=stMain]')
        self.open()

    def open(self):
        self.page.goto(URL, wait_until='domcontentloaded')
        self.page.locator('.st-key-metrics_overview').wait_for(timeout=110000)
        self.settled()

    def settled(self, *, invalid_link=False):
        page = self.page
        page.wait_for_timeout(550)
        page.wait_for_function("document.querySelector('[data-testid=stApp]')?.getAttribute('data-test-script-state') === 'notRunning'",
                               timeout=110000)
        page.wait_for_timeout(450)
        require(not self.errors, str(self.errors))
        require(not page.locator('[data-testid=stException]').count(), 'Streamlit error')
        error = page.locator('[data-testid=stAlertContentError]')
        require(bool(error.count()) == invalid_link, 'Unexpected error state on screen')

    def click(self, name, **kwargs):
        self.page.get_by_role('button', name=name, exact=True).first.click()
        self.settled(**kwargs)

    def admin(self, name):
        if not self.page.locator('.st-key-admin_page').count():
            self.page.locator('.st-key-sidebar_admin summary').click()
            self.page.locator('.st-key-admin_mode label').first.click()
            self.settled()
            if name == 'Gán nhãn':
                return
        self.page.locator('.st-key-admin_page [role=combobox]').click()
        self.page.get_by_role('option', name=name, exact=True).click()
        self.settled()

    def simulate(self, text):
        field = self.page.locator('.st-key-simulator_text textarea')
        field.fill(text)
        field.press('Tab')
        self.settled()
        require(not self.main.locator('.kpi-value').count(), 'Stale result after text changed')
        self.click('Phân tích đánh giá ngay')
        kpi = self.main.locator('.kpi-value').all_text_contents()
        alerts = ' '.join(self.main.locator('[data-testid=stAlert]').all_text_contents())
        grid = self.main.locator('[data-testid=stDataFrame]')
        # Streamlit can keep an empty grid container when no opinions are shown.
        if grid.count():
            self.page.wait_for_timeout(350)
        return simulation_output(kpi, alerts, grid.locator('tr').all_text_contents())


    def download(self, label):
        button = self.page.locator('[data-testid=stDownloadButton]').filter(has_text=label).locator('button').first
        with self.page.expect_download(timeout=60000) as pending:
            button.scroll_into_view_if_needed()
            button.click()
        file = pending.value
        data = file.path().read_bytes()
        file.delete()
        require(data.startswith(b'\xef\xbb\xbf'), 'Expected UTF-8 BOM')
        rows = list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'), newline='')))
        require(all(None not in row for row in rows), 'Malformed CSV')
        self.settled()
        return rows

    def reviews(self, label='Tải danh sách đang xem'):
        rows = self.download(label)
        result = {(r['Sàn'], r['Mã sản phẩm'], r['Mã đánh giá']): r for r in rows}
        require(len(rows) == len(result), 'Duplicate export key')
        require(all(all(key) and row['Sản phẩm'] and '>' not in row['Ngành hàng'] for key, row in result.items()),
                'Incomplete export identity')
        return result

    def nav(self, label):
        self.page.locator('[data-testid=stSidebar] [data-testid=stRadioGroup]').get_by_text(label, exact=True).click()
        self.settled()

    def option(self, key, prefix):
        group = self.page.locator(f'.st-key-{key} [data-testid=stRadioGroup]')
        group.get_by_text(re.compile('^' + re.escape(prefix))).first.click()
        self.settled()

    def search(self, text):
        field = self.page.locator('.st-key-risk_review_search input')
        field.fill(text)
        field.press('Enter')
        self.settled()

    def resize(self):
        widths = []
        for width, height in ((1440, 1000), (768, 1024), (375, 880)):
            if width == 768:
                collapse = self.page.locator('[data-testid=stSidebarCollapseButton] button')
                if collapse.is_visible():
                    collapse.click()
            self.page.set_viewport_size({'width': width, 'height': height})
            self.page.wait_for_timeout(900)
            for loc in (self.page.locator('html'), self.main, self.page.locator('[role=dialog]')):
                if loc.count():
                    require(loc.first.evaluate('e => e.scrollWidth - e.clientWidth') <= 1,
                            f'Page overflow at width {width}')
            widths.append(width)
        self.page.set_viewport_size({'width': 1440, 'height': 1000})
        self.page.wait_for_timeout(600)
        opener = self.page.locator('[data-testid=stSidebarCollapsedControl] button, [data-testid=stExpandSidebarButton]')
        if opener.count() and opener.first.is_visible():
            opener.first.click()
        return widths

    def close_drawer(self):
        self.page.locator('[role=dialog]').get_by_role('button', name='Close', exact=True).click()
        self.settled()

    def advanced(self):
        self.page.locator('.st-key-filters_popover button').first.click()
        field = self.page.locator('.st-key-scope_category input').first
        field.wait_for(state='attached')
        if not field.is_visible():
            self.page.locator('summary').filter(has_text='Bộ lọc nâng cao').first.click()
        return field

    def apply(self):
        self.click('Áp dụng')
        self.page.keyboard.press('Escape')
        self.settled()

    def research(self):
        rows = self.download('Tải bảng chỉ số tổng hợp (.csv)')
        report = {r['Chỉ số nghiên cứu']: r['Giá trị'] for r in rows}
        require(len(rows) == len(report), 'Duplicate KPI')
        return report


def run_simulator(ui):
    cases = samples()
    with threadpool_limits(limits=1):
        runtime = infer(simulator_frame(cases), *locked_p2())[RESULT].to_dict('records')
    ui.admin('Thử phân tích')
    ui.click('Phân tích đánh giá ngay')
    require('Vui lòng nhập nội dung đánh giá' in ui.main.inner_text(), 'Missing blank warning')
    counts = Counter()
    outputs = []
    for i, (case, pred) in enumerate(zip(cases, runtime, strict=True), 1):
        actual = ui.simulate(case['text'])
        expected = (pred['sentiment_predicted'] or pred['sentiment_status'], compact(aspects(pred)))
        require(actual == expected, f"Simulator mismatch {case['id']} {actual} vs {expected}")
        counts[case['cohort']] += 1
        outputs.append(dict(id=case['id'], cohort=case['cohort'], actual=actual[0], actual_aspects=actual[1]))
        if i % 20 == 0:
            print('Edge simulator', i, '/', len(cases), flush=True)
    return dict(counts=dict(counts), rows=len(outputs), unique_texts=len({r['text'] for r in cases}),
                empty_warning=True, matched=len(outputs), results=outputs)


P4 = OUT.with_name('2026-12-15-priority-4')
CATEGORY_CSV = 'Tải bảng ngành hàng (.csv)'
PAIR_CSV = 'Tải cảm xúc theo khía cạnh'


def snapshot():
    return json.loads((P4 / 'summary.json').read_text('utf8'))


def number(value):
    return f'{value:,}'.replace(',', '.')


def run_seller(ui):
    import hashlib

    def verify_keys(rows, digest):
        payload = json.dumps(sorted(rows), ensure_ascii=False, separators=(',', ':'))
        require(hashlib.sha256(payload.encode()).hexdigest() == digest, 'Export keys differ from P4')

    data = snapshot()
    totals = data['default']
    page = ui.page
    charts = page.locator('.js-plotly-plot').count()
    require(charts and number(totals['unfavorable']) in page.locator('.st-key-metrics_overview').inner_text(),
            'Missing chart or count')
    widths = {'overview': ui.resize()}
    categories = ui.download(CATEGORY_CSV)
    require(len({r['Ngành hàng'] for r in categories}) == len(categories) == data['eligible_categories'] and
            sum(int(r['Đánh giá hợp lệ']) for r in categories) == totals['valid'] and
            sum(int(r['Có ý tiêu cực']) for r in categories) == totals['unfavorable'], 'Category totals')
    ui.click(f"Đọc {number(totals['unfavorable'])} đánh giá có ý tiêu cực")
    visible = page.locator('.attention-review-card')
    require(visible.count() == 25, 'Pagination')
    negatives = ui.reviews()
    verify_keys(negatives, totals['unfavorable_ids_sha256'])
    ui.click('Sau')
    require(page.locator('.st-key-all_reviews_page_2 button').first.is_disabled() and ui.reviews() == negatives,
            'Incomplete export on page two')
    ui.click('Trước')
    require(page.locator('.st-key-all_reviews_page_1 button').first.is_disabled(), 'Page one')
    # Select a unique, searchable example from the actual export, with no review ID exception.
    as_only = [k for k, r in negatives.items() if r['Cảm xúc mô hình dự đoán'] == 'Tích cực']
    require(len(as_only) == totals['aspect_only'], 'ABSA-only evidence count')
    texts = {k: r['Nội dung nhận xét'].strip() for k, r in negatives.items()}
    key = next(k for k in as_only if 18 <= len(texts[k]) <= 90 and '\n' not in texts[k] and
               sum(texts[k].lower() in v.lower() for v in texts.values()) == 1)
    ui.search(texts[key])
    require(visible.count() == 1 and 'có lời chê về' in visible.first.inner_text(), 'Missing ABSA-only reason')
    ui.click('Đọc đầy đủ')
    dialog = page.locator('[role=dialog]')
    dialog.locator('summary').filter(has_text='Mã tra cứu').click()
    page.wait_for_timeout(400)
    require(key[-1] in dialog.inner_text(), 'Incorrect detail')
    widths['detail'] = ui.resize()
    ui.click('Xem báo cáo sản phẩm')
    product = ui.reviews('Tải đánh giá của sản phẩm')
    require(key in product and {k[:2] for k in product} == {key[:2]}, 'Product scope')
    ui.click('Quay lại danh sách đánh giá')
    if dialog.is_visible():
        ui.close_drawer()
    require(visible.count() == 1, 'Search not restored')
    ui.click('Quay lại màn hình trước')
    require(page.locator('.st-key-metrics_overview').count() == 1, 'Return to overview')
    ui.nav('Tất cả đánh giá')
    ui.search('')
    all_rows = ui.reviews()
    verify_keys(all_rows, totals['valid_ids_sha256'])
    require({k for k, r in all_rows.items() if r['Nguồn ý tiêu cực']} == set(negatives), 'Source column')
    widths['reviews'] = ui.resize()
    query = 'giao hàng'
    ui.search(query)
    found = ui.reviews()
    require(set(found) == {k for k, r in all_rows.items() if query in r['Nội dung nhận xét'].lower()}, 'Search')
    ui.search('__no_result_p5__')
    require(not visible.count() and not page.get_by_role('button', name='Tải danh sách đang xem', exact=True).count(),
            'Stale table after empty search')
    ui.search('')
    ui.nav('Đánh giá cần chú ý')
    attention = ui.reviews()
    verify_keys(attention, data['attention_ids_sha256'])
    widths['attention'] = ui.resize()
    ui.option('attention_tabs', 'Có ý tiêu cực')
    require(set(ui.reviews()) == set(negatives), 'Unfavorable tab')
    ui.option('attention_tabs', 'Số sao khác nội dung')
    mismatch = ui.reviews()
    verify_keys(mismatch, data['mismatch_ids_sha256'])
    require(set(mismatch) | set(negatives) == set(attention), 'Attention union')
    ui.option('attention_tabs', 'Nhiều lượt thích')
    liked = ui.reviews()
    require(set(liked) == {k for k, r in attention.items() if int(r['Lượt thích'].replace('.', '')) >= 5}, 'Likes')
    ui.nav('Tổng quan')
    ui.click('Xem đánh giá cần chú ý')
    require(set(ui.reviews()) == set(attention), 'Stale tab')
    return dict(charts=charts, widths=widths, categories=len(categories), all_reviews=len(all_rows),
                unfavorable=len(negatives), aspect_only=len(as_only), attention=len(attention), mismatch=len(mismatch),
                overlap=len(set(mismatch) & set(negatives)), liked=len(liked), search=len(found), product=len(product),
                page_two_export=True, navigation=True, empty_search=True)


def run_scope(ui):
    group = min((r for r in read(P4 / 'by_category.csv') if int(r['products']) >= 2 and
                 int(r['valid']) >= 25 and int(r['all_rows']) > int(r['valid']) and int(r['unfavorable'])),
                key=lambda r: int(r['valid']))
    category = group['category']
    n = int(group['valid'])
    wide_n = int(group['all_rows'])
    page = ui.page
    field = ui.advanced()
    field.click()
    field.fill(category)
    page.get_by_role('option', name=category, exact=True).click()
    ui.apply()
    cat = ui.download(CATEGORY_CSV)
    require(len(cat) == 1 and cat[0]['Ngành hàng'] == category and int(cat[0]['Đánh giá hợp lệ']) == n, 'Scope')

    def pairs():
        page.locator('summary').filter(has_text='Đọc đánh giá và cảm xúc của từng khía cạnh').first.click()
        rows = ui.download(PAIR_CSV)
        require({r['Ngành hàng'] for r in rows} == {category}, 'Mixed categories')
        require(len(rows) == len({(r['Sàn'], r['Mã sản phẩm'], r['Mã đánh giá'], r['Khía cạnh']) for r in rows}),
                'Repeated pair')
        return rows

    def scope(key):
        control = page.locator(f'.st-key-{key}_scope_counts')
        control.locator('summary').first.click()
        page.wait_for_timeout(400)
        return control.inner_text()

    original = scope('overview')
    opinions = pairs()
    require(len(opinions) == int(group['pairs']), 'Pair count')
    ui.admin('Báo cáo đề tài')
    rep = ui.research()
    require(rep['Số đánh giá đang xem'] == f'{number(n)} đánh giá' and
            rep['Số cặp khía cạnh và cảm xúc'] == f'{number(len(opinions))} cặp' and
            ui.download(CATEGORY_CSV) == cat and scope('research') == original, 'Research scope')

    def toggle():
        ui.advanced()
        page.locator('.st-key-scope_valid_only label').first.click()
        ui.apply()

    toggle()
    rep = ui.research()
    require(rep['Số đánh giá đang xem'] == f'{number(wide_n)} đánh giá' and
            rep['Đánh giá đủ điều kiện phân tích'] == f'{number(n)} đánh giá' and ui.download(CATEGORY_CSV) == cat,
            'Denominator change')
    widths = {'research': ui.resize()}
    ui.click('Về không gian người bán')
    require(ui.download(CATEGORY_CSV) == cat, 'Return from admin changed scope')
    ui.nav('Tất cả đánh giá')
    wide = ui.reviews()
    require(len(wide) == wide_n and {r['Ngành hàng'] for r in wide.values()} == {category}, 'All reviews')
    toggle()
    valid = ui.reviews()
    require(len(valid) == n and set(valid) <= set(wide), 'Valid reviews')
    ui.nav('Đánh giá cần chú ý')
    ui.option('attention_tabs', 'Có ý tiêu cực')
    unfavorable = ui.reviews()
    require(set(unfavorable) == {k for k, r in valid.items() if r['Nguồn ý tiêu cực']}, 'Category negatives')
    ui.nav('Sản phẩm')
    page.locator('.st-key-product_suggestion_volume_open button').first.click()
    ui.settled()
    product = ui.reviews('Tải đánh giá của sản phẩm')
    keys = {k[:2] for k in product}
    require(len(keys) == 1 and set(product) == {k for k in valid if k[:2] in keys}, 'Product reviews')
    product_pairs = pairs()
    require(product_pairs == [r for r in opinions if (r['Sàn'], r['Mã sản phẩm']) in keys], 'Product pairs')
    widths['product'] = ui.resize()
    ui.nav('Tổng quan')
    require(int(ui.download(CATEGORY_CSV)[0]['Đánh giá hợp lệ']) == len(product), 'Return to product overview')
    return dict(category=category, all_reviews=len(wide), valid=len(valid), pairs=len(opinions),
                unfavorable=len(unfavorable), product=len(product), product_pairs=len(product_pairs),
                widths=widths, seller_research_agree=True)


def run_admin(ui):
    page = ui.page
    data = snapshot()
    ui.nav('Tất cả đánh giá')
    column = 'Nhận định của bạn trong phiên'

    def queue(label):
        ui.option('review_content_scope', label)
        rows = ui.reviews()
        require({r['Cảm xúc mô hình dự đoán'] for r in rows.values()} == {label}, 'Unexpected queue prediction')
        return rows

    pending = queue('Cần người nhận định')
    require(len(pending) == data['routing']['needs_review'] and all(not r[column] for r in pending.values()),
            'Unexpected initial session decisions')
    ui.click('Đọc đầy đủ')
    pane = page.locator('[role=dialog]')
    pane.get_by_role('combobox', name='Nhận định của bạn').click()
    page.get_by_role('option', name='Tích cực', exact=True).click()
    ui.click('Ghi nhận trong phiên')
    if pane.is_visible():
        ui.close_drawer()
    saved = ui.reviews()
    require([r[column] for r in saved.values() if r[column]] == ['Tích cực'] and
            pending == {k: {**r, column: ''} for k, r in saved.items()}, 'Decision changed prediction or key')
    excluded = queue('Đã loại khỏi phân tích')
    require(len(excluded) == data['routing']['excluded'] and set(excluded).isdisjoint(pending), 'Queue overlap')
    require(queue('Cần người nhận định') == saved, 'Decision disappeared during same session')
    page.reload(wait_until='domcontentloaded')
    page.locator('.st-key-metrics_overview').wait_for(timeout=100000)
    ui.settled()
    ui.nav('Tất cả đánh giá')
    require(pending == queue('Cần người nhận định'), 'Decision persisted across sessions')
    ui.nav('Thêm đánh giá')
    previews = [('https://tiki.vn/a-p123.html', '123'), ('https://shopee.vn/product/12345/67890', '67890'),
                ('https://example.com/product', '')]
    for url, product in previews:
        ctl = page.locator('.st-key-collection_url input')
        ctl.fill(url)
        ctl.press('Enter')
        ui.settled()
        start = page.locator('.st-key-collection_start button')
        require(not start.is_visible(), 'Stale collection confirmation')
        ui.click('Kiểm tra liên kết', invalid_link=not product)
        require(start.is_visible() == bool(product), 'URL validation')
        if product:
            require(product in page.locator('.collection-preview').inner_text(), 'Product preview')
    ctl.fill('')
    ctl.press('Enter')
    ui.settled()
    ui.click('Tải lại lịch sử gần đây')
    n = page.locator('.collection-history-table tbody tr').count()
    require(n, 'No history loaded')
    widths = ui.resize()
    admin_pages = {'Gán nhãn': 'Gán nhãn đánh giá', 'Huấn luyện / kiểm thử': 'Mô hình cảm xúc',
                   'Huấn luyện ABSA': 'Huấn luyện ABSA', 'Mô hình BamiBERT': 'Mô hình BamiBERT',
                   'Từ khóa khía cạnh': 'Duyệt từ khóa khía cạnh',
                   'Tệp thu thập': 'Tệp và nhật ký thu thập', 'Báo cáo đề tài': 'Báo cáo tổng hợp đề tài',
                   'Thử phân tích': 'Thử phân tích'}
    for name, heading in admin_pages.items():
        ui.admin(name)
        require(heading in ui.main.inner_text(), f'Admin page {name}')
        if name == 'Báo cáo đề tài':
            report = ui.research()
    totals = data['default']
    for label, key in [('Số đánh giá đang xem', 'valid'), ('Được mô hình khía cạnh xử lý', 'absa'),
                       ('Có ý kiến theo khía cạnh', 'with_opinions'), ('Đánh giá nên xem trước', 'attention'),
                       ('Chỉ có ý tiêu cực ở khía cạnh', 'aspect_only'), ('Số sao khác cảm xúc chung', 'mismatch'),
                       ('Số cặp khía cạnh và cảm xúc', 'pairs')]:
        require(report[label].split()[0] == number(totals[key]), f'KPI mismatch for {key}')
    return dict(queues=[len(pending), len(excluded)], isolated_decision=True, fresh_session=True,
                link_previews=len(previews), history=n, collection_widths=widths, pages=list(admin_pages),
                research=report)


CHECKS = {'simulator': run_simulator, 'seller': run_seller, 'scope': run_scope, 'admin': run_admin}


def run(mode):
    require(__debug__, 'Run the checker without -O')
    WORK.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True)
        try:
            ui = Edge(browser)
            result = CHECKS[mode](ui)
            result.update(edge=browser.version, page_errors=ui.errors)
            (WORK / f'edge_{mode}.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf8')
            print(mode, 'OK', {key: value for key, value in result.items() if key != 'results'})
        finally:
            browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=list(CHECKS))
    run(parser.parse_args().mode)
