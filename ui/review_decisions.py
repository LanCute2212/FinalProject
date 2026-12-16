"""Seller review decisions live only in this session, separate from model and SQL labels."""
from __future__ import annotations

from hashlib import sha256
import json

import pandas as pd
import streamlit as st

from src.sentiment_schema import LABEL_NAMES
from ui.filters import filter_reviews
from ui.presentation import format_number
from ui.reporting import aspect_label_vn


OPTIONS = {'': 'Chưa thể kết luận', **LABEL_NAMES, 'excluded': 'Không có ý kiến đánh giá'}
SESSION = 'review_decisions_by_content'


def decision_id(row, *, simulator=False):
    """Bind a session decision to both the transaction and its original wording."""
    from ui.review_workflow import review_identity, review_text
    identity = ('simulator',) if simulator else review_identity(row)
    if not identity:
        return None
    payload = json.dumps([*identity, review_text(row)], ensure_ascii=False)
    return sha256(payload.encode('utf-8')).hexdigest()


def with_session_decisions(frame: pd.DataFrame, saved: dict) -> pd.DataFrame:
    result = frame.copy()
    decisions = [''] * len(frame)
    if 'sentiment_status' in frame:
        for i, status in enumerate(frame['sentiment_status']):
            if isinstance(status, str) and status == 'needs_review':
                ident = decision_id(frame.iloc[i])
                key = saved.get(ident) if ident else None
                decisions[i] = OPTIONS.get(key, '') if key else ''
    result['session_assessment'] = decisions
    return result


def render_assessment(row, *, simulator=False):
    """Prompt without preselecting any polarity. No shared follow-up writes."""
    status = row.get('sentiment_status')
    if status == 'excluded':
        st.info('Đã loại khỏi phân tích. ' + str(row.get('routing_reason_vn', '')))
        return
    if status != 'needs_review':
        return
    st.warning('Cần người nhận định. ' + str(row.get('routing_reason_vn', '')))
    proof = row.get('review_evidence_json')
    if isinstance(proof, str) and proof:
        for aspect, signs in json.loads(proof).items():
            for sign, span in signs.items():
                st.text(f'{aspect_label_vn(aspect)} · {LABEL_NAMES[sign]} · “{span}”', width='stretch')
    ident = decision_id(row, simulator=simulator)
    if ident is None:
        st.caption('Thiếu mã đánh giá nên chưa thể ghi nhận lựa chọn cho riêng câu này.')
        return
    saved = st.session_state.setdefault(SESSION, {})
    previous = saved.get(ident, '')
    st.caption('Cảm xúc chung đang để trống. Lựa chọn của bạn chỉ lưu trong phiên này, tách riêng khỏi dự đoán và dữ liệu huấn luyện.')
    if not simulator:
        st.caption('Bạn có thể tải lựa chọn cùng danh sách đang xem trước khi đóng phiên.')
    with st.form(f'assess_review_{ident}'):
        choice = st.selectbox('Nhận định của bạn', list(OPTIONS), index=list(OPTIONS).index(previous),
                              format_func=OPTIONS.get, key=f'assessment_value_{ident}')
        submitted = st.form_submit_button('Ghi nhận trong phiên')
    if submitted:
        if choice:
            saved[ident] = choice
        else:
            saved.pop(ident, None)
        if not simulator:
            st.rerun()
    if saved.get(ident):
        st.success('Đã ghi nhận trong phiên · ' + OPTIONS[saved[ident]])


def _on_content_change():
    from ui.review_workflow import reset_review_browser
    st.session_state['risk_review_statuses'] = []
    reset_review_browser('all_reviews')


def content_scope(frame, applied):
    """Allow inspection of referrals even under the default valid-only scope."""
    context = filter_reviews(frame, {**applied, 'valid_only': False})
    status = context['sentiment_status']
    pending = status.eq('needs_review')
    excluded = status.eq('excluded')
    ordinary = filter_reviews(frame, applied) if applied.get('valid_only', True) else context
    if not pending.any() and not excluded.any():
        return ordinary.copy(), ''
    counts = {'scope': len(ordinary), 'needs_review': int(pending.sum()), 'excluded': int(excluded.sum())}
    labels = {'scope': 'Theo bộ lọc', 'needs_review': 'Cần người nhận định', 'excluded': 'Đã loại khỏi phân tích'}
    mode = st.radio('Phân loại nội dung', list(counts), horizontal=True, key='review_content_scope',
                    format_func=lambda value: f'{labels[value]} ({format_number(counts[value])})',
                    on_change=_on_content_change)
    if mode == 'scope':
        return ordinary.copy(), ''
    result = context.loc[pending if mode == 'needs_review' else excluded].copy()
    if mode == 'needs_review':
        assessed = with_session_decisions(result, st.session_state.get(SESSION, {}))
        done = int(assessed['session_assessment'].ne('').sum())
        st.caption(f'Đã nhận định {done}/{len(result)} trong phiên. Mở chi tiết một đánh giá để đọc nguyên văn và tự phân loại.')
    else:
        st.caption('Những nội dung này vẫn được giữ để đối chiếu. Chúng không được tính vào các chỉ số cảm xúc.')
    return result, labels[mode]
