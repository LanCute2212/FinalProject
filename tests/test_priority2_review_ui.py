"""Streamlit review choices, scope and exports use synthetic rows without SQL writes."""
import csv
import io
import unittest
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from ui.filters import default_filters, filter_reviews, valid_review_mask
from ui.presentation import review_csv_bytes
from ui.reporting import review_attention_rows
from ui.review_decisions import SESSION, decision_id, with_session_decisions
from ui.trained_absa import attach_absa_predictions


class ReviewScopeTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(platform='Tiki', product_id='P1', review_id='R1', rating=2,
                        comment_text_raw='  Giao sớm, nhưng… ', sentiment_status='needs_review',
                        sentiment_predicted='', routing_reason_vn='Thiếu vế sau.', is_valid_for_analysis=True)

    def test_decision_key_uses_raw_text_and_full_identity(self):
        key = decision_id(self.row)
        self.assertIsNotNone(key)
        self.assertEqual(key, decision_id(dict(self.row, platform=' tiki ', rating=5)))
        self.assertNotEqual(key, decision_id(self.row, simulator=True))
        for col in ('platform', 'product_id', 'review_id', 'comment_text_raw'):
            self.assertNotEqual(key, decision_id(dict(self.row, **{col: 'different'})))
        self.assertIsNone(decision_id(dict(self.row, product_id='')))
        self.assertIsNotNone(decision_id({'text': 'Mùi hơi kho'}, simulator=True))

    def test_session_choice_only_on_matching_pending_row_and_csv(self):
        key = decision_id(self.row)
        frame = pd.DataFrame([self.row, dict(self.row, review_id='R2'), dict(self.row, sentiment_status='excluded'),
                              dict(self.row, sentiment_status='predicted', sentiment_predicted='negative')], index=[1] * 4)
        view = with_session_decisions(frame, {key: 'positive'})
        self.assertEqual(view.session_assessment.tolist(), ['Tích cực', '', '', ''])
        pd.testing.assert_frame_equal(frame, view[frame.columns])
        self.assertNotIn('session_assessment', frame)
        data = review_csv_bytes(view[['comment_text_raw', 'routing_reason_vn', 'session_assessment', 'sentiment_status']])
        export = list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
        self.assertEqual(export[0]['Nhận định của bạn trong phiên'], 'Tích cực')
        self.assertEqual(export[0]['Trạng thái phân tích cảm xúc'], 'Cần người nhận định')
        self.assertEqual(export[0]['Lý do xử lý nội dung'], 'Thiếu vế sau.')
        self.assertIn(self.row['comment_text_raw'], export[0].values())
        self.assertEqual(export[1]['Nhận định của bạn trong phiên'], '')
        self.assertEqual(with_session_decisions(frame, {}).session_assessment.tolist(), [''] * 4)

    def test_attention_scope_cannot_count_referrals_or_excluded(self):
        frame = pd.DataFrame([self.row, dict(self.row, review_id='R2', sentiment_status='excluded'),
                              dict(self.row, review_id='R3', sentiment_status='predicted', sentiment_predicted='negative',
                                   is_valid_for_analysis=False, review_restored=True),
                              dict(self.row, review_id='R4', sentiment_status='not_eligible'),
                              dict(self.row, review_id='R5', sentiment_status='predicted', rating=0,
                                   is_valid_for_analysis=False, review_restored=True)])
        frame['rating_text_contradiction'] = 'LOW_RATING_WITH_POSITIVE_SIGNAL'
        self.assertEqual(valid_review_mask(frame).tolist(), [False, False, True, False, False])
        self.assertEqual(review_attention_rows(frame).review_id.tolist(), ['R3'])
        self.assertEqual(filter_reviews(frame, default_filters()).review_id.tolist(), ['R3'])
        self.assertEqual(len(filter_reviews(frame, dict(default_filters(), valid_only=False))), 4)

    def test_referral_does_not_show_an_old_prediction_warning(self):
        from ui.review_workflow import review_reasons
        row = dict(self.row, rating=4, rating_text_contradiction='LOW_RATING_WITH_POSITIVE_SIGNAL')
        self.assertFalse(review_reasons(row))
        self.assertTrue(review_reasons(dict(row, sentiment_status='predicted')))

    def test_absa_display_is_explicit_even_without_a_bundle(self):
        frame = pd.DataFrame([self.row, dict(self.row, comment_text_raw='Chưa dùng', sentiment_status='excluded')])
        with patch('ui.trained_absa.shared_absa_bundle', return_value=None):
            view = attach_absa_predictions(frame)
        self.assertIn('Phần đã rõ', view.absa_sentiment_display.iat[0])
        self.assertIn('Tích cực', view.absa_sentiment_display.iat[0])
        self.assertEqual(view.absa_sentiment_display.iat[1], 'Đã loại khỏi phân tích')
        self.assertEqual(view.sentiment_predicted.tolist(), ['', ''])


