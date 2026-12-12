"""Collection UI state checks; all workers, history and files are fixtures."""
from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest
from ui.collection import _history_table_html, _product_preview_html


SCRIPT = '''
from unittest.mock import patch
import queue
import pandas as pd
import streamlit as st
import ui.collection as collection

class FixtureThread:
    def __init__(self, target, kwargs, daemon):
        self.target, self.kwargs, self.alive = target, kwargs, True
    def start(self):
        self.target(**self.kwargs)
    def is_alive(self):
        return self.alive

def worker(**kwargs):
    st.session_state.worker_calls = st.session_state.get('worker_calls', 0) + 1
    st.session_state.worker_kwargs = {k:v for k,v in kwargs.items() if k != 'log_queue'}
    kwargs['log_queue'].put({'type':'progress','message':'Đang nhận dữ liệu <giữ nguyên> từ sàn'})
    if st.session_state.get('outcome'):
        kwargs['log_queue'].put({'type':'result', 'status': st.session_state.outcome,
            'analysis_ready':st.session_state.get('analysis_ready',False),
            'source_warning':'Tiki từ chối yêu cầu (HTTP 403).' if st.session_state.outcome == 'failed' else '',
            'error':'FIXTURE_ERROR_FOR_ADMIN', 'platform':kwargs['platform'], 'product_id':kwargs['product_id'],
            'collected':3 if st.session_state.outcome == 'partial' else 0,
            'requested':kwargs['max_reviews'], 'inserted':None, 'updated':None,
            'not_received':kwargs['max_reviews'], 'duplicates_in_batch':0, 'preview':[]})
        kwargs['log_queue'].put('__DONE__')

def clear_cache():
    st.session_state.clear_calls = st.session_state.get('clear_calls',0) + 1

def load_history():
    return pd.DataFrame([{'platform':'tiki','product_id':'p1','product_name':'<img src=x onerror=alert(1)>',
       'requested_reviews':1200,'reviews_collected':1000,'reviews_upserted':999,
       'status':'partial','started_at':'2026-12-12T01:00:00Z','completed_at':None}])

with patch.object(collection.threading,'Thread',FixtureThread):
    if st.session_state.get('show_admin'):
        collection.render_collection_admin_files(st.session_state.get('output_dir','no-fixture-files'))
    else:
        collection.render_collection(worker,lambda *args:None,sql_server='fixture',database_name='fixture',
            output_dir='no-fixture-files',clear_data_cache=clear_cache,load_history=load_history)
'''


def markup(app):
    return '\n'.join(item.value for item in app.markdown)


def active_step(app):
    text = next(item.value for item in app.markdown if 'collection-steps' in item.value)
    return int(re.search(r'aria-current="step"><span class="collection-step-number">(\d)', text).group(1))


def ready_app():
    app = AppTest.from_string(SCRIPT, default_timeout=20).run()
    app.text_input(key='collection_url').set_value('https://tiki.vn/a-p123.html').run()
    app.button(key='collection_check').click().run()
    assert not app.exception, app.exception
    return app


