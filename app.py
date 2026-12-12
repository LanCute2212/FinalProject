"""
==============================================================================
CUSTOMER VOICE AI - SAAS ANALYTICS DASHBOARD
Chuẩn thiết kế: Stripe Dashboard, Linear, Shopify Admin, Metabase
TUYỆT ĐỐI KHÔNG thay đổi logic xử lý dữ liệu, tên hàm nghiệp vụ, import gốc.
==============================================================================
"""

import io
import json
import logging
import os
import queue
import re
import subprocess
import sys
import threading
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import joblib
import pandas as pd
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from scripts.run_eda import build_report, load_aspects
from src.features.aspect_discovery import discover_aspect_candidates, normalize_phrase
from src.features.feature_engineering import FeatureEngineeringPipeline
from src.modeling.sentiment_evaluation import (
    evaluate_models,
    load_audited_training_data,
    train_and_save_best_model,
    write_evaluation_artifacts,
)
from src.modeling.sentiment_holdout import blocked_holdout_rows
from src.modeling.ai_assisted_training import load_ai_assisted_training_data
from src.modeling.ai_experiment import ai_experiment_paths, save_ai_training_run
from src.modeling.sentiment_runtime import load_shared_runtime_paths
from src.modeling.holdout_workflow import load_reserved_test
from src.modeling.shared_annotations import SharedAnnotations
from src.storage.annotation_store import clean_annotations
from src.sentiment_schema import (
    LABELS, LABEL_NAMES, SENTIMENT_CHOICES, EXCLUDE_CHOICE, SCHEMA_ID,
    compatible_model, label_needs_review,
)
from src.preprocessing.pipeline import PreprocessingPipeline
from src.storage.sql_server_store import DEFAULT_DATABASE_NAME, SQLServerStore

# Import Design System & Chart Modules
import ui.charts as charts
from ui.reporting import (
    aspect_label_vn,
    attention_summary,
    public_review_rows,
    review_attention_rows,
)
from ui.filters import (
    ALL, default_filters, filter_reviews, product_catalog, product_keys, review_dates,
    valid_review_mask, validate_dates,
)
from ui.presentation import (
    format_number, format_date, status_label_vn, display_review_table, review_csv_bytes,
    review_table_data, review_table_style, review_table_columns,
)
from ui.evidence import RATING_GROUPS, criterion_label, evidence_rows
from ui.analysis_cache import cached_aspect_rows, cached_report
from ui.sentiment_workflow import render_independent_test
from ui.trained_sentiment import shared_sentiment_paths, classify_reviews
from ui.trained_absa import attach_absa_predictions, render_aspect_sentiments, shared_absa_bundle
from ui.absa_workflow import render_absa_training

logger = logging.getLogger(__name__)


ROOT = Path(__file__).parent
DEFAULT_DATA = ROOT / "data" / "processed" / "reviews_processed.csv"
ASPECT_DATA = ROOT / "data" / "dictionaries" / "aspect_keywords.json"
ASPECT_CANDIDATES_IGNORED_PATH = ROOT / "data" / "processed" / "aspect_candidates_ignored.json"
MODEL_PATH = ROOT / "models" / "sentiment_model.joblib"
MODEL_METADATA_PATH = ROOT / "models" / "sentiment_model_metadata.json"
INDEPENDENT_TEST_PATH = ROOT / "data" / "processed" / "test_data.csv"
CSS_PATH = ROOT / "ui" / "style.css"
AI_TRAINING_SOURCE = "Bộ dữ liệu đã xác nhận trên DB"
MANUAL_TRAINING_SOURCE = "Nhãn thủ công trên SQL Server"

# ==============================================================================
# CẤU HÌNH TRANG VÀ NẠP CSS DESIGN SYSTEM
# ==============================================================================
st.set_page_config(
    page_title="Lắng nghe khách hàng",
    page_icon="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAAC0lEQVR4nGNgAAIAAAUAAXpeqz8AAAAASUVORK5CYII=",
    layout="wide",
    initial_sidebar_state="auto",
)

