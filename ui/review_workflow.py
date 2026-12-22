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
from ui.components import clamp_typed_page
from ui.language import FOREIGN_TEXT_NOTICE, likely_foreign
from ui.presentation import (
    OVERALL_COLUMN, REASON_COLUMN, format_date, format_number, platform_label_vn, review_csv_bytes,
    review_table_columns, review_table_data, review_table_style, status_label_vn,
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
READING_HELP = ("Chưa xem: chưa ai đọc. Đã xem: đã đọc, không cần làm gì thêm. "
                "Cần theo dõi: còn việc phải xử lý.")
# Technical sources stay in the download; they do not help someone read a review.
SCREEN_HIDDEN_COLUMNS = ("sentiment_source", "absa_prediction_source", "unfavorable_source")
SCREEN_COLUMN_ORDER = (
    "comment_text_raw", "comment_text", "sentiment_display", "rating", "created_at", "loai_tin_hieu",
    "session_assessment", "routing_reason_vn", "absa_sentiment_display", "product_name", "category",
    "platform", "like_count", "reviewer_name",
)
IDENTITY_COLUMNS = ("platform", "product_id", "review_id")
PAGE_SIZES = (10, 25, 50, 100)
# These cards follow the suggested actions, so a shorter page keeps them reachable.
DEFAULT_PAGE_SIZES = {"attention_reviews": 10}
MAX_KEPT_DRAFTS = 50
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
        raise ValueError("Số dòng mỗi trang phải là 10, 25, 50 hoặc 100.")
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
    """Export the entire post-follow-up listing with traceable business keys.

    Customer names are shortened like on screen: a downloaded file travels
    further than the page, and the review code still identifies the row.
    """
    result = frame.copy()
    if "reviewer_name" in result:
        result["reviewer_name"] = result["reviewer_name"].map(short_customer)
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


def _criticized_topics(row) -> list[str]:
    """Aspect names behind the signal; the overall label is described separately."""
    parts = [part.strip() for part in _signal_source(row).split("·")]
    return [part[0].lower() + part[1:] for part in parts if part and part != "Cảm xúc chung"]


def attention_reason(row) -> str:
    """One specific sentence for a card or table row, never a generic category name."""
    rating = pd.to_numeric(row.get("rating"), errors="coerce")
    stars = f"chấm {format_number(rating)} sao" if pd.notna(rating) else ""
    topics = _criticized_topics(row)
    complaint = ""
    if topics:
        complaint = "có lời chê về " + ", ".join(topics)
    elif _signal_source(row):
        complaint = {"mixed": "nội dung vừa khen vừa chê", "negative": "nội dung chung là lời chê"}.get(
            _text(row.get("sentiment_predicted")), "có lời chê")
    if stars and _has_contradiction(row):
        if _text(row.get("rating_text_contradiction")).upper().startswith("HIGH"):
            return f"{stars} nhưng {complaint or 'nội dung có lời chê'}"
        praise = f"{stars} nhưng nội dung có lời khen"
        return f"{praise}; {complaint}" if topics else praise
    if complaint:
        return complaint
    return f"khách {stars}" if stars and 1 <= rating <= 2 else ""


def review_reasons(row) -> list[str]:
    reasons = []
    if "Cảm xúc chung" in _signal_source(row):
        reasons.append("Nội dung chung vừa khen vừa chê." if _text(row.get("sentiment_predicted")) == "mixed"
                       else "Nội dung chung là lời chê.")
    topics = _criticized_topics(row)
    if topics:
        reasons.append("Có lời chê về " + ", ".join(topics) + ".")
    rating = pd.to_numeric(row.get("rating"), errors="coerce")
    if pd.notna(rating) and 1 <= rating <= 2:
        reasons.append(f"Khách chỉ chấm {format_number(rating)} sao.")
    if _has_contradiction(row):
        reasons.append("Số sao không khớp với cảm xúc đoán từ nội dung." if "sentiment_predicted" in row
                       else "Từ khóa trong nhận xét gợi ý số sao có thể khác nội dung, chưa phải kết luận.")
    return reasons


def short_customer(value) -> str:
    """Show the given name and initials on screen and in downloads; stored names stay whole."""
    parts = _text(value).split()
    return " ".join([parts[-1], *(part[0] + "." for part in parts[:-1])]) if parts else "Khách hàng"


def review_preview(value: str, limit: int = 300) -> str:
    """Shorten at a sentence or word end so the ellipsis always follows a whole word."""
    text = " ".join(value.split())
    if len(text) <= limit:
        return text
    cut = text[:limit + 1]
    sentence = max(cut.rfind(mark) for mark in (". ", "! ", "? "))
    end = sentence + 1 if sentence >= limit // 2 else cut.rfind(" ")
    return cut[:end if end > 0 else limit].rstrip(" .,;:-") + "…"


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


def _default_page_size(key) -> int:
    return DEFAULT_PAGE_SIZES.get(key, 25)


def _draft_key(identity) -> str:
    return json.dumps(list(identity), ensure_ascii=False)


def _remember_draft(key) -> bool:
    """Keep unsaved follow-up input per review, with the version it was based on.

    The base version travels with the draft, so saving it later still detects
    that somebody else changed the review in the meantime.
    """
    editor = st.session_state.get(f"{key}_editor")
    status = st.session_state.get(f"{key}_followup_status")
    note = st.session_state.get(f"{key}_followup_note")
    if not editor or status is None or note is None:
        return False
    drafts = dict(st.session_state.get(f"{key}_drafts", {}))
    name = _draft_key(editor["identity"])
    drafts.pop(name, None)
    changed = status != editor.get("followup_status") or note != (editor.get("followup_note") or "")
    if changed:
        drafts[name] = {"editor": dict(editor), "status": status, "note": note}
        while len(drafts) > MAX_KEPT_DRAFTS:
            drafts.pop(next(iter(drafts)))
    st.session_state[f"{key}_drafts"] = drafts
    return changed


def _drop_draft(key, identity) -> None:
    drafts = dict(st.session_state.get(f"{key}_drafts", {}))
    drafts.pop(_draft_key(identity), None)
    st.session_state[f"{key}_drafts"] = drafts


def _close_detail(key):
    if _remember_draft(key):
        st.session_state[f"{key}_draft_notice"] = True
    st.session_state[f"{key}_selected_review"] = ""
    st.session_state.pop(f"{key}_editor", None)
    _clear_table_selection(key)
    view = dict(st.session_state.get(f"{key}_view", {}))
    view["selected_review"] = ""
    st.session_state[f"{key}_view"] = view


def _clear_table_selection(key):
    """A fresh widget key unticks the row, so the same review can be opened again."""
    st.session_state[f"{key}_table_nonce"] = st.session_state.get(f"{key}_table_nonce", 0) + 1


def _open_table_row(key, table_key, choices):
    rows = st.session_state.get(table_key, {}).get("selection", {}).get("rows", [])
    if rows and rows[0] < len(choices):
        _select_attention_review(key, choices[rows[0]])
    else:
        _close_detail(key)


def _set_following(key, identity, follow, factory, sql_server, database_name):
    """Change only the state from a card; keep any note and refuse a stale version."""
    try:
        current = _read_followup(identity, factory, sql_server, database_name)
        version = int(current.get("followup_version", 0))
        with _open_store(factory, sql_server, database_name) as store:
            saved = store.save_review_followup(
                *identity, status="following" if follow else "reviewed",
                note=current.get("followup_note") or "", expected_version=version,
            )
        if not isinstance(saved, dict) or int(saved.get("followup_version", 0)) <= version:
            raise RuntimeError("Storage did not confirm a new version")
        notice = ("success", "Đã chuyển đánh giá sang Cần theo dõi." if follow else "Đã bỏ theo dõi. Đánh giá chuyển sang Đã xem.")
    except FollowupConflictError:
        notice = ("error", "Chưa lưu vì đánh giá này vừa được cập nhật ở nơi khác. Hãy thử lại.")
    except Exception:
        logger.exception("Could not change the follow-up state from a card")
        notice = ("error", "Chưa lưu được trạng thái theo dõi. Hãy kiểm tra kết nối rồi thử lại.")
    st.session_state[f"{key}_card_notice"] = notice


def reset_review_browser(key: str) -> None:
    """Reset a drill-down target from an on_click callback before it renders."""
    _close_detail(key)
    st.session_state[f"{key}_page"] = 1
    st.session_state[f"{key}_followup_filter"] = ""
    st.session_state[f"{key}_view"] = {
        "page": 1, "selected_review": "", "followup_filter": "",
        "page_size": st.session_state.get(f"{key}_page_size", _default_page_size(key)),
    }
    for suffix in ("scope", "notice", "editor_unavailable", "followup_status", "followup_note"):
        st.session_state.pop(f"{key}_{suffix}", None)


def _page_changed(key):
    st.session_state[f"{key}_scroll_to_top"] = True
    _close_detail(key)


def _change_page(key, delta):
    st.session_state[f"{key}_page"] += delta
    _page_changed(key)


def _page_typed(key, pages):
    clamp_typed_page(f"{key}_page", pages)
    _page_changed(key)


def _select_page(key, page):
    st.session_state[f"{key}_page"] = page
    _page_changed(key)


def _scroll_to_list_top(key):
    """Bring a newly chosen page into view once; other reruns keep the position."""
    if not st.session_state.pop(f"{key}_scroll_to_top", False):
        return
    # A changing number makes the browser run the script again for the next page.
    count = st.session_state.get(f"{key}_scroll_count", 0) + 1
    st.session_state[f"{key}_scroll_count"] = count
    target = json.dumps(f".st-key-{key}_list_top")
    st.html(
        f"<script>/* {count} */ document.querySelector({target})?.scrollIntoView({{block: 'start'}});</script>",
        unsafe_allow_javascript=True,
    )


def _render_pagination(key, page, pages):
    controls = st.container(horizontal=True, vertical_alignment="bottom", key=f"{key}_pagination")
    controls.button("Trang trước", key=f"{key}_previous", disabled=page <= 1, on_click=_change_page, args=(key, -1))
    controls.number_input("Trang", step=1, key=f"{key}_page", width=150, on_change=_page_typed, args=(key, pages))
    controls.button("Trang sau", key=f"{key}_next", disabled=page >= pages, on_click=_change_page, args=(key, 1))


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
        st.number_input("Trang", step=1, key=f"{key}_page", on_change=_page_typed, args=(key, pages))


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
        _drop_draft(key, identity)
        _set_editor(key, identity, snapshot)
        st.session_state.pop(f"{key}_editor_unavailable", None)
        st.session_state[f"{key}_notice"] = ("info", "Đã tải lại bản đã lưu mới nhất.")
    except Exception:
        logger.exception("Could not reload review follow-up")
        st.session_state[f"{key}_notice"] = ("error", "Chưa tải được bản đã lưu. Nội dung bạn đang nhập vẫn được giữ, hãy thử lại.")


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
    st.caption(f"Đã lưu: {label}" + (f" · {updated}" if updated else ""))
    editor = st.session_state.get(f"{key}_editor", {})
    if int(current.get("followup_version", 0)) != int(editor.get("followup_version", 0)):
        st.warning("Có người vừa cập nhật đánh giá này. Ghi chú bạn đang nhập được giữ nguyên. Hãy nhấn Tải lại bản đã lưu trước khi lưu tiếp.")


def _sentiment_badges(row, *, overall_prefix="") -> str:
    """Coloured labels shared by the card and the opened detail."""
    sentiments = {"positive": "Tích cực", "negative": "Tiêu cực", "mixed": "Hỗn hợp"}
    sentiment = _text(row.get("sentiment_predicted"))
    style = sentiment if sentiment in sentiments else "unknown"
    label = sentiments.get(sentiment, "Chưa có dự đoán")
    if row.get("sentiment_status") in ("needs_review", "excluded"):
        style, label = "unknown", _text(row.get("sentiment_display"))
    return f'<span class="badge-{style}">{escape(overall_prefix + label)}</span>'


def _aspect_badges(row) -> str:
    if row.get("absa_prediction_status") != "predicted":
        return ""
    from src.modeling.absa_data import ASPECTS

    sentiments = {"positive": "Tích cực", "negative": "Tiêu cực", "mixed": "Hỗn hợp"}
    labels = ((aspect, _text(row.get(f"pred_{aspect}_sentiment"))) for aspect in ASPECTS)
    return "".join(
        f'<span class="attention-aspect-chip badge-{polarity}">{escape(aspect_label_vn(aspect))}: {escape(sentiments[polarity])}</span>'
        for aspect, polarity in labels if polarity in sentiments
    )


# The browser sends a note when its box loses focus. Escape closes the drawer
# without that, so leave the box first; clicking elsewhere already does.
_SEND_NOTE_BEFORE_ESCAPE = """<script>
if (!window.cvaNoteBeforeEscape) {
  window.cvaNoteBeforeEscape = true;
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && document.activeElement?.tagName === "TEXTAREA") document.activeElement.blur();
  }, true);
}
</script>"""


def _open_editor(key, identity, factory, sql_server, database_name):
    """Load the saved follow-up, or the reader's own unsaved input for this review."""
    editor = st.session_state.get(f"{key}_editor")
    reopened = not editor or tuple(editor.get("identity", ())) != identity
    if reopened and editor:
        _remember_draft(key)
    missing = any(f"{key}_{suffix}" not in st.session_state for suffix in ("followup_status", "followup_note"))
    draft = st.session_state.get(f"{key}_drafts", {}).get(_draft_key(identity)) if reopened or missing else None
    if draft:
        _set_editor(key, identity, draft["editor"])
        st.session_state[f"{key}_followup_status"] = draft["status"]
        st.session_state[f"{key}_followup_note"] = draft["note"]
        st.session_state.pop(f"{key}_editor_unavailable", None)
        st.session_state[f"{key}_notice"] = ("info", "Đã mở lại phần bạn nhập dở và chưa lưu. Nhấn Lưu theo dõi để lưu, hoặc Tải lại bản đã lưu để bỏ.")
    elif reopened:
        try:
            snapshot = _read_followup(identity, factory, sql_server, database_name)
            _set_editor(key, identity, snapshot)
            st.session_state.pop(f"{key}_editor_unavailable", None)
        except Exception:
            logger.exception("Could not open review follow-up editor")
            _set_editor(key, identity, {"followup_status": "unseen", "followup_note": "", "followup_version": 0})
            st.session_state[f"{key}_editor_unavailable"] = True
    elif missing:
        _set_editor(key, identity, {name: value for name, value in editor.items() if name != "identity"})


def _render_followup_readonly(identity, factory, sql_server, database_name):
    st.markdown("###### Theo dõi đánh giá")
    try:
        current = _read_followup(identity, factory, sql_server, database_name)
    except Exception:
        logger.exception("Could not read the review follow-up")
        st.caption("Chưa đọc được trạng thái theo dõi. Hãy thử mở lại đánh giá sau ít phút.")
        return
    updated = _updated_label(current.get("followup_updated_at"))
    st.caption(f"Trạng thái: {FOLLOWUP_LABELS.get(current['followup_status'], 'Chưa xác định')}"
               + (f" · {updated}" if updated else ""))
    note = _text(current.get("followup_note"))
    if note:
        st.caption("Ghi chú nội bộ")
        st.text(note, width="stretch")
    st.caption("Tài khoản của bạn chỉ xem được phần theo dõi, không sửa được.")


def _render_review_detail(row, key, factory, sql_server, database_name, on_open_product, *, drawer=False, can_edit=True):
    if not drawer:
        # A drawer already has a title and its own close button.
        st.markdown("##### Nội dung đầy đủ của đánh giá")
        st.button("Đóng chi tiết", key=f"{key}_close_detail", on_click=_close_detail, args=(key,))
    aspects = _aspect_badges(row)
    st.markdown(
        '<div class="attention-review-card review-detail-labels">'
        f'<div class="attention-review-chips">{_sentiment_badges(row, overall_prefix="Cảm xúc chung: ")}{aspects}</div></div>',
        unsafe_allow_html=True,
    )
    if not aspects and row.get("absa_sentiment_display"):
        st.caption(str(row["absa_sentiment_display"]))
    rating = pd.to_numeric(row.get("rating"), errors="coerce")
    stars = f"{format_number(rating)} / 5 sao" if pd.notna(rating) else "Chưa có số sao"
    st.caption(" · ".join([stars, format_date(row.get("created_at")), short_customer(row.get("reviewer_name"))]))
    raw = review_text(row)
    if raw:
        st.text(raw, width="stretch")
    else:
        st.info("Đánh giá này chưa có nội dung nhận xét.")
    if likely_foreign(raw):
        st.warning(FOREIGN_TEXT_NOTICE)
    if row.get('sentiment_status') in ('needs_review', 'excluded'):
        from ui.review_decisions import render_assessment
        render_assessment(row)
    reasons = review_reasons(row)
    if reasons:
        st.info("**Vì sao cần chú ý**\n\n" + "\n".join(f"- {reason}" for reason in reasons)
                + "\n\nĐây là gợi ý tự động, hãy đối chiếu với nhận xét ở trên.")
    st.markdown("###### Sản phẩm")
    st.text(_text(row.get("product_name")) or "Sản phẩm chưa có tên", width="stretch")
    place = " · ".join(filter(None, [_text(row.get("platform")).capitalize(), _text(row.get("category"))]))
    if place:
        st.caption(place)
    identity = review_identity(row)
    if identity:
        from src.crawler.product_links import product_source_url
        source_url = product_source_url(identity[0], identity[1], _text(row.get("shop_id")))
        actions = st.container(horizontal=True)
        if source_url:
            actions.link_button("Mở sản phẩm trên sàn", source_url)
        if on_open_product:
            actions.button("Xem báo cáo sản phẩm", key=f"{key}_open_product", on_click=on_open_product, args=identity[:2])
    codes = [f"{label}: {_text(row.get(field))}" for field, label in
             (("product_id", "Mã sản phẩm"), ("review_id", "Mã đánh giá")) if _text(row.get(field))]
    if codes:
        with st.expander("Mã tra cứu"):
            st.text("\n".join(codes), width="stretch")
    if not identity:
        st.warning("Đánh giá thiếu mã sàn, sản phẩm hoặc đánh giá. Bạn vẫn đọc được nội dung nhưng chưa thể lưu trạng thái theo dõi.")
        return
    if not can_edit:
        _render_followup_readonly(identity, factory, sql_server, database_name)
        return
    _open_editor(key, identity, factory, sql_server, database_name)
    unavailable = st.session_state.get(f"{key}_editor_unavailable", False)
    st.markdown("###### Theo dõi đánh giá")
    _render_shared_status(identity, key, factory, sql_server, database_name)
    if unavailable:
        st.error("Chưa đọc được trạng thái dùng chung. Bạn vẫn có thể đọc nhận xét, hãy tải lại bản đã lưu trước khi lưu.")
    st.button(
        "Tải lại bản đã lưu", key=f"{key}_reload_followup", on_click=_reload_editor,
        args=(key, identity, factory, sql_server, database_name),
        help="Bỏ phần đang nhập và lấy lại trạng thái, ghi chú đã lưu gần nhất.",
    )
    notice = st.session_state.pop(f"{key}_notice", None)
    if notice:
        getattr(st, notice[0])(notice[1])
    # Plain widgets, not a form: a form keeps its text in the browser, so closing
    # the drawer would discard a note without the application ever seeing it.
    with st.container(border=True, key=f"{key}_followup_form"):
        status = st.selectbox(
            "Trạng thái đọc", list(FOLLOWUP_LABELS), format_func=FOLLOWUP_LABELS.get,
            key=f"{key}_followup_status", disabled=unavailable, filter_mode=None, help=READING_HELP,
        )
        note = st.text_area("Ghi chú nội bộ", key=f"{key}_followup_note", max_chars=2000, disabled=unavailable,
                            placeholder="Ví dụ: đã liên hệ khách, chờ kiểm tra lô hàng…")
        st.html(_SEND_NOTE_BEFORE_ESCAPE, unsafe_allow_javascript=True)
        st.caption("Mọi người cùng dùng hệ thống này đều đọc được ghi chú. Khách hàng và sàn không nhìn thấy.")
        submitted = st.button("Lưu theo dõi", key=f"{key}_followup_save", type="primary", disabled=unavailable)
    _remember_draft(key)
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
            _drop_draft(key, identity)
            st.session_state[f"{key}_save_notice"] = "Đã lưu trạng thái và ghi chú."
            # Recompute the filtered list and its download scope after the write.
            # The success notice lives at browser entry, even if this row leaves
            # the active status filter and the detail editor disappears.
            st.rerun()
        except FollowupConflictError:
            # A conflict must retain both draft widgets and their original version.
            st.warning("Chưa lưu vì có người vừa cập nhật đánh giá này. Ghi chú của bạn vẫn còn. Hãy sao chép phần cần giữ rồi nhấn Tải lại bản đã lưu để đối chiếu.")
        except Exception:
            logger.exception("Could not save review follow-up")
            st.error("Chưa xác nhận được việc lưu. Ghi chú của bạn vẫn được giữ, hãy thử lại.")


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
def _render_all_reviews_drawer(row, key, factory, sql_server, database_name, on_open_product, origin_page, can_edit):
    if not st.session_state.get(f"{key}_selected_review") or st.session_state.get("seller_page") != origin_page:
        st.rerun()
    with st.container(key="all_reviews_review_drawer"):
        _render_review_detail(row, key, factory, sql_server, database_name, on_open_product, drawer=True, can_edit=can_edit)


@st.dialog("Đọc và theo dõi đánh giá", position="right", width="medium", on_dismiss=_dismiss_attention_drawer)
def _render_attention_drawer(row, key, factory, sql_server, database_name, on_open_product, origin_page, can_edit):
    # Dialog widgets rerun only this function. Closing or opening a product must
    # rerun the app so its existing navigation and list state take effect.
    if not st.session_state.get(f"{key}_selected_review") or st.session_state.get("seller_page") != origin_page:
        st.rerun()
    with st.container(key="attention_review_drawer"):
        _render_review_detail(row, key, factory, sql_server, database_name, on_open_product, drawer=True, can_edit=can_edit)


def _review_card_html(row) -> str:
    """Presentation only: use existing labels, signals and ABSA predictions."""
    rating = pd.to_numeric(row.get("rating"), errors="coerce")
    rating_label = f"{format_number(rating)} / 5 sao" if pd.notna(rating) else "Chưa có số sao"
    filled = min(5, max(0, round(float(rating)))) if pd.notna(rating) else 0
    stars = (f'<span class="review-stars" aria-hidden="true">{"★" * filled}<span>{"★" * (5 - filled)}</span></span>'
             if pd.notna(rating) else "")
    rating_html = f'<span class="review-rating">{stars}{escape(rating_label)}</span>'
    likes = pd.to_numeric(row.get("like_count"), errors="coerce")
    likes_label = f"{format_number(likes)} lượt thích" if pd.notna(likes) else "Chưa có số lượt thích"
    reason = attention_reason(row)
    reason_html = f'<p class="attention-review-reason"><strong>Vì sao cần chú ý:</strong> {escape(reason)}.</p>' if reason else ""
    chosen = _text(row.get('session_assessment'))
    chips = (f'<span class="attention-reason-chip">{escape("Bạn chọn · " + chosen)}</span>' if chosen else "") + _aspect_badges(row)
    category = _text(row.get("category"))
    parts = [part.strip() for part in category.split(">") if part.strip()]
    category_label = " / ".join([parts[0], "…", *parts[-2:]] if len(parts) > 3 else parts)
    status = _text(row.get("followup_status"))
    state = status if status in FOLLOWUP_LABELS else "unknown"
    meta = [_text(row.get("platform")).capitalize(), short_customer(row.get("reviewer_name")),
            format_date(row.get("created_at")), likes_label]
    preview = review_preview(review_text(row)) or "Đánh giá này chưa có nội dung nhận xét."
    return (
        f'<article class="attention-review-card is-{state}">'
        f'<div class="attention-review-topline"><span class="attention-review-verdict">{rating_html}{_sentiment_badges(row)}</span>'
        f'<span class="attention-review-state">{escape(FOLLOWUP_LABELS.get(status, "Chưa nạp được trạng thái"))}</span></div>'
        f'<p class="attention-review-text">{escape(preview)}</p>'
        f'{reason_html}'
        f'<div class="attention-review-chips">{chips}</div>'
        f'<div class="attention-review-product">{escape(_text(row.get("product_name")) or "Sản phẩm chưa có tên")}</div>'
        f'<div class="attention-review-category" title="{escape(category, quote=True)}">{escape(category_label)}</div>'
        f'<div class="attention-review-meta">{escape(" · ".join(filter(None, meta)))}</div>'
        '</article>'
    )


def _screen_table(current: pd.DataFrame, columns, key: str) -> pd.DataFrame:
    """Reading order for the screen only; ``listing_csv`` keeps every column and full value."""
    available = [column for column in columns if column in current and column not in SCREEN_HIDDEN_COLUMNS]
    ordered = [column for column in SCREEN_COLUMN_ORDER if column in available]
    visible = current.loc[:, [*ordered, *(column for column in available if column not in ordered)]].copy()
    records = current.to_dict("records")
    if "loai_tin_hieu" in visible:
        reasons = [attention_reason(row) for row in records]
        visible["loai_tin_hieu"] = [reason[:1].upper() + reason[1:] if reason else old
                                    for reason, old in zip(reasons, visible["loai_tin_hieu"])]
    for column in ("comment_text_raw", "comment_text"):
        if column in visible:
            # About three lines, ending on a whole word. Ticking the row opens the full text.
            visible[column] = visible[column].map(lambda value: review_preview(_text(value), 130))
    if "reviewer_name" in visible:
        visible["reviewer_name"] = visible["reviewer_name"].map(short_customer)
    if "platform" in visible:
        visible["platform"] = visible["platform"].map(platform_label_vn)
    if key == "all_reviews":
        merged = [column for column in ("product_name", "category") if column in visible]
        if merged:
            index = min(visible.columns.get_loc(column) for column in merged)
            combined = ["\n".join(filter(None, [_text(row.get("product_name")), _text(row.get("category"))])) for row in records]
            visible = visible.drop(columns=merged)
            visible.insert(index, "Sản phẩm / Ngành hàng", combined)
        if "filter_status" in visible:
            visible = visible.rename(columns={"filter_status": "Chất lượng dữ liệu"})
            visible["Chất lượng dữ liệu"] = visible["Chất lượng dữ liệu"].map(status_label_vn)
    visible["Trạng thái đọc"] = current["followup_status"].map(FOLLOWUP_LABELS).fillna("Chưa nạp được")
    return visible.rename(columns={"sentiment_display": OVERALL_COLUMN, "loai_tin_hieu": REASON_COLUMN})


def render_review_browser(
    frame: pd.DataFrame, columns=None, *, key: str,
    sql_server=None, database_name=None, on_open_product=None, store_factory=None, can_edit: bool = True,
) -> pd.DataFrame:
    """Return all matched reviews after the local status filter, across all pages.

    ``can_edit`` is False for accounts that may read shared follow-ups only.

    Callers own upstream filters and export selected public columns from this
    returned copy. Pagination changes the visible slice, never the download scope.
    """
    factory = store_factory or SQLServerStore
    save_notice = st.session_state.pop(f"{key}_save_notice", None)
    if save_notice:
        st.success(save_notice)
    card_notice = st.session_state.pop(f"{key}_card_notice", None)
    if card_notice:
        # The clicked card can be far below the top of the list, so also use a toast.
        st.toast(card_notice[1])
        if card_notice[0] == "error":
            st.error(card_notice[1])
    if st.session_state.pop(f"{key}_draft_notice", False):
        st.toast("Ghi chú vừa nhập chưa được lưu. Mở lại đánh giá đó để xem tiếp và lưu.")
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
        show_table = table_target.toggle("Xem dạng bảng", key=f"{key}_show_table")
    if key == "attention_reviews":
        _restore_view(key)
        with st.container(key="attention_reviews_controls"):
            followup_target, size_target, table_target = st.columns([1.4, 1, 0.8], vertical_alignment="bottom")
        show_table = table_target.toggle("Xem dạng bảng", key=f"{key}_show_table")
    if key == "product_reviews":
        with st.container(key="product_review_controls"):
            sort_target, followup_target, size_target = st.columns([1.2, 1.2, 1])
        sort_options = ["Nhiều lượt thích nhất", "Ít sao nhất", "Nhiều sao nhất", "Mới nhất"]
        sort_key = "absa_review_sort_selection"
        if st.session_state.get(sort_key) not in sort_options:
            st.session_state[sort_key] = sort_options[0]
        sort_p = sort_target.selectbox(
            "Sắp xếp theo", sort_options, key=sort_key,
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
        "Trạng thái đọc", ["", *FOLLOWUP_LABELS], key=filter_key,
        format_func=lambda value: FOLLOWUP_LABELS.get(value, "Tất cả trạng thái"), disabled=not states_ready,
        filter_mode=None, help=READING_HELP,
    )
    if followup_filter:
        listing = listing.loc[listing["followup_status"].eq(followup_filter)].copy()
    size_key = f"{key}_page_size"
    if st.session_state.get(size_key) not in PAGE_SIZES:
        st.session_state[size_key] = _default_page_size(key)
    size = size_target.selectbox("Số đánh giá mỗi trang", PAGE_SIZES, key=size_key, filter_mode=None)
    signature = (review_scope_fingerprint(listing), size, followup_filter)
    if st.session_state.get(f"{key}_scope") != signature:
        st.session_state[f"{key}_scope"] = signature
        st.session_state[f"{key}_page"] = 1
        _close_detail(key)
    page, pages, start, stop = page_bounds(len(listing), st.session_state.get(f"{key}_page", 1), size)
    st.session_state[f"{key}_page"] = page
    if key not in ("all_reviews", "attention_reviews"):
        _render_pagination(key, page, pages)
    with st.container(key=f"{key}_list_top"):
        st.caption(f"Hiển thị {format_number(start + 1 if len(listing) else 0)}–{format_number(stop)} / {format_number(len(listing))} đánh giá · Trang {format_number(page)}/{format_number(pages)}.")
        _scroll_to_list_top(key)
    if listing.empty:
        if not (key == "all_reviews" and review_browser_layout_targets().get("empty_notice_rendered")):
            st.info("Không tìm thấy nhận xét phù hợp. Hãy đổi từ khóa hoặc bỏ bớt điều kiện lọc." if frame.empty else "Không có đánh giá ở trạng thái này. Hãy chọn Tất cả trạng thái để xem lại.")
        _remember_view(key)
        return listing.copy()
    current = listing.iloc[start:stop].copy()
    if columns is None:
        columns = ["created_at", "platform", "product_name", "reviewer_name", "rating", "like_count", "comment_text_raw", "comment_text"]
    options = {}
    labels = {}
    for position, row in enumerate(current.to_dict("records"), start=start):
        choice = review_choice_key(row, position)
        options.setdefault(choice, row)
        preview = next((_text(row.get(column)) for column in ("comment_text_raw", "comment_text") if _text(row.get(column))), "Không có nhận xét")
        rating = pd.to_numeric(row.get("rating"), errors="coerce")
        labels[choice] = f"{format_number(position + 1)}. " + " · ".join(filter(None, [
            f"{format_number(rating)} sao" if pd.notna(rating) else "Chưa có số sao", _text(row.get("sentiment_display")),
            format_date(row.get("created_at")), review_preview(preview, 60), review_preview(_text(row.get("product_name")), 40),
        ]))
    selected_key = f"{key}_selected_review"
    if st.session_state.get(selected_key, "") not in options:
        st.session_state[selected_key] = ""
    if show_table:
        table = review_table_data(_screen_table(current, columns, key))
        # One comment can wrap onto three lines; show whole rows up to six at a time.
        table_key = f"{key}_table_{st.session_state.get(f'{key}_table_nonce', 0)}"
        st.caption("Đánh dấu ô ở đầu dòng để đọc đầy đủ và theo dõi đánh giá đó.")
        config = review_table_columns(table)
        if "Nội dung nhận xét" in config:
            config["Nội dung nhận xét"] = st.column_config.TextColumn(
                width="large", help="Bảng chỉ hiện phần đầu của nhận xét dài. Đánh dấu ô ở đầu dòng để đọc đầy đủ.")
        st.dataframe(
            review_table_style(table), column_config=config, hide_index=True, width="stretch",
            row_height=76, height=76 * min(len(table), 6) + 38, key=table_key, selection_mode="single-row",
            on_select=lambda: _open_table_row(key, table_key, [
                review_choice_key(row, position) for position, row in enumerate(current.to_dict("records"), start=start)
            ]),
        )
    if key in ("attention_reviews", "all_reviews") and not show_table:
        for choice, row in options.items():
            card_key = f"{key}_card_{sha1(choice.encode('utf-8')).hexdigest()[:16]}"
            with st.container(key=card_key):
                st.markdown(_review_card_html(row), unsafe_allow_html=True)
                actions = st.container(horizontal=True)
                actions.button("Đọc đầy đủ", key=f"{card_key}_open", on_click=_select_attention_review, args=(key, choice))
                identity = review_identity(row)
                following = row.get("followup_status") == "following"
                if identity and states_ready and can_edit:
                    actions.button(
                        "Bỏ theo dõi" if following else "Theo dõi", key=f"{card_key}_follow", on_click=_set_following,
                        args=(key, identity, not following, factory, sql_server, database_name),
                    )
        selected = st.session_state[selected_key]
    else:
        selector_target = st.expander("Chọn đánh giá từ danh sách") if key in ("attention_reviews", "all_reviews") else st
        selected = selector_target.selectbox(
            "Chọn đánh giá để đọc đầy đủ và theo dõi", ["", *options], key=selected_key,
            format_func=lambda value: labels.get(value, "Chọn một đánh giá trong trang này"),
            on_change=_clear_table_selection, args=(key,),
        )
    if key == "all_reviews":
        _render_all_reviews_pagination(key, page, pages)
    elif key == "attention_reviews":
        _render_pagination(key, page, pages)
    _remember_view(key)
    if selected and key == "attention_reviews":
        _render_attention_drawer(options[selected], key, factory, sql_server, database_name, on_open_product, st.session_state.get("seller_page"), can_edit)
    elif selected and key == "all_reviews":
        _render_all_reviews_drawer(options[selected], key, factory, sql_server, database_name, on_open_product, st.session_state.get("seller_page"), can_edit)
    elif selected:
        with st.container(border=True):
            _render_review_detail(options[selected], key, factory, sql_server, database_name, on_open_product, can_edit=can_edit)
    return listing.copy()
