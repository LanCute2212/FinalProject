"""Bounded review lists, full-text reading and shared follow-up states.

The workflow uses copies for presentation; it never changes review text or model
labels. Shared state is stored beside the reviews in the configured SQL Server.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha1
from html import escape
import json
import logging
import math
from typing import Any

import pandas as pd
import streamlit as st

from src.storage.sql_server_store import (
    DEFAULT_DATABASE_NAME, FollowupConflictError, SQLServerStore,
)
from ui.presentation import (
    format_date, format_number, review_csv_bytes, review_table_columns, review_table_data,
    review_table_style,
)
from ui.reporting import (
    CONTRADICTION_CODES, aspect_label_vn, review_signals, unique_review_rows,
)


logger = logging.getLogger(__name__)
FOLLOWUP_LABELS = {
    "unseen": "Chưa xem",
    "reviewed": "Đã xem",
    "following": "Cần theo dõi",
}
IDENTITY_COLUMNS = ("platform", "product_id", "review_id")
PAGE_SIZES = (25, 50, 100)
_BROWSER_LAYOUT = ContextVar("review_browser_layout", default=None)


@contextmanager
def review_browser_layout(**targets):
    """Place native controls in a caller's toolbar without retaining UI objects.

    The context is local to the current render, including nested render helpers;
    it is always reset, so sessions cannot inherit another session's containers.
    """
    token = _BROWSER_LAYOUT.set({**review_browser_layout_targets(), **targets})
    try:
        yield
    finally:
        _BROWSER_LAYOUT.reset(token)


def review_browser_layout_targets():
    """Return a copy so nested helpers cannot mutate their caller's layout."""
    return dict(_BROWSER_LAYOUT.get() or {})


def _text(value: Any) -> str:
    if value is None:
        return ""
    try:
        if bool(pd.isna(value)):
            return ""
    except (ValueError, TypeError):
        pass
    return str(value).strip()


def review_identity(row) -> tuple[str, str, str] | None:
    """The full case-sensitive product/review key, with normalized platform."""
    identity = tuple(_text(row.get(column)) for column in IDENTITY_COLUMNS)
    if not all(identity):
        return None
    return identity[0].casefold(), identity[1], identity[2]


def review_choice_key(row, position: int) -> str:
    """Complete keys survive sorting; incomplete rows stay individually readable."""
    identity = review_identity(row)
    payload = identity if identity else ("missing", position, _text(row.get("comment_text_raw")))
    return json.dumps(payload, ensure_ascii=False)


def review_scope_fingerprint(frame: pd.DataFrame) -> str:
    """Identify the ordered population so changed filters cannot leave stale pages."""
    columns = [column for column in (*IDENTITY_COLUMNS, "created_at", "rating", "comment_text_raw", "comment_text") if column in frame]
    values = frame.loc[:, columns].astype("string").fillna("")
    digest = sha1(pd.util.hash_pandas_object(values, index=False).values.tobytes())
    digest.update(str(len(frame)).encode("ascii"))
    return digest.hexdigest()


def page_bounds(total: int, page: int, page_size: int) -> tuple[int, int, int, int]:
    """Return bounded one-based page, page count and a zero-based slice."""
    if page_size not in PAGE_SIZES:
        raise ValueError("Số dòng mỗi trang phải là 25, 50 hoặc 100.")
    total = max(0, int(total))
    pages = max(1, math.ceil(total / page_size))
    page = min(pages, max(1, int(page)))
    start = (page - 1) * page_size
    return page, pages, start, min(total, start + page_size)


def attach_followups(frame: pd.DataFrame, followups: pd.DataFrame) -> pd.DataFrame:
    """Attach exact-key states without joining away or multiplying source rows."""
    states = {}
    for row in followups.to_dict("records"):
        identity = review_identity(row)
        if identity:
            states[identity] = row
    result = frame.copy(deep=True)
    keys = frame.reindex(columns=IDENTITY_COLUMNS)
    records = [states.get(review_identity(row), {}) for row in keys.to_dict("records")]
    result["followup_status"] = [row.get("followup_status", "unseen") for row in records]
    result["followup_version"] = [int(row.get("followup_version", 0)) for row in records]
    return result


