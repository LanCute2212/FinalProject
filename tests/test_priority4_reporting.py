"""P4 contracts across the catalog, filters, charts, linked lists and CSV."""
import csv
from datetime import date
import io
import unittest

import pandas as pd

from scripts.run_eda import build_report
from src.product_metadata import UNKNOWN_CATEGORY, category_leaf, report_products, tiki_category
from ui.analysis_cache import cached_report
from ui.evidence import evidence_rows
from ui.filters import filter_reviews, product_catalog, product_keys
from ui.reporting import (
    attention_summary, category_summary, reporting_status, review_attention_rows,
    review_signals, scope_metrics,
)
from ui.review_workflow import listing_csv
from ui.trained_absa import aspect_sentiment_counts


def review(key, **changes):
    return dict({
        'platform': 'shop', 'product_id': 'p', 'product_name': 'Mẫu A', 'category': 'Đồ gia dụng',
        'review_id': key, 'rating': 5, 'like_count': 0, 'comment_text_raw': 'Dùng tốt',
        'is_valid_for_analysis': True, 'sentiment_status': 'predicted',
        'sentiment_predicted': 'positive', 'absa_prediction_status': 'predicted',
    }, **changes)


class ProductMetadataTests(unittest.TestCase):
    def test_only_complete_product_suffix_is_removed(self):
        title = 'Kệ A > B'
        self.assertEqual(category_leaf('Nhà > Kệ > Kệ A>B', title), 'Kệ')
        self.assertEqual(category_leaf('Nhà > Kệ A', 'Kệ'), 'Kệ A')
        self.assertEqual(category_leaf('Trang chủ > Kệ', 'Kệ'), UNKNOWN_CATEGORY)

    def test_typed_old_title_and_direct_fallback(self):
        data = {'name': 'Mẫu mới', 'categories': {'name': 'Gia dụng'},
                'breadcrumbs': [{'type': 'product', 'name': 'Mẫu cũ'}]}
        self.assertEqual(tiki_category(data), 'Gia dụng')
        data['breadcrumbs'].insert(0, {'type': 'category', 'name': 'Ấm điện'})
        self.assertEqual(tiki_category(data), 'Ấm điện')

    def test_master_precedes_review_history_within_platform(self):
        raw = pd.DataFrame([review('a', platform=' SHOP '), review('b', product_name='Tên cũ'),
                            review('a', platform='other', category='Sách')])
        catalog = pd.DataFrame([review('x', product_name='Mẫu B', category='Nhà > Bếp > Mẫu B')])
        result = report_products(raw, catalog)
        self.assertEqual(result.category.tolist(), ['Bếp', 'Bếp', 'Sách'])
        self.assertEqual(result.product_name.tolist(), ['Mẫu B', 'Mẫu B', 'Mẫu A'])
        self.assertEqual(raw.product_name.iloc[1], 'Tên cũ')

    def test_ambiguous_accentless_spelling_stays_separate(self):
        labels = ['ban', 'Bàn', 'Bán', 'Sua', 'Sữa']
        rows = [review(str(i), product_id=str(i), category=c) for i, c in enumerate(labels)]
        self.assertEqual(report_products(pd.DataFrame(rows)).category.tolist(), labels[:3] + ['Sữa'] * 2)

    def test_product_filter_separates_same_titles_and_cross_platform_ids(self):
        data = pd.DataFrame([review('a'), review('a', product_id='q'), review('a', platform='other')])
        self.assertEqual(len(set(product_catalog(data).values())), 3)
        result = filter_reviews(data, {'product': product_keys(data).iat[1]})
        self.assertEqual(result.product_id.tolist(), ['q'])