if CSS_PATH.exists():
    with open(CSS_PATH, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


# ==============================================================================
# HÀM BỔ TRỢ HỆ THỐNG & CACHING DỮ LIỆU
# ==============================================================================

@st.cache_data(show_spinner="Đang tải đánh giá…", ttl=30)
def load_data(
    path: str,
    mtime: float,
    data_source: str = "SQL Server",
    sql_server: str = "localhost",
    database_name: str = DEFAULT_DATABASE_NAME,
) -> pd.DataFrame:
    del mtime
    if data_source == "SQL Server":
        started = time.perf_counter()
        with SQLServerStore(
            server=sql_server,
            database_name=database_name,
        ) as store:
            logger.info("Kết nối và kiểm tra DB hoàn tất sau %.2f giây.", time.perf_counter() - started)
            store.ping()
            started = time.perf_counter()
            frame = store.load_reviews_dataframe(include_raw_payload=False)
            logger.info("Đã đọc %s đánh giá sau %.2f giây.", len(frame), time.perf_counter() - started)
    else:
        frame = pd.read_csv(path)
    if "rating" in frame.columns:
        frame["rating"] = pd.to_numeric(frame["rating"], errors="coerce").fillna(0).astype(int)
    if "created_at" in frame.columns:
        frame["created_at"] = pd.to_datetime(frame["created_at"], errors="coerce")
    return frame


def cached_build_report(frame: pd.DataFrame, aspects: Dict[str, List[str]]) -> Tuple[pd.DataFrame, Dict]:
    return cached_report(frame, aspects, build_report)


def valid_rows(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.loc[valid_review_mask(frame)].copy()


@st.cache_data(show_spinner=False, ttl=60)
def _eligible_manual_label_reviews(frame: pd.DataFrame, reserved: pd.DataFrame) -> pd.DataFrame:
    """Cache review eligibility, which depends on data and holdout only."""
    candidates = valid_rows(frame)
    if not reserved.empty:
        candidates = candidates.loc[~blocked_holdout_rows(candidates, reserved)].copy()
    if "platform" not in candidates or "review_id" not in candidates:
        return candidates.iloc[0:0]
    platform = candidates["platform"].astype("string").fillna("").str.strip()
    return candidates.loc[platform.ne("")].copy()


def manual_label_candidates(
    frame: pd.DataFrame,
    manual_labels: List[dict],
    show_labeled: bool = False,
    reserved: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    if reserved is None:
        reserved = load_reserved_test(INDEPENDENT_TEST_PATH)
    candidates = _eligible_manual_label_reviews(frame, reserved)
    if "platform" not in candidates.columns or "review_id" not in candidates.columns:
        return candidates.iloc[0:0]
    labels_by_identity: dict[tuple[str, str], dict] = {}
    unscoped_ids: dict[str, dict] = {}
    for label in manual_labels:
        key = _review_label_key(label.get("platform", ""), label.get("review_id", ""))
        if key[0]:
            labels_by_identity[key] = label
        elif key[1]:
            unscoped_ids.setdefault(key[1], label)

    if candidates.empty:
        return candidates
    keys = pd.MultiIndex.from_arrays(
        [
            candidates["platform"].astype("string").fillna("").str.strip().str.casefold(),
            candidates["review_id"].astype("string").fillna("").str.strip(),
        ],
        names=["platform", "review_id"],
    )
    scoped_keys = pd.MultiIndex.from_tuples(labels_by_identity.keys(), names=keys.names)
    pending_keys = pd.MultiIndex.from_tuples(
        [key for key, label in labels_by_identity.items() if label_needs_review(label)],
        names=keys.names,
    )
    is_scoped_label = keys.isin(scoped_keys)
    review_ids = candidates["review_id"].astype("string").fillna("").str.strip()
    unlabelled = pd.Series(
        ~is_scoped_label & ~review_ids.isin(unscoped_ids).to_numpy(),
        index=candidates.index,
        dtype=bool,
    )
    needs_review = pd.Series(keys.isin(pending_keys), index=candidates.index, dtype=bool)
    if unscoped_ids:
        pending_unscoped_ids = {
            review_id for review_id, label in unscoped_ids.items() if label_needs_review(label)
        }
        needs_review |= pd.Series(
            ~is_scoped_label & review_ids.isin(pending_unscoped_ids).to_numpy(),
            index=candidates.index,
            dtype=bool,
        )
    if not show_labeled:
        candidates = candidates.loc[unlabelled | needs_review].copy()
    priority = needs_review.loc[candidates.index]
    if not candidates.empty and priority.any():
        candidates = pd.concat([candidates.loc[priority], candidates.loc[~priority]])
    return candidates


def _review_label_key(platform: object, review_id: object) -> Tuple[str, str]:
    """Return a platform-scoped review key while tolerating legacy labels."""
    platform_value = "" if platform is None or pd.isna(platform) else str(platform)
    review_id_value = "" if review_id is None or pd.isna(review_id) else str(review_id)
    return (
        platform_value.strip().lower(),
        review_id_value.strip(),
    )


def _find_manual_label(
    labels: List[dict], platform: object, review_id: object
) -> Optional[dict]:
    target = _review_label_key(platform, review_id)
    for label in labels:
        label_key = _review_label_key(label.get("platform", ""), label.get("review_id", ""))
        if label_key == target:
            return label
        # Older rows did not store platform. Match those conservatively by ID.
        if not label_key[0] and label_key[1] == target[1]:
            return label
    return None


def _rerun_annotation_panel() -> None:
    """Rerun only the labeling fragment when Streamlit provides that context."""
    try:
        from streamlit.runtime.scriptrunner_utils.script_run_context import get_script_run_ctx
    except ImportError:
        try:
            from streamlit.runtime.scriptrunner import get_script_run_ctx
        except ImportError:
            get_script_run_ctx = None
    context = get_script_run_ctx(suppress_warning=True) if get_script_run_ctx else None
    if context is not None and getattr(context, "fragment_ids_this_run", None):
        st.rerun(scope="fragment")
    st.rerun()


def misclassified_test_rows(
    data: pd.DataFrame,
    x_test: pd.Series,
    y_test: pd.Series,
    predictions,
) -> pd.DataFrame:
    label_names = {
        "negative": "Tiêu cực",
        "mixed": "Hỗn hợp",
        "positive": "Tích cực",
    }
    columns = [
        column for column in ["review_id", "product_name", "rating"]
        if column in data.columns
    ]
    errors = data.loc[x_test.index, columns].copy()
    if "review_id" not in errors.columns:
        errors.insert(0, "review_id", x_test.index.astype(str))
    errors["comment_text"] = data.loc[x_test.index, "text_original"].astype(str)
    errors["sentiment_actual"] = y_test.map(label_names)
    errors["sentiment_predicted"] = pd.Series(
        predictions, index=x_test.index
    ).map(label_names)
    return errors[
        errors["sentiment_actual"] != errors["sentiment_predicted"]
    ].rename(columns={
        "review_id": "Mã đánh giá",
        "product_name": "Sản phẩm",
        "rating": "Số sao",
        "comment_text": "Nội dung bình luận",
        "sentiment_actual": "Nhãn thủ công",
        "sentiment_predicted": "Mô hình dự đoán",
    })


def _search_normalize(value: object) -> str:
    normalized = unicodedata.normalize("NFD", str(value).casefold())
    without_marks = "".join(
        character for character in normalized
        if unicodedata.category(character) != "Mn"
    )
    return without_marks.replace("đ", "d")


def searchable_selectbox(
    label: str,
    options: list,
    key: str,
    format_func=None,
    container=None,
):
    target = container if container is not None else st
    choices = list(options)
    if not choices:
        target.info(f"Không có lựa chọn cho “{label.rstrip(':')}”.")
        return None

    selection_key = f"{key}_selection"
    if selection_key not in st.session_state or st.session_state[selection_key] not in choices:
        st.session_state[selection_key] = choices[0]
    widget_options = {"key": selection_key, "placeholder": "Nhập tên để tìm và chọn"}
    if format_func is not None:
        widget_options["format_func"] = format_func
    return target.selectbox(label, choices, **widget_options)


def searchable_multiselect(
    label: str,
    options: list,
    default: list,
    key: str,
    format_func=None,
    container=None,
):
    target = container if container is not None else st
    choices = list(options)
    if key not in st.session_state:
        st.session_state[key] = list(default)
    else:
        st.session_state[key] = [
            option for option in st.session_state[key] if option in choices
        ]

    widget_options = {"key": key, "placeholder": "Nhập tên để tìm và chọn"}
    if format_func is not None:
        widget_options["format_func"] = format_func
    return target.multiselect(label, choices, **widget_options)


def sentiment_label_vn(rating: pd.Series) -> pd.Series:
    return pd.cut(
        rating,
        bins=[0, 2, 3, 5],
        labels=["Tiêu cực", "Trung tính", "Tích cực"],
    ).astype(str)


def sentiment_summary(frame: pd.DataFrame) -> pd.DataFrame:
    labels = frame.get("sentiment_predicted", pd.Series("", index=frame.index)).map(LABEL_NAMES)
    return labels.value_counts().reindex(list(LABEL_NAMES.values()), fill_value=0).rename_axis("Sắc thái").to_frame("Số lượng đánh giá")


def _shared_model_paths():
    return shared_sentiment_paths(str(ROOT), os.getenv("SQLSERVER_SERVER") or "localhost",
                                  os.getenv("SQLSERVER_DATABASE") or DEFAULT_DATABASE_NAME)


def _classify_dashboard_reviews(frame):
    return classify_reviews(frame, _shared_model_paths())


def _classify_collected_reviews(frame, *, server=None, database=None):
    return classify_reviews(frame, load_shared_runtime_paths(ROOT, server=server, database=database))


def build_aspect_mentions(text, aspects, meta=None):
    """Detect mentions only; no sentiment lexicon or untrained aspect polarity."""
    normalized = re.sub(r"[\s_]+", " ", str(text or "").casefold())
    rows = []
    for aspect, keywords in aspects.items():
        matches = []
        for keyword in keywords:
            term = re.sub(r"[\s_]+", " ", keyword.casefold()).strip()
            for match in re.finditer(r"(?<!\w)" + re.escape(term) + r"(?!\w)", normalized):
                if aspect == "price" and term.startswith("giá") and re.search(r"đánh\s+$", normalized[:match.start()]):
                    continue
                matches.append(keyword)
                break
        if matches:
            rows.append({"aspect": aspect, "sentiment": "Chưa huấn luyện theo khía cạnh",
                         "matched_keywords": ", ".join(matches), **(meta or {})})
    return rows


POSITIVE_ASPECT_TERMS = ("tốt", "hay", "đẹp", "nhanh", "ổn", "hài lòng", "ưng ý", "mượt", "đáng tiền", "chuẩn", "chính hãng")
NEGATIVE_ASPECT_TERMS = ("lỗi", "hỏng", "chậm", "tệ", "thất vọng", "móp", "trầy", "đắt", "kém", "chập chờn", "kém chất lượng")

ASPECT_SENTIMENT_NEGATIONS = ("không", "chẳng", "chả", "chưa", "ko", "khum", "hông")

ASPECT_CONTRAST_MARKERS = ("nhưng", "tuy nhiên", "song", "trái lại", "ngược lại")


def build_aspect_sentiment_rows(text: str, aspect_keywords: dict, meta: dict = None) -> list[dict]:
    """Extract aspect sentiment with a lightweight, clause-local lexicon heuristic.

    This is an explainable baseline, not a trained ABSA model. Unicode-aware
    word boundaries prevent partial-token matches; the explicit "đánh giá"
    exception avoids treating the verb phrase as a mention of price.
    """
    normalized = re.sub(r"[\s_]+", " ", str(text or "").lower()).strip()

    def term_pattern(term: str) -> re.Pattern:
        normalized_term = re.sub(r"[\s_]+", " ", str(term).lower()).strip()
        if not normalized_term:
            return re.compile(r"(?!x)x")
        pieces = [re.escape(piece) for piece in normalized_term.split()]
        return re.compile(r"(?<!\w)" + r"\s+".join(pieces) + r"(?!\w)", re.UNICODE)

    def term_occurs(clause: str, term: str, aspect: str = "") -> bool:
        pattern = term_pattern(term)
        for match in pattern.finditer(clause):
            # "giá" is common inside the non-price phrase "đánh giá".
            normalized_term = re.sub(r"[\s_]+", " ", str(term).lower()).strip()
            if aspect.lower() == "price" and normalized_term.startswith("giá"):
                prefix = clause[:match.start()]
                if re.search(r"(?:^|\s)đánh\s+$", prefix, re.UNICODE):
                    continue
            return True
        return False

    # Punctuation and contrast markers create local opinion clauses. Commas
    # are included because reviews often list separate aspects this way.
    clause_splitter = re.compile(
        r"[,;:!?\.\n]+|\b(?:"
        + "|".join(
            re.escape(marker)
            for marker in sorted(ASPECT_CONTRAST_MARKERS, key=len, reverse=True)
        )
        + r")\b",
        re.UNICODE,
    )
    clauses = [part.strip() for part in clause_splitter.split(normalized) if part.strip()]

    positive_patterns = [(term, term_pattern(term)) for term in POSITIVE_ASPECT_TERMS]
    negative_patterns = [(term, term_pattern(term)) for term in NEGATIVE_ASPECT_TERMS]

    def clause_polarities(clause: str) -> set[str]:
        polarities = set()
        for base_polarity, terms in (
            ("positive", positive_patterns),
            ("negative", negative_patterns),
        ):
            for _, pattern in terms:
                for match in pattern.finditer(clause):
                    prefix = clause[:match.start()]
                    tail = prefix.split()[-2:]
                    negated = bool(tail) and tail[-1] in ASPECT_SENTIMENT_NEGATIONS
                    if len(tail) == 2 and tail[-2] in ASPECT_SENTIMENT_NEGATIONS:
                        negated = True
                    polarity = (
                        ("negative" if base_polarity == "positive" else "positive")
                        if negated else base_polarity
                    )
                    polarities.add(polarity)
        return polarities

    rows = []
    for aspect, keywords in aspect_keywords.items():
        matches = [
            keyword for keyword in keywords
            if term_occurs(normalized, keyword, aspect)
        ]
        if not matches:
            continue

        local_polarities = set()
        for clause in clauses:
            if any(term_occurs(clause, keyword, aspect) for keyword in matches):
                local_polarities.update(clause_polarities(clause))

        if local_polarities == {"positive"}:
            sentiment = "Tích cực"
        elif local_polarities == {"negative"}:
            sentiment = "Tiêu cực"
        elif local_polarities == {"positive", "negative"}:
            sentiment = "Hỗn hợp"
        else:
            sentiment = "Chưa rõ cảm xúc"
        row_dict = {
            "aspect": aspect,
            "sentiment": sentiment,
            "matched_keywords": ", ".join(matches),
        }
        if meta:
            row_dict.update(meta)
        rows.append(row_dict)
    return rows



# ==============================================================================
# HỆ THỐNG GIAO DIỆN CHUẨN SAAS (COMPONENTS)
# ==============================================================================

def render_page_header(title: str, description: str, action_label: str = "", action_help: str = "") -> None:
    from ui.components import render_page_header as render_shared_header

    render_shared_header(title, description, action_label, action_help)


def render_kpi(
    label: str,
    value: str,
    icon: str = "",
    delta: str = "",
    delta_type: str = "neutral",
    tooltip: str = "",
) -> None:
    from ui.components import render_kpi as render_shared_kpi

    render_shared_kpi(label, value, icon, delta, delta_type, tooltip)


def render_alert_card(level: str, title: str, message: str) -> None:
    level_class = "alert-card-high" if level == "Cao" else "alert-card-med" if level == "Trung bình" else "alert-card-low"
    st.markdown(
        f'<div class="alert-card {level_class}">'
        f'  <div>'
        f'    <div class="alert-title">{escape(str(level))}: {escape(str(title))}</div>'
        f'    <p class="alert-message">{escape(str(message))}</p>'
        f'  </div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, description: str, icon_text: str = "") -> None:
    st.markdown(
        f'<div class="empty-state">'
        f'  <div class="empty-state-title">{escape(str(title))}</div>'
        f'  <p class="empty-state-desc">{escape(str(description))}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_review_table(frame: pd.DataFrame, *, key: Optional[str] = None) -> None:
    """Keep numeric/date sorting while formatting a copy for Vietnamese readers."""
    table = review_table_data(frame)
    st.dataframe(
        review_table_style(table), column_config=review_table_columns(table),
        width="stretch", hide_index=True, row_height=48, key=key,
    )
    if "comment_text_raw" in frame or "comment_text" in frame:
        st.caption("Nhấp đúp vào ô nhận xét để đọc đầy đủ nội dung.")


def render_review_browser(frame: pd.DataFrame, columns=None, *, key: str) -> pd.DataFrame:
    """Use the same shared review workflow on each seller list."""
    from ui.review_workflow import render_review_browser as render_browser

    return render_browser(
        frame, columns=columns, key=key,
        sql_server=os.getenv("SQLSERVER_SERVER") or "localhost",
        database_name=os.getenv("SQLSERVER_DATABASE") or DEFAULT_DATABASE_NAME,
        on_open_product=open_review_product if st.session_state.get("seller_page") != "Sản phẩm" else None,
    )


def render_evidence_actions(
    frame: pd.DataFrame, aspects: dict, *, key: str, kind: str,
    options: dict[str, str], aspect_method: str = "report",
) -> None:
    """Put a counted, explicit way to open the supporting rows in each card."""
    if not options:
        return
    saved = st.session_state.setdefault("evidence_choices", {})
    widget_key = f"{key}_evidence_choice"
    if st.session_state.get(widget_key) not in options:
        st.session_state[widget_key] = saved.get(key) if saved.get(key) in options else next(iter(options))
    chosen = st.selectbox("Chọn nhóm để đọc", list(options), key=widget_key, format_func=options.get)
    saved[key] = chosen
    criterion = {"kind": kind, "value": chosen, "aspect_method": aspect_method}
    count = len(evidence_rows(frame, criterion, aspects, aspect_matcher=build_aspect_mentions))
    st.button(
        f"Xem {format_number(count)} đánh giá liên quan", key=f"{key}_open_evidence",
        disabled=count == 0, on_click=open_review_evidence,
        args=(criterion, criterion_label(kind, chosen)), width="stretch",
    )


# ==============================================================================
# PHÂN HỆ 1: BÁO CÁO THỊ TRƯỜNG & TỔNG QUAN
# ==============================================================================

def render_overview_landscape(
    view: pd.DataFrame, valid: pd.DataFrame, aspects: dict, *, show_header: bool = True
) -> None:
    from ui.presentation import format_number, status_label_vn

    if show_header:
        render_page_header(
            title="Tổng quan đánh giá của khách hàng",
            description="Số sao, nội dung được nhắc tới và trạng thái đánh giá trong bộ lọc hiện tại.",
            action_label=f"Đang xem: {format_number(len(view))} đánh giá",
        )
    if view.empty:
        render_empty_state("Không có đánh giá phù hợp", "Hãy mở rộng thời gian hoặc đặt lại bộ lọc phía trên.")
        return

    negative = int(valid.get("sentiment_predicted", pd.Series(dtype=str)).isin(("negative", "mixed")).sum())
    predicted_count = int(valid.get("sentiment_predicted", pd.Series(dtype=str)).isin(LABELS).sum())
    neg_pct = (negative / predicted_count * 100) if predicted_count else 0.0
    avg_rating = view["rating"].mean() if not view.empty else 0.0

    try:
        report_details, report_summary = cached_build_report(view, aspects)
        attention_counts = attention_summary(report_details)
    except Exception:
        attention_counts = None
        report_summary = {}
        report_details = pd.DataFrame()

    if attention_counts is not None:
        render_dynamic_executive_summary(view, valid, report_summary, report_details)

    with st.container(key="metrics_overview"):
        cols = st.columns(4)
    with cols[0]:
        render_kpi("Đánh giá đang xem", format_number(len(view)), delta="Theo bộ lọc hiện tại", tooltip="Số đánh giá sau khi áp dụng bộ lọc phía trên")
    with cols[1]:
        delta_type = "good" if avg_rating >= 4.2 else "bad" if avg_rating < 3.5 else "neutral"
        render_kpi("Điểm đánh giá trung bình", f"{format_number(avg_rating, 2)} / 5", delta="Trung bình số sao", delta_type=delta_type, tooltip="Trung bình số sao của các đánh giá đang xem")
    with cols[2]:
        delta_type = "bad" if neg_pct >= 10 else "good"
        render_kpi("Có ý tiêu cực", format_number(negative), delta=f"Tiêu cực + Hỗn hợp · {format_number(neg_pct, 1)}% trong nhóm đã dự đoán", delta_type=delta_type, tooltip="Số đánh giá hợp lệ được dự đoán Tiêu cực hoặc Hỗn hợp. Tỷ lệ tính trên các đánh giá có kết quả cảm xúc.")
    with cols[3]:
        attention_count = attention_counts["count"] if attention_counts is not None else None
        render_kpi("Đánh giá nên xem trước", format_number(attention_count) if attention_count is not None else "Chưa xác định", delta="Có ý tiêu cực hoặc số sao khác nội dung" if attention_counts is not None else "Chưa tạo được kết quả", delta_type="bad" if attention_count else "neutral", tooltip="Danh sách hợp nhất Tiêu cực, Hỗn hợp và số sao khác nội dung; loại trùng theo từng đánh giá. Vì có thêm điều kiện hợp lệ và nhận diện đánh giá, số này không phải phép cộng các KPI.")

    with st.container(key="charts_overview"):
        c1, c2 = st.columns(2)
    with c1:
        fig_sent = charts.chart_sentiment_donut(sentiment_summary(valid), height=360)
        charts.render_chart_card(
            "Cảm xúc từ nội dung", "Dự đoán của mô hình đã huấn luyện; số sao được hiển thị riêng.", fig_sent,
            actions=lambda: render_evidence_actions(valid, aspects, key="overview_sentiments", kind="sentiment", options=LABEL_NAMES),
        )
    with c2:
        coverage = report_summary.get("aspect_coverage", {})
        if coverage:
            aspect_counts = pd.DataFrame([
                {"Khía cạnh": aspect_label_vn(name), "Số lượt nhắc": item["reviews"]}
                for name, item in coverage.items()
            ]).sort_values("Số lượt nhắc", ascending=False)
            fig_aspects = charts.chart_aspect_frequency(aspect_counts, height=360)
            charts.render_chart_card(
                "Nội dung được khách hàng nhắc tới", "Lượt nhắc theo từ khóa; có thể là khen, chê hoặc nhận xét trung tính.", fig_aspects,
                actions=lambda: render_evidence_actions(valid, aspects, key="overview_aspects", kind="aspect", options={name: aspect_label_vn(name) for name in coverage}),
            )
        else:
            render_empty_state("Chưa có số liệu về nội dung", "Chưa tổng hợp được các chủ đề được nhắc trong phạm vi này.")

    with st.container(key="overview_monthly_trend"):
        trend = valid.dropna(subset=["created_at"]).copy() if "created_at" in valid else pd.DataFrame()
        if not trend.empty:
            trend["sentiment"] = trend.get("sentiment_predicted", pd.Series("", index=trend.index)).map(LABEL_NAMES)
            trend = trend.dropna(subset=["sentiment"])
            trend["tháng"] = trend["created_at"].dt.to_period("M").astype(str)
            chart_data = trend.pivot_table(
                index="tháng", columns="sentiment", values="review_id",
                aggfunc="count", fill_value=0,
            ).reindex(columns=list(LABEL_NAMES.values()), fill_value=0)
            if not chart_data.empty:
                fig_trend = charts.chart_sentiment_trend(chart_data)
                charts.render_chart_card(
                    "Cảm xúc theo thời gian", "Theo tháng đánh giá; chỉ tính phản hồi có ngày và kết quả cảm xúc.", fig_trend,
                    actions=lambda: render_evidence_actions(valid, aspects, key="overview_months", kind="month", options={month: criterion_label("month", month) for month in chart_data.index}),
                )
            else:
                render_empty_state("Chưa có xu hướng cảm xúc", "Các đánh giá có ngày trong phạm vi này chưa có kết quả cảm xúc.")
        else:
            st.info("Chưa có ngày đánh giá để thể hiện xu hướng theo thời gian.")

    with st.expander("Thông tin dữ liệu đang xem"):
        st.caption(f"Có {format_number(len(valid))} đánh giá đủ nội dung phân tích trên {format_number(len(view))} đánh giá đang xem. Nhóm bị bộ lọc loại bỏ không có trong thống kê bên dưới.")
        status_counts = view.get("filter_status", pd.Series(["VALID"] * len(view))).value_counts()
        status_counts.index = [status_label_vn(value) for value in status_counts.index]
        status_counts = status_counts.groupby(level=0).sum()
        if len(status_counts) > 1 or int(status_counts.sum()) != len(view):
            fig_health = charts.chart_data_health(status_counts)
            charts.render_chart_card(
                "Trạng thái đánh giá đang xem", "Chỉ tính trong phạm vi bộ lọc hiện tại.", fig_health,
                actions=lambda: render_evidence_actions(view, aspects, key="overview_status", kind="status", options={str(status): str(status) for status in status_counts.index}),
            )
        elif not status_counts.empty:
            st.caption(f"Toàn bộ {format_number(int(status_counts.iloc[0]))} đánh giá cùng trạng thái: {status_counts.index[0]}.")
            render_evidence_actions(view, aspects, key="overview_status", kind="status", options={str(status): str(status) for status in status_counts.index})
        with st.expander("Độ tin cậy mô hình cảm xúc"):
            st.caption(f"Đã dự đoán {format_number(predicted_count)}/{format_number(len(valid))} đánh giá hợp lệ. Tỷ lệ cảm xúc tính trên phần có kết quả; {format_number(len(valid) - predicted_count)} đánh giá chưa có kết quả.")
            if attention_counts is not None:
                st.caption(f"{format_number(attention_counts['mismatch_count'])} đánh giá có số sao khác cảm xúc dự đoán; {format_number(attention_counts['overlap_count'])} đồng thời có ý tiêu cực. Trong danh sách nên xem trước, mỗi đánh giá được tính một lần.")


def render_overview_category(view: pd.DataFrame, valid: pd.DataFrame) -> None:
    from ui.presentation import format_number

    if "category" not in valid.columns or valid.empty:
        render_empty_state("Chưa có thông tin ngành hàng", "Chưa có đánh giá hợp lệ kèm thông tin ngành hàng trong bộ lọc này.")
        return

    valid = valid.copy()
    valid["category"] = valid["category"].astype("string").fillna("Chưa phân loại").str.split(">").str[0].str.strip()
    cat_counts = valid["category"].value_counts()
    top_categories = cat_counts.head(12).index

    cat_summary = (
        valid.groupby("category", dropna=False)
        .agg(
            total_reviews=("review_id", "count"),
            avg_rating=("rating", "mean"),
            low_rating=("rating", lambda s: int((s <= 2).sum())),
            low_rating_pct=("rating", lambda s: round(float((s <= 2).mean() * 100), 1)),
            **({"total_likes": ("like_count", "sum")} if "like_count" in valid.columns else {}),
        )
        .sort_values(["total_reviews"], ascending=[False])
        .reset_index()
    )
    cat_summary["avg_rating"] = cat_summary["avg_rating"].round(2)

    def category_actions():
        volume_col, rating_col = st.columns(2)
        with volume_col:
            render_evidence_actions(valid, {}, key="category_volume", kind="category_group", options={str(category): str(category) for category in top_categories})
        with rating_col:
            render_evidence_actions(valid, {}, key="category_rating", kind="category_group", options={str(category): str(category) for category in top_categories})

    scatter_data = cat_summary.loc[cat_summary["category"].isin(top_categories)].rename(columns={"low_rating_pct": "negative_rate"})
    charts.render_chart_card(
        "Số đánh giá theo ngành hàng",
        "12 ngành hàng nhiều đánh giá nhất. Chấm càng lớn, tỷ lệ 1–2 sao càng cao; mốc 4 sao để đối chiếu. Bảng dưới chứa đầy đủ.",
        charts.chart_category_scatter(scatter_data), actions=category_actions,
    )

    st.markdown("##### Bảng chỉ số chi tiết từng ngành hàng")

    category_display = cat_summary.rename(columns={
        "category": "Ngành hàng", "total_reviews": "Đánh giá hợp lệ",
        "avg_rating": "Điểm trung bình", "low_rating": "Đánh giá 1–2 sao",
        "low_rating_pct": "Tỷ lệ đánh giá 1–2 sao", "total_likes": "Lượt thích",
    })
    formats = {column: format_number for column in ("Đánh giá hợp lệ", "Đánh giá 1–2 sao", "Lượt thích") if column in category_display}
    formats.update({"Điểm trung bình": lambda value: f"{format_number(value, 2)} / 5", "Tỷ lệ đánh giá 1–2 sao": lambda value: f"{format_number(value, 1)}%"})
    styled = category_display.style.format(formats).map(
        lambda value: f"background-color: rgba(36,84,214,{0.04 + float(value) / 100 * 0.16:.3f}); color: #142b4b",
        subset=["Tỷ lệ đánh giá 1–2 sao"],
    )
    st.dataframe(styled, width="stretch", hide_index=True)


def render_overview_platform(view: pd.DataFrame, valid: pd.DataFrame) -> None:
    from ui.presentation import format_number

    if "platform" not in valid.columns or valid.empty:
        render_empty_state("Chưa có thông tin sàn", "Chưa có đánh giá hợp lệ kèm thông tin sàn trong bộ lọc này.")
        return

    c1, c2 = st.columns(2)
    with c1:
        plat_counts = valid["platform"].value_counts()
        fig_pie = charts.chart_platform_pie(plat_counts)
        charts.render_chart_card(
            "Tỷ lệ đánh giá đã thu thập theo sàn", "Tính trong dữ liệu đang xem, không đại diện cho thị phần các sàn.", fig_pie,
            actions=lambda: render_evidence_actions(valid, {}, key="platform_volume", kind="platform", options={str(platform): str(platform).capitalize() for platform in plat_counts.index}),
        )
    with c2:
        plat_rating = valid.groupby("platform")["rating"].mean().round(2)
        fig_bar = charts.chart_rating_dots(plat_rating)
        charts.render_chart_card(
            "Điểm đánh giá trung bình theo sàn", "Trung bình số sao của các đánh giá hợp lệ đang xem", fig_bar,
            actions=lambda: render_evidence_actions(valid, {}, key="platform_rating", kind="platform", options={str(platform): str(platform).capitalize() for platform in plat_rating.index}),
        )

    st.markdown("##### Bảng đối chiếu đánh giá đã thu thập theo sàn")
    plat_table = (
        valid.groupby("platform")
        .agg(
            total=("review_id", "count"),
            avg_star=("rating", "mean"),
            negative_count=("rating", lambda s: int((s <= 2).sum())),
            negative_rate=("rating", lambda s: round(float((s <= 2).mean() * 100), 1)),
            **({"avg_likes": ("like_count", "mean")} if "like_count" in valid.columns else {}),
        )
        .reset_index()
    )
    plat_table["avg_star"] = plat_table["avg_star"].round(2)
    if "avg_likes" in plat_table:
        plat_table["avg_likes"] = plat_table["avg_likes"].round(1)

    platform_display = plat_table.rename(columns={
        "platform": "Sàn", "total": "Đánh giá hợp lệ", "avg_star": "Điểm trung bình",
        "negative_count": "Đánh giá 1–2 sao", "negative_rate": "Tỷ lệ đánh giá 1–2 sao",
        "avg_likes": "Lượt thích trung bình",
    })
    for column in ("Đánh giá hợp lệ", "Đánh giá 1–2 sao"):
        platform_display[column] = platform_display[column].map(format_number)
    platform_display["Điểm trung bình"] = platform_display["Điểm trung bình"].map(lambda value: f"{format_number(value, 2)} / 5")
    platform_display["Tỷ lệ đánh giá 1–2 sao"] = platform_display["Tỷ lệ đánh giá 1–2 sao"].map(lambda value: f"{format_number(value, 1)}%")
    if "Lượt thích trung bình" in platform_display:
        platform_display["Lượt thích trung bình"] = platform_display["Lượt thích trung bình"].map(lambda value: format_number(value, 1))
    st.dataframe(platform_display, width="stretch", hide_index=True)


# ==========================================
# PHÂN HỆ 2: PHÂN TÍCH KHÍA CẠNH (ABSA)
# ==========================================

def render_absa_product(
    view: pd.DataFrame, aspects: dict, *, show_header: bool = True
) -> None:
    from html import escape
    from ui.presentation import display_review_table, format_number, review_csv_bytes

    if show_header:
        render_page_header(
            title="Sản phẩm — Khách hàng nói gì?",
            description="Xem số sao, nội dung được khách hàng nhắc tới và các nhận xét của sản phẩm.",
        )
    if view.empty:
        render_empty_state("Không có dữ liệu", "Vui lòng chọn sản phẩm khác hoặc mở rộng bộ lọc.")
        return

    identity_columns = [column for column in ("platform", "product_id") if column in view]
    if "product_id" not in identity_columns and "product_name" in view:
        identity_columns.append("product_name")
    if identity_columns and len(view[identity_columns].drop_duplicates()) > 1:
        st.info("Chọn một sản phẩm trong bộ lọc phía trên để xem các nhận xét của đúng sản phẩm đó.")
        return
    selected = view.copy()
    product_names = selected["product_name"].dropna().astype(str) if "product_name" in selected else pd.Series(dtype=str)
    selected_product = product_names.iloc[0] if not product_names.empty else "Sản phẩm đang chọn"

    valid = valid_rows(selected)

    cat_val = selected["category"].dropna().iloc[0] if "category" in selected.columns and not selected["category"].dropna().empty else "Chưa phân loại"
    plat_val = selected["platform"].dropna().iloc[0] if "platform" in selected.columns and not selected["platform"].dropna().empty else "Chưa rõ"
    max_likes = int(selected["like_count"].max()) if "like_count" in selected.columns and not selected["like_count"].dropna().empty else 0

    p_avg = selected["rating"].mean() if not selected.empty else 0.0
    category_text = str(cat_val).strip()
    product_text = str(selected_product).strip()
    if product_text and category_text.casefold().endswith(product_text.casefold()):
        category_text = category_text[:-len(product_text)].rstrip(" >")
    category_parts = [part.strip() for part in category_text.split(">") if part.strip()]
    category_parts = list(dict.fromkeys(part for part in category_parts if _search_normalize(part) != _search_normalize(selected_product)))
    if len(category_parts) > 3:
        category_parts = [category_parts[0], "…", *category_parts[-2:]]
    category_path = " / ".join(category_parts) or "Chưa phân loại"
    rating_counts = selected["rating"].value_counts().reindex(range(1, 6), fill_value=0)
    rating_total = int(rating_counts.sum())
    histogram = "".join(
        '<div class="product-rating-row">'
        f'<span>{stars} sao</span><div class="product-rating-track"><span style="width:{(int(rating_counts[stars]) / rating_total * 100) if rating_total else 0:.2f}%"></span></div>'
        f'<span>{format_number(int(rating_counts[stars]))}</span></div>'
        for stars in range(5, 0, -1)
    )
    with st.container(key="product_identity"):
        st.markdown(
            '<div class="product-hero">'
            '<div class="product-identity">'
            f'<span class="product-platform">{escape(str(plat_val).capitalize())}</span>'
            f'<h2 class="product-name">{escape(str(selected_product))}</h2>'
            f'<p class="product-category" title="{escape(category_path, quote=True)}">{escape(category_path)}</p>'
            f'<p class="product-meta">Nhiều lượt thích nhất: {format_number(max_likes)} lượt · Theo bộ lọc hiện tại</p>'
            '</div><div class="product-rating-summary">'
            '<span class="product-rating-label">Điểm đánh giá trung bình</span>'
            f'<div class="product-rating-value">{format_number(p_avg, 2)}<span> / 5</span></div>'
            f'<div class="product-rating-histogram" aria-label="Phân bố số sao">{histogram}</div>'
            '</div></div>', unsafe_allow_html=True,
        )

    with st.container(key="metrics_product"):
        cols = st.columns(2)
    with cols[0]:
        render_kpi("Đánh giá đang xem", format_number(len(selected)), delta=f"{format_number(len(valid))} hợp lệ", tooltip="Số đánh giá sản phẩm trong bộ lọc hiện tại")
    with cols[1]:
        p_neg = int(selected.get("sentiment_predicted", pd.Series(dtype=str)).isin(("negative", "mixed")).sum())
        p_neg_pct = (p_neg / len(selected) * 100) if len(selected) else 0.0
        render_kpi("Có ý tiêu cực", format_number(p_neg), delta=f"{format_number(p_neg_pct, 1)}% đang xem", delta_type="bad" if p_neg > 0 else "good", tooltip="Mô hình dự đoán Tiêu cực hoặc Hỗn hợp từ nội dung")

    with st.container(key="charts_product"):
        c1, c2 = st.columns(2)
    with c1:
        fig_prod_sent = charts.chart_sentiment_distribution(sentiment_summary(valid), height=360)
        charts.render_chart_card(
            "Cảm xúc toàn bình luận", "Mô hình cảm xúc chung phân loại toàn nội dung thành Tích cực, Tiêu cực, Hỗn hợp.", fig_prod_sent,
            actions=lambda: render_evidence_actions(valid, aspects, key="product_sentiments", kind="sentiment", options=LABEL_NAMES),
        )
    with c2:
        selected_valid = valid_rows(selected)
        text_column = "comment_text_clean" if "comment_text_clean" in selected_valid else "comment_text_raw"
        matched = cached_aspect_rows(selected_valid[text_column].fillna("").astype(str), aspects, build_aspect_mentions)
        mention_counts = {aspect: 0 for aspect in aspects}
        for review_matches in matched:
            for aspect, _, _ in review_matches:
                mention_counts[aspect] = mention_counts.get(aspect, 0) + 1
        aspect_rows = [
            {"Khía cạnh": aspect_label_vn(aspect), "Số lượt nhắc": count}
            for aspect, count in mention_counts.items()
        ]
        fig_asp = charts.chart_aspect_frequency(pd.DataFrame(aspect_rows).sort_values("Số lượt nhắc", ascending=False), height=360)
        charts.render_chart_card(
            "Nội dung được khách hàng nhắc tới", "Đếm theo từ khóa; một lượt nhắc có thể là lời khen, lời chê hoặc nhận xét trung tính.", fig_asp,
            actions=lambda: render_evidence_actions(valid, aspects, key="product_aspects", kind="aspect", options={name: aspect_label_vn(name) for name in aspects}, aspect_method="local"),
        )

    render_absa_matrix(selected, aspects)

    st.markdown("##### Đọc đánh giá của sản phẩm")
    prod_reviews = selected.copy()

    display_cols = [c for c in ["created_at", "reviewer_name", "rating", "sentiment_display", "absa_sentiment_display", "like_count", "comment_text_raw"] if c in prod_reviews.columns]
    visible_reviews = render_review_browser(prod_reviews, display_cols, key="product_reviews")
    st.download_button(
        "Tải đánh giá của sản phẩm",
        review_csv_bytes(visible_reviews[display_cols]),
        "danh_gia_san_pham.csv",
        "text/csv",
        help="Tệp bảng tính (.csv) chứa toàn bộ đánh giá của sản phẩm trong bộ lọc hiện tại.",
        key="download_product_reviews",
    )


def render_absa_matrix(view: pd.DataFrame, aspects: dict) -> None:
    render_aspect_sentiments(view, key="product_absa")


def render_aspect_discovery(view: pd.DataFrame, aspects: dict) -> None:
    render_page_header(
        title="Duyệt từ khóa khía cạnh",
        description="Đọc các đánh giá minh họa, chọn khía cạnh phù hợp rồi thêm cụm từ vào từ điển.",
    )
    if "aspect_discovery_notice" in st.session_state:
        st.success(st.session_state.pop("aspect_discovery_notice"))

    st.caption("Từ khóa tham khảo cho khía cạnh; cảm xúc được dự đoán bằng mô hình riêng.")
    min_frequency = st.slider(
        "Số đánh giá tối thiểu",
        min_value=1,
        max_value=20,
        value=5,
        help="Tăng ngưỡng để giảm các cụm hiếm hoặc nhiễu.",
    )
    try:
        discovery_view = view
        if "platform" in view.columns:
            mock_mask = view["platform"].fillna("").astype(str).str.lower().str.startswith("mock_")
            discovery_view = view.loc[~mock_mask]
            if mock_mask.any():
                st.caption(f"Đã loại {format_number(mock_mask.sum())} đánh giá mô phỏng.")
        candidates = discover_aspect_candidates(
            discovery_view,
            aspects,
            min_frequency=min_frequency,
        )
        if ASPECT_CANDIDATES_IGNORED_PATH.exists():
            ignored_values = json.loads(ASPECT_CANDIDATES_IGNORED_PATH.read_text(encoding="utf-8"))
            if not isinstance(ignored_values, list):
                raise ValueError("Tệp lưu các cụm từ đã bỏ qua phải chứa một danh sách JSON.")
            ignored = {normalize_phrase(value) for value in ignored_values}
        else:
            ignored = set()
    except (OSError, ValueError) as error:
        st.error(f"Không thể tạo danh sách từ khóa gợi ý: {error}")
        return

    if not candidates.empty:
        candidates = candidates[
            ~candidates["keyword"].map(normalize_phrase).isin(ignored)
        ].reset_index(drop=True)
    if candidates.empty:
        st.info("Chưa có cụm từ phù hợp. Hãy mở rộng bộ lọc hoặc giảm số đánh giá tối thiểu.")
        return

    st.markdown("#### Cụm từ đang chờ duyệt")
    st.dataframe(
        candidates[["keyword", "review_count"]]
        .rename(columns={"keyword": "Cụm từ gợi ý", "review_count": "Số đánh giá"})
        .head(20),
        width="stretch",
        hide_index=True,
    )
    selected_keyword = searchable_selectbox(
        "Chọn cụm từ cần xem:",
        candidates["keyword"].tolist(),
        key="aspect_candidate",
    )
    if selected_keyword is None:
        return
    selected = candidates[candidates["keyword"] == selected_keyword].iloc[0]

    st.markdown("#### Đánh giá minh họa")
    for example in selected["examples"]:
        st.caption(
            f"{example['platform']} · {example['product_name']} · "
            f"Mã đánh giá {example['review_id']} · {example['rating']} sao"
        )
        st.text(example["text"])

    aspect_options = ["-- Chọn aspect --", *aspects.keys(), "__new_aspect__"]
    selected_aspect = searchable_selectbox(
        "Gán cụm từ vào khía cạnh:",
        aspect_options,
        key="aspect_target",
        format_func=lambda value: (
            "Tạo khía cạnh mới..." if value == "__new_aspect__"
            else aspect_label_vn(value) if value != "-- Chọn aspect --"
            else "Chọn khía cạnh"
        ),
    )
    if selected_aspect is None:
        return
    new_aspect_key = ""
    if selected_aspect == "__new_aspect__":
        new_aspect_key = st.text_input(
            "Mã khía cạnh mới",
            placeholder="content hoặc book_format",
            help="Dùng mã tiếng Anh dạng snake_case để giữ thống nhất với các khía cạnh hiện có.",
        )

    add_col, ignore_col = st.columns(2)
    with add_col:
        add_clicked = st.button("Thêm từ khóa vào từ điển", type="primary")
    with ignore_col:
        ignore_clicked = st.button("Bỏ qua cụm từ này")

    if add_clicked:
        if selected_aspect == "-- Chọn aspect --":
            st.error("Hãy chọn khía cạnh trước khi thêm từ khóa.")
        else:
            target_aspect = selected_aspect
            if selected_aspect == "__new_aspect__":
                target_aspect = re.sub(r"[^a-z0-9]+", "_", new_aspect_key.lower()).strip("_")
                if not target_aspect:
                    st.error("Nhập mã khía cạnh mới, ví dụ `content` hoặc `book_format`.")
                    return

            try:
                current_aspects = load_aspects(str(ASPECT_DATA))
                normalized_keyword = normalize_phrase(selected_keyword)
                existing_aspect = next(
                    (
                        aspect for aspect, keywords in current_aspects.items()
                        if any(normalize_phrase(keyword) == normalized_keyword for keyword in keywords)
                    ),
                    None,
                )
                if existing_aspect:
                    raise ValueError(f"Từ khóa này đã thuộc khía cạnh {aspect_label_vn(existing_aspect)}.")
                current_aspects.setdefault(target_aspect, []).append(selected_keyword)
                temporary_path = ASPECT_DATA.with_suffix(".json.tmp")
                temporary_path.write_text(
                    json.dumps(current_aspects, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                temporary_path.replace(ASPECT_DATA)
            except (OSError, ValueError, json.JSONDecodeError) as error:
                st.error(f"Không thể thêm từ khóa vào từ điển: {error}")
            else:
                st.session_state["aspect_discovery_notice"] = (
                    f"Đã thêm “{selected_keyword}” vào khía cạnh {aspect_label_vn(target_aspect)}."
                )
                st.rerun()

    if ignore_clicked:
        ignored.add(normalize_phrase(selected_keyword))
        try:
            ASPECT_CANDIDATES_IGNORED_PATH.parent.mkdir(parents=True, exist_ok=True)
            temporary_path = ASPECT_CANDIDATES_IGNORED_PATH.with_suffix(".json.tmp")
            temporary_path.write_text(
                json.dumps(sorted(ignored), ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            temporary_path.replace(ASPECT_CANDIDATES_IGNORED_PATH)
        except OSError as error:
            st.error(f"Không thể lưu cụm từ đã bỏ qua: {error}")
        else:
            st.session_state["aspect_discovery_notice"] = f"Đã bỏ qua cụm từ “{selected_keyword}”."
            st.rerun()


def predict_validated_sentiment(
    text: str,
    model_path: Path = MODEL_PATH,
    metadata_path: Path = MODEL_METADATA_PATH,
) -> Tuple[Optional[str], str]:
    """Keep unvalidated model artifacts out of the user-facing prediction."""
    if not model_path.exists() or not metadata_path.exists():
        return None, "Chưa sẵn sàng"
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if not isinstance(metadata, dict) or metadata.get("deployment_ready") is not True:
            return None, "Đang kiểm định"
        if not compatible_model(metadata):
            return None, "Cần huấn luyện lại theo bộ nhãn mới"
        prediction = joblib.load(model_path).predict([text])[0]
        label = LABEL_NAMES.get(prediction)
        if label is None:
            raise ValueError("Unexpected sentiment class in validated model.")
        return label, "Sẵn sàng"
    except Exception:
        logger.exception("Không thể đọc kết quả mô hình cảm xúc đã kiểm định.")
        return None, "Chưa có kết quả"


def render_absa_simulator(aspects: dict) -> None:
    render_page_header("Thử phân tích", "Dự đoán cảm xúc bằng mô hình đang dùng trên website.")
    examples = {
        "Tích cực": "Sản phẩm dùng rất tốt, đóng gói cẩn thận và giao hàng siêu nhanh.",
        "Tiêu cực": "Hàng bị lỗi nặng, giao hàng quá chậm và shop phản hồi rất thiếu trách nhiệm.",
        "Hỗn hợp": "Sản phẩm xài ổn áp nhưng giao hàng chậm, hộp bị móp méo và giá hơi đắt.",
        "Tiếng lóng": "sp okela lắm nha mn, ship nhanh cực ưng bụng luôn",
        "Nội dung rác": "hình ảnh và video chỉ mang tính chất nhận xu ạ",
    }
    choice = st.selectbox("Ví dụ", ["Tự nhập", *examples], key="simulator_example")
    if st.session_state.get("simulator_previous_example") != choice:
        st.session_state["simulator_text"] = examples.get(choice, "")
        st.session_state["simulator_previous_example"] = choice
        st.session_state.pop("simulator_result", None)
    text = st.text_area("Nhận xét", height=110, key="simulator_text")
    if st.button("Phân tích đánh giá ngay", type="primary"):
        st.session_state.pop("simulator_result", None)
        if not text.strip():
            st.warning("Vui lòng nhập nội dung đánh giá.")
        else:
            try:
                with st.spinner("Đang phân tích…"):
                    processed = PreprocessingPipeline().process_single_text(text)
                    sample = pd.DataFrame([{"comment_text_raw": text, **processed,
                                            "is_valid_for_text_analysis": not processed.get("is_spam") and not processed.get("low_information")}])
                    predicted = attach_absa_predictions(_classify_dashboard_reviews(sample)).iloc[0]
                st.session_state["simulator_result"] = (text, predicted.to_dict())
            except Exception:
                logger.exception("Không thể phân tích nhận xét.")
                st.error("Chưa tải được mô hình từ DB. Nhấn Cập nhật dữ liệu rồi thử lại.")
    result = st.session_state.get("simulator_result")
    if result and result[0] == text:
        row = result[1]
        if row.get("sentiment_predicted"):
            render_kpi("Cảm xúc dự đoán", row["sentiment_display"], delta="Mô hình đã huấn luyện")
        else:
            st.info("Chưa thể dự đoán: nội dung rác, quá ít thông tin hoặc ngoài vốn từ của mô hình.")
        st.markdown("##### Cảm xúc theo từng khía cạnh")
        from ui.trained_absa import SENTIMENT_NAMES
        from src.modeling.absa_data import ASPECTS
        pairs = [{"Khía cạnh": aspect_label_vn(a), "Cảm xúc dự đoán": SENTIMENT_NAMES[row[f"pred_{a}_sentiment"]]}
                 for a in ASPECTS if row.get(f"pred_{a}_sentiment") in SENTIMENT_NAMES]
        if pairs:
            st.dataframe(pd.DataFrame(pairs), hide_index=True, width="stretch")
            st.caption("Dự đoán riêng bằng baseline ABSA đã huấn luyện trên nhãn theo khía cạnh.")
        else:
            st.info(row.get("absa_sentiment_display", "Chưa có dự đoán ABSA."))
        with st.expander("Lượt nhắc tham khảo · từ khóa"):
            mentions = build_aspect_mentions(row.get("comment_text_clean") or text, aspects)
            if mentions:
                st.dataframe(pd.DataFrame([{"Khía cạnh": aspect_label_vn(x["aspect"]), "Từ khóa": x["matched_keywords"]} for x in mentions]), hide_index=True, width="stretch")
            else:
                st.caption("Chưa tìm thấy khía cạnh.")
            st.caption("Từ khóa dùng để tham khảo lượt nhắc; bảng cảm xúc phía trên dùng mô hình ABSA riêng.")


# ==========================================
# PHÂN HỆ 3: CẢNH BÁO RỦI RO & KHÁCH HÀNG
# ==========================================

def render_risk_attention(
    view: pd.DataFrame, aspects: dict, *, show_header: bool = True
) -> None:
    from ui.presentation import format_number, review_csv_bytes
    from ui.review_workflow import review_text
    from ui.reporting import CONTRADICTION_CODES

    if show_header:
        render_page_header(
            title="Đánh giá nên xem trước",
            description="Cảm xúc Tiêu cực, Hỗn hợp hoặc có số sao khác cảm xúc dự đoán.",
        )
    if view.empty:
        render_empty_state("Không có dữ liệu", "Không phát hiện đánh giá cần chú ý trong phạm vi lọc hiện tại.")
        return

    details, _ = cached_build_report(view, aspects)
    attention = review_attention_rows(details)
    # Older imports may only have the compatibility ``comment_text`` field,
    # or have a blank raw field. Keep the fallback on this display/export copy.
    attention = attention.copy(deep=True)
    attention["comment_text_raw"] = [
        review_text(row) for row in attention.to_dict("records")
    ]
    unfavorable = attention.get("sentiment_predicted", pd.Series("", index=attention.index)).isin(("negative", "mixed"))
    mismatch = attention.get("rating_text_contradiction", pd.Series("", index=attention.index)).astype("string").fillna("").str.strip().str.upper().isin(CONTRADICTION_CODES)
    liked = pd.to_numeric(attention.get("like_count", pd.Series(0, index=attention.index)), errors="coerce").ge(5)
    attention["loai_tin_hieu"] = [
        "; ".join(filter(None, [
            "Có ý tiêu cực" if negative else "",
            "Số sao khác nội dung" if different else "",
        ])) or "Đánh giá 1–2 sao"
        for negative, different in zip(unfavorable, mismatch)
    ]
    tab_masks = {
        "Tất cả": pd.Series(True, index=attention.index),
        "Có ý tiêu cực": unfavorable,
        "Số sao khác nội dung": mismatch,
        "Nhiều lượt thích": liked,
    }
    selection_key = "risk_signal_filter_selection"
    if st.session_state.get(selection_key) not in tab_masks:
        remembered = st.session_state.get("attention_signal_view", "Tất cả")
        st.session_state[selection_key] = remembered if remembered in tab_masks else "Tất cả"
    with st.container(key="attention_tabs"):
        sig_choice = st.radio(
            "Lý do cần xem", list(tab_masks), key=selection_key,
            format_func=lambda name: f"{name} · {format_number(int(tab_masks[name].sum()))}",
            horizontal=True, label_visibility="collapsed",
        )
        st.caption("Mỗi đánh giá được tính một lần trong Tất cả; các nhóm có thể trùng nhau. Nhiều lượt thích: từ 5 lượt.")
    st.session_state["attention_signal_view"] = sig_choice
    attention = attention.loc[tab_masks[sig_choice]].copy()
    # Presentation order only: keep the selected population and exported values.
    sort_columns = [column for column in ("like_count", "created_at") if column in attention]
    if sort_columns:
        attention = attention.sort_values(
            sort_columns, ascending=False, kind="stable", na_position="last",
            key=lambda column: pd.to_numeric(column, errors="coerce") if column.name == "like_count" else pd.to_datetime(column, errors="coerce", utc=True),
        )

    if attention.empty:
        render_empty_state("Chưa có đánh giá cần xem trước", "Không có đánh giá đáp ứng lý do đã chọn trong phạm vi hiện tại.")
        return

    columns = ["loai_tin_hieu", "sentiment_display", "absa_sentiment_display", "created_at", "platform", "category", "product_name", "reviewer_name", "rating", "like_count", "comment_text_raw"]
    attention_columns = [column for column in columns if column in attention]
    visible_reviews = render_review_browser(attention, attention_columns, key="attention_reviews")
    if not visible_reviews.empty:
        st.download_button(
            "Tải danh sách đang xem",
            review_csv_bytes(visible_reviews[attention_columns]),
            "danh_sach_danh_gia_can_chu_y.csv",
            "text/csv",
            help="Tệp bảng tính (.csv) chứa toàn bộ đánh giá sau bộ lọc chung, tab lý do và tình trạng theo dõi, gồm tất cả các trang.",
        )


def render_risk_alerts(view: pd.DataFrame, aspects: dict) -> None:
    from ui.presentation import format_number

    st.markdown("### Việc nên làm")
    valid = valid_rows(view)
    if valid.empty:
        render_empty_state("Chưa có dữ liệu", "Không có đánh giá hợp lệ để tạo gợi ý kiểm tra.")
        return

    details, summary = cached_build_report(valid, aspects)
    negative_rate = float(valid.get("sentiment_predicted", pd.Series("", index=valid.index)).isin(("negative", "mixed")).mean() * 100)
    alerts = []

    if negative_rate >= 15:
        alerts.append(("Cao", "Tỷ lệ phản hồi có ý tiêu cực cao", f"Có {format_number(negative_rate, 1)}% đánh giá hợp lệ có ý Tiêu cực hoặc Hỗn hợp, đạt ngưỡng cảnh báo mặc định 15%. Đọc nguyên văn để xác định nguyên nhân.", {"kind": "sentiment", "value": "unfavorable"}))
    mismatch_count = attention_summary(details)["mismatch_count"]
    if mismatch_count > 0:
        alerts.append(("Trung bình", "Số sao có dấu hiệu khác nội dung", f"Có {format_number(mismatch_count)} đánh giá có số sao khác cảm xúc mô hình dự đoán. Hãy đọc nguyên văn trước khi kết luận hoặc chỉnh dữ liệu.", {"kind": "mismatch"}))

    coverage = summary["aspect_coverage"]
    if coverage and any(item["reviews"] > 0 for item in coverage.values()):
        top_aspect = max(coverage, key=lambda name: coverage[name]["reviews"])
        alerts.append(("Thông tin", "Nội dung được nhắc nhiều nhất", f"'{aspect_label_vn(top_aspect)}' xuất hiện trong {format_number(coverage[top_aspect]['reviews'])} đánh giá hợp lệ ({format_number(coverage[top_aspect]['rate_percent'], 1)}%). Lượt nhắc có thể là khen, chê hoặc nhận xét trung tính.", {"kind": "aspect", "value": top_aspect, "aspect_method": "report"}))

    if "category" in valid.columns:
        cat_neg = valid.assign(_unfavorable=valid.get("sentiment_predicted", pd.Series("", index=valid.index)).isin(("negative", "mixed"))).groupby("category")["_unfavorable"].mean() * 100
        if not cat_neg.empty:
            worst_cat = cat_neg.idxmax()
            worst_rate = cat_neg.max()
            if worst_rate >= 8:
                category_count = int(valid["category"].eq(worst_cat).sum())
                category_parts = [part.strip() for part in str(worst_cat).split(">") if part.strip()]
                category_display = " / ".join(category_parts if len(category_parts) <= 2 else [category_parts[0], "…", category_parts[-1]])
                if len(category_display) > 100:
                    category_display = category_display[:97].rstrip() + "…"
                alerts.append(("Cao", "Ngành hàng nên đọc đánh giá trước", f"'{category_display}' có tỷ lệ có ý tiêu cực cao nhất: {format_number(worst_rate, 1)}% trên {format_number(category_count)} đánh giá hợp lệ. Ngưỡng cảnh báo mặc định: 8%. Đọc nội dung trước khi quyết định.", {"kind": "category_unfavorable", "value": str(worst_cat)}))

    if "like_count" in valid.columns:
        high_like_neg = valid[valid.get("sentiment_predicted", pd.Series("", index=valid.index)).isin(("negative", "mixed")) & (pd.to_numeric(valid["like_count"], errors="coerce") >= 5)]
        if not high_like_neg.empty:
            alerts.append(("Cao", "Phản hồi có ý tiêu cực, nhiều lượt thích", f"Có {format_number(len(high_like_neg))} phản hồi có ý tiêu cực nhận từ 5 lượt thích trở lên trong dữ liệu đang xem. Bạn có thể đọc các đánh giá này trước để tìm hiểu điều khách hàng phản ánh.", {"kind": "liked_unfavorable"}))

    if not alerts:
        render_empty_state("Chưa có gợi ý cần kiểm tra", "Các đánh giá đang xem chưa đạt ngưỡng cảnh báo mặc định. Bạn vẫn có thể đọc các nhận xét bên dưới.")
    else:
        with st.container(key="attention_actions"):
            for start in range(0, len(alerts), 3):
                columns = st.columns(3)
                for index in range(start, min(start + 3, len(alerts))):
                    level, title, message, criterion = alerts[index]
                    tone = "info" if level == "Thông tin" else "med" if level == "Trung bình" else "high"
                    label = "Điểm đáng chú ý" if level == "Thông tin" else "Cần đối chiếu" if level == "Trung bình" else "Nên xem trước"
                    category_attr = f' title="{escape(criterion["value"], quote=True)}"' if criterion["kind"] == "category_unfavorable" else ""
                    with columns[index - start]:
                        with st.container(border=True, key=f"attention_action_{index}"):
                            st.markdown(
                                f'<div class="attention-action attention-action-{tone}">'
                                f'<span class="attention-action-label">{label}</span>'
                                f'<h3 class="attention-action-title">{escape(title)}</h3>'
                                f'<p class="attention-action-message"{category_attr}>{escape(message)}</p>'
                                '</div>', unsafe_allow_html=True,
                            )
                            count = len(evidence_rows(valid, criterion, aspects, aspect_matcher=build_aspect_mentions))
                            st.button(
                                f"Đọc {format_number(count)} đánh giá liên quan", key=f"alert_{index}_evidence",
                                disabled=count == 0, on_click=open_review_evidence,
                                args=(criterion, title), width="stretch",
                            )
    with st.expander("Cách kiểm tra tiếp theo"):
        st.markdown("Đọc nguyên văn, đối chiếu theo sản phẩm và xác nhận nguyên nhân trước khi thay đổi cách đóng gói, vận chuyển hoặc chăm sóc khách hàng.")


def render_risk_explorer(view: pd.DataFrame, *, show_header: bool = True) -> None:
    from ui.presentation import display_review_table, format_number, review_csv_bytes, status_label_vn
    from ui.review_workflow import review_browser_layout, review_browser_layout_targets

    if show_header:
        render_page_header(
            title="Tất cả đánh giá",
            description="Tìm nhận xét theo nội dung, chọn cách sắp xếp và tải đúng danh sách đang xem.",
        )
    # Widget values are cleaned when leaving this page. Keep a separate UI
    # snapshot so returning from a product restores the same reading context.
    saved_controls = st.session_state.get("all_reviews_explorer_view", {})
    for widget_key in ("risk_review_search", "risk_review_sort_selection", "risk_review_statuses"):
        if widget_key not in st.session_state and widget_key in saved_controls:
            st.session_state[widget_key] = saved_controls[widget_key]
    status_options = sorted(view["filter_status"].dropna().astype(str).unique()) if "filter_status" in view else []
    if "risk_review_statuses" in st.session_state:
        st.session_state["risk_review_statuses"] = [
            value for value in st.session_state["risk_review_statuses"] if value in status_options
        ]
    toolbar = review_browser_layout_targets().get("toolbar")
    if toolbar is None:
        toolbar = st.container(key="all_reviews_toolbar")
    with toolbar:
        with st.container(key="all_reviews_search_controls"):
            col_search, col_sort = st.columns([2.5, 1], vertical_alignment="bottom")
            search = col_search.text_input(
                "Tìm trong nhận xét", placeholder="Nhập nội dung cần tìm…", key="risk_review_search",
            )
            sort_by = searchable_selectbox(
                "Sắp xếp theo", ["Mới nhất", "Nhiều lượt thích nhất", "Ít sao nhất", "Nhiều sao nhất"],
                key="risk_review_sort", container=col_sort,
            )
        with st.container(key="all_reviews_filter_controls"):
            quality_target, followup_target, size_target = st.columns([1.4, 1.2, 0.8], vertical_alignment="bottom")
            statuses = quality_target.multiselect(
                "Chất lượng dữ liệu", status_options, key="risk_review_statuses",
                format_func=status_label_vn, placeholder="Tất cả chất lượng",
            )
    st.session_state["all_reviews_explorer_view"] = {
        "risk_review_search": search,
        "risk_review_sort_selection": sort_by,
        "risk_review_statuses": list(statuses),
    }
    table = view.copy(deep=True)
    if "comment_text_raw" not in table:
        table["comment_text_raw"] = table.get("comment_text", pd.Series("", index=table.index))
    elif "comment_text" in table:
        # Some imports contain a blank raw field and usable source text in the
        # compatibility column. Fall back only where raw text is absent; keep
        # non-empty customer wording byte-for-byte as stored.
        raw_text = table["comment_text_raw"].astype("string")
        missing_raw = raw_text.isna() | raw_text.str.strip().eq("").fillna(True)
        table.loc[missing_raw, "comment_text_raw"] = table.loc[missing_raw, "comment_text"]
    if search:
        search_text = table["comment_text_raw"].astype("string")
        table = table[search_text.str.contains(search, case=False, na=False, regex=False)]
    if statuses and "filter_status" in table:
        table = table[table["filter_status"].astype(str).isin(statuses)]
    if "filter_status" not in view:
        st.caption("Danh sách này không có cột trạng thái; bạn vẫn có thể tìm và đọc nội dung hiện có.")

    if sort_by == "Nhiều lượt thích nhất" and "like_count" in table:
        table = table.sort_values(
            by="like_count", ascending=False, na_position="last", kind="mergesort",
            key=lambda values: pd.to_numeric(values, errors="coerce"),
        )
    elif sort_by == "Ít sao nhất":
        if "rating" in table:
            table = table.sort_values(
                by="rating", ascending=True, na_position="last", kind="mergesort",
                key=lambda values: pd.to_numeric(values, errors="coerce"),
            )
    elif sort_by == "Nhiều sao nhất":
        if "rating" in table:
            table = table.sort_values(
                by="rating", ascending=False, na_position="last", kind="mergesort",
                key=lambda values: pd.to_numeric(values, errors="coerce"),
            )
    elif sort_by == "Mới nhất" and "created_at" in table:
        table = table.sort_values(
            by="created_at", ascending=False, na_position="last", kind="mergesort",
            key=lambda values: pd.to_datetime(values, errors="coerce", utc=True),
        )

    columns = ["sentiment_display", "absa_sentiment_display", "created_at", "platform", "category", "product_name", "reviewer_name", "rating", "like_count", "filter_status", "comment_text_raw"]
    visible_columns = [column for column in columns if column in table]
    st.caption(f"Tìm thấy **{format_number(len(table))}** đánh giá phù hợp")
    if table.empty:
        st.info("Không tìm thấy nhận xét phù hợp. Hãy đổi từ khóa hoặc bỏ bớt điều kiện lọc.")
    with review_browser_layout(followup=followup_target, size=size_target, empty_notice_rendered=table.empty):
        visible_reviews = render_review_browser(table, visible_columns, key="all_reviews")
    if not visible_reviews.empty:
        with st.container(key="all_reviews_export"):
            st.download_button(
                "Tải danh sách đang xem",
                review_csv_bytes(visible_reviews[visible_columns]),
                "ket_qua_tra_cuu_danh_gia.csv",
                "text/csv",
                help="Tệp bảng tính (.csv) chứa đúng các đánh giá phù hợp với bộ lọc và từ khóa hiện tại.",
            )


# ==========================================
# PHÂN HỆ 4: PHÒNG NGHIÊN CỨU & MÔ HÌNH AI
# ==========================================

def render_research_lab(view: pd.DataFrame, processed: Optional[pd.DataFrame] = None) -> None:
    repository = SharedAnnotations(ROOT)
    try:
        if processed is None and _uses_ai_training_source():
            processed = pd.DataFrame()
        with repository.snapshot(processed_frame=processed) as paths:
            _render_research_lab(view, processed, repository=repository, paths=paths)
    except Exception:
        logger.exception("Không thể đọc nhãn dùng chung.")
        st.error("Chưa đọc được nhãn từ SQL Server. Kiểm tra kết nối rồi tải lại trang.")


def _selected_training_experiment():
    """Prefer the SQL-published run so another machine needs no local model."""
    candidate = st.session_state.get("sentiment_training_candidate")
    if candidate and all(Path(candidate[name]).exists() for name in ("training", "model", "metadata")):
        return candidate
    try:
        shared = _shared_model_paths()
    except Exception:
        logger.warning("Chưa có bộ mô hình dùng chung; kiểm tra bản thử nghiệm cục bộ.", exc_info=True)
    else:
        return {**shared, "confirmed": bool(shared.get("human_confirmed")), "storage": "sql",
                "model_training": shared.get("model_training", shared["training"])}
    return ai_experiment_paths(ROOT)


def _uses_ai_training_source():
    return (st.session_state.get("sentiment_training_source", AI_TRAINING_SOURCE) == AI_TRAINING_SOURCE
            and _selected_training_experiment() is not None)


def _render_research_lab(view, processed, *, repository, paths) -> None:
    render_page_header(
        title="Mô hình cảm xúc",
        description="Huấn luyện và kiểm thử bằng dữ liệu dùng chung trên DB.",
    )
    st.info("Mục này huấn luyện cảm xúc toàn bình luận. Để huấn luyện và chọn mô hình cảm xúc theo từng khía cạnh, mở Công cụ quản trị, mục Huấn luyện ABSA.")
    try:
        experiment = _selected_training_experiment()
    except (OSError, ValueError, KeyError) as exc:
        st.error(f"Chưa đọc được bộ huấn luyện đã chọn: {exc}")
        return
    sources = ([AI_TRAINING_SOURCE] if experiment else [])
    if not (experiment and experiment.get("confirmed")):
        sources.append(MANUAL_TRAINING_SOURCE)
    if st.session_state.get("sentiment_training_source") not in (None, *sources):
        st.session_state["sentiment_training_source"] = sources[0]
    source = st.selectbox("Nguồn dữ liệu huấn luyện", sources, key="sentiment_training_source")
    use_experiment = experiment is not None and source == AI_TRAINING_SOURCE
    if use_experiment and experiment.get("confirmed"):
        # Use current SQL labels for fitting, but the frozen inputs for testing
        # the saved model whose fingerprint refers to the original training run.
        experiment = {**experiment, "training": paths["train"]}
    workflow = st.radio(
        "Chọn công việc",
        ["Huấn luyện mô hình", "Tập kiểm thử"],
        horizontal=True,
        key="sentiment_model_workflow",
    )
    if workflow == "Tập kiểm thử":
        render_independent_test(
        training_path=experiment.get("model_training", experiment["training"]) if use_experiment else paths["train"],
        test_path=paths["test"],
        processed_path=paths["processed"], reference_path=paths["reference"],
        model_path=experiment["model"] if use_experiment else MODEL_PATH,
        metadata_path=experiment["metadata"] if use_experiment else MODEL_METADATA_PATH,
        output_dir=experiment["holdout"] if use_experiment else ROOT / "data" / "processed" / "evaluation" / "holdout",
        repository=repository,
        )
        return
    _render_training_model_section(paths, experiment=experiment if use_experiment else None)


def _render_training_model_section(paths, *, experiment=None):
    confirmed = bool(experiment and experiment.get("confirmed"))
    st.markdown("##### Huấn luyện từ training_data" if confirmed else
                "##### Huấn luyện từ bộ CSV đã chọn" if experiment else "##### Huấn luyện từ nhãn thủ công")
    if confirmed:
        st.caption("training_data.csv · SQL Server dùng chung")
    elif experiment:
        st.caption("Bộ train đang dùng: reviews_clean_ai_provisional_4237.csv · bản chụp lưu trong dự án, nguồn nhãn AI hỗ trợ.")
        st.caption(f"Tệp đang nạp: {experiment['training'].name}")
    else:
        st.caption("Nhãn huấn luyện được lưu chung trên SQL Server. Bổ sung nhãn ở Quản trị, mục Gán nhãn rồi quay lại đây để huấn luyện.")
    model_names = {
        "majority_baseline": "Mốc so sánh: luôn chọn lớp nhiều mẫu nhất",
        "logistic_word": "Hồi quy logistic — đặc trưng từ",
        "logistic_word_char": "Hồi quy logistic — đặc trưng từ và ký tự",
        "linear_svm_word": "Máy véc-tơ hỗ trợ tuyến tính — đặc trưng từ",
        "multinomial_nb_word": "Naïve Bayes đa thức — đặc trưng từ",
        "logistic_word_nested_tuned": "Hồi quy logistic đã tinh chỉnh",
    }
    algorithm_names = {
        "majority_class": "Luôn chọn lớp nhiều mẫu nhất",
        "logistic_regression": "Hồi quy logistic",
        "linear_svc": "Máy véc-tơ hỗ trợ tuyến tính",
        "multinomial_nb": "Naïve Bayes đa thức",
    }
    feature_names = {"none": "Không sử dụng", "word": "Từ", "word_char": "Từ và ký tự"}

    def metric_range(metrics: dict, name: str) -> str:
        return f"{format_number(metrics[f'{name}_mean'], 3)} ± {format_number(metrics[f'{name}_std'], 3)}"

    training_path = experiment["training"] if experiment else paths["train"]
    if not training_path.exists():
        st.info("Chưa có nhãn thủ công. Hãy gán nhãn trong mục 'Công cụ Gán nhãn Thủ công' trước khi huấn luyện.")
        return

    try:
        if confirmed:
            data, audit_issues, audit_summary = load_audited_training_data(
                training_path, holdout_path=paths["test"],
            )
            audit_summary.update(label_source="manual", manual_review_scope="user_confirmed")
        elif experiment:
            data, audit_issues, audit_summary = load_ai_assisted_training_data(training_path, holdout_path=paths["test"])
        else:
            data, audit_issues, audit_summary = load_audited_training_data(
                training_path, processed_path=paths["processed"], reference_path=paths["reference"],
                holdout_path=paths["test"],
            )
    except (OSError, ValueError, KeyError) as exc:
        st.error(f"Không thể chuẩn bị dữ liệu huấn luyện sau khi rà soát: {exc}")
        return

    counts = data["label"].value_counts().reindex(LABELS, fill_value=0)
    st.caption(
        f"Nguồn huấn luyện: {format_number(audit_summary['training_samples'])} mẫu {'nhãn đã xác nhận thủ công' if confirmed else 'nhãn AI hỗ trợ' if experiment else 'gán nhãn thủ công hợp lệ'} · "
        f"{format_number(audit_summary['audit_issue_rows'])} dòng cần lưu ý sau rà soát"
    )
    if experiment:
        st.download_button("Tải bộ train đang dùng (.csv)", training_path.read_bytes(),
                           "training_data.csv", "text/csv", key="download_training_dataset")
        with st.expander("Xem dữ liệu huấn luyện"):
            preview = data[["review_id", "comment_text_raw", "label"]].head(30).copy()
            preview["label"] = preview["label"].map(LABEL_NAMES)
            st.dataframe(preview.rename(columns={"review_id": "Mã đánh giá", "comment_text_raw": "Nhận xét", "label": "Cảm xúc"}), hide_index=True)
    st.dataframe(
        counts.rename(index=LABEL_NAMES)
        .map(format_number)
        .rename("Số mẫu")
        .to_frame().rename_axis("Cảm xúc"),
        width="content",
    )
    if audit_summary.get("class_distribution", {}).get("positive", 0) > max(
        audit_summary.get("class_distribution", {}).get("negative", 0),
        audit_summary.get("class_distribution", {}).get("mixed", 0),
    ) * 3:
        st.caption("Train lệch về Tích cực; theo dõi Macro-F1 và kết quả từng lớp.")
    if confirmed:
        st.caption("Train và test lưu riêng. Test chỉ dùng chấm điểm.")
    elif experiment:
        st.info("Chỉ số huấn luyện bên dưới là kiểm định chéo trên nhãn AI hỗ trợ. Xem điểm trên bộ test đã chốt tại Tập kiểm thử; nhãn test không dùng để huấn luyện hoặc chọn tham số.")
    elif audit_summary.get("independent_test_available") is False:
        st.info(
            "Chưa có tập kiểm thử độc lập đủ điều kiện. Các chỉ số dưới đây là ước lượng phát triển "
            "từ kiểm định chéo lặp có cân đối tỷ lệ các lớp; chưa chứng minh kết quả trên sản phẩm mới."
        )

    with st.expander("Cấu hình huấn luyện"):
        c1, c2 = st.columns(2)
        with c1:
            n_splits = st.slider(
                "Số phần chia khi kiểm định chéo",
                min_value=2,
                max_value=5,
                value=5,
                step=1,
                help="Tự động giảm nếu lớp ít mẫu nhất không đủ cho số phần đã chọn.",
            )
        with c2:
            n_repeats = st.slider(
                "Số lần lặp kiểm định chéo",
                min_value=1,
                max_value=5,
                value=3,
                step=1,
            )

    training_ready = bool(counts.ge(3).all())
    if not training_ready:
        st.info("Cần bổ sung ít nhất 3 mẫu thủ công ở mỗi lớp Tích cực, Tiêu cực, Hỗn hợp trước khi huấn luyện. Đây chỉ là mức tối thiểu để chạy kiểm định, chưa bảo đảm đủ dữ liệu.")
    if st.button("Đánh giá và huấn luyện mô hình tốt nhất", type="primary", disabled=not training_ready):
        with st.spinner("Đang so sánh các mô hình trên dữ liệu đã rà soát..."):
            evaluation = evaluate_models(
                data,
                n_splits=n_splits,
                n_repeats=n_repeats,
                random_state=42,
            )
            if experiment:
                metadata = save_ai_training_run(ROOT, data, evaluation, audit_summary, audit_issues)
            else:
                metadata = train_and_save_best_model(
                    data, evaluation, model_path=MODEL_PATH, metadata_path=MODEL_METADATA_PATH,
                    training_dataset_fingerprint=audit_summary["training_dataset_fingerprint"],
                    audit_summary=audit_summary, random_state=42,
                )
                write_evaluation_artifacts(evaluation, output_dir=ROOT / "data/processed/evaluation",
                                           audit_summary=audit_summary, issues=audit_issues)
        state_key = "ai_model_lab" if experiment else "model_lab"
        st.session_state[f"{state_key}_evaluation"] = evaluation
        st.session_state[f"{state_key}_metadata"] = metadata
        st.session_state[f"{state_key}_audit_summary"] = audit_summary
        if not experiment:
            st.session_state["trained_model"] = joblib.load(MODEL_PATH)
        else:
            candidate = ai_experiment_paths(ROOT)
            if candidate is not None:
                st.session_state["sentiment_training_candidate"] = {
                    **candidate, "confirmed": confirmed, "storage": "local_candidate",
                    "model_training": candidate["training"],
                }
            st.rerun()
        st.success(
            f"Đã so sánh {format_number(len(evaluation['models']))} cấu hình và lưu mô hình đề xuất: "
            f"{model_names.get(metadata['model_name'], metadata['model_name'])}."
        )
        st.warning(
            "Mô hình được lưu để kiểm thử; việc huấn luyện không tự bật mô hình vào báo cáo vận hành."
        )

    state_key = "ai_model_lab" if experiment else "model_lab"
    evaluation = st.session_state.get(f"{state_key}_evaluation")
    previous_summary = st.session_state.get(f"{state_key}_audit_summary", {})
    if experiment:
        try:
            saved = json.loads((experiment["evaluation"] / "summary.json").read_text(encoding="utf-8-sig"))
            metadata = json.loads(experiment["metadata"].read_text(encoding="utf-8-sig"))
            if (saved.get("training_dataset_fingerprint") == audit_summary["training_dataset_fingerprint"]
                    and metadata.get("training_dataset_fingerprint") == audit_summary["training_dataset_fingerprint"]
                    and metadata.get("label_source") in ({"ai_assisted", "manual"} if confirmed else {"ai_assisted"})):
                evaluation, previous_summary = saved, saved
                st.success(f"Đã huấn luyện mô hình từ {format_number(len(data))} mẫu trong bộ train đang chọn.")
            else:
                evaluation = None
        except (OSError, ValueError):
            evaluation = None
    if evaluation and previous_summary.get("training_dataset_fingerprint") != audit_summary["training_dataset_fingerprint"]:
        st.info("Tập nhãn đã thay đổi kể từ lần so sánh trước; hãy chạy lại đánh giá để xem chỉ số mới nhất.")
        evaluation = None
    if not evaluation:
        st.caption("Nhấn nút trên để đánh giá và huấn luyện lại theo cùng cấu hình, giúp đối chiếu kết quả giữa các lần chạy.")
        return

    nested_metrics = evaluation.get("nested_selection", {}).get("outer_reporting_metrics")
    best = next(item for item in evaluation["models"] if item["name"] == evaluation["best_model"])
    metric_values = nested_metrics or best["metrics"]
    st.markdown("##### Kết quả kiểm định chéo")
    accuracy_col, f1_col = st.columns(2)
    with accuracy_col:
        render_kpi("Accuracy", f"{metric_values['accuracy_mean']:.1%}", delta="Trung bình kiểm định chéo")
    with f1_col:
        render_kpi("Macro-F1", f"{metric_values['macro_f1_mean']:.1%}", delta="Trung bình kiểm định chéo")
    st.caption("Ước lượng trên train; kết quả test độc lập nằm ở Tập kiểm thử.")
    with st.expander("So sánh mô hình, ma trận nhầm lẫn và chi tiết kiểm định"):
        best_name = evaluation["best_model"]
        best_result = next(item for item in evaluation["models"] if item["name"] == best_name)
        st.markdown("##### Kết quả so sánh mô hình")
        st.caption(
            "Tiêu chí chọn mô hình: điểm F1 trung bình các lớp · "
            f"{evaluation['folds_per_model']} lần đánh giá cho mỗi mô hình "
            f"({evaluation['n_splits']} phần chia × {evaluation['n_repeats']} lần lặp) · "
            "chưa sử dụng tập kiểm thử độc lập"
        )
        st.caption("Độ chính xác tổng thể: tỷ lệ dự đoán đúng. Độ chuẩn xác: bao nhiêu dự đoán thuộc một lớp là đúng. Tỷ lệ tìm đúng: tìm được bao nhiêu mẫu thực sự thuộc lớp đó. F1 cân bằng độ chuẩn xác và tỷ lệ tìm đúng; trung bình các lớp cho mỗi lớp trọng số ngang nhau.")
        comparison_rows = []
        for result in evaluation["models"]:
            metrics = result["metrics"]
            comparison_rows.append(
                {
                    "Mô hình": model_names.get(result["name"], result["name"]),
                    "Thuật toán": algorithm_names.get(result["algorithm"], result["algorithm"]),
                    "Đặc trưng": feature_names.get(result["features"], result["features"]),
                    "Độ chính xác tổng thể": metric_range(metrics, "accuracy"),
                    "Độ chuẩn xác trung bình các lớp": metric_range(metrics, "macro_precision"),
                    "Tỷ lệ tìm đúng trung bình các lớp": metric_range(metrics, "macro_recall"),
                    "F1 trung bình các lớp": metric_range(metrics, "macro_f1"),
                }
            )
        st.dataframe(pd.DataFrame(comparison_rows), width="stretch", hide_index=True)

        nested = evaluation.get("nested_selection")
        if nested:
            nested_metrics = nested["outer_reporting_metrics"]
            st.markdown("##### Kiểm định chéo lồng nhau cho mô hình tinh chỉnh")
            st.caption(
                f"Vòng ngoài: {nested['outer_splits']} phần chia × {nested['outer_repeats']} lần lặp; "
                f"vòng trong: {nested['inner_splits']} phần chia để chọn tham số theo F1 trung bình các lớp. "
                "Vòng ngoài ước lượng kết quả phát triển, chưa thay thế kiểm định độc lập."
            )
            nested_kpis = st.columns(4)
            with nested_kpis[0]:
                render_kpi(
                    "Độ chính xác tổng thể",
                    metric_range(nested_metrics, "accuracy"),
                    delta="Kiểm định vòng ngoài",
                )
            with nested_kpis[1]:
                render_kpi(
                    "Độ chuẩn xác trung bình các lớp",
                    metric_range(nested_metrics, "macro_precision"),
                    delta="Kiểm định vòng ngoài",
                )
            with nested_kpis[2]:
                render_kpi(
                    "Tỷ lệ tìm đúng trung bình các lớp",
                    metric_range(nested_metrics, "macro_recall"),
                    delta="Kiểm định vòng ngoài",
                )
            with nested_kpis[3]:
                render_kpi(
                    "F1 trung bình các lớp",
                    metric_range(nested_metrics, "macro_f1"),
                    delta="Kiểm định vòng ngoài",
                )

            nested_recall = pd.DataFrame(nested["per_class_recall"]).T.rename(
                index=LABEL_NAMES,
                columns={"mean": "Tỷ lệ tìm đúng trung bình", "std": "Độ lệch chuẩn giữa các phần chia"},
            )
            st.markdown("##### Tỷ lệ tìm đúng từng lớp của mô hình tinh chỉnh")
            st.dataframe(nested_recall.apply(lambda column: column.map(lambda value: format_number(value, 3))), width="stretch")
            nested_params = nested["full_data_inner_best_params"]
            st.caption(
                f"Tham số được chọn để huấn luyện lại mô hình đề xuất: C={nested_params['C']}; "
                f"class_weight={nested_params['class_weight']} · "
                "điểm kiểm định vòng trong chỉ dùng chọn tham số, không phải điểm kiểm thử độc lập."
            )
            st.warning(
                "Mô hình đã lưu để kiểm thử. Đánh giá độ ổn định từng lớp trước khi dùng cho báo cáo vận hành."
            )

        st.markdown(f"##### Kiểm định chéo lặp chưa tinh chỉnh — {model_names.get(best_name, best_name)}")
        st.caption(
            "Các chỉ số ở phần này phục vụ so sánh nhanh cấu hình. Kiểm định chéo lồng nhau của "
            "quy trình chọn tham số được báo cáo riêng phía trên."
        )
        metrics = best_result["metrics"]
        kpis = st.columns(4)
        with kpis[0]:
            render_kpi("Độ chính xác tổng thể", format_number(metrics['accuracy_mean'], 3), delta="Trung bình kiểm định chéo")
        with kpis[1]:
            render_kpi("Độ chuẩn xác trung bình các lớp", format_number(metrics['macro_precision_mean'], 3), delta="Trung bình kiểm định chéo")
        with kpis[2]:
            render_kpi("Tỷ lệ tìm đúng trung bình các lớp", format_number(metrics['macro_recall_mean'], 3), delta="Trung bình kiểm định chéo")
        with kpis[3]:
            render_kpi("F1 trung bình các lớp", format_number(metrics['macro_f1_mean'], 3), delta="Trung bình kiểm định chéo")

        labels = list(LABELS)
        labels_vn = [LABEL_NAMES[label] for label in LABELS]
        matrix = pd.DataFrame(best_result["confusion_matrix"], index=labels_vn, columns=labels_vn)
        st.markdown(f"##### Ma trận nhầm lẫn cộng dồn — {model_names.get(best_name, best_name)}")
        st.caption("Số lượt dự đoán qua tất cả các phần chia; mỗi mẫu xuất hiện một lần trong mỗi lần lặp.")
        st.dataframe(matrix.apply(lambda column: column.map(format_number)), width="stretch")

        per_class = best_result.get("per_class", {})
        if per_class:
            class_table = pd.DataFrame(per_class).T.rename(
                index=LABEL_NAMES,
                columns={
                    "precision_mean": "Độ chuẩn xác trung bình", "precision_std": "Độ lệch chuẩn độ chuẩn xác",
                    "recall_mean": "Tỷ lệ tìm đúng trung bình", "recall_std": "Độ lệch chuẩn tỷ lệ tìm đúng",
                    "f1_mean": "F1 trung bình", "f1_std": "Độ lệch chuẩn F1",
                    "support_mean": "Số mẫu trung bình", "support_std": "Độ lệch chuẩn số mẫu",
                },
            )
            st.markdown("##### Chỉ số theo từng lớp")
            st.dataframe(class_table.apply(lambda column: column.map(lambda value: format_number(value, 3))), width="stretch")

        with st.expander("Chi tiết rà soát dữ liệu (dành cho quản trị)"):
            st.write(
                f"Mã đối chiếu phiên bản tập huấn luyện: {audit_summary['training_dataset_fingerprint']}"
            )
            if audit_issues.empty:
                st.success("Không có vấn đề cần xem thêm sau rà soát.")
            else:
                st.dataframe(audit_issues, width="stretch", hide_index=True)



@st.fragment
def render_research_labeling(view: pd.DataFrame, aspects: dict) -> None:
    render_page_header(
        title="Gán nhãn đánh giá",
        description="Đọc nhận xét, chọn nhãn và lưu vào DB chung.",
    )
    repository = SharedAnnotations(ROOT)
    try:
        bundle = repository.load_bundle()
    except Exception:
        logger.exception("Không thể đọc nhãn huấn luyện dùng chung.")
        st.error("Chưa đọc được nhãn từ SQL Server. Kiểm tra kết nối rồi tải lại trang.")
        return
    manual_labels = bundle["train"].to_dict("records")
    review_count = sum(label_needs_review(record) for record in manual_labels)
    if review_count:
        st.warning(f"Có {review_count} nhãn cũ cần xem lại theo bộ Tích cực, Tiêu cực, Hỗn hợp. Nhãn Trung tính cũ không tự đổi thành Hỗn hợp.")
    st.caption("Đã tách các sản phẩm thuộc bộ test khỏi danh sách gán train.")
    refresh_col, status_col = st.columns([1, 4])
    if refresh_col.button("Làm mới nhãn", key="refresh_training_labels"):
        _rerun_annotation_panel()
    show_labeled = st.checkbox(
        "Hiện cả bình luận đã gán nhãn (để xem/sửa)",
        value=False,
        key="show_labeled_manual_reviews",
    )
    candidates = manual_label_candidates(view, manual_labels, show_labeled, reserved=bundle["test"])
    opened = st.session_state.get("training_annotation_editor")
    if opened and not show_labeled:
        eligible = manual_label_candidates(view, manual_labels, True, reserved=bundle["test"])
        if not eligible.empty:
            opened_platform, opened_review_id = opened["identity"]
            active_mask = (
                eligible["platform"].astype("string").fillna("").str.strip().str.casefold()
                .eq(str(opened_platform).strip().casefold())
                & eligible["review_id"].astype("string").fillna("").str.strip()
                .eq(str(opened_review_id).strip())
            )
            active = eligible.loc[active_mask]
        else:
            active = eligible
        candidates = pd.concat([candidates, active]).drop_duplicates(subset=["platform", "review_id"])
    remaining_count = len(candidates)
    status_col.caption(f"Cần gán hoặc xem lại: **{format_number(remaining_count)}** · {format_number(review_count)} nhãn cũ đang chờ rà soát")
    with st.expander("Hướng dẫn gán nhãn", expanded=False):
        st.markdown("Chỉ khen: **Tích cực** · Chỉ chê: **Tiêu cực** · Có cả khen và chê: **Hỗn hợp**. Không có cảm xúc hoặc chưa đủ thông tin: **Bỏ qua**. Đọc nội dung, không suy nhãn từ số sao.")

    if candidates.empty:
        if show_labeled:
            st.info("Không có đánh giá đã thu thập phù hợp với bộ lọc hiện tại.")
        else:
            st.info("Không còn đánh giá chưa gán nhãn trong bộ lọc hiện tại.")
    else:
        candidates = candidates.copy()
        batch_size = 50
        page_count = max(1, (len(candidates) + batch_size - 1) // batch_size)
        page_key = "training_annotation_page"
        current_page = min(max(int(st.session_state.get(page_key, 0)), 0), page_count - 1)
        pager_left, pager_status, pager_right = st.columns([1, 3, 1])
        if pager_left.button("Trước", key="previous_training_annotation_page", disabled=current_page == 0):
            st.session_state[page_key] = current_page - 1
            _rerun_annotation_panel()
        pager_status.caption(f"Nhận xét {current_page * batch_size + 1}–{min((current_page + 1) * batch_size, remaining_count)} / {format_number(remaining_count)} · mỗi trang {batch_size}")
        if pager_right.button("Tiếp", key="next_training_annotation_page", disabled=current_page >= page_count - 1):
            st.session_state[page_key] = current_page + 1
            _rerun_annotation_panel()
        candidates = candidates.iloc[current_page * batch_size:(current_page + 1) * batch_size].copy()
        candidates["_review_key"] = list(zip(
            candidates["platform"].astype("string").fillna("").str.strip().str.casefold(),
            candidates["review_id"].astype("string").fillna("").str.strip(),
        ))
        review_keys = candidates["_review_key"].tolist()
        review_key = st.selectbox(
            "Chọn mã đánh giá cần gán nhãn:",
            review_keys,
            format_func=lambda key: f"{key[0] or 'không rõ nền tảng'} · {key[1]}",
        )
        row = candidates[candidates["_review_key"] == review_key].iloc[0]
        review_id = str(row.get("review_id", "")).strip()
        platform = str(row.get("platform", "")).strip()
        existing_label = _find_manual_label(manual_labels, platform, review_id)
        identity = (platform, review_id)
        editor = st.session_state.get("training_annotation_editor")
        if not editor or editor["identity"] != identity:
            editor = {"identity": identity, "record": existing_label or {}}
            st.session_state["training_annotation_editor"] = editor
        expected_version = int(editor["record"].get("_annotation_version", 0))
        if int((existing_label or {}).get("_annotation_version", 0)) != expected_version:
            st.warning("Nhãn này vừa được cập nhật ở phiên khác. Bản nhập hiện tại được giữ lại; tải lại nhãn trước khi lưu.")
        if st.button("Tải nhãn mới nhất cho bình luận này", key="reload_training_annotation"):
            st.session_state["training_annotation_editor"] = {"identity": identity, "record": existing_label or {}}
            _rerun_annotation_panel()
        existing_label = editor["record"] or None
        editor_key = f"training_{platform}_{review_id}_{expected_version}"

        prod_name = row.get("product_name", "Chưa có tên sản phẩm")
        cat_name = row.get("category", "Chưa có ngành hàng")
        user = row.get("reviewer_name", "Khách hàng ẩn danh")
        likes = row.get("like_count", 0)

        st.markdown(
            f'<div class="info-strip">'
            f'  <span><b>Sản phẩm:</b> {escape(str(prod_name))}</span>'
            f'  <span><b>Ngành hàng:</b> {escape(str(cat_name))}</span>'
            f'  <span><b>Khách hàng:</b> {escape(str(user))} ({format_number(likes)} lượt thích)</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.info(f"Nội dung nhận xét: \"{row.get('comment_text_raw', '')}\"")

        sentiment_options = ["Chọn nhãn", *SENTIMENT_CHOICES, EXCLUDE_CHOICE]
        existing_sentiment = (
            existing_label.get("sentiment_manual") if existing_label else None
        )
        if existing_label and existing_label.get("annotation_status") == "excluded":
            existing_sentiment = EXCLUDE_CHOICE
        elif existing_sentiment and existing_sentiment not in SENTIMENT_CHOICES:
            st.info(f"Nhãn cũ: {existing_sentiment}. Hãy đọc lại và chọn nhãn mới hoặc Bỏ qua.")
        sentiment_index = (
            sentiment_options.index(existing_sentiment)
            if existing_sentiment in sentiment_options
            else 0
        )
        existing_aspects_value = (
            str(existing_label.get("aspects_manual", "")) if existing_label else ""
        )
        existing_aspects = [
            aspect.strip()
            for aspect in existing_aspects_value.split(",")
            if aspect.strip() in aspects
        ]

        with st.form("manual_label_form"):
            sentiment = st.selectbox(
                "Cảm xúc trong nội dung:",
                sentiment_options,
                index=sentiment_index,
                key=f"{editor_key}_sentiment",
            )
            selected_aspects = st.multiselect(
                "Các khía cạnh đề cập trong câu:",
                list(aspects.keys()),
                default=existing_aspects,
                format_func=aspect_label_vn,
                placeholder="Chọn các khía cạnh được nhắc tới",
                key=f"{editor_key}_aspects",
            )
            submitted = st.form_submit_button(
                "Cập nhật nhãn" if existing_label else "Lưu nhãn đánh giá này"
            )

        if submitted:
            if sentiment == "Chọn nhãn":
                st.error("Hãy chọn nhãn cảm xúc trước khi lưu.")
                st.stop()
            raw_text = str(row.get("comment_text_raw", ""))
            processed_label = PreprocessingPipeline().process_single_text(raw_text)
            record = {
                "review_id": review_id,
                "platform": platform,
                "product_id": row.get("product_id", ""),
                "product_name": prod_name,
                "category": cat_name,
                # Keep rating as metadata for later audit, but never show it
                # while an annotator decides sentiment from the review text.
                "rating": row.get("rating", ""),
                "text": raw_text,
                "text_model": processed_label.get("comment_text_segmented") or raw_text,
                "sentiment_manual": "" if sentiment == EXCLUDE_CHOICE else sentiment,
                "aspects_manual": ", ".join(selected_aspects),
                "sentiment_source": "" if sentiment == EXCLUDE_CHOICE else "manual",
                "annotation_status": "excluded" if sentiment == EXCLUDE_CHOICE else "labelled",
                "label_schema": SCHEMA_ID,
                "labelled_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            try:
                repository.save_training(record, expected_version)
                st.session_state.pop("training_annotation_editor", None)
                st.session_state.pop("model_lab_evaluation", None)
                st.session_state[f"training_annotation_success_{platform}_{review_id}"] = True
                _rerun_annotation_panel()
            except Exception as exc:
                st.error(f"Chưa lưu được nhãn; bản nhập vẫn được giữ: {exc}")

    labels_df = clean_annotations(bundle["train"])
    complete_counts = labels_df.loc[labels_df.get("annotation_status", pd.Series("labelled", index=labels_df.index)).eq("labelled"), "sentiment_manual"].value_counts() if not labels_df.empty else pd.Series(dtype=int)
    st.caption("Đã gán: " + " · ".join(f"{label}: {format_number(int(complete_counts.get(label, 0)))}" for label in SENTIMENT_CHOICES))
    if not labels_df.empty:
        with st.expander("Bảng nhãn đã lưu · tải hoặc rà soát", expanded=False):
            displayed_labels = labels_df.copy()
            if "aspects_manual" in displayed_labels:
                displayed_labels["aspects_manual"] = displayed_labels["aspects_manual"].map(
                    lambda value: ", ".join(aspect_label_vn(item.strip()) for item in str(value or "").split(",") if item.strip())
                )
            timestamp_column = next(
                (column for column in ("labelled_at", "annotated_at") if column in displayed_labels),
                None,
            )
            if timestamp_column is not None:
                displayed_labels = displayed_labels.sort_values(
                    timestamp_column, ascending=False, na_position="last"
                )
            displayed_labels = displayed_labels.head(50)
            displayed_labels = displayed_labels[[column for column in
                ("review_id", "platform", "comment_text_raw", "text", "sentiment_manual", "aspects_manual", "annotation_status", "labelled_at")
                if column in displayed_labels]]
            if "comment_text_raw" in displayed_labels and "text" in displayed_labels:
                displayed_labels = displayed_labels.drop(columns="text")
            st.caption("Hiển thị tối đa 50 nhãn gần đây; nút tải xuống chứa toàn bộ.")
            st.dataframe(display_review_table(displayed_labels), width="stretch", hide_index=True)
            st.download_button(
                "Tải toàn bộ bảng nhãn (.csv)",
                review_csv_bytes(clean_annotations(bundle["train"])),
                "nhan_da_xac_nhan.csv",
                "text/csv",
            )



def render_research_report(view: pd.DataFrame, aspects: dict) -> None:
    render_page_header(
        title="Báo cáo tổng hợp đề tài",
        description="Tổng hợp số liệu trong bộ lọc hiện tại để tham khảo và báo cáo đồ án.",
    )
    if view.empty:
        render_empty_state("Không có dữ liệu", "Không có dữ liệu để lập báo cáo.")
        return

    valid = valid_rows(view)
    report_details, summary = cached_build_report(view, aspects)

    st.markdown("##### 1. Thống kê mô tả tổng thể dữ liệu")
    report_rows = [
        {"Chỉ số nghiên cứu": "Số đánh giá đang xem", "Giá trị": f"{format_number(len(view))} dòng"},
        {"Chỉ số nghiên cứu": "Đánh giá đủ điều kiện phân tích", "Giá trị": f"{format_number(len(valid))} dòng ({format_number(len(valid)/len(view)*100, 1)}%)"},
        {"Chỉ số nghiên cứu": "Đánh giá chưa đủ điều kiện trong bộ lọc này", "Giá trị": f"{format_number(len(view) - len(valid))} dòng"},
        {"Chỉ số nghiên cứu": "Điểm đánh giá trung bình trong bộ lọc này", "Giá trị": f"{format_number(view['rating'].mean(), 2)} / 5"},
        {"Chỉ số nghiên cứu": "Số đánh giá 1–2 sao đang xem", "Giá trị": f"{format_number((view['rating'] <= 2).sum())} dòng"},
        {"Chỉ số nghiên cứu": "Tỷ lệ đánh giá 1–2 sao trong bộ lọc này", "Giá trị": f"{format_number((view['rating'] <= 2).mean() * 100, 1)}%"},
        {"Chỉ số nghiên cứu": "Đánh giá hợp lệ có dấu hiệu số sao khác nội dung", "Giá trị": f"{format_number(attention_summary(report_details)['mismatch_count'])} trường hợp"},
    ]
    report_df = pd.DataFrame(report_rows)
    st.dataframe(report_df, width="stretch", hide_index=True)

    if "category" in valid.columns:
        st.markdown("##### 2. Số liệu theo ngành hàng")
        cat_stats = valid.groupby("category").agg(
            total_reviews=("review_id", "count"),
            avg_rating=("rating", "mean"),
            negative_reviews=("rating", lambda s: int((s <= 2).sum())),
            negative_rate=("rating", lambda s: round(float((s <= 2).mean() * 100), 1)),
            total_likes=("like_count", "sum") if "like_count" in valid.columns else ("review_id", "count")
        ).reset_index()
        cat_stats["avg_rating"] = cat_stats["avg_rating"].round(2)

        cat_display = pd.DataFrame({
            "Ngành hàng": cat_stats["category"],
            "Số đánh giá": cat_stats["total_reviews"].map(format_number),
            "Điểm trung bình": cat_stats["avg_rating"].map(lambda value: f"{format_number(value, 2)} / 5"),
            "Đánh giá 1–2 sao": cat_stats["negative_reviews"].map(format_number),
            "Tỷ lệ đánh giá 1–2 sao": cat_stats["negative_rate"].map(lambda value: f"{format_number(value, 1)}%"),
            "Tổng lượt thích": cat_stats["total_likes"].map(format_number),
        })
        st.dataframe(cat_display, width="stretch", hide_index=True)

    st.markdown("##### 3. Nội dung được nhận diện theo từ khóa")
    st.caption("Tỷ lệ tính trên các đánh giá hợp lệ đang xem; một lượt nhắc chưa xác định đó là lời khen hay lời chê.")
    coverage_rows = [
        {"Khía cạnh sản phẩm": aspect_label_vn(asp), "Số lượt xuất hiện": format_number(data["reviews"]), "Tỷ lệ được nhắc": f"{format_number(data['rate_percent'], 2)}%"}
        for asp, data in summary.get("aspect_coverage", {}).items()
    ]
    cov_df = pd.DataFrame(coverage_rows)
    st.dataframe(cov_df, width="stretch", hide_index=True)

    st.download_button(
        "Tải bảng chỉ số tổng hợp (.csv)",
        report_df.to_csv(index=False).encode("utf-8-sig"),
        "bao_cao_khoa_hoc_customer_voice.csv",
        "text/csv",
    )


# ==============================================================================
# MODULE 5: THU THẬP DỮ LIỆU (CRAWLER UI)
# ==============================================================================

def _crawl_worker(
    platform: str,
    product_id: str,
    shop_id: str,
    product_name: str,
    category: str,
    max_reviews: int,
    output_dir: str,
    run_preprocess: bool,
    log_queue: queue.Queue,
    sql_server: Optional[str] = None,
    database_name: Optional[str] = None,
) -> None:
    """Collect once, persist a batch and report verified outcomes as structured events."""
    from ui.collection import collection_write_lock, product_preparation_context

    sql_store = None
    crawl_run_id = None
    crawl_finished = False
    crawler = None
    product = None
    result = {
        "type": "result", "status": "failed", "platform": platform,
        "product_id": product_id, "shop_id": shop_id, "requested": max_reviews,
        "collected": 0, "inserted": None, "updated": None, "duplicates_in_batch": 0,
        "not_received": max_reviews, "saved": False, "sql_saved": False,
        "analysis_ready": False, "preprocessing_requested": run_preprocess,
        "preprocessing_ok": False, "valid_reviews": 0, "error": None, "preview": [],
    }

    def progress(message):
        log_queue.put({"type": "progress", "message": message})
        log_queue.put(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")

    try:
        if platform not in {"tiki", "shopee"}:
            raise ValueError("Sàn thu thập chưa được hỗ trợ.")
        progress("Đang kết nối với nguồn đánh giá…")
        if sql_server and database_name:
            sql_store = SQLServerStore(server=sql_server, database_name=database_name)
            sql_store.ping()
            crawl_run_id = sql_store.start_crawl_run(
                platform=platform, product_id=product_id, shop_id=shop_id,
                product_name=product_name or "", category=category or "",
                requested_reviews=max_reviews,
            )
        result["run_id"] = crawl_run_id
        if platform == "tiki":
            from src.crawler.tiki_crawler import TikiCrawler
            crawler = TikiCrawler()
            name, item_category = product_name or None, category or None
        else:
            from src.crawler.shopee_crawler import ShopeeCrawler
            crawler = ShopeeCrawler()
            name, item_category = product_name or f"Sản phẩm Shopee {product_id}", category or "Chưa phân loại"
        progress("Đang lấy đánh giá từ sàn. Sàn có thể trả về ít hơn mức yêu cầu…")
        crawler.fetch_product_reviews(shop_id=shop_id, product_id=product_id,
                                      product_name=name, max_reviews=max_reviews, category=item_category)
        records = crawler.reviews
        source_warning = getattr(crawler, "last_error", None)
        if isinstance(source_warning, str) and source_warning:
            result["source_warning"] = source_warning
            if not records:
                raise RuntimeError(source_warning)
        result["collected"] = len(records)
        result["not_received"] = max(0, max_reviews - len(records))
        result["preview"] = [{k: row.get(k) for k in ("created_at", "rating", "reviewer_name", "comment_text")}
                             for row in records[:20]]
        product = crawler.product_info or {
            "platform": platform, "product_id": product_id, "shop_id": shop_id,
            "product_name": product_name or f"Sản phẩm {product_id}", "category": category or "Chưa phân loại",
        }
        result["product_name"] = product.get("product_name", "")
        # A changed source must not retain a previous run's cleaned text or
        # eligibility while this batch is waiting for (or fails) preparation.
        raw_records = [
            {**record,
             "comment_text_raw": record.get("comment_text", record.get("comment_text_raw")),
             "comment_text_clean": None, "comment_text_segmented": None,
             "word_count": None, "char_count": None,
             "is_valid_for_analysis": False, "is_valid_for_text_analysis": False,
             "filter_status": "PENDING_PREPARATION"}
            for record in records
        ]
        if records:
            progress(f"Đang lưu {format_number(len(records))} đánh giá nhận được…")
            with collection_write_lock:
                saved = crawler.save_raw_data(output_dir=output_dir)
            if not saved:
                raise RuntimeError("Chưa xác nhận lưu thành công tệp gốc của lượt thu thập.")
            result["saved"] = True
        # Snapshot canonical ownership before invalidating this batch's prior
        # processing fields. Read once; a failed context read still permits raw
        # persistence, but must prevent a false preparation-ready result.
        history = pd.DataFrame()
        history_error = None
        if records and run_preprocess and sql_store:
            try:
                history = sql_store.load_reviews_dataframe()
                if not isinstance(history, pd.DataFrame):
                    raise RuntimeError("Chưa đọc được đánh giá cùng sản phẩm để kiểm tra trùng lặp.")
                if not history.empty:
                    history = history.copy(deep=True)
                    for column in ("platform", "product_id", "review_id"):
                        history[column] = history[column].astype(str).str.strip()
                    history["platform"] = history["platform"].str.lower()
                    history = history[history["platform"].eq(platform) & history["product_id"].eq(product_id)]
            except Exception as exc:
                history_error = exc
        if sql_store and crawl_run_id:
            if records:
                sql_store.upsert_product(product)
            stats = sql_store.upsert_reviews_with_stats(raw_records, crawl_run_id=crawl_run_id)
            result["inserted"] = int(stats["inserted"])
            result["updated"] = int(stats["updated"])
            result["duplicates_in_batch"] = int(stats["duplicates_in_batch"])
            result["unique"] = int(stats["unique"])
            result["sql_saved"] = True
        if records and run_preprocess:
            progress("Đang chuẩn bị nội dung và đối chiếu đánh giá cùng sản phẩm…")
            if history_error is not None:
                raise history_error
            incoming = pd.DataFrame(raw_records)
            identity = ["platform", "product_id", "review_id"]
            for column in identity:
                incoming[column] = incoming[column].astype(str).str.strip()
            incoming["platform"] = incoming["platform"].str.lower()
            incoming = incoming.drop_duplicates(identity, keep="last")
            incoming_ids = set(map(tuple, incoming[identity].itertuples(index=False, name=None)))
            context = product_preparation_context(history, incoming)
            processed = PreprocessingPipeline().process_dataframe(context)
            selected = [tuple(row) in incoming_ids for row in processed[identity].itertuples(index=False, name=None)]
            batch = processed.loc[selected].copy()
            if len(batch) != len(incoming):
                raise RuntimeError("Số đánh giá được chuẩn bị không khớp lượt vừa thu thập.")
            progress("Đang dự đoán cảm xúc bằng mô hình đã huấn luyện…")
            batch = _classify_collected_reviews(batch, server=sql_server, database=database_name)
            result["predicted_reviews"] = int(batch["sentiment_predicted"].isin(LABELS).sum())
            result["preview"] = batch.head(20)[[column for column in
                ("created_at", "rating", "reviewer_name", "comment_text_raw", "sentiment_display") if column in batch]].to_dict("records")
            if sql_store:
                from src.storage.sql_server_store import REVIEW_COLUMNS
                prepared_records = []
                for record in batch.to_dict("records"):
                    # Concatenating sparse history adds NaN metadata columns.
                    # Omit those absent extras; preserve explicit None in source
                    # fields such as raw_payload and all actual derived values.
                    prepared_records.append({
                        key: value for key, value in record.items()
                        if key in REVIEW_COLUMNS or value is None or not (
                            value is pd.NA or value is pd.NaT or
                            (pd.api.types.is_scalar(value) and bool(pd.isna(value)))
                        )
                    })
                # An edited canonical review can release an older duplicate.
                # Save its recomputed preparation alongside this batch, without
                # replacing historical annotations, predictions or source data.
                historical_updates = []
                if not history.empty and "is_duplicate" in history and "is_duplicate" in processed:
                    previous_duplicates = history.set_index(identity)["is_duplicate"].to_dict()
                    boolean_values = {"true": True, "1": True, "1.0": True,
                                      "false": False, "0": False, "0.0": False}
                    preparation_columns = (
                        "comment_text_clean", "comment_text_segmented", "word_count", "char_count",
                        "is_spam", "spam_reason", "low_information", "low_information_reason",
                        "rating_is_valid", "rating_validation_status", "is_duplicate",
                        "is_valid_for_analysis", "is_valid_for_text_analysis", "filter_status",
                    )
                    for record in processed.loc[[not value for value in selected]].to_dict("records"):
                        key = tuple(record[column] for column in identity)
                        previous = boolean_values.get(str(previous_duplicates.get(key)).strip().casefold())
                        current = boolean_values.get(str(record["is_duplicate"]).strip().casefold())
                        if previous is not None and current is not None and previous != current:
                            historical_updates.append({
                                column: record[column] for column in (*identity, *preparation_columns)
                                if column in record
                            })
                # Keep these patches in the same write so product metadata comes
                # from the fetched batch and all preparation changes commit together.
                prepared_records.extend(historical_updates)
                prepared_count = sql_store.upsert_reviews(prepared_records)
                if prepared_count != len(incoming) + len(historical_updates):
                    raise RuntimeError("Chưa xác nhận lưu đủ nội dung đã chuẩn bị.")
                result["analysis_ready"] = True
            result["preprocessing_ok"] = True
            result["valid_reviews"] = int(valid_review_mask(batch).sum())
            progress("Đã lưu nội dung được chuẩn bị cho đúng lượt thu thập.")
        result["status"] = ("partial" if result.get("source_warning") else "completed") if records else "no_reviews"
        if sql_store and crawl_run_id:
            sql_store.finish_crawl_run(
                run_id=crawl_run_id, status="failed" if result.get("source_warning") else result["status"], reviews_collected=result["collected"],
                reviews_upserted=result.get("unique", 0), product=product,
                **({"error": result["source_warning"]} if result.get("source_warning") else {}),
            )
            crawl_finished = True
    except Exception as exc:
        result["status"] = "partial" if result["sql_saved"] and result["collected"] else "failed"
        result["error"] = str(exc)
        logger.exception("Lượt thu thập chưa hoàn tất")
        if sql_store and crawl_run_id and not crawl_finished:
            try:
                sql_store.finish_crawl_run(
                    run_id=crawl_run_id, status="failed", reviews_collected=result["collected"],
                    reviews_upserted=result.get("unique", 0), error=str(exc),
                    product=crawler.product_info if crawler else None,
                )
            except Exception as status_error:
                log_queue.put(f"Chưa cập nhật được lịch sử: {status_error}")
    finally:
        try:
            if sql_store:
                sql_store.close()
        except Exception as close_error:
            log_queue.put(f"Chưa đóng được kết nối dữ liệu: {close_error}")
        finally:
            log_queue.put(result)
            log_queue.put("__DONE__")


def render_crawler(
    sql_server: Optional[str] = None,
    database_name: Optional[str] = None,
) -> None:
    """Paste, confirm and collect without manually extracting source identifiers."""
    from ui.collection import render_collection

    sql_server = sql_server or os.getenv("SQLSERVER_SERVER") or "localhost"
    database_name = database_name or os.getenv("SQLSERVER_DATABASE") or DEFAULT_DATABASE_NAME
    render_page_header("Thêm đánh giá", "Dán liên kết sản phẩm, xác nhận rồi xem kết quả thu thập.")

    def load_history():
        with SQLServerStore(server=sql_server, database_name=database_name) as store:
            return store.load_crawl_runs(limit=20)

    render_collection(
        _crawl_worker, open_collected_product, sql_server=sql_server, database_name=database_name,
        output_dir=str(ROOT / "data" / "raw"), clear_data_cache=load_data.clear,
        load_history=load_history,
    )


# ==============================================================================
# HÀM TẠO 3-4 THẺ INSIGHT ĐỘNG CHO EXECUTIVE SUMMARY (KHÔNG HARDCODE)
# ==============================================================================


def render_dynamic_executive_summary(
    view: pd.DataFrame, valid: pd.DataFrame, summary: dict, details: pd.DataFrame
) -> None:
    if view.empty or valid.empty:
        return

    # A mention can be praise, criticism or neutral; do not call it a complaint.
    coverage = summary.get("aspect_coverage", {})
    if coverage:
        top_aspect_name = max(coverage, key=lambda k: coverage[k]["reviews"])
        top_aspect_cnt = coverage[top_aspect_name]["reviews"]
        card1_val = aspect_label_vn(top_aspect_name)
        card1_desc = f"Được nhắc trong <b>{format_number(top_aspect_cnt)}</b> trên {format_number(len(valid))} đánh giá hợp lệ đang xem; có thể là khen, chê hoặc nhận xét trung tính."
    else:
        card1_val = "Chưa rõ"
        card1_desc = "Chưa phát hiện khía cạnh nào nổi bật."

    card2_val = "Chưa có thông tin"
    card2_desc = "Chưa có thông tin ngành hàng trong dữ liệu đang xem."
    if "category" in valid.columns and valid["category"].notna().any():
        cat_neg = valid.assign(_unfavorable=valid.get("sentiment_predicted", pd.Series("", index=valid.index)).isin(("negative", "mixed"))).groupby("category")["_unfavorable"].mean() * 100
        worst_cat = cat_neg.idxmax()
        worst_rate = cat_neg.max()
        category_count = int(valid["category"].eq(worst_cat).sum())
        card2_val = f"{format_number(worst_rate, 1)}% có ý tiêu cực"
        card2_desc = f"Ngành hàng <b>{escape(str(worst_cat))}</b>, trên {format_number(category_count)} đánh giá hợp lệ; tỷ lệ cao nhất trong mẫu đang xem."

    # 3. Sàn hài lòng hơn (Tính toán động từ dữ liệu nền tảng)
    if "platform" in valid.columns and valid["platform"].nunique() >= 2:
        plat_means = valid.groupby("platform")["rating"].mean()
        best_plat = plat_means.idxmax()
        worst_plat = plat_means.idxmin()
        diff = plat_means.max() - plat_means.min()
        card3_val = f"{best_plat.upper()}"
        card3_desc = f"Trung bình <b>{format_number(plat_means.max(), 2)} sao</b>, cao hơn {escape(str(worst_plat).upper())} <b>{format_number(diff, 2)} sao</b> trong mẫu đang xem. Số lượng mẫu giữa các sàn có thể khác nhau."
    elif "platform" in valid.columns and valid["platform"].nunique() == 1:
        single_plat = str(valid["platform"].dropna().iloc[0])
        p_mean = valid["rating"].mean()
        card3_val = f"{single_plat.upper()}"
        card3_desc = f"Trung bình <b>{format_number(p_mean, 2)} sao</b> / 5 trong mẫu đang xem. Chưa có dữ liệu sàn khác để so sánh."
    else:
        card3_val = "Chưa có thông tin"
        card3_desc = "Chưa có thông tin nền tảng."

    counts = attention_summary(details)
    card4_val = f"{format_number(counts['count'])} đánh giá"
    attention_reason = "có ý tiêu cực" if "sentiment_predicted" in details else "chấm 1–2 sao"
    card4_desc = (
        f"Có {format_number(counts['low_rating_count'])} đánh giá {attention_reason} và "
        f"{format_number(counts['mismatch_count'])} dấu hiệu số sao khác nội dung. "
        f"{format_number(counts['overlap_count'])} đánh giá thuộc cả hai nhóm; mỗi đánh giá chỉ đếm một lần."
    )

    facts = [
        ("Nhắc nhiều nhất", card1_val, card1_desc),
        ("Ý tiêu cực cao nhất theo ngành", card2_val, card2_desc),
        ("Điểm đánh giá theo sàn", card3_val, card3_desc),
    ]
    fact_html = "".join(
        '<div class="executive-fact">'
        f'<span>{escape(label)}</span><strong>{escape(str(value))}</strong>'
        f'<p>{description}</p></div>'
        for label, value, description in facts
    )
    with st.container(key="overview_executive_summary"):
        st.markdown(
            '<div class="executive-banner">'
            '<div class="executive-lead"><span class="executive-eyebrow">ĐÁNH GIÁ NÊN XEM TRƯỚC</span>'
            f'<strong class="executive-value">{escape(card4_val)}</strong>'
            f'<p>{escape(card4_desc)}</p></div>'
            f'<div class="executive-context"><div class="executive-facts">{fact_html}</div></div>'
            '<details class="executive-mobile-context"><summary>Chi tiết kết luận</summary>'
            f'<div class="executive-facts">{fact_html}</div></details></div>',
            unsafe_allow_html=True,
        )


# ==============================================================================
# CHƯƠNG TRÌNH CHÍNH (MAIN APPLICATION)
# ==============================================================================

def render_data_load_error() -> None:
    render_page_header(
        "Chưa tải được đánh giá",
        "Kết nối đến nơi lưu dữ liệu đang gặp sự cố.",
    )
    st.error(
        "Hiện chưa thể tải đánh giá. Bạn có thể thử tải lại sau ít phút. "
        "Nếu vẫn gặp lỗi, hãy liên hệ người quản trị để kiểm tra kết nối dữ liệu."
    )
    if st.button("Thử tải lại", key="retry_load_reviews", type="primary"):
        load_data.clear()
        st.rerun()


SCOPE_WIDGET_DEFAULTS = {
    "scope_product": ALL,
    "scope_platform": ALL,
    "scope_category": ALL,
    "scope_period": "Tất cả thời gian",
    "scope_dates": (),
    "scope_ratings": (1, 5),
    "scope_valid_only": True,
}


def reset_review_scope() -> None:
    apply_review_scope(default_filters())


def apply_review_scope(selection: dict) -> None:
    """Set the applied scope and its draft widgets before the next render."""
    selection = {**default_filters(), **selection}
    st.session_state["review_scope"] = selection.copy()
    values = {
        "scope_product": selection["product"], "scope_platform": selection["platform"],
        "scope_category": selection["category"], "scope_dates": tuple(selection["dates"]),
        "scope_period": "Chọn khoảng ngày" if selection["dates"] else "Tất cả thời gian",
        "scope_ratings": tuple(selection["ratings"]), "scope_valid_only": selection["valid_only"],
    }
    for key, value in values.items():
        st.session_state[key] = value


def select_report_product(product: str) -> None:
    """Apply a product choice while preserving the other filters and their drafts."""
    selection = st.session_state.get("review_scope", default_filters()).copy()
    selection["product"] = product
    st.session_state["review_scope"] = selection
    st.session_state["scope_product"] = product


def on_product_picker_change() -> None:
    select_report_product(st.session_state.get("scope_product", ALL))


def render_product_suggestions(frame: pd.DataFrame) -> None:
    """Offer entry points from the current scope without changing report criteria."""
    if frame.empty:
        render_empty_state("Chưa có sản phẩm phù hợp", "Hãy mở rộng phạm vi hoặc đặt lại bộ lọc để chọn sản phẩm.")
        return
    catalog = product_catalog(frame)
    grouped = frame.assign(_product_key=product_keys(frame)).groupby("_product_key", sort=False)
    counts = grouped.size()
    rates = frame.assign(
        _product_key=product_keys(frame),
        _negative=frame.get("sentiment_predicted", pd.Series("", index=frame.index)).isin(("negative", "mixed")),
    ).groupby("_product_key", sort=False)["_negative"].mean() * 100
    suggestions = [("Nhiều đánh giá nhất", counts.idxmax(), "volume")]
    has_sentiment = frame.get("sentiment_predicted", pd.Series("", index=frame.index)).isin(LABELS).any()
    if has_sentiment and rates.max() > 0:
        suggestions.append(("Tỷ lệ có ý tiêu cực cao nhất", rates.idxmax(), "negative"))
    st.markdown("### Chọn sản phẩm để bắt đầu")
    st.caption("Tìm tên trong ô phía trên hoặc mở một gợi ý trong phạm vi bộ lọc hiện tại.")
    with st.container(key="product_suggestions"):
        columns = st.columns(len(suggestions))
        for column, (label, product, reason) in zip(columns, suggestions):
            with column:
                with st.container(border=True, key=f"product_suggestion_{reason}"):
                    value = f"{format_number(int(counts[product]))} đánh giá" if reason == "volume" else f"{format_number(float(rates[product]), 1)}% có ý tiêu cực"
                    st.markdown(
                        f'<div class="product-suggestion"><span>{escape(label)}</span>'
                        f'<h3>{escape(catalog.get(product, "Sản phẩm chưa có tên"))}</h3>'
                        f'<strong>{escape(value)}</strong>'
                        f'<p>{format_number(int(counts[product]))} đánh giá trong phạm vi đang xem</p></div>',
                        unsafe_allow_html=True,
                    )
                    st.button("Xem sản phẩm", key=f"product_suggestion_{reason}_open", on_click=select_report_product, args=(product,), width="stretch")
    st.caption("Có ý tiêu cực gồm Tiêu cực và Hỗn hợp; tỷ lệ gợi ý tính trên đánh giá đang xem của từng sản phẩm. Nhóm ít đánh giá cần đọc đối chiếu với nhận xét gốc.")
    if not has_sentiment:
        st.caption("Chưa có kết quả cảm xúc để gợi ý sản phẩm theo tỷ lệ có ý tiêu cực.")
    elif rates.max() == 0:
        st.caption("Chưa ghi nhận ý tiêu cực trong phạm vi đang xem.")


def render_review_filters(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Draft form values are applied together and retained across seller pages."""
    if "review_scope" not in st.session_state:
        st.session_state["review_scope"] = default_filters()
    applied = st.session_state["review_scope"]
    catalog = product_catalog(frame)
    platforms = sorted(frame["platform"].dropna().astype(str).unique())
    categories = sorted(frame["category"].dropna().astype(str).unique()) if "category" in frame else []
    saved = {
        "scope_product": applied.get("product", ALL),
        "scope_platform": applied.get("platform", ALL),
        "scope_category": applied.get("category", ALL),
        "scope_period": "Chọn khoảng ngày" if applied.get("dates") else "Tất cả thời gian",
        "scope_dates": applied.get("dates") or (),
        "scope_ratings": tuple(applied.get("ratings", (1, 5))),
        "scope_valid_only": applied.get("valid_only", True),
    }
    for key, value in saved.items():
        if key not in st.session_state:
            st.session_state[key] = value
    for key, options in (
        ("scope_product", catalog), ("scope_platform", platforms), ("scope_category", categories)
    ):
        if st.session_state[key] and st.session_state[key] not in options:
            st.session_state[key] = ALL

    product_page = st.session_state.get("seller_page") == "Sản phẩm"
    if product_page:
        # The immediate picker must show the applied product, including after
        # a rejected form submission on another page left an unapplied draft.
        current_product = applied.get("product", ALL)
        if current_product not in catalog:
            current_product = ALL
            st.session_state["review_scope"] = {**applied, "product": ALL}
        st.session_state["scope_product"] = current_product
        with st.container(key="product_picker"):
            st.selectbox(
                "Sản phẩm", [ALL, *catalog], key="scope_product",
                format_func=lambda key: catalog.get(key, "Tất cả sản phẩm"),
                placeholder="Nhập tên để tìm sản phẩm", on_change=on_product_picker_change,
            )
    filter_actions = st.container(horizontal=True, key="filter_actions")
    with filter_actions.popover("Bộ lọc đánh giá", key="filters_popover"):
        st.markdown("**Chọn phạm vi đánh giá**")
        st.caption("Thay đổi lựa chọn rồi nhấn Áp dụng. Nhấn ra ngoài để đóng bộ lọc.")
        with st.form("review_filters", border=False):
            if product_page:
                product = st.session_state.get("scope_product", ALL)
            else:
                product = st.selectbox(
                    "Sản phẩm", [ALL, *catalog], key="scope_product",
                    format_func=lambda key: catalog.get(key, "Tất cả sản phẩm"),
                    placeholder="Nhập tên để tìm sản phẩm",
                )
            platform_col, period_col = st.columns(2)
            with platform_col:
                platform = st.selectbox(
                    "Sàn", [ALL, *platforms], key="scope_platform",
                    format_func=lambda value: value.capitalize() if value else "Tất cả sàn",
                )
            with period_col:
                period = st.selectbox(
                    "Thời gian", ["Tất cả thời gian", "Chọn khoảng ngày"], key="scope_period",
                )
            dates = st.date_input(
                "Từ ngày — đến ngày", key="scope_dates", format="DD/MM/YYYY",
                help="Chỉ áp dụng khi chọn Chọn khoảng ngày; chọn đủ ngày bắt đầu và ngày kết thúc.",
            )
            with st.expander("Bộ lọc nâng cao"):
                category = st.selectbox(
                    "Ngành hàng", [ALL, *categories], key="scope_category",
                    format_func=lambda value: value or "Tất cả ngành hàng",
                )
                ratings = st.slider("Số sao", 1, 5, key="scope_ratings")
                valid_only = st.checkbox("Chỉ xem đánh giá đủ nội dung phân tích", key="scope_valid_only")
            with st.container(key="review_filter_submit"):
                apply_col, reset_col = st.columns(2)
                apply = apply_col.form_submit_button("Áp dụng", type="primary", width="stretch")
                reset_col.form_submit_button("Đặt lại", on_click=reset_review_scope, width="stretch")
    if apply:
        chosen_dates = tuple(dates) if isinstance(dates, (tuple, list)) else (dates,) if dates else ()
        chosen_dates = chosen_dates if period == "Chọn khoảng ngày" else ()
        error = validate_dates(chosen_dates)
        if period == "Chọn khoảng ngày" and not chosen_dates:
            error = "Hãy chọn ngày bắt đầu và ngày kết thúc rồi nhấn Áp dụng."
        if error:
            st.warning(error)
        else:
            st.session_state["review_scope"] = {
                "product": product, "platform": platform, "category": category,
                "dates": chosen_dates, "ratings": ratings, "valid_only": valid_only,
            }
    applied = st.session_state["review_scope"]
    view = filter_reviews(frame, applied)
    scope_parts = [catalog.get(applied.get("product"), "Tất cả sản phẩm")]
    platform_text = applied.get("platform", ALL).capitalize() or "Tất cả sàn"
    if not applied.get("product") or platform_text not in scope_parts[0].split(" · ")[1:]:
        if not applied.get("product") or applied.get("platform"):
            scope_parts.append(platform_text)
    if applied.get("dates"):
        scope_parts.append(" — ".join(format_date(value) for value in applied["dates"]))
    else:
        scope_parts.append("Tất cả thời gian")
    if applied.get("category"):
        scope_parts.append(applied["category"])
    if tuple(applied.get("ratings", (1, 5))) != (1, 5):
        scope_parts.append(f"{applied['ratings'][0]}–{applied['ratings'][1]} sao")
    scope_parts.append("Đủ nội dung phân tích" if applied.get("valid_only", True) else "Gồm đánh giá chưa đủ nội dung")
    if applied != default_filters():
        filter_actions.button("Đặt lại bộ lọc", key="reset_scope_quick", on_click=reset_review_scope)
    if st.session_state.get("seller_page") == "Tổng quan":
        filter_actions.button("Xem đánh giá cần chú ý", type="primary", on_click=open_seller_page, args=("Đánh giá cần chú ý",))
    with st.container(key="review_scope_summary"):
        chips = "".join(f'<span class="scope-chip" title="{escape(str(part), quote=True)}">{escape(str(part))}</span>' for part in scope_parts)
        st.markdown(f'<div class="scope-chips" aria-label="Bộ lọc đang áp dụng">{chips}</div>', unsafe_allow_html=True)
    if applied.get("dates"):
        undated = int(review_dates(frame).isna().sum())
        if undated:
            st.caption(f"{format_number(undated)} đánh giá thiếu ngày không được đưa vào khoảng thời gian đã chọn.")
    return view, applied


def open_seller_page(page: str) -> None:
    st.session_state["seller_page"] = page
    st.session_state["admin_mode"] = False
    st.session_state.pop("review_evidence", None)
    st.session_state.pop("product_return_context", None)


def on_seller_navigation() -> None:
    st.session_state["admin_mode"] = False
    st.session_state.pop("review_evidence", None)
    st.session_state.pop("product_return_context", None)


def open_review_evidence(criterion: dict, label: str) -> None:
    """Navigate to a counted list without discarding the originating scope."""
    from ui.review_workflow import reset_review_browser

    origin = st.session_state.get("seller_page", "Tổng quan")
    st.session_state["review_evidence"] = {
        **criterion, "label": label, "return_page": origin,
        "return_scope": st.session_state.get("review_scope", default_filters()).copy(),
    }
    st.session_state["risk_review_search"] = ""
    st.session_state["risk_review_statuses"] = []
    st.session_state["risk_review_sort_selection"] = "Mới nhất"
    reset_review_browser("all_reviews")
    st.session_state["seller_page"] = "Tất cả đánh giá"
    st.session_state["admin_mode"] = False


def return_from_evidence() -> None:
    context = st.session_state.pop("review_evidence", {})
    apply_review_scope(context.get("return_scope", st.session_state.get("review_scope", default_filters())))
    st.session_state["seller_page"] = context.get("return_page", "Tổng quan")


def clear_review_evidence() -> None:
    from ui.review_workflow import reset_review_browser

    st.session_state.pop("review_evidence", None)
    reset_review_browser("all_reviews")


def open_review_product(platform: str, product_id: str) -> None:
    st.session_state["product_return_context"] = {
        "page": st.session_state.get("seller_page", "Tất cả đánh giá"),
        "scope": st.session_state.get("review_scope", default_filters()).copy(),
        "evidence": st.session_state.pop("review_evidence", None),
    }
    selected = st.session_state.get("review_scope", default_filters()).copy()
    selected["product"] = json.dumps([str(platform).strip().casefold(), "id", str(product_id).strip()], ensure_ascii=False)
    selected["platform"] = str(platform).strip().casefold()
    apply_review_scope(selected)
    st.session_state["seller_page"] = "Sản phẩm"
    st.session_state["admin_mode"] = False


def return_from_product() -> None:
    context = st.session_state.pop("product_return_context", {})
    apply_review_scope(context.get("scope", default_filters()))
    if context.get("evidence"):
        st.session_state["review_evidence"] = context["evidence"]
    st.session_state["seller_page"] = context.get("page", "Tất cả đánh giá")


def open_collected_product(platform: str, product_id: str) -> None:
    """Open freshly collected rows even if every text was filtered by quality."""
    load_data.clear()
    st.session_state.pop("review_evidence", None)
    st.session_state.pop("product_return_context", None)
    selection = default_filters()
    selection.update(
        product=json.dumps([str(platform).strip().casefold(), "id", str(product_id).strip()], ensure_ascii=False),
        platform=str(platform).strip().casefold(), valid_only=False,
    )
    apply_review_scope(selection)
    st.session_state["seller_page"] = "Sản phẩm"
    st.session_state["admin_mode"] = False


def render_sidebar_data_status(placeholder, *, loaded: bool = False, failed: bool = False) -> None:
    """Display the last successful session load without advancing it on navigation."""
    if loaded:
        if (
            not st.session_state.get("sidebar_data_loaded_at")
            or st.session_state.get("sidebar_refresh_pending")
            or st.session_state.get("sidebar_data_load_failed")
        ):
            st.session_state["sidebar_data_loaded_at"] = datetime.now(
                timezone(timedelta(hours=7))
            ).strftime("%H:%M")
        st.session_state.pop("sidebar_refresh_pending", None)
        st.session_state.pop("sidebar_data_load_failed", None)
    elif failed:
        st.session_state["sidebar_data_load_failed"] = True
    updated_at = st.session_state.get("sidebar_data_loaded_at")
    message = f"Cập nhật lúc {updated_at}" if updated_at else "Chưa tải dữ liệu trong phiên này"
    if st.session_state.get("sidebar_data_load_failed"):
        message += " · Chưa tải lại được dữ liệu" if updated_at else " · Chưa tải được dữ liệu"
    elif st.session_state.get("sidebar_refresh_pending"):
        message += " · Chờ mở trang báo cáo"
    placeholder.markdown(
        f'<p class="sidebar-refresh-time">{escape(message)}</p>', unsafe_allow_html=True,
    )


def render_admin_workspace(page, renderer, *args, **kwargs) -> None:
    """Give every admin tool the same visual shell and return action."""
    groups = {
        "Gán nhãn": "Dữ liệu và gán nhãn",
        "Tệp thu thập": "Dữ liệu và gán nhãn",
        "Huấn luyện / kiểm thử": "Mô hình và kiểm thử",
        "Huấn luyện ABSA": "Mô hình và kiểm thử",
        "Thử phân tích": "Mô hình và kiểm thử",
        "Từ khóa khía cạnh": "Khía cạnh và báo cáo",
        "Báo cáo đề tài": "Khía cạnh và báo cáo",
    }
    with st.container(key="admin_workspace"):
        with st.container(key="admin_context"):
            label, action = st.columns([2, 1], vertical_alignment="center")
            label.markdown(
                '<p class="admin-context-label">CÔNG CỤ QUẢN TRỊ</p>'
                f'<p class="admin-context-group">{escape(groups.get(page, "Quản trị"))}</p>',
                unsafe_allow_html=True,
            )
            action.button(
                "Về không gian người bán", key="admin_return_to_reports", width="stretch",
                on_click=open_seller_page, args=(st.session_state.get("seller_page", "Tổng quan"),),
            )
        renderer(*args, **kwargs)


def render_collection_files() -> None:
    from ui.collection import render_collection_admin_files

    render_page_header("Tệp và nhật ký thu thập", "Tra cứu tệp gốc trên máy chủ và chi tiết lượt thu thập của phiên hiện tại.")
    with st.container(key="collection_admin_files"):
        render_collection_admin_files(str(ROOT / "data" / "raw"))


def main() -> None:
    with st.sidebar:
        with st.container(key="sidebar_shell"):
            st.markdown(
                '<div class="brand-block">'
                '<div class="brand-wordmark">Lắng nghe<br>khách hàng</div>'
                '<div class="brand-kicker">Hiểu đánh giá, cải thiện bán hàng</div>'
                '</div>', unsafe_allow_html=True,
            )
            st.markdown('<p class="sidebar-section-label">KHÔNG GIAN NGƯỜI BÁN</p>', unsafe_allow_html=True)
            pages = ["Tổng quan", "Sản phẩm", "Đánh giá cần chú ý", "Tất cả đánh giá", "Thêm đánh giá"]
            with st.container(key="sidebar_navigation"):
                nav_page = st.radio(
                    "Bạn muốn làm gì?", pages, key="seller_page",
                    on_change=on_seller_navigation, label_visibility="collapsed",
                )
            with st.container(key="sidebar_data_tools"):
                if st.button("Cập nhật dữ liệu", use_container_width=True):
                    load_data.clear()
                    shared_sentiment_paths.clear()
                    shared_absa_bundle.clear()
                    st.session_state["sidebar_refresh_pending"] = True
                    st.session_state.pop("sidebar_data_load_failed", None)
                    st.rerun()
                data_status = st.empty()
                render_sidebar_data_status(data_status)
            with st.container(key="sidebar_help"):
                with st.expander("Hướng dẫn sử dụng", expanded=False):
                    st.markdown(
                        "1. Chọn sản phẩm, sàn hoặc khoảng ngày rồi nhấn **Áp dụng**.\n"
                        "2. Mở **Sản phẩm** để xem cảm xúc riêng cho từng khía cạnh và đọc bình luận gốc.\n"
                        "3. Mở **Đánh giá cần chú ý** để đọc phản hồi nên xem trước.\n\n"
                        "Dùng **Đặt lại** để xem toàn bộ phạm vi mặc định. Kết quả theo số sao khác với cảm xúc đọc từ nội dung."
                    )
            with st.container(key="sidebar_footer"):
                admin_active = bool(st.session_state.get("admin_mode", False))
                with st.container(key="sidebar_admin_active" if admin_active else "sidebar_admin"):
                    with st.expander("Công cụ quản trị", expanded=admin_active):
                        st.caption("Xác nhận mở khu vực gán nhãn, huấn luyện và báo cáo.")
                        admin = st.checkbox("Mở công cụ quản trị", key="admin_mode")
                        admin_page = None
                        if admin:
                            admin_page = st.selectbox(
                                "Công cụ quản trị",
                                ["Gán nhãn", "Huấn luyện / kiểm thử", "Huấn luyện ABSA", "Từ khóa khía cạnh", "Thử phân tích", "Báo cáo đề tài", "Tệp thu thập"],
                                key="admin_page",
                            )
                st.markdown(
                    '<div class="sidebar-footer">'
                    '<p class="sidebar-project-label">ĐỀ TÀI NGHIÊN CỨU</p>'
                    '<p class="sidebar-project-title">Phân tích ý kiến người dùng<br>thương mại điện tử</p>'
                    '</div>', unsafe_allow_html=True,
                )
    sql_server = os.getenv("SQLSERVER_SERVER") or "localhost"
    database_name = os.getenv("SQLSERVER_DATABASE") or DEFAULT_DATABASE_NAME

    if admin and admin_page == "Huấn luyện ABSA":
        render_admin_workspace(admin_page, render_absa_training, root=ROOT, server=sql_server, database=database_name)
        return

    if admin and admin_page == "Tệp thu thập":
        render_admin_workspace(admin_page, render_collection_files)
        return

    if not admin and nav_page == "Thêm đánh giá":
        render_crawler(sql_server=sql_server, database_name=database_name)
        return
    if admin and admin_page == "Thử phân tích":

        render_admin_workspace(admin_page, render_absa_simulator, load_aspects(str(ASPECT_DATA)))
        return
    if admin and admin_page == "Huấn luyện / kiểm thử":

        try:
            # The selected CSV already has its own model text and product IDs.
            # SQL is needed only for shared labels/test, not the full review bank.
            uses_ai_source = _uses_ai_training_source()
            research_reviews = pd.DataFrame() if uses_ai_source else load_data(
                str(DEFAULT_DATA), 0.0, data_source="SQL Server",
                sql_server=sql_server, database_name=database_name,
            )
        except Exception:
            logger.exception("Không thể nạp dữ liệu cho kiểm định mô hình.")
            render_sidebar_data_status(data_status, failed=True)
            render_data_load_error()
            st.stop()
        if not uses_ai_source:
            render_sidebar_data_status(data_status, loaded=True)
        render_admin_workspace(admin_page, render_research_lab, research_reviews, processed=research_reviews)
        return
    try:
        df = load_data(str(DEFAULT_DATA), 0.0, data_source="SQL Server",
                       sql_server=sql_server, database_name=database_name)
    except Exception:
        logger.exception("Không thể nạp dữ liệu đánh giá.")
        render_sidebar_data_status(data_status, failed=True)
        render_data_load_error()
        st.stop()
    render_sidebar_data_status(data_status, loaded=True)
    df = public_review_rows(df)
    aspects = load_aspects(str(ASPECT_DATA))

    if admin:

        if admin_page == "Gán nhãn":
            render_admin_workspace(admin_page, render_research_labeling, df, aspects)
        elif admin_page == "Từ khóa khía cạnh":
            render_admin_workspace(admin_page, render_aspect_discovery, df, aspects)
        else:
            try:
                render_admin_workspace(admin_page, render_research_report, _classify_dashboard_reviews(df), aspects)
            except Exception:
                logger.exception("Không thể tạo báo cáo bằng mô hình đã huấn luyện.")
                st.error("Chưa tải được mô hình cảm xúc từ DB. Nhấn Cập nhật dữ liệu rồi thử lại.")
        return

    try:
        with st.spinner("Đang phân tích cảm xúc bằng mô hình đã huấn luyện…"):
            df = _classify_dashboard_reviews(df)
    except Exception:
        logger.exception("Không thể dự đoán cảm xúc cho báo cáo.")
        st.error("Chưa tải được mô hình cảm xúc từ DB. Kiểm tra kết nối rồi nhấn Cập nhật dữ liệu.")
        return

    titles = {
        "Tổng quan": ("Tổng quan đánh giá", "Xem tình hình đánh giá và chọn phản hồi cần đọc trước."),
        "Sản phẩm": ("Sản phẩm — Khách hàng nói gì?", "Chọn sản phẩm để xem cảm xúc từng khía cạnh, số sao và nhận xét gốc."),
        "Đánh giá cần chú ý": ("Đánh giá cần chú ý", "Phản hồi Tiêu cực, Hỗn hợp hoặc có số sao khác cảm xúc dự đoán."),
        "Tất cả đánh giá": ("Tất cả đánh giá", "Tìm nhận xét theo nội dung và tải danh sách phù hợp."),
    }
    if nav_page != "Tổng quan" or df.empty:
        render_page_header(*titles[nav_page])
    if df.empty:
        st.info("Chưa có đánh giá thực tế để lập báo cáo. Hãy thêm đánh giá để bắt đầu.")
        st.button("Thêm đánh giá", type="primary", on_click=open_seller_page, args=("Thêm đánh giá",))
        return
    all_reviews_controls = None
    if nav_page == "Tổng quan":
        with st.container(key="overview_toolbar"):
            heading, controls = st.columns([1, 1.55], vertical_alignment="center")
            with heading:
                render_page_header(*titles[nav_page])
            with controls:
                view, applied = render_review_filters(df)
    elif nav_page == "Tất cả đánh giá":
        # Populate local controls later, inside the same panel as scope chips.
        # Keep the existing filtering, evidence and model order unchanged.
        with st.container(key="all_reviews_toolbar"):
            all_reviews_controls = st.container(key="all_reviews_local_controls")
            view, applied = render_review_filters(df)
    else:
        view, applied = render_review_filters(df)
    if nav_page == "Tất cả đánh giá" and st.session_state.get("review_evidence"):
        context = st.session_state["review_evidence"]
        st.info("Đang đọc đánh giá liên quan · " + str(context["label"]))
        actions = st.container(horizontal=True)
        actions.button("Quay lại màn hình trước", key="back_from_evidence", on_click=return_from_evidence)
        actions.button("Bỏ điều kiện liên quan", key="clear_evidence", on_click=clear_review_evidence)
        view = evidence_rows(view, context, aspects, aspect_matcher=build_aspect_mentions)
        st.caption(f"Có {format_number(len(view))} đánh giá liên quan trong bộ lọc hiện tại. Tìm kiếm bên dưới sẽ lọc tiếp danh sách này.")
    if nav_page == "Sản phẩm" and st.session_state.get("product_return_context"):
        st.button("Quay lại danh sách đánh giá", key="back_from_product", on_click=return_from_product)
    if view.empty:
        st.info("Không có đánh giá phù hợp với bộ lọc đang áp dụng. Hãy mở rộng lựa chọn hoặc nhấn Đặt lại.")
        return
    if nav_page == "Sản phẩm" and not applied.get("product"):
        render_product_suggestions(view)
        return
    try:
        with st.spinner("Đang phân tích cảm xúc theo từng khía cạnh…"):
            view = attach_absa_predictions(view, server=sql_server, database=database_name)
    except Exception:
        logger.exception("Không thể tải hoặc áp dụng mô hình ABSA.")
        view = view.copy()
        view["absa_prediction_status"] = "unavailable"
        view["absa_sentiment_display"] = "Chưa tải được mô hình ABSA"
        st.warning("Chưa tải được mô hình ABSA. Kiểm tra kết nối rồi nhấn Cập nhật dữ liệu.")
    valid = valid_rows(view)
    if nav_page == "Tổng quan":
        render_overview_landscape(view, valid, aspects, show_header=False)
        render_aspect_sentiments(view, key="overview_absa")
        with st.container(key="overview_comparisons"):
            st.markdown("### So sánh trong phạm vi đang xem")
            category_tab, platform_tab = st.tabs(["Theo ngành hàng", "Theo sàn"])
            with category_tab:
                render_overview_category(view, valid)
            with platform_tab:
                render_overview_platform(view, valid)
    elif nav_page == "Sản phẩm":
        render_absa_product(view, aspects, show_header=False)
    elif nav_page == "Đánh giá cần chú ý":
        render_risk_alerts(view, aspects)
        render_risk_attention(view, aspects, show_header=False)
    elif nav_page == "Tất cả đánh giá":
        from ui.review_workflow import review_browser_layout

        with review_browser_layout(toolbar=all_reviews_controls):
            render_risk_explorer(view, show_header=False)

if __name__ == "__main__":
    main()