def distinct_review_rows(frame: pd.DataFrame) -> pd.DataFrame:
    """An aspect-expanded review appears once; incomplete identities stay separate."""
    return unique_review_rows(frame).copy()


def _signal_source(row) -> str:
    if "unfavorable_source" in row:
        return _text(row.get("unfavorable_source"))
    return review_signals(pd.DataFrame([row]))["unfavorable_source"].iat[0]


def listing_csv(frame: pd.DataFrame, columns) -> bytes:
    """Export the entire post-follow-up listing with traceable business keys."""
    result = frame.copy()
    if "unfavorable_source" not in result:
        result["unfavorable_source"] = review_signals(result)["unfavorable_source"]
    if "followup_status" in result:
        result["followup_status"] = result["followup_status"].map(FOLLOWUP_LABELS).fillna("Chưa nạp được")
    export = [*IDENTITY_COLUMNS, "product_name", "category", *columns, "unfavorable_source",
              "rating_text_contradiction", "followup_status"]
    return review_csv_bytes(result.loc[:, [key for key in dict.fromkeys(export) if key in result]])


def _has_contradiction(row) -> bool:
    if _text(row.get("sentiment_status")) not in ("", "predicted"):
        return False
    return _text(row.get("rating_text_contradiction")).upper() in CONTRADICTION_CODES


def review_reasons(row) -> list[str]:
    reasons = []
    source = _signal_source(row)
    if source:
        reasons.append(f"Có ý tiêu cực theo dự đoán ở {source}. Hãy đọc nguyên văn để xác nhận.")
    rating = pd.to_numeric(row.get("rating"), errors="coerce")
    if pd.notna(rating) and 1 <= rating <= 2:
        reasons.append("Khách hàng chấm 1–2 sao. Hãy đọc nhận xét để xác định điều chưa hài lòng.")
    if _has_contradiction(row):
        reasons.append("Số sao có thể khác cảm xúc mô hình dự đoán. Hãy đọc nguyên văn để xác nhận." if "sentiment_predicted" in row else "Quy tắc từ khóa gợi ý số sao có thể khác nội dung. Đây là dấu hiệu cần kiểm tra, chưa phải kết luận của mô hình cảm xúc.")
    return reasons


def review_text(row) -> str:
    """Read the original text, including its whitespace, without interpreting HTML."""
    for column in ("comment_text_raw", "comment_text", "text"):
        value = row.get(column)
        if _text(value):
            return str(value)
    return ""


def _open_store(factory, sql_server, database_name):
    return factory(
        server=sql_server or "localhost",
        database_name=database_name or DEFAULT_DATABASE_NAME,
        initialize=False,
    )


def _read_followup(identity, factory, sql_server, database_name):
    with _open_store(factory, sql_server, database_name) as store:
        current = store.get_review_followup(*identity)
    return current or {
        "followup_status": "unseen", "followup_note": "",
        "followup_version": 0, "followup_updated_at": None,
    }


def _close_detail(key):
    st.session_state[f"{key}_selected_review"] = ""
    st.session_state.pop(f"{key}_editor", None)
    view = dict(st.session_state.get(f"{key}_view", {}))
    view["selected_review"] = ""
    st.session_state[f"{key}_view"] = view


def reset_review_browser(key: str) -> None:
    """Reset a drill-down target from an on_click callback before it renders."""
    _close_detail(key)
    st.session_state[f"{key}_page"] = 1
    st.session_state[f"{key}_followup_filter"] = ""
    st.session_state[f"{key}_view"] = {
        "page": 1, "selected_review": "", "followup_filter": "",
        "page_size": st.session_state.get(f"{key}_page_size", 25),
    }
    for suffix in ("scope", "notice", "editor_unavailable", "followup_status", "followup_note"):
        st.session_state.pop(f"{key}_{suffix}", None)


def _change_page(key, delta):
    st.session_state[f"{key}_page"] += delta
    _close_detail(key)


def _select_page(key, page):
    st.session_state[f"{key}_page"] = page
    _close_detail(key)