class StreamlitReviewTests(unittest.TestCase):
    def test_queue_navigation_and_reset_preserve_original_filter(self):
        page = AppTest.from_string('''
import streamlit as st
import app
from ui.filters import default_filters
st.session_state.setdefault('seller_page', 'Tất cả đánh giá')
st.session_state.setdefault('review_scope', default_filters())
if st.session_state.seller_page == 'Sản phẩm':
    st.button('return', on_click=app.return_from_product)
else:
    st.radio('scope', ['scope', 'needs_review', 'excluded'], key='review_content_scope')
    st.button('product', on_click=app.open_review_product, args=('tiki','demo'))
    st.button('reset', on_click=app.reset_review_scope)
''', default_timeout=35).run()
        for mode in ('needs_review', 'excluded'):
            page.radio[0].set_value(mode).run()
            page.button[0].click().run()
            self.assertFalse(page.exception)
            self.assertFalse(page.session_state.review_scope['valid_only'])
            page.button[0].click().run()
            self.assertTrue(page.session_state.review_scope['valid_only'])
            self.assertEqual(page.radio[0].value, mode)
            page.button[1].click().run()
            self.assertEqual(page.radio[0].value, 'scope')

    def test_radio_preserves_scopes_even_with_valid_only_checked(self):
        page = AppTest.from_string('''
import pandas as pd
import streamlit as st
from ui.filters import default_filters
from ui.review_decisions import content_scope
frame = pd.DataFrame({'review_id': [1, 2, 3, 4, 5], 'rating': [3, 3, 3, 1, 3],
    'platform': ['tiki'] * 4 + ['mock_demo'], 'is_valid_for_analysis': [True] * 5,
    'sentiment_status': ['predicted', 'needs_review', 'excluded', 'needs_review', 'excluded']})
view, status = content_scope(frame, dict(default_filters(), ratings=(2, 5)))
st.session_state.ids = view.review_id.tolist()
''', default_timeout=35).run()
        self.assertFalse(page.exception)
        self.assertEqual(page.session_state.ids, [1])
        for choice, ids in [('needs_review', [2]), ('excluded', [3]), ('scope', [1])]:
            page.radio(key='review_content_scope').set_value(choice).run()
            self.assertFalse(page.exception)
            self.assertEqual(page.session_state.ids, ids)

    def test_choose_change_and_clear_with_no_database(self):
        page = AppTest.from_string('''
import streamlit as st
from ui.review_decisions import render_assessment
row = {'platform':'tiki', 'product_id':'A', 'review_id':'B', 'comment_text_raw':'Giao sớm, nhưng…',
       'sentiment_status':'needs_review', 'routing_reason_vn':'Thiếu vế sau.',
       'review_evidence_json':'{"delivery":{"positive":"Giao sớm"}}'}
render_assessment(row)
''', default_timeout=35).run()
        self.assertFalse(page.exception)
        self.assertIn('Thiếu vế sau', page.warning[0].value)
        self.assertIn('Giao sớm', page.text[0].value)
        self.assertEqual(page.selectbox[0].value, '')
        for choice in ('negative', 'mixed', 'excluded', ''):
            page.selectbox[0].select(choice)
            page.button[0].click().run()
            self.assertFalse(page.exception)
            self.assertEqual(list(page.session_state[SESSION].values()), [choice] if choice else [])

    def test_exclusion_or_missing_identity_never_creates_an_assessment(self):
        page = AppTest.from_string('''
from ui.review_decisions import render_assessment
render_assessment({'sentiment_status':'excluded', 'routing_reason_vn':'Quảng cáo'})
render_assessment({'sentiment_status':'needs_review', 'text':'to'})
''', default_timeout=35).run()
        self.assertFalse(page.exception)
        self.assertIn('Quảng cáo', page.info[0].value)
        self.assertFalse(page.selectbox)
        self.assertFalse(page.button)

    def test_simulator_routes_raw_text_and_does_not_reuse_old_choice(self):
        page = AppTest.from_string('''
from unittest.mock import patch
import app
with patch.object(app, '_shared_model_paths', return_value={}), patch('ui.trained_absa.shared_absa_bundle', return_value=None):
    app.render_absa_simulator({})
''', default_timeout=65).run()
        self.assertFalse(page.exception)
        page.selectbox(key='simulator_example').select('Cần người nhận định').run()
        next(b for b in page.button if b.label == 'Phân tích đánh giá ngay').click().run()
        self.assertFalse(page.exception)
        self.assertFalse(page.error)
        row = page.session_state.simulator_result[1]
        self.assertEqual((row['sentiment_status'], row['sentiment_predicted']), ('needs_review', ''))
        self.assertEqual(row['pred_delivery_sentiment'], 'positive')
        next(c for c in page.selectbox if c.label == 'Nhận định của bạn').select('mixed')
        next(b for b in page.button if b.label == 'Ghi nhận trong phiên').click().run()
        self.assertEqual(list(page.session_state[SESSION].values()), ['mixed'])
        page.text_area(key='simulator_text').input('Nhập mã ngay để được giảm 35%!').run()
        self.assertFalse(page.warning)
        next(b for b in page.button if b.label == 'Phân tích đánh giá ngay').click().run()
        self.assertFalse(page.exception)
        self.assertFalse(page.error)
        self.assertEqual(page.session_state.simulator_result[1]['sentiment_status'], 'excluded')
        self.assertFalse(any(c.label == 'Nhận định của bạn' for c in page.selectbox))


if __name__ == '__main__':
    unittest.main()