class FinalCollectionTests(unittest.TestCase):
    def test_steps_follow_real_confirmation_job_completion_and_new_draft(self):
        app = AppTest.from_string(SCRIPT, default_timeout=20).run()
        self.assertEqual(active_step(app), 1)
        self.assertEqual(app.button(key='collection_check').proto.type, 'primary')
        app.text_input(key='collection_url').set_value('https://tiki.vn/a-p123.html').run()
        app.button(key='collection_check').click().run()
        self.assertEqual(active_step(app), 2)
        self.assertNotIn('worker_calls', app.session_state)
        app.button(key='collection_start').click().run()
        self.assertFalse(app.exception)
        self.assertEqual(active_step(app), 3)
        self.assertTrue(app.text_input(key='collection_url').disabled)
        self.assertTrue(app.button(key='collection_check').disabled)
        self.assertEqual(app.session_state.worker_calls, 1)
        job = app.session_state['collection_job']
        job['events'].put({'type':'result', 'status':'completed','analysis_ready':True,
            'platform':'tiki','product_id':'123','collected':100,'requested':100,
            'inserted':90,'updated':10,'not_received':0,'duplicates_in_batch':0,'preview':[]})
        job['events'].put('__DONE__')
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(active_step(app), 4)
        self.assertEqual(app.session_state.clear_calls, 1)
        app.text_input(key='collection_url').set_value('https://tiki.vn/b-p456.html').run()
        self.assertEqual(active_step(app), 1)
        app.button(key='collection_check').click().run()
        self.assertEqual(active_step(app), 2)
        self.assertEqual(app.session_state.worker_calls, 1)

    def test_progress_is_indeterminate_and_escapes_stage_text(self):
        app = ready_app()
        app.button(key='collection_start').click().run()
        self.assertFalse(app.exception)
        progress = next(item.value for item in app.markdown if '<progress ' in item.value)
        self.assertNotRegex(progress, r'\svalue=')
        self.assertNotIn('%', progress)
        self.assertIn('&lt;giữ nguyên&gt;', progress)
        self.assertEqual(active_step(app), 3)

    def test_source_403_stays_failed_and_retry_keeps_draft_without_restarting(self):
        app = ready_app()
        app.session_state['outcome'] = 'failed'
        app.button(key='collection_start').click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any('HTTP 403' in item.value for item in app.warning))
        self.assertTrue(any('Chưa hoàn tất' in item.value for item in app.error))
        self.assertFalse(app.success)
        self.assertNotIn('FIXTURE_ERROR_FOR_ADMIN', markup(app))
        self.assertFalse(any(item.key == 'collection_open_product' for item in app.button))
        app.button(key='collection_retry').click().run()
        self.assertFalse(app.exception)
        self.assertEqual(active_step(app), 1)
        self.assertEqual(app.text_input(key='collection_url').value, 'https://tiki.vn/a-p123.html')
        self.assertEqual(app.session_state.worker_calls, 1)

    def test_partial_with_analysis_ready_can_open_and_has_truthful_counts(self):
        app = ready_app()
        app.session_state['outcome'] = 'partial'
        app.session_state['analysis_ready'] = True
        app.button(key='collection_start').click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.warning)
        self.assertFalse(app.button(key='collection_open_product').disabled)
        html = markup(app)
        self.assertIn('Chưa xác định', html)
        self.assertIn('kpi-card', html)
        self.assertIn('Nhận được', html)

    def test_preview_escapes_name_category_and_keeps_local_check_claim(self):
        html = _product_preview_html({'name':'<img src=x onerror=alert(1)>','category':'<script>test</script>',
            'maximum':100,'preprocess':False}, {'platform':'tiki','product_id':'123'})
        self.assertNotIn('<img', html)
        self.assertNotIn('<script>', html)
        self.assertIn('&lt;img', html)
        self.assertIn('chưa xác nhận sản phẩm tồn tại', html)
        self.assertIn('Chỉ lưu đánh giá gốc', html)

    def test_history_escapes_values_formats_numbers_and_leaves_source_unchanged(self):
        history = pd.DataFrame([{'platform':'tiki','product_id':'<b>p1</b>',
            'product_name':'<img src=x onerror=alert(1)>','requested_reviews':1200,
            'reviews_collected':1000,'reviews_upserted':999,'status':'partial',
            'started_at':'2026-12-12T01:00:00Z','completed_at':None},
            {'platform':'shopee','status':'<svg onload=alert(1)>','reviews_collected':None}])
        original = history.copy(deep=True)
        html = _history_table_html(history)
        pd.testing.assert_frame_equal(history, original)
        self.assertNotIn('<img', html)
        self.assertNotIn('<svg', html)
        self.assertIn('&lt;img', html)
        self.assertIn('collection-status-partial', html)
        self.assertIn('collection-status-unknown', html)
        self.assertIn('1.200', html)
        self.assertIn('1.000', html)
        self.assertIn('12/12/2026 08:00', html)
        self.assertIn('Tiki', html)
        self.assertIn('Shopee', html)

    def test_files_and_execution_logs_are_only_in_admin_and_keys_still_work(self):
        app = ready_app()
        app.session_state['outcome'] = 'failed'
        app.button(key='collection_start').click().run()
        self.assertFalse(any(item.key == 'collection_show_files' for item in app.checkbox))
        with tempfile.TemporaryDirectory() as folder:
            Path(folder,'fixture.csv').write_text('review_id,comment_text\n1,Nguyên văn\n',encoding='utf-8-sig')
            app.session_state['output_dir'] = folder
            app.session_state['show_admin'] = True
            app.run()
            self.assertFalse(app.exception)
            self.assertTrue(any('FIXTURE_ERROR_FOR_ADMIN' in item.value for item in app.code))
            app.checkbox(key='collection_show_files').check().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.selectbox(key='collection_raw_file').value.name, 'fixture.csv')
            downloads = app.get('download_button')
            self.assertEqual(len(downloads), 1)
            self.assertEqual(downloads[0].label, 'Tải tệp gốc dưới dạng bảng tiếng Việt')


if __name__ == '__main__':
    unittest.main()