def _render_all_reviews_pagination(key, page, pages):
    """Keep direct page navigation below the list, including its end points."""
    with st.container(key="all_reviews_pagination", horizontal=True, gap="small", vertical_alignment="center"):
        st.button("Trước", key=f"{key}_previous", disabled=page <= 1, on_click=_change_page, args=(key, -1))
        numbers = sorted({1, pages, *range(max(1, page - 1), min(pages, page + 1) + 1)})
        previous = 0
        for number in numbers:
            if previous and number > previous + 1:
                st.caption("…")
            st.button(
                format_number(number), key=f"{key}_page_{number}",
                type="primary" if number == page else "secondary",
                disabled=number == page, on_click=_select_page, args=(key, number),
                help=f"Trang {format_number(number)}" + (" đang xem" if number == page else ""),
            )
            previous = number
        st.button("Sau", key=f"{key}_next", disabled=page >= pages, on_click=_change_page, args=(key, 1))
    with st.expander("Đi đến trang cụ thể", expanded=False):
        st.number_input(
            "Trang", min_value=1, max_value=pages, step=1, key=f"{key}_page",
            on_change=_close_detail, args=(key,),
        )


def _restore_view(key):
    """Keep navigation state outside widget keys, which Streamlit cleans on exit."""
    view = st.session_state.get(f"{key}_view", {})
    for suffix in ("page", "page_size", "followup_filter", "selected_review"):
        widget_key = f"{key}_{suffix}"
        if widget_key not in st.session_state and suffix in view:
            st.session_state[widget_key] = view[suffix]


def _remember_view(key):
    st.session_state[f"{key}_view"] = {
        suffix: st.session_state.get(f"{key}_{suffix}")
        for suffix in ("page", "page_size", "followup_filter", "selected_review")
    }


def _set_editor(key, identity, snapshot):
    st.session_state[f"{key}_editor"] = {"identity": identity, **snapshot}
    st.session_state[f"{key}_followup_status"] = snapshot["followup_status"]
    st.session_state[f"{key}_followup_note"] = snapshot.get("followup_note") or ""


def _reload_editor(key, identity, factory, sql_server, database_name):
    try:
        snapshot = _read_followup(identity, factory, sql_server, database_name)
        _set_editor(key, identity, snapshot)
        st.session_state.pop(f"{key}_editor_unavailable", None)
        st.session_state[f"{key}_notice"] = ("info", "Đã nạp bản mới nhất. Nội dung biểu mẫu được thay bằng bản đã lưu.")
    except Exception:
        logger.exception("Could not reload review follow-up")
        st.session_state[f"{key}_notice"] = ("error", "Chưa nạp được bản mới. Nội dung bạn đang nhập vẫn được giữ; hãy thử lại.")


def _updated_label(value):
    if not _text(value):
        return ""
    try:
        timestamp = pd.Timestamp(value)
        if timestamp.tzinfo is None:
            timestamp = timestamp.tz_localize("UTC")
        return timestamp.tz_convert("Asia/Ho_Chi_Minh").strftime("%H:%M:%S %d/%m/%Y")
    except (ValueError, TypeError):
        return ""


@st.fragment(run_every="5s")
def _render_shared_status(identity, key, factory, sql_server, database_name):
    """Only this read-only area refreshes; an unsaved form is never rerendered."""
    try:
        current = _read_followup(identity, factory, sql_server, database_name)
    except Exception:
        st.caption("Chưa kiểm tra được cập nhật dùng chung. Biểu mẫu đang nhập được giữ nguyên.")
        return
    label = FOLLOWUP_LABELS.get(current["followup_status"], "Chưa xác định")
    updated = _updated_label(current.get("followup_updated_at"))
    st.caption(f"Trạng thái đã lưu: {label}" + (f" · Cập nhật {updated}" if updated else "") + ". Kiểm tra cập nhật mỗi 5 giây.")
    editor = st.session_state.get(f"{key}_editor", {})
    if int(current.get("followup_version", 0)) != int(editor.get("followup_version", 0)):
        st.warning("Bản đã lưu vừa thay đổi ở phiên khác. Ghi chú bạn đang nhập được giữ nguyên; nạp bản mới trước khi lưu tiếp.")