class FilterTests(unittest.TestCase):
    def test_public_unique_full_keys_only(self):
        data = pd.DataFrame([review('x'), review(' x ', platform=' SHOP '), review('x', platform='mock_a'),
                             review('x', product_id='q'), review(''), review(''), review('y', rating=1.5)])
        self.assertEqual(filter_reviews(data, {}).review_id.tolist(), ['x', 'x', '', ''])

    def test_restored_and_referred_rows_in_both_scopes(self):
        data = pd.DataFrame([
            review('a', is_valid_for_analysis='False', review_restored='1', filter_status='SPAM'),
            review('b', is_valid_for_analysis='0', review_restored='False'),
            review('c', sentiment_status='needs_review', pred_quality_sentiment='negative'),
            review('d', sentiment_status='excluded'), review('e', sentiment_status='not_eligible'),
        ])
        self.assertEqual(filter_reviews(data, {}).review_id.tolist(), ['a'])
        wide = filter_reviews(data, {'valid_only': False})
        self.assertEqual(reporting_status(wide).iloc[[0, 2, 3]].tolist(), ['VALID', 'NEEDS_REVIEW', 'EXCLUDED'])
        metrics = scope_metrics(wide)
        self.assertEqual((metrics.total, metrics.valid, metrics.unfavorable), (5, 1, 0))

    def test_vietnam_month_boundary_matches_single_day_and_chart(self):
        data = pd.DataFrame([review(str(i), created_at=t) for i, t in enumerate([
            '2025-01-31T16:59:59Z', '2025-01-31T17:00:00Z', '2025-02-01 23:59:59', None,
        ])])
        selected = filter_reviews(data, {'dates': (date(2025, 2, 1),) * 2})
        month = evidence_rows(data, {'kind': 'month', 'value': '2025-02'}, {})
        self.assertEqual(selected.review_id.tolist(), ['1', '2'])
        self.assertEqual(month.review_id.tolist(), selected.review_id.tolist())

    def test_no_scored_rows_has_no_rate(self):
        data = pd.DataFrame([review('a', sentiment_predicted='', absa_prediction_status='no_vocabulary')])
        self.assertIsNone(scope_metrics(data).unfavorable_rate)
        self.assertTrue(pd.isna(category_summary(data).unfavorable_rate.iat[0]))
        self.assertIsNone(scope_metrics(data.iloc[:0]).mean_rating)


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.view = pd.DataFrame([
            review('a', pred_quality_sentiment='mixed', pred_delivery_sentiment='negative', like_count=5),
            review('b', sentiment_predicted='mixed', pred_quality_sentiment='negative'),
            review('c', rating=1, absa_prediction_status='no_vocabulary', pred_price_sentiment='negative'),
            review('d', rating=3, sentiment_predicted='negative'),
            review('e', rating=4, pred_price_sentiment='positive'),
        ], index=[2, 7, 8, 11, 15])

    def test_sources_and_scored_denominators(self):
        signals = review_signals(self.view)
        self.assertEqual(signals.unfavorable_source.tolist(), [
            'Chất lượng · Giao hàng', 'Cảm xúc chung · Chất lượng', '', 'Cảm xúc chung', '',
        ])
        counts = scope_metrics(self.view)
        self.assertEqual((counts.overall, counts.absa, counts.with_opinions, counts.pairs), (5, 4, 3, 4))
        self.assertEqual((counts.unfavorable, counts.aspect_only, counts.unfavorable_rate), (3, 1, 60))
        self.assertEqual(self.view.sentiment_predicted.iat[0], 'positive')

    def test_absa_chart_excludes_unprocessed_pairs(self):
        counts = aspect_sentiment_counts(self.view)
        self.assertEqual(counts.loc['price', 'negative'], 0)
        self.assertEqual(counts.loc['quality', 'mixed'], 1)
        self.assertEqual(counts.to_numpy().sum(), scope_metrics(self.view).pairs)

    def test_attention_union_uses_overall_only_for_star_disagreement(self):
        details, _ = cached_report(self.view, {}, build_report)
        self.assertEqual(attention_summary(details), dict(count=4, low_rating_count=3,
                                                         mismatch_count=2, overlap_count=1))
        self.assertEqual(review_attention_rows(details).review_id.tolist(), list('abcd'))
        self.assertEqual(evidence_rows(self.view, {'kind': 'mismatch'}, {}).review_id.tolist(), ['b', 'c'])
        self.assertEqual(evidence_rows(self.view, {'kind': 'liked_unfavorable'}, {}).review_id.tolist(), ['a'])

    def test_category_chart_matches_evidence_and_csv_with_embedded_newline(self):
        self.view.loc[2, 'comment_text_raw'] = 'Dùng tốt, nhưng\n"giao chậm"'
        group = category_summary(self.view).iloc[0]
        rows = evidence_rows(self.view, {'kind': 'category_unfavorable', 'value': group.category}, {})
        self.assertEqual((group.low_rating, group.unfavorable, group.unfavorable_rate), (1, 3, 60))
        payload = listing_csv(rows, ['comment_text_raw'])
        self.assertTrue(payload.startswith(b'\xef\xbb\xbf'))
        records = list(csv.DictReader(io.StringIO(payload.decode('utf-8-sig'), newline='')))
        self.assertEqual([r['Mã đánh giá'] for r in records], ['a', 'b', 'd'])
        self.assertEqual(records[0]['Ngành hàng'], group.category)
        self.assertEqual(records[0]['Nguồn ý tiêu cực'], 'Chất lượng · Giao hàng')
        self.assertEqual(records[0]['Nội dung nhận xét'], self.view.comment_text_raw.iat[0])

    def test_keyword_whole_words_fallback_and_one_hit_per_review(self):
        self.view['comment_text_clean'] = ['Giá_rẻ, giá tốt', 'đánh giá', 'giáo trình', '', 'ổn']
        self.view['comment_text_raw'] = 'giá cao'
        words = {'price': ['giá']}
        _, summary = cached_report(self.view, words, build_report)
        selected = evidence_rows(self.view, {'kind': 'aspect', 'value': 'price'}, words)
        self.assertEqual(summary['aspect_coverage']['price']['reviews'], 2)
        self.assertEqual(selected.review_id.tolist(), ['a', 'd'])

    def test_stale_filter_never_opens_all_reviews(self):
        self.assertTrue(evidence_rows(self.view, {'kind': 'removed'}, {}).empty)
        self.assertTrue(evidence_rows(self.view, {'kind': 'aspect', 'value': 'old'}, {}).empty)