def _render_review_detail(row, key, factory, sql_server, database_name, on_open_product):
    st.markdown("##### Nội dung đầy đủ của đánh giá")
    st.button("Đóng chi tiết", key=f"{key}_close_detail", on_click=_close_detail, args=(key,))
    st.text(_text(row.get("product_name")) or "Sản phẩm chưa có tên", width="stretch")
    identity_labels = [_text(row.get("category"))]
    for field, label in (("product_id", "Mã sản phẩm"), ("review_id", "Mã đánh giá")):
        if _text(row.get(field)):
            identity_labels.append(f"{label} {_text(row.get(field))}")
    if any(identity_labels):
        st.text(" · ".join(filter(None, identity_labels)), width="stretch")
    rating = pd.to_numeric(row.get("rating"), errors="coerce")
    stars = f"{format_number(rating)} / 5 sao" if pd.notna(rating) else "Chưa có số sao"
    st.caption(" · ".join(filter(None, [
        _text(row.get("platform")).capitalize(), stars, format_date(row.get("created_at")),
        _text(row.get("reviewer_name")),
    ])))
    raw = review_text(row)
    if row.get("sentiment_display") and row.get("sentiment_status") not in ("needs_review", "excluded"):
        st.caption("Cảm xúc mô hình: " + str(row["sentiment_display"]))
    if row.get("absa_sentiment_display"):
        st.caption("Cảm xúc theo khía cạnh: " + str(row["absa_sentiment_display"]))
    if raw:
        st.text(raw, width="stretch")
    else:
        st.info("Đánh giá này chưa có nội dung nhận xét.")
    if row.get('sentiment_status') in ('needs_review', 'excluded'):
        from ui.review_decisions import render_assessment
        render_assessment(row)
    for reason in review_reasons(row):
        st.info(reason)
    identity = review_identity(row)
    if identity:
        from src.crawler.product_links import product_source_url
        source_url = product_source_url(identity[0], identity[1], _text(row.get("shop_id")))
        actions = st.container(horizontal=True)
        if source_url:
            actions.link_button("Mở sản phẩm trên sàn", source_url)
        if on_open_product:
            actions.button("Xem báo cáo sản phẩm", key=f"{key}_open_product", on_click=on_open_product, args=identity[:2])
    if not identity:
        st.warning("Đánh giá thiếu mã sàn, sản phẩm hoặc đánh giá. Bạn vẫn đọc được nội dung nhưng chưa thể lưu trạng thái theo dõi.")
        return
    editor = st.session_state.get(f"{key}_editor")
    if not editor or tuple(editor.get("identity", ())) != identity:
        try:
            snapshot = _read_followup(identity, factory, sql_server, database_name)
            _set_editor(key, identity, snapshot)
            st.session_state.pop(f"{key}_editor_unavailable", None)
        except Exception:
            logger.exception("Could not open review follow-up editor")
            _set_editor(key, identity, {"followup_status": "unseen", "followup_note": "", "followup_version": 0})
            st.session_state[f"{key}_editor_unavailable"] = True
    unavailable = st.session_state.get(f"{key}_editor_unavailable", False)
    editor = st.session_state[f"{key}_editor"]
    for suffix, default in (("followup_status", "unseen"), ("followup_note", "")):
        if f"{key}_{suffix}" not in st.session_state:
            st.session_state[f"{key}_{suffix}"] = editor.get(suffix, default)
    st.markdown("###### Theo dõi đánh giá")
    _render_shared_status(identity, key, factory, sql_server, database_name)
    if unavailable:
        st.error("Chưa đọc được trạng thái dùng chung. Bạn vẫn có thể đọc nhận xét; hãy thử nạp lại trước khi lưu.")
    st.button(
        "Nạp trạng thái đã lưu", key=f"{key}_reload_followup", on_click=_reload_editor,
        args=(key, identity, factory, sql_server, database_name),
        help="Thay nội dung biểu mẫu bằng bản mới nhất đã lưu. Hãy sao chép ghi chú đang sửa nếu cần giữ lại.",
    )
    notice = st.session_state.pop(f"{key}_notice", None)
    if notice:
        getattr(st, notice[0])(notice[1])
    with st.form(f"{key}_followup_form", border=True):
        status = st.selectbox(
            "Tình trạng xử lý", list(FOLLOWUP_LABELS), format_func=FOLLOWUP_LABELS.get,
            key=f"{key}_followup_status", disabled=unavailable,
        )
        note = st.text_area("Ghi chú nội bộ", key=f"{key}_followup_note", max_chars=2000, disabled=unavailable)
        st.caption("Lưu vào cơ sở dữ liệu dùng chung. Những phiên kết nối cùng cơ sở dữ liệu có thể xem cập nhật; ghi chú không được gửi lên sàn.")
        submitted = st.form_submit_button("Lưu theo dõi", type="primary", disabled=unavailable)
    if submitted:
        snapshot = st.session_state[f"{key}_editor"]
        try:
            with _open_store(factory, sql_server, database_name) as store:
                saved = store.save_review_followup(
                    *identity, status=status, note=note,
                    expected_version=int(snapshot.get("followup_version", 0)),
                )
            if not isinstance(saved, dict) or int(saved.get("followup_version", 0)) <= int(snapshot.get("followup_version", 0)):
                raise RuntimeError("Storage did not confirm a new version")
            st.session_state[f"{key}_editor"] = {"identity": identity, **saved}
            st.session_state[f"{key}_save_notice"] = "Đã lưu trạng thái và ghi chú vào cơ sở dữ liệu dùng chung."
            # Recompute the filtered list and its download scope after the write.
            # The success notice lives at browser entry, even if this row leaves
            # the active status filter and the detail editor disappears.
            st.rerun()
        except FollowupConflictError:
            # A conflict must retain both draft widgets and their original version.
            st.warning("Chưa lưu: đánh giá này đã được cập nhật ở phiên khác. Ghi chú của bạn vẫn còn. Hãy sao chép phần cần giữ rồi nạp trạng thái đã lưu để đối chiếu.")
        except Exception:
            logger.exception("Could not save review follow-up")
            st.error("Chưa xác nhận được việc lưu. Ghi chú của bạn vẫn được giữ; kiểm tra trạng thái đã lưu hoặc thử lại.")


def _select_attention_review(key, choice):
    """Open a card through the same selection used by the table fallback."""
    st.session_state[f"{key}_selected_review"] = choice
    view = dict(st.session_state.get(f"{key}_view", {}))
    view["selected_review"] = choice
    st.session_state[f"{key}_view"] = view


def _dismiss_attention_drawer():
    _close_detail("attention_reviews")


def _dismiss_all_reviews_drawer():
    _close_detail("all_reviews")


@st.dialog("Đọc và theo dõi đánh giá", position="right", width="medium", on_dismiss=_dismiss_all_reviews_drawer)
def _render_all_reviews_drawer(row, key, factory, sql_server, database_name, on_open_product, origin_page):
    if not st.session_state.get(f"{key}_selected_review") or st.session_state.get("seller_page") != origin_page:
        st.rerun()
    with st.container(key="all_reviews_review_drawer"):
        _render_review_detail(row, key, factory, sql_server, database_name, on_open_product)


@st.dialog("Đọc và theo dõi đánh giá", position="right", width="medium", on_dismiss=_dismiss_attention_drawer)
def _render_attention_drawer(row, key, factory, sql_server, database_name, on_open_product, origin_page):
    # Dialog widgets rerun only this function. Closing or opening a product must
    # rerun the app so its existing navigation and list state take effect.
    if not st.session_state.get(f"{key}_selected_review") or st.session_state.get("seller_page") != origin_page:
        st.rerun()
    with st.container(key="attention_review_drawer"):
        _render_review_detail(row, key, factory, sql_server, database_name, on_open_product)


def _review_card_html(row) -> str:
    """Presentation only: use existing labels, signals and ABSA predictions."""
    sentiments = {"positive": "Tích cực", "negative": "Tiêu cực", "mixed": "Hỗn hợp"}
    sentiment = _text(row.get("sentiment_predicted"))
    sentiment_class = sentiment if sentiment in sentiments else "unknown"
    sentiment_label = sentiments.get(sentiment, "Chưa có dự đoán")
    if row.get('sentiment_status') in ('needs_review', 'excluded'):
        sentiment_label = _text(row.get('sentiment_display'))
    name_parts = _text(row.get("reviewer_name")).split()
    customer = " ".join([name_parts[-1], *(part[0] + "." for part in name_parts[:-1])]) if name_parts else "Khách hàng"
    rating = pd.to_numeric(row.get("rating"), errors="coerce")
    rating_label = f"{format_number(rating)} / 5 sao" if pd.notna(rating) else "Chưa có số sao"
    likes = pd.to_numeric(row.get("like_count"), errors="coerce")
    likes_label = f"{format_number(likes)} lượt thích" if pd.notna(likes) else "Chưa có số lượt thích"
    reasons = []
    if _text(row.get('session_assessment')):
        reasons.append('Bạn chọn · ' + _text(row.get('session_assessment')))
    if _signal_source(row):
        reasons.append("Có ý tiêu cực")
    if _has_contradiction(row):
        reasons.append("Số sao khác nội dung")
    if pd.notna(rating) and 1 <= rating <= 2:
        reasons.append("Khách chấm 1–2 sao")
    if pd.notna(likes) and likes >= 5:
        reasons.append("Từ 5 lượt thích")
    chips = [f'<span class="attention-reason-chip">{escape(reason)}</span>' for reason in reasons]
    if row.get("absa_prediction_status") == "predicted":
        from src.modeling.absa_data import ASPECTS

        for aspect in ASPECTS:
            polarity = _text(row.get(f"pred_{aspect}_sentiment"))
            if polarity in sentiments:
                chips.append(f'<span class="attention-aspect-chip badge-{polarity}">{escape(aspect_label_vn(aspect))}: {escape(sentiments[polarity])}</span>')
    category = _text(row.get("category"))
    parts = [part.strip() for part in category.split(">") if part.strip()]
    category_label = " / ".join([parts[0], "…", *parts[-2:]] if len(parts) > 3 else parts)
    state_label = FOLLOWUP_LABELS.get(_text(row.get("followup_status")), "Chưa nạp được tình trạng")
    return (
        '<article class="attention-review-card">'
        f'<div class="attention-review-topline"><span class="badge-{sentiment_class}">{escape(sentiment_label)}</span>'
        f'<span class="attention-review-state">{escape(state_label)}</span></div>'
        f'<p class="attention-review-text">{escape(review_text(row) or "Đánh giá này chưa có nội dung nhận xét.")}</p>'
        f'<div class="attention-review-chips">{"".join(chips)}</div>'
        f'<div class="attention-review-product">{escape(_text(row.get("product_name")) or "Sản phẩm chưa có tên")}</div>'
        f'<div class="attention-review-category" title="{escape(category, quote=True)}">{escape(category_label)}</div>'
        f'<div class="attention-review-meta">{escape(" · ".join(filter(None, [_text(row.get("platform")).capitalize(), customer, format_date(row.get("created_at")), rating_label, likes_label])))}</div>'
        '</article>'
    )


def render_review_browser(
    frame: pd.DataFrame, columns=None, *, key: str,
    sql_server=None, database_name=None, on_open_product=None, store_factory=None,
) -> pd.DataFrame:
    """Return all matched reviews after the local status filter, across all pages.

    Callers own upstream filters and export selected public columns from this
    returned copy. Pagination changes the visible slice, never the download scope.
    """
    factory = store_factory or SQLServerStore
    save_notice = st.session_state.pop(f"{key}_save_notice", None)
    if save_notice:
        st.success(save_notice)
    if frame.empty and key != "all_reviews":
        st.info("Không có đánh giá trong danh sách này.")
        return frame.copy()
    followup_target = size_target = st
    show_table = True
    if key == "all_reviews":
        _restore_view(key)
        targets = review_browser_layout_targets()
        if "followup" in targets and "size" in targets:
            followup_target, size_target = targets["followup"], targets["size"]
            table_target = targets.get("table", st)
        else:
            with st.container(key="all_reviews_controls"):
                followup_target, size_target, table_target = st.columns([1.4, 1, 0.8], vertical_alignment="bottom")
        show_table = table_target.checkbox("Xem dạng bảng", key=f"{key}_show_table")
    if key == "attention_reviews":
        _restore_view(key)
        with st.container(key="attention_reviews_controls"):
            followup_target, size_target, table_target = st.columns([1.4, 1, 0.8], vertical_alignment="bottom")
        show_table = table_target.checkbox("Xem dạng bảng", key=f"{key}_show_table")
    if key == "product_reviews":
        with st.container(key="product_review_controls"):
            sort_target, followup_target, size_target = st.columns([1.2, 1.2, 1])
        sort_options = ["Nhiều lượt thích nhất", "Ít sao nhất", "Nhiều sao nhất", "Mới nhất"]
        sort_key = "absa_review_sort_selection"
        if st.session_state.get(sort_key) not in sort_options:
            st.session_state[sort_key] = sort_options[0]
        sort_p = sort_target.selectbox(
            "Sắp xếp đánh giá:", sort_options, key=sort_key,
            placeholder="Nhập tên để tìm và chọn",
        )
        # Keep the product page's existing ordering before review deduplication.
        if sort_p == "Nhiều lượt thích nhất" and "like_count" in frame.columns:
            frame = frame.sort_values(by="like_count", ascending=False)
        elif sort_p == "Ít sao nhất":
            frame = frame.sort_values(by="rating", ascending=True)
        elif sort_p == "Nhiều sao nhất":
            frame = frame.sort_values(by="rating", ascending=False)
        elif sort_p == "Mới nhất" and "created_at" in frame.columns:
            frame = frame.sort_values(by="created_at", ascending=False)
    frame = distinct_review_rows(frame)
    _restore_view(key)
    try:
        with _open_store(factory, sql_server, database_name) as store:
            followups = store.load_review_followups()
        listing = attach_followups(frame, followups)
        states_ready = True
    except Exception:
        logger.exception("Could not load shared follow-up states")
        listing = frame.copy(deep=True)
        listing["followup_status"] = "unavailable"
        states_ready = False
        st.warning("Chưa nạp được trạng thái theo dõi dùng chung. Danh sách đánh giá vẫn đọc được.")
        st.button("Thử nạp trạng thái lại", key=f"{key}_retry_followups")
    filter_key = f"{key}_followup_filter"
    if not states_ready:
        st.session_state[filter_key] = ""
    followup_filter = followup_target.selectbox(
        "Trạng thái theo dõi" if key == "all_reviews" else "Lọc tình trạng xử lý", ["", *FOLLOWUP_LABELS], key=filter_key,
        format_func=lambda value: FOLLOWUP_LABELS.get(value, "Tất cả tình trạng"), disabled=not states_ready,
    )
    if followup_filter:
        listing = listing.loc[listing["followup_status"].eq(followup_filter)].copy()
    size = size_target.selectbox("Số dòng / trang" if key == "all_reviews" else "Số đánh giá mỗi trang", PAGE_SIZES, key=f"{key}_page_size")
    signature = (review_scope_fingerprint(listing), size, followup_filter)
    if st.session_state.get(f"{key}_scope") != signature:
        st.session_state[f"{key}_scope"] = signature
        st.session_state[f"{key}_page"] = 1
        _close_detail(key)
    page, pages, start, stop = page_bounds(len(listing), st.session_state.get(f"{key}_page", 1), size)
    st.session_state[f"{key}_page"] = page
    if key != "all_reviews":
        controls = st.columns([1, 1, 1])
        controls[0].button("Trang trước", key=f"{key}_previous", disabled=page <= 1, on_click=_change_page, args=(key, -1))
        controls[1].number_input("Trang", min_value=1, max_value=pages, step=1, key=f"{key}_page")
        controls[2].button("Trang sau", key=f"{key}_next", disabled=page >= pages, on_click=_change_page, args=(key, 1))
    st.caption(f"Hiển thị {format_number(start + 1 if len(listing) else 0)}–{format_number(stop)} / {format_number(len(listing))} đánh giá · Trang {format_number(page)}/{format_number(pages)}.")
    if listing.empty:
        if not (key == "all_reviews" and review_browser_layout_targets().get("empty_notice_rendered")):
            st.info("Không tìm thấy nhận xét phù hợp. Hãy đổi từ khóa hoặc bỏ bớt điều kiện lọc." if frame.empty else "Không có đánh giá ở tình trạng này. Hãy chọn Tất cả tình trạng để xem lại.")
        _remember_view(key)
        return listing.copy()
    current = listing.iloc[start:stop].copy()
    if columns is None:
        columns = ["created_at", "platform", "product_name", "reviewer_name", "rating", "like_count", "comment_text_raw", "comment_text"]
    if show_table:
        visible = current.loc[:, [column for column in columns if column in current]].copy()
        if key in ("attention_reviews", "all_reviews"):
            # Keep the original text in the first visible table column.
            text_column = next((column for column in ("comment_text_raw", "comment_text") if column in visible), None)
            if text_column:
                visible = visible[[text_column, *[column for column in visible if column != text_column]]]
        if key == "all_reviews":
            if "platform" in visible:
                visible["platform"] = visible["platform"].map(lambda value: _text(value).capitalize())
            if "product_name" in visible or "category" in visible:
                product_index = min(visible.columns.get_loc(column) for column in ("product_name", "category") if column in visible)
                combined = ["\n".join(filter(None, [_text(row.get("product_name")), _text(row.get("category"))])) for row in current.to_dict("records")]
                visible = visible.drop(columns=[column for column in ("product_name", "category") if column in visible])
                visible.insert(product_index, "Sản phẩm / Ngành hàng", combined)
            if "filter_status" in visible:
                visible = visible.rename(columns={"filter_status": "Chất lượng dữ liệu"})
                from ui.presentation import status_label_vn
                visible["Chất lượng dữ liệu"] = visible["Chất lượng dữ liệu"].map(status_label_vn)
        visible["Trạng thái theo dõi" if key == "all_reviews" else "Tình trạng xử lý"] = current["followup_status"].map(FOLLOWUP_LABELS).fillna("Chưa nạp được")
        table = review_table_data(visible)
        st.dataframe(review_table_style(table), column_config=review_table_columns(table), hide_index=True, row_height=48, width="stretch", key=f"{key}_table")
    options = {}
    labels = {}
    for position, row in enumerate(current.to_dict("records"), start=start):
        choice = review_choice_key(row, position)
        options.setdefault(choice, row)
        preview = next((_text(row.get(column)) for column in ("comment_text_raw", "comment_text") if _text(row.get(column))), "Không có nhận xét")
        labels[choice] = f"{format_number(position + 1)}. {format_number(row.get('rating'))} sao · {_text(row.get('product_name'))[:70]} · {preview[:90]}"
    selected_key = f"{key}_selected_review"
    if st.session_state.get(selected_key, "") not in options:
        st.session_state[selected_key] = ""
    selector_target = st
    if key in ("attention_reviews", "all_reviews"):
        if not show_table:
            for choice, row in options.items():
                card_key = f"{key}_card_{sha1(choice.encode('utf-8')).hexdigest()[:16]}"
                with st.container(key=card_key):
                    st.markdown(_review_card_html(row), unsafe_allow_html=True)
                    st.button("Xem thêm và theo dõi", key=f"{card_key}_open", on_click=_select_attention_review, args=(key, choice))
        selector_target = st.expander("Chọn đánh giá từ danh sách", expanded=False)
    selected = selector_target.selectbox(
        "Chọn đánh giá để đọc đầy đủ và theo dõi", ["", *options], key=selected_key,
        format_func=lambda value: labels.get(value, "Chọn một đánh giá trong trang này"),
    )
    if key == "all_reviews":
        _render_all_reviews_pagination(key, page, pages)
    _remember_view(key)
    if selected and key == "attention_reviews":
        _render_attention_drawer(options[selected], key, factory, sql_server, database_name, on_open_product, st.session_state.get("seller_page"))
    elif selected and key == "all_reviews":
        _render_all_reviews_drawer(options[selected], key, factory, sql_server, database_name, on_open_product, st.session_state.get("seller_page"))
    elif selected:
        with st.container(border=True):
            _render_review_detail(options[selected], key, factory, sql_server, database_name, on_open_product)
    return listing.copy()
