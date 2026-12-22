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

from scripts.run_eda import build_report, find_matches, load_aspects
from src.review_scope import rating_disagreement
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
from src.modeling.absa_data import ASPECTS
from src.modeling.bamibert_runtime import apply_overall
from src.modeling.absa_labels import NOT_MENTIONED, UNRESOLVED, aspect_choices, aspect_label_fields, has_aspect_labels
from src.modeling.shared_annotations import SharedAnnotations
from src.storage.annotation_store import clean_annotations
from src.sentiment_schema import (
    LABELS, LABEL_NAMES, SENTIMENT_CHOICES, EXCLUDE_CHOICE, SCHEMA_ID,
    compatible_model, label_needs_review,
)
from src.preprocessing.pipeline import PreprocessingPipeline
from src.product_metadata import report_products
from src.auth import (
    User,
    authenticate,
    authentication_enabled,
    has_permission,
    load_users,
    login_guard,
    login_sessions,
)
from src.storage.sentiment_bundle_store import SentimentBundleStore
from src.storage.sql_server_store import DEFAULT_DATABASE_NAME, SQLServerStore

# Import Design System & Chart Modules
import ui.charts as charts
from ui.reporting import (
    SIGNAL_HELP, category_summary, overall_labels, reporting_status, review_signals,
    ScopeMetrics, product_reading_rates, scope_metrics, signal_summary, unique_review_rows,
    aspect_label_vn,
    model_provenance,
    attention_summary,
    public_review_rows,
    review_attention_rows,
)
from ui.filters import (
    ALL, default_filters, filter_reviews, product_catalog, product_keys, product_label_parts, review_dates,
    local_timestamps, valid_review_mask, validate_dates,
)
from ui.presentation import (
    format_number, format_date, status_label_vn, display_review_table, review_csv_bytes,
    review_table_data, review_table_style, review_table_columns, platform_label_vn, spreadsheet_safe,
)
from ui.evidence import RATING_GROUPS, criterion_label, evidence_rows
from ui import jobs
from ui.language import FOREIGN_TEXT_NOTICE, likely_foreign
from ui.messages import reader_message
from ui.review_workflow import listing_csv
from ui.analysis_cache import cached_report
from ui.sentiment_workflow import render_independent_test
from ui import bamibert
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
AI_TRAINING_SOURCE = "Bộ dữ liệu đã xác nhận (dùng chung)"
MANUAL_TRAINING_SOURCE = "Nhãn thủ công trên SQL Server"
# One level for every "share of negative reviews" alert, whole scope or category.
NEGATIVE_ALERT_PERCENT = 15
# Below this a share such as 3 of 5 says little, so it is not offered as a suggestion.
SUGGESTION_MIN_REVIEWS = 20
LOGIN_COOKIE = "cva_login"
ASPECT_CHOICE_NAMES = {NOT_MENTIONED: "Không nhắc tới", "positive": "Khen", "negative": "Chê",
                       "mixed": "Vừa khen vừa chê", UNRESOLVED: "Chưa chốt"}
ADMIN_PAGE_PERMISSIONS = {
    "Gán nhãn": "edit_annotations",
    "Huấn luyện / kiểm thử": "manage_models",
    "Huấn luyện ABSA": "manage_models",
    "Mô hình BamiBERT": "manage_models",
    "Từ khóa khía cạnh": "manage_models",
    "Thử phân tích": "manage_models",
    "Báo cáo đề tài": "admin_tools",
    "Tệp thu thập": "manage_collection_files",
}
# A longer list makes the browser stop responding; the search box covers the rest.
KEYWORD_CHOICES_SHOWN = 500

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

# Collecting reviews and "Cập nhật dữ liệu" clear this cache at once, so a longer
# life only spares readers a full SQL reload on nearly every page change.
@st.cache_data(show_spinner="Đang tải đánh giá…", ttl=300)
def load_data(
    path: str,
    mtime: float,
    data_source: str = "SQL Server",
    sql_server: str = "localhost",
    database_name: str = DEFAULT_DATABASE_NAME,
    *, reporting: bool = False,
) -> pd.DataFrame:
    del mtime
    catalog = None
    if data_source == "SQL Server":
        started = time.perf_counter()
        with SQLServerStore(
            server=sql_server,
            database_name=database_name,
            initialize=False,
            check_database=False,
        ) as store:
            logger.info("Kết nối và kiểm tra DB hoàn tất sau %.2f giây.", time.perf_counter() - started)
            store.ping()
            started = time.perf_counter()
            frame = store.load_reviews_dataframe(include_raw_payload=False)
            if reporting:
                catalog = store.load_product_catalog()
            logger.info("Đã đọc %s đánh giá sau %.2f giây.", len(frame), time.perf_counter() - started)
    else:
        frame = pd.read_csv(path, dtype={"review_id": str, "product_id": str, "shop_id": str})
    if "rating" in frame.columns:
        frame["rating"] = pd.to_numeric(frame["rating"], errors="coerce")
    if "created_at" in frame.columns:
        frame["created_at"] = local_timestamps(frame["created_at"])
    return report_products(frame, catalog) if reporting else frame


def cached_build_report(frame: pd.DataFrame, aspects: Dict[str, List[str]]) -> Tuple[pd.DataFrame, Dict]:
    return cached_report(frame, aspects, build_report)


def valid_rows(frame: pd.DataFrame) -> pd.DataFrame:
    return unique_review_rows(frame.loc[valid_review_mask(frame)].copy())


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


_COMBINING_MARKS = re.compile("[\u0300-\u036f]+")


def _search_normalize(value: object) -> str:
    normalized = unicodedata.normalize("NFD", str(value).casefold())
    return _COMBINING_MARKS.sub("", normalized).replace("đ", "d")


def search_mask(texts: pd.Series, query: str) -> pd.Series:
    """Match a typed phrase whatever its spacing or letter case.

    Typed without accents it finds accented text too ("giao hang" finds "giao
    hàng"). Typed with accents it stays exact, so "giá" does not return "gia".
    """
    def accented(value: str) -> str:
        return " ".join(unicodedata.normalize("NFC", value).casefold().split())

    wanted = accented(query)
    if not wanted:
        return pd.Series(True, index=texts.index)
    exact = _search_normalize(wanted) != wanted
    return pd.Series(
        [isinstance(value, str) and wanted in (accented(value) if exact else " ".join(_search_normalize(value).split()))
         for value in texts],
        index=texts.index, dtype=bool,
    )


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
    labels = overall_labels(frame).map(LABEL_NAMES)
    return labels.value_counts().reindex(list(LABEL_NAMES.values()), fill_value=0).rename_axis("Sắc thái").to_frame("Số lượng đánh giá")


def _shared_model_paths():
    return shared_sentiment_paths(str(ROOT), os.getenv("SQLSERVER_SERVER") or "localhost",
                                  os.getenv("SQLSERVER_DATABASE") or DEFAULT_DATABASE_NAME)


def _classify_dashboard_reviews(frame):
    # The standard model is the default for everyone; see _use_chosen_model.
    return classify_reviews(frame, _shared_model_paths(), use_bamibert=False)


def _use_chosen_model(frame):
    """Switch the whole population to BamiBERT if this visitor asked for it."""
    answers = bamibert.session_answers(frame)
    return frame if answers is None else apply_overall(frame, prepared=answers), answers


def _analyze_scope(view, server, database, *, bamibert=None):
    """Attach per-aspect results before product suggestions/evidence."""
    if view.empty:
        return view
    try:
        with st.spinner("Đang phân tích cảm xúc theo từng khía cạnh…"):
            view = attach_absa_predictions(
                view, server=server, database=database, bamibert=bamibert,
            )
    except Exception:
        logger.exception("Không thể tải hoặc áp dụng mô hình ABSA.")
        view = view.copy()
        view["absa_prediction_status"] = "unavailable"
        view["absa_sentiment_display"] = "Chưa tải được mô hình theo khía cạnh"
    if view["absa_prediction_status"].eq("unavailable").any():
        st.warning("Một số đánh giá chưa có kết quả theo khía cạnh. Các đánh giá này chỉ dùng cảm xúc chung để tính ý tiêu cực.")
    view["unfavorable_source"] = review_signals(view)["unfavorable_source"]
    if "sentiment_predicted" in view:
        view["rating_text_contradiction"] = rating_disagreement(view["rating"], overall_labels(view))
    if "filter_status" in view:
        view["filter_status"] = reporting_status(view)
    return view


def _classify_collected_reviews(frame, *, server=None, database=None):
    return classify_reviews(frame, load_shared_runtime_paths(ROOT, server=server, database=database), use_bamibert=False)


def build_aspect_mentions(text, aspects, meta=None):
    """Detect mentions only; no sentiment lexicon or untrained aspect polarity."""
    rows = []
    for aspect, keywords in aspects.items():
        matches = find_matches(text, keywords, aspect=aspect)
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
        can_edit=user_can("edit_followups"),
    )


def render_evidence_actions(
    frame: pd.DataFrame, aspects: dict, *, key: str, kind: str,
    options: dict[str, str], counts=None,
) -> None:
    """Put a counted, explicit way to open the supporting rows in each card.

    ``counts`` holds the numbers the chart already shows for these options;
    without it the matching rows are looked up again just to be counted.
    """
    if not options:
        return
    saved = st.session_state.setdefault("evidence_choices", {})
    widget_key = f"{key}_evidence_choice"
    if st.session_state.get(widget_key) not in options:
        st.session_state[widget_key] = saved.get(key) if saved.get(key) in options else next(iter(options))
    chosen = st.selectbox("Chọn nhóm để đọc", list(options), key=widget_key, format_func=options.get)
    saved[key] = chosen
    criterion = {"kind": kind, "value": chosen}
    count = int(counts[chosen]) if counts is not None and chosen in counts else len(
        evidence_rows(frame, criterion, aspects, aspect_matcher=build_aspect_mentions))
    st.button(
        f"Xem {format_number(count)} đánh giá liên quan", key=f"{key}_open_evidence",
        disabled=count == 0, on_click=open_review_evidence,
        args=(criterion, criterion_label(kind, chosen)), width="stretch",
    )


def render_scope_counts(metrics: ScopeMetrics, *, key: str, subset: str = "", view: Optional[pd.DataFrame] = None) -> None:
    """Separate ratings, eligible text, successful predictions and opinion pairs.

    Pages place this reference block after their main content.
    """
    with st.container(key=f"{key}_scope_counts"):
        with st.expander("Đối chiếu số liệu trong bộ lọc"):
            if subset:
                st.caption(f"Phạm vi riêng của danh sách này · {subset}")
            st.caption(f"Đang xem {format_number(metrics.total)} đánh giá có số sao hợp lệ. "
                       f"Trong đó có {format_number(metrics.valid)} đánh giá đủ điều kiện phân tích nội dung.")
            st.caption(f"Biểu đồ cảm xúc chung dùng {format_number(metrics.overall)} đánh giá có nhãn. "
                       f"Tỷ lệ có ý tiêu cực dùng {format_number(metrics.scored)} đánh giá có nhãn chung hoặc ý kiến theo khía cạnh.")
            if view is not None and metrics.unfavorable:
                st.caption(f"{format_number(metrics.unfavorable)} đánh giá có ý tiêu cực. {signal_breakdown(metrics, view)}")
            st.caption(f"Mô hình khía cạnh đã xử lý {format_number(metrics.absa)} đánh giá. "
                       f"Có {format_number(metrics.with_opinions)} đánh giá chứa {format_number(metrics.pairs)} "
                       "cặp khía cạnh và cảm xúc. Mỗi hàng của biểu đồ tính phần trăm trên số đánh giá có ý kiến về khía cạnh đó.")
            st.caption("Điểm sao chung tính trên toàn bộ đánh giá đang xem. Bảng ngành hàng, bảng theo sàn và "
                       "thống kê từ khóa chỉ dùng đánh giá đủ điều kiện phân tích. Bộ lọc riêng của từng danh sách chỉ ảnh hưởng danh sách và tệp tải xuống tương ứng.")


def render_overall_chart(valid: pd.DataFrame, aspects: dict, metrics: ScopeMetrics, *, product: bool) -> None:
    if not metrics.overall:
        render_empty_state("Chưa có kết quả cảm xúc chung", "Chưa có đánh giá mang nhãn trong phạm vi này.")
        return
    from ui.presentation import format_number

    sentiments = sentiment_summary(valid)
    chart = charts.chart_sentiment_distribution if product else charts.chart_sentiment_donut
    key = "product_sentiments" if product else "overview_sentiments"
    charts.render_chart_card(
        "Cảm xúc từ nội dung",
        f"Trên {format_number(metrics.overall)} đánh giá có kết quả. Hỗn hợp (vừa khen vừa chê) được đếm riêng.",
        chart(sentiments, height=360),
        actions=lambda: render_evidence_actions(
            valid, aspects, key=key, kind="sentiment", options=LABEL_NAMES,
            counts={label: sentiments["Số lượng đánh giá"][name] for label, name in LABEL_NAMES.items()}),
    )


def render_keyword_chart(valid: pd.DataFrame, aspects: dict, summary: dict, *, key: str) -> None:
    coverage = summary.get("aspect_coverage", {})
    if not coverage or valid.empty:
        render_empty_state("Chưa có số liệu về nội dung", "Chưa có dữ liệu từ khóa trong phạm vi này.")
        return
    ordered = sorted(coverage, key=lambda name: -coverage[name]["reviews"])
    counts = pd.DataFrame([{"Khía cạnh": aspect_label_vn(name), "Số lượt nhắc": coverage[name]["reviews"]}
                           for name in ordered])
    charts.render_chart_card(
        "Nội dung được khách hàng nhắc tới",
        f"Số đánh giá có chứa từ khóa, trên {format_number(len(valid))} đánh giá hợp lệ. Gồm cả khen và chê.",
        charts.chart_aspect_frequency(counts, height=360),
        actions=lambda: render_evidence_actions(valid, aspects, key=key, kind="aspect",
                                                options={name: aspect_label_vn(name) for name in ordered},
                                                counts={name: coverage[name]["reviews"] for name in ordered}),
    )


def signal_breakdown(metrics: ScopeMetrics, view: Optional[pd.DataFrame] = None) -> str:
    """Explain how the "Có ý tiêu cực" count relates to the overall labels."""
    labels = overall_labels(valid_rows(view)) if view is not None else pd.Series(dtype=object)
    only_negative, mixed = int(labels.eq("negative").sum()), int(labels.eq("mixed").sum())
    rest = f"{format_number(metrics.aspect_only)} đánh giá không mang hai nhãn này nhưng vẫn chê ít nhất một khía cạnh"
    if only_negative + mixed + metrics.aspect_only == metrics.unfavorable:
        return (f"Gồm {format_number(only_negative)} đánh giá nhãn Tiêu cực, {format_number(mixed)} đánh giá nhãn Hỗn hợp "
                f"(vừa khen vừa chê) và {rest}.")
    return f"Trong đó có {rest}."


def render_signal_kpi(metrics: ScopeMetrics, *, key: str, view: pd.DataFrame) -> None:
    """The figure people act on, in one highlighted box with the way to read its reviews."""
    count = metrics.unfavorable
    with st.container(key=f"kpi_signal_{key}"):
        render_kpi("Có ý tiêu cực", format_number(count),
                   delta=f"{format_number(metrics.unfavorable_rate, 1)}% trên {format_number(metrics.scored)} đánh giá có kết quả"
                   if metrics.scored else "Chưa có dự đoán", tooltip=SIGNAL_HELP)
        st.button(f"Đọc {format_number(count)} đánh giá", key=f"{key}_open_unfavorable",
                  on_click=open_review_evidence, disabled=not count, width="stretch",
                  help=signal_breakdown(metrics, view) if count else None,
                  args=({"kind": "sentiment", "value": "unfavorable"}, criterion_label("sentiment", "unfavorable")))


def render_model_provenance(frame: pd.DataFrame) -> None:
    """Say plainly that results are predictions; keep model details in the help text."""
    info = model_provenance(frame)
    status = frame.get("absa_prediction_status", pd.Series("", index=frame.index))
    absa_ready = format_number(int(status.eq("predicted").sum()))
    bami_overall, bami_absa = info["overall_bamibert"], info["absa_bamibert"]
    if bami_overall or bami_absa:
        details = (f"Mô hình BamiBERT (bami_v1). Cảm xúc chung: {format_number(bami_overall)} đánh giá, "
                   f"{format_number(info['overall_changed'])} đánh giá đổi nhãn so với mô hình tiêu chuẩn. "
                   f"Cảm xúc theo khía cạnh: {format_number(bami_absa)} đánh giá, "
                   f"{format_number(info['absa_changed'])} đánh giá đổi kết quả.")
        source = "mô hình BamiBERT"
    elif info["overall_baseline"] or info["absa_baseline"]:
        details = (f"Mô hình TF-IDF + Logistic Regression. Cảm xúc chung: {format_number(info['overall_baseline'])} đánh giá. "
                   f"Cảm xúc theo khía cạnh: {absa_ready} đánh giá có kết quả.")
        source = "mô hình tiêu chuẩn"
    else:
        return
    st.caption(f"Cảm xúc do {source} tự động dự đoán từ nội dung. Hãy đọc nguyên văn trước khi kết luận.", help=details)


# ==============================================================================
# PHÂN HỆ 1: BÁO CÁO THỊ TRƯỜNG & TỔNG QUAN
# ==============================================================================

def hidden_ratings_note(frame: pd.DataFrame, applied: dict, shown: pd.DataFrame) -> tuple[str, str]:
    """Say how many ratings the default filter leaves out; the help text says what they change."""
    if not applied.get("valid_only", True):
        return "", ""
    everything = filter_reviews(frame, {**applied, "valid_only": False})
    hidden = len(everything) - len(shown)
    if hidden <= 0:
        return "", ""
    average = pd.to_numeric(everything["rating"], errors="coerce").mean()
    return (f"Điểm trung bình chưa tính {format_number(hidden)} đánh giá không đưa vào phân tích.",
            f"Gồm đánh giá chỉ chấm sao, bản trùng và spam. Tính cả các đánh giá đó, điểm trung bình là {format_number(average, 2)} / 5. "
            "Muốn xem chúng, mở Bộ lọc đánh giá, vào Bộ lọc nâng cao và bỏ chọn Chỉ xem đánh giá đủ nội dung phân tích.")


def render_overview_landscape(
    view: pd.DataFrame, valid: pd.DataFrame, aspects: dict, *, show_header: bool = True, ratings_note: tuple[str, str] = ("", ""),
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

    metrics = scope_metrics(view)
    predicted_count = metrics.overall
    avg_rating = metrics.mean_rating

    try:
        report_details, report_summary = cached_build_report(view, aspects)
        attention_counts = attention_summary(report_details)
    except Exception:
        logger.exception("Không thể tổng hợp dữ liệu báo cáo.")
        st.warning("Chưa tổng hợp được chỉ số chú ý và từ khóa. Hãy cập nhật dữ liệu rồi thử lại.")
        attention_counts = None
        report_summary = {}
        report_details = pd.DataFrame()

    with st.container(key="metrics_overview"):
        cols = st.columns(4)
    with cols[0]:
        render_kpi("Đánh giá đang xem", format_number(len(view)), delta="Theo bộ lọc hiện tại", tooltip="Số đánh giá sau khi áp dụng bộ lọc phía trên")
    with cols[1]:
        delta_type = "good" if avg_rating >= 4.2 else "bad" if avg_rating < 3.5 else "neutral"
        render_kpi("Điểm đánh giá trung bình", f"{format_number(avg_rating, 2)} / 5", delta="Trung bình số sao", delta_type=delta_type, tooltip="Trung bình số sao của các đánh giá đang xem")
    with cols[2]:
        render_signal_kpi(metrics, key="overview", view=view)
    with cols[3]:
        # The combined total is the headline of the summary below the charts.
        mismatch_count = attention_counts["mismatch_count"] if attention_counts is not None else None
        render_kpi("Số sao không khớp nội dung", format_number(mismatch_count) if mismatch_count is not None else "Chưa xác định", delta="Ví dụ: chấm 5 sao nhưng có lời chê" if mismatch_count is not None else "Chưa tạo được kết quả", delta_type="bad" if mismatch_count else "neutral", tooltip="Đánh giá 4–5 sao có cảm xúc Tiêu cực hoặc Hỗn hợp, hoặc 1–2 sao có cảm xúc Tích cực hoặc Hỗn hợp.")

    if ratings_note[0]:
        st.caption(ratings_note[0], help=ratings_note[1])

    with st.container(key="charts_overview"):
        c1, c2 = st.columns(2)
    with c1:
        render_overall_chart(valid, aspects, metrics, product=False)
    with c2:
        render_keyword_chart(valid, aspects, report_summary, key="overview_aspects")

    if attention_counts is not None:
        render_dynamic_executive_summary(view, valid, report_summary, report_details)

    with st.container(key="overview_monthly_trend"):
        trend = valid.dropna(subset=["created_at"]).copy() if "created_at" in valid else pd.DataFrame()
        if not trend.empty:
            trend["sentiment"] = overall_labels(trend).map(LABEL_NAMES)
            trend = trend.dropna(subset=["sentiment"])
            trend["tháng"] = local_timestamps(trend["created_at"]).dt.strftime("%Y-%m")
            chart_data = pd.crosstab(trend["tháng"], trend["sentiment"]).reindex(
                columns=list(LABEL_NAMES.values()), fill_value=0)
            if not chart_data.empty:
                fig_trend = charts.chart_sentiment_trend(chart_data)
                charts.render_chart_card(
                    "Cảm xúc theo thời gian", "Theo tháng đánh giá; chỉ tính phản hồi có ngày và kết quả cảm xúc.", fig_trend,
                    actions=lambda: render_evidence_actions(valid, aspects, key="overview_months", kind="month", options={month: criterion_label("month", month) for month in reversed(chart_data.index)}, counts=chart_data.sum(axis=1).to_dict()),
                )
            else:
                render_empty_state("Chưa có xu hướng cảm xúc", "Các đánh giá có ngày trong phạm vi này chưa có kết quả cảm xúc.")
        else:
            st.info("Chưa có ngày đánh giá để thể hiện xu hướng theo thời gian.")

    render_scope_counts(metrics, key="overview", view=view)
    with st.expander("Thông tin dữ liệu đang xem"):
        if len(valid) == len(view):
            st.caption(f"Cả {format_number(len(view))} đánh giá đang xem đều đủ nội dung để phân tích.")
        else:
            st.caption(f"{format_number(len(valid))} trong {format_number(len(view))} đánh giá đang xem đủ nội dung để phân tích.")
        status_counts = reporting_status(view).value_counts()
        status_counts.index = [status_label_vn(value) for value in status_counts.index]
        status_counts = status_counts.groupby(level=0).sum()
        if len(status_counts) > 1 or int(status_counts.sum()) != len(view):
            fig_health = charts.chart_data_health(status_counts)
            charts.render_chart_card(
                "Trạng thái đánh giá đang xem", "Chỉ tính trong phạm vi bộ lọc hiện tại.", fig_health,
                actions=lambda: render_evidence_actions(view, aspects, key="overview_status", kind="status", options={str(status): str(status) for status in status_counts.index}),
            )
        elif not status_counts.empty:
            if len(valid) != len(view):
                st.caption(f"Tất cả đều ở trạng thái: {status_counts.index[0]}.")
            render_evidence_actions(view, aspects, key="overview_status", kind="status", options={str(status): str(status) for status in status_counts.index})
        with st.expander("Độ tin cậy mô hình cảm xúc"):
            missing = len(valid) - predicted_count
            st.caption(f"Mô hình đã dự đoán cảm xúc cho {format_number(predicted_count)}/{format_number(len(valid))} đánh giá."
                       + (f" {format_number(missing)} đánh giá chưa có kết quả nên không được tính vào tỷ lệ." if missing else ""))
            if attention_counts is not None:
                st.caption(f"{format_number(attention_counts['mismatch_count'])} đánh giá có số sao không khớp nội dung, trong đó {format_number(attention_counts['overlap_count'])} đánh giá cũng có ý tiêu cực. Danh sách nên xem trước chỉ tính mỗi đánh giá một lần.")


def render_overview_category(view: pd.DataFrame, valid: pd.DataFrame) -> None:
    from ui.presentation import format_number

    if "category" not in valid.columns or valid.empty:
        render_empty_state("Chưa có thông tin ngành hàng", "Chưa có đánh giá hợp lệ kèm thông tin ngành hàng trong bộ lọc này.")
        return

    cat_summary = category_summary(valid)
    top_categories = cat_summary["category"].head(12)
    options = {name: name for name in cat_summary["category"]}

    def category_actions():
        saved = st.session_state.setdefault("evidence_choices", {})
        selected = saved.get("category_volume")
        chosen = st.selectbox("Chọn ngành để đọc đánh giá", list(options), key="category_volume_evidence_choice",
                              index=list(options).index(selected) if selected in options else 0)
        saved["category_volume"] = chosen
        row = cat_summary.loc[cat_summary["category"].eq(chosen)].iloc[0]
        volume_col, signal_col = st.columns(2)
        for col, kind, count, label, key in (
            (volume_col, "category", row["total_reviews"], "hợp lệ", "category_volume"),
            (signal_col, "category_unfavorable", row["unfavorable"], "có ý tiêu cực", "category_signal"),
        ):
            col.button(f"Đọc {format_number(count)} đánh giá {label}", key=f"{key}_open_evidence",
                       disabled=not count, on_click=open_review_evidence, width="stretch",
                       args=({"kind": kind, "value": chosen}, criterion_label(kind, chosen)))

    category_data = cat_summary.loc[cat_summary["category"].isin(top_categories)].rename(columns={"low_rating_pct": "negative_rate"})
    charts.render_chart_card(
        "Điểm trung bình và số đánh giá theo ngành hàng",
        f"{len(top_categories)}/{len(cat_summary)} ngành có nhiều đánh giá nhất, xếp từ nhiều đến ít. "
        "Vị trí chấm là điểm sao trung bình; chấm càng to, tỷ lệ 1–2 sao càng cao. "
        "Đường chấm là mốc tham khảo 4 sao. Bảng dưới có đủ các ngành.",
        charts.chart_category_dots(category_data), actions=category_actions,
    )

    st.markdown("##### Bảng chỉ số chi tiết từng ngành hàng")

    render_category_table(cat_summary, key="overview_categories_csv")


def render_category_table(summary: pd.DataFrame, *, key: str) -> None:
    category_display = category_table(summary)
    formats = {column: format_number for column in ("Đánh giá hợp lệ", "Đánh giá 1–2 sao", "Lượt thích", "Có kết quả", "Có ý tiêu cực") if column in category_display}
    formats.update({"Điểm trung bình": lambda value: f"{format_number(value, 2)} / 5",
                    "Tỷ lệ đánh giá 1–2 sao": lambda value: f"{format_number(value, 1)}%",
                    "Tỷ lệ có ý tiêu cực (%)": lambda value: f"{format_number(value, 1)}%" if pd.notna(value) else "—"})
    styled = category_display.style.format(formats).map(
        lambda value: f"background-color: rgba(36,84,214,{0.04 + float(value) / 100 * 0.16:.3f}); color: #142b4b",
        subset=["Tỷ lệ đánh giá 1–2 sao"],
    )
    st.dataframe(styled, width="stretch", hide_index=True)
    st.caption(SIGNAL_HELP)
    download_category_table(category_display, key=key)


def category_table(summary: pd.DataFrame) -> pd.DataFrame:
    return summary.rename(columns={
        "category": "Ngành hàng", "total_reviews": "Đánh giá hợp lệ", "avg_rating": "Điểm trung bình",
        "low_rating": "Đánh giá 1–2 sao", "low_rating_pct": "Tỷ lệ đánh giá 1–2 sao", "total_likes": "Lượt thích",
        "scored": "Có kết quả", "unfavorable": "Có ý tiêu cực", "unfavorable_rate": "Tỷ lệ có ý tiêu cực (%)",
    })


def download_category_table(table: pd.DataFrame, *, key: str) -> None:
    st.download_button("Tải bảng ngành hàng (.csv)", spreadsheet_safe(table).to_csv(index=False, float_format="%.6f").encode("utf-8-sig"),
                       "chi_so_nganh_hang.csv", "text/csv", key=key, on_click="ignore")


def _render_platform_comparison(valid: pd.DataFrame) -> None:
    """Compare marketplaces only when the scope holds at least two of them."""
    plat_counts = valid["platform"].value_counts()
    plat_rating = valid.groupby("platform")["rating"].mean().round(2)
    c1, c2 = st.columns(2)
    with c1:
        charts.render_chart_card(
            "Tỷ lệ đánh giá hợp lệ theo sàn", "Tính trên các đánh giá đủ điều kiện phân tích trong bộ lọc.",
            charts.chart_platform_pie(plat_counts.rename(index=platform_label_vn)),
            actions=lambda: render_evidence_actions(valid, {}, key="platform_volume", kind="platform", options={str(platform): platform_label_vn(platform) for platform in plat_counts.index}),
        )
    with c2:
        charts.render_chart_card(
            "Điểm đánh giá trung bình theo sàn", "Trung bình số sao của các đánh giá hợp lệ đang xem. Đường chấm là mốc tham khảo 4 sao.",
            charts.chart_rating_dots(plat_rating.rename(index=platform_label_vn)),
            actions=lambda: render_evidence_actions(valid, {}, key="platform_rating", kind="platform", options={str(platform): platform_label_vn(platform) for platform in plat_rating.index}),
        )


def render_overview_platform(view: pd.DataFrame, valid: pd.DataFrame) -> None:
    from ui.presentation import format_number

    if "platform" not in valid.columns or valid.empty:
        render_empty_state("Chưa có thông tin sàn", "Chưa có đánh giá hợp lệ kèm thông tin sàn trong bộ lọc này.")
        return

    names = valid["platform"].dropna().map(platform_label_vn).unique()
    if len(names) < 2:
        only = f" chỉ có đánh giá từ {names[0]}" if len(names) else " chưa ghi nhận tên sàn"
        st.info(f"Phạm vi đang xem{only} nên chưa đủ dữ liệu để so sánh giữa các sàn. "
                "Biểu đồ so sánh sẽ hiện khi phạm vi này có đánh giá từ ít nhất hai sàn.")
    else:
        _render_platform_comparison(valid)

    st.markdown("##### Bảng số liệu theo sàn")
    plat_table = (
        valid.groupby("platform")
        .agg(
            total=("rating", "size"),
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
    platform_display["Sàn"] = platform_display["Sàn"].map(platform_label_vn)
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
    view: pd.DataFrame, aspects: dict, *, show_header: bool = True, ratings_note: tuple[str, str] = ("", ""),
) -> None:
    from html import escape
    from ui.presentation import display_review_table, format_number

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

    metrics = scope_metrics(selected)
    p_avg = metrics.mean_rating
    category_path = str(cat_val).strip() or "Chưa phân loại"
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
            + (f'<p class="product-meta">Đánh giá được thích nhiều nhất có {format_number(max_likes)} lượt thích</p>' if max_likes else "") +
            '</div><div class="product-rating-summary">'
            '<span class="product-rating-label">Điểm đánh giá trung bình</span>'
            f'<div class="product-rating-value">{format_number(p_avg, 2)}<span> / 5</span></div>'
            f'<div class="product-rating-histogram" aria-label="Phân bố số sao">{histogram}</div>'
            '</div></div>', unsafe_allow_html=True,
        )

    with st.container(key="metrics_product"):
        cols = st.columns(2)
    with cols[0]:
        render_kpi("Đánh giá đang xem", format_number(len(selected)), delta="Đều đủ nội dung để phân tích" if len(valid) == len(selected) else f"{format_number(len(valid))} đánh giá đủ nội dung để phân tích", tooltip="Số đánh giá sản phẩm trong bộ lọc hiện tại")
    with cols[1]:
        render_signal_kpi(metrics, key="product", view=view)

    if ratings_note[0]:
        st.caption(ratings_note[0], help=ratings_note[1])
    with st.container(key="charts_product"):
        c1, c2 = st.columns(2)
    with c1:
        render_overall_chart(valid, aspects, metrics, product=True)
    with c2:
        _, summary = cached_build_report(selected, aspects)
        render_keyword_chart(valid, aspects, summary, key="product_aspects")

    render_absa_matrix(valid, aspects)

    st.markdown("##### Đọc đánh giá của sản phẩm")
    prod_reviews = selected.copy()
    if 'sentiment_status' in selected and selected['sentiment_status'].eq('needs_review').any():
        from ui.review_decisions import SESSION, with_session_decisions
        prod_reviews = with_session_decisions(selected, st.session_state.get(SESSION, {}))
    columns = ["created_at", "reviewer_name", "rating", "sentiment_display", "sentiment_source",
               "session_assessment", "absa_sentiment_display", "absa_prediction_source",
               "like_count", "comment_text_raw"]
    if 'routing_reason_vn' in prod_reviews and prod_reviews['routing_reason_vn'].fillna('').ne('').any():
        columns.append('routing_reason_vn')
    display_cols = [c for c in columns if c in prod_reviews.columns]
    visible_reviews = render_review_browser(prod_reviews, display_cols, key="product_reviews")
    if not visible_reviews.empty:
        st.download_button(
            "Tải đánh giá của sản phẩm", listing_csv(visible_reviews, display_cols),
            "danh_gia_san_pham.csv", "text/csv", key="download_product_reviews", on_click="ignore",
            help="Tệp chứa toàn bộ đánh giá của sản phẩm sau các bộ lọc, gồm tất cả các trang.",
        )


def render_absa_matrix(view: pd.DataFrame, aspects: dict) -> None:
    render_aspect_sentiments(view, key="product_absa")


# Shared without copying, so callers must filter it into a new table.
@st.cache_resource(show_spinner="Đang gom các cụm từ…", ttl=300, max_entries=2)
def _all_aspect_candidates(reviews: pd.DataFrame, aspects: dict) -> pd.DataFrame:
    """Every phrase with its review count; the page filters it by frequency."""
    return discover_aspect_candidates(reviews, aspects, min_frequency=1)


def aspect_candidates(reviews: pd.DataFrame, aspects: dict, min_frequency: int) -> pd.DataFrame:
    columns = ["review_id", "platform", "product_id", "product_name", "rating", "comment_text_raw",
               "comment_text_clean", "comment_text_segmented", "is_valid_for_analysis"]
    found = _all_aspect_candidates(reviews[[column for column in columns if column in reviews]], aspects)
    return found.loc[found["review_count"].ge(min_frequency)]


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
        candidates = aspect_candidates(discovery_view, aspects, min_frequency)
        if ASPECT_CANDIDATES_IGNORED_PATH.exists():
            ignored_values = json.loads(ASPECT_CANDIDATES_IGNORED_PATH.read_text(encoding="utf-8"))
            if not isinstance(ignored_values, list):
                raise ValueError("Tệp lưu các cụm từ đã bỏ qua phải chứa một danh sách JSON.")
            ignored = {normalize_phrase(value) for value in ignored_values}
        else:
            ignored = set()
    except (OSError, ValueError) as error:
        logger.exception("Không thể tạo danh sách từ khóa gợi ý.")
        st.error(reader_message(error, "Chưa tạo được danh sách từ khóa gợi ý. Hãy thử lại; nếu vẫn lỗi, xem nhật ký máy chủ."))
        return

    if not candidates.empty:
        candidates = candidates[
            ~candidates["keyword"].map(normalize_phrase).isin(ignored)
        ].reset_index(drop=True)
    if candidates.empty:
        st.info("Chưa có cụm từ phù hợp. Hãy mở rộng bộ lọc hoặc giảm số đánh giá tối thiểu.")
        return

    st.markdown("#### Cụm từ đang chờ duyệt")
    wanted = st.text_input("Tìm cụm từ", key="aspect_candidate_search", placeholder="Ví dụ: màn hình, gói hàng…")
    total = len(candidates)
    if wanted.strip():
        candidates = candidates.loc[search_mask(candidates["keyword"], wanted)].reset_index(drop=True)
        if candidates.empty:
            st.info("Không có cụm từ nào khớp. Hãy đổi từ cần tìm hoặc giảm số đánh giá tối thiểu.")
            return
    matched = len(candidates)
    candidates = candidates.head(KEYWORD_CHOICES_SHOWN)
    st.caption(f"Có {format_number(total)} cụm từ"
               + (f", {format_number(matched)} cụm khớp từ cần tìm" if wanted.strip() else "") + ". "
               + (f"Ô chọn bên dưới có {format_number(len(candidates))} cụm được nhắc nhiều nhất; dùng ô tìm để thấy các cụm khác."
                  if matched > len(candidates) else "Ô chọn bên dưới có đủ các cụm này."))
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

    aspect_options = ["-- Chọn khía cạnh --", *aspects.keys(), "__new_aspect__"]
    selected_aspect = searchable_selectbox(
        "Gán cụm từ vào khía cạnh:",
        aspect_options,
        key="aspect_target",
        format_func=lambda value: (
            "Tạo khía cạnh mới..." if value == "__new_aspect__"
            else aspect_label_vn(value) if value != "-- Chọn khía cạnh --"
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
        if selected_aspect == "-- Chọn khía cạnh --":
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
                logger.exception("Không thể thêm từ khóa vào từ điển.")
                st.error(reader_message(error, "Chưa thêm được từ khóa vào từ điển. Hãy thử lại; nếu vẫn lỗi, xem nhật ký máy chủ."))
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
        except OSError:
            logger.exception("Không thể lưu cụm từ đã bỏ qua.")
            st.error("Chưa lưu được cụm từ đã bỏ qua. Hãy thử lại; nếu vẫn lỗi, xem nhật ký máy chủ.")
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
        "Cần người nhận định": "Giao hàng sớm, còn lúc sử dụng thì…",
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
                                            "is_valid_for_text_analysis": not processed.get("is_spam")}])
                    sample = _classify_dashboard_reviews(sample)
                    answers = bamibert.typed_answers(sample)
                    if answers is not None:
                        sample = apply_overall(sample, prepared=answers)
                    predicted = attach_absa_predictions(sample, bamibert=answers).iloc[0]
                st.session_state["simulator_result"] = (text, predicted.to_dict())
            except Exception:
                logger.exception("Không thể phân tích nhận xét.")
                st.error("Chưa tải được mô hình. Nhấn Cập nhật dữ liệu rồi thử lại.")
    result = st.session_state.get("simulator_result")
    if result and result[0] == text:
        row = result[1]
        if likely_foreign(text):
            st.warning(FOREIGN_TEXT_NOTICE)
        if row.get("sentiment_predicted"):
            deeper = row.get("sentiment_source") == "trained_bamibert"
            render_kpi("Cảm xúc dự đoán", row["sentiment_display"],
                       delta="Mô hình BamiBERT" if deeper else "Mô hình tiêu chuẩn")
            if st.session_state.get(bamibert.TOGGLE) and not deeper:
                st.caption("Kết quả này do mô hình tiêu chuẩn đoán: câu được phân tích lúc chưa bật BamiBERT, "
                           "hoặc BamiBERT chưa trả lời kịp. Nhấn phân tích lại để thử BamiBERT.")
        elif row.get('sentiment_status') in ('needs_review', 'excluded'):
            from ui.review_decisions import render_assessment
            render_assessment(row, simulator=True)
            if row['sentiment_status'] == 'excluded':
                return
        else:
            st.info("Chưa thể dự đoán: nội dung rác, quá ít thông tin hoặc ngoài vốn từ của mô hình.")
        st.markdown("##### Cảm xúc theo từng khía cạnh")
        from ui.trained_absa import SENTIMENT_NAMES
        from src.modeling.absa_data import ASPECTS
        pairs = [{"Khía cạnh": aspect_label_vn(a), "Cảm xúc dự đoán": SENTIMENT_NAMES[row[f"pred_{a}_sentiment"]]}
                 for a in ASPECTS if row.get(f"pred_{a}_sentiment") in SENTIMENT_NAMES]
        if pairs:
            st.dataframe(pd.DataFrame(pairs), hide_index=True, width="stretch")
            if row.get('review_evidence_json'):
                st.caption('Chỉ hiển thị các ý có bằng chứng rõ theo quy tắc. Cảm xúc chung vẫn để trống.')
            else:
                st.caption("Do mô hình riêng cho từng khía cạnh dự đoán, tách với cảm xúc chung ở trên.")
        else:
            st.info(row.get("absa_sentiment_display", "Chưa có dự đoán theo khía cạnh."))
        with st.expander("Lượt nhắc tham khảo · từ khóa"):
            mentions = build_aspect_mentions(row.get("comment_text_clean") or text, aspects)
            if mentions:
                st.dataframe(pd.DataFrame([{"Khía cạnh": aspect_label_vn(x["aspect"]), "Từ khóa": x["matched_keywords"]} for x in mentions]), hide_index=True, width="stretch")
            else:
                st.caption("Chưa tìm thấy khía cạnh.")
            st.caption("Từ khóa chỉ cho biết khía cạnh được nhắc tới, không cho biết khen hay chê.")


# ==========================================
# PHÂN HỆ 3: CẢNH BÁO RỦI RO & KHÁCH HÀNG
# ==========================================

def render_risk_attention(
    view: pd.DataFrame, aspects: dict, *, show_header: bool = True
) -> None:
    from ui.presentation import format_number
    from ui.review_workflow import review_text
    from ui.reporting import CONTRADICTION_CODES

    if show_header:
        render_page_header(
            title="Đánh giá nên xem trước",
            description="Những đánh giá có lời chê, hoặc có số sao không khớp với nội dung khách viết.",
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
        review_text(row) for row in attention.reindex(columns=["comment_text_raw", "comment_text", "text"]).to_dict("records")
    ]
    flags = review_signals(attention)
    unfavorable = flags["unfavorable"]
    attention["unfavorable_source"] = flags["unfavorable_source"]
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
        overlap = int((unfavorable & mismatch).sum())
        negatives, mismatches = int(unfavorable.sum()), int(mismatch.sum())
        with st.expander("Các nhóm này nghĩa là gì và cộng lại ra sao?"):
            st.markdown("- **Có ý tiêu cực:** mô hình đoán khách chê, hoặc vừa khen vừa chê, ở nội dung chung hay ở ít nhất một khía cạnh.\n"
                        "- **Số sao khác nội dung:** khách chấm nhiều sao nhưng viết lời chê, hoặc chấm ít sao nhưng viết lời khen.\n"
                        "- **Nhiều lượt thích:** các đánh giá cần chú ý có từ 5 lượt thích trở lên.")
            if overlap and len(attention) == negatives + mismatches - overlap:
                st.markdown(f"{format_number(overlap)} đánh giá thuộc cả hai nhóm Có ý tiêu cực và Số sao khác nội dung nhưng chỉ đếm một lần: "
                            f"{format_number(negatives)} + {format_number(mismatches)} − {format_number(overlap)} = {format_number(len(attention))}.")
    st.session_state["attention_signal_view"] = sig_choice
    attention = attention.loc[tab_masks[sig_choice]].copy()
    # Presentation order only: keep the selected population and exported values.
    sort_columns = [column for column in ("like_count", "created_at") if column in attention]
    if sort_columns:
        attention = attention.sort_values(
            sort_columns, ascending=False, kind="stable", na_position="last",
            key=lambda column: pd.to_numeric(column, errors="coerce") if column.name == "like_count" else local_timestamps(column),
        )

    if attention.empty:
        render_empty_state("Chưa có đánh giá cần xem trước", "Không có đánh giá đáp ứng lý do đã chọn trong phạm vi hiện tại.")
        return

    columns = ["loai_tin_hieu", "unfavorable_source", "sentiment_display", "sentiment_source",
               "absa_sentiment_display", "absa_prediction_source", "created_at", "platform",
               "category", "product_name", "reviewer_name", "rating", "like_count", "comment_text_raw"]
    attention_columns = [column for column in columns if column in attention]
    visible_reviews = render_review_browser(attention, attention_columns, key="attention_reviews")
    if not visible_reviews.empty:
        st.download_button(
            "Tải danh sách đang xem",
            listing_csv(visible_reviews, attention_columns),
            "danh_sach_danh_gia_can_chu_y.csv",
            "text/csv", on_click="ignore",
            help="Tệp bảng tính (.csv) chứa toàn bộ đánh giá sau bộ lọc chung, tab lý do và tình trạng theo dõi, gồm tất cả các trang.",
        )


def _render_alert_cards(alerts: list, first: int) -> None:
    """One row of suggestion cards; ``first`` keeps button keys unique on the page."""
    for offset, (column, (level, title, message, criterion, count)) in enumerate(zip(st.columns(len(alerts)), alerts)):
        index = first + offset
        tone = "info" if level == "Thông tin" else "med" if level == "Trung bình" else "high"
        label = "Điểm đáng chú ý" if level == "Thông tin" else "Cần đối chiếu" if level == "Trung bình" else "Nên xem trước"
        category_attr = f' title="{escape(criterion["value"], quote=True)}"' if criterion["kind"] == "category_unfavorable" else ""
        with column:
            with st.container(border=True, key=f"attention_action_{index}"):
                st.markdown(
                    f'<div class="attention-action attention-action-{tone}">'
                    f'<span class="attention-action-label">{label}</span>'
                    f'<h3 class="attention-action-title">{escape(title)}</h3>'
                    f'<p class="attention-action-message"{category_attr}>{escape(message)}</p>'
                    '</div>', unsafe_allow_html=True,
                )
                st.button(
                    f"Đọc {format_number(count)} đánh giá liên quan", key=f"alert_{index}_evidence",
                    disabled=count == 0, on_click=open_review_evidence,
                    args=(criterion, title), width="stretch",
                )


def render_risk_alerts(view: pd.DataFrame, aspects: dict) -> None:
    from ui.presentation import format_number

    st.markdown("### Việc nên làm")
    valid = valid_rows(view)
    if valid.empty:
        render_empty_state("Chưa có dữ liệu", "Không có đánh giá hợp lệ để tạo gợi ý kiểm tra.")
        return

    details, summary = cached_build_report(valid, aspects)
    metrics = scope_metrics(view)
    signals = review_signals(valid)
    scored = metrics.scored
    negative_rate = metrics.unfavorable_rate
    alerts = []

    if negative_rate is not None and negative_rate >= NEGATIVE_ALERT_PERCENT:
        alerts.append(("Cao", "Tỷ lệ phản hồi có ý tiêu cực cao", f"Có {format_number(negative_rate, 1)}% trong {format_number(scored)} đánh giá có kết quả mang ý tiêu cực, từ mức nhắc {NEGATIVE_ALERT_PERCENT}% trở lên.", {"kind": "sentiment", "value": "unfavorable"}, metrics.unfavorable))
    mismatch_count = attention_summary(details)["mismatch_count"]
    if mismatch_count > 0:
        alerts.append(("Trung bình", "Số sao có dấu hiệu khác nội dung", f"Có {format_number(mismatch_count)} đánh giá có số sao khác cảm xúc mô hình dự đoán. Hãy đọc nguyên văn trước khi kết luận.", {"kind": "mismatch"}, mismatch_count))

    coverage = summary["aspect_coverage"]
    if coverage and any(item["reviews"] > 0 for item in coverage.values()):
        top_aspect = max(coverage, key=lambda name: coverage[name]["reviews"])
        alerts.append(("Thông tin", "Nội dung được nhắc nhiều nhất", f"“{aspect_label_vn(top_aspect)}” xuất hiện trong {format_number(coverage[top_aspect]['reviews'])} đánh giá hợp lệ ({format_number(coverage[top_aspect]['rate_percent'], 1)}%). Gồm cả lời khen lẫn lời chê.", {"kind": "aspect", "value": top_aspect}, coverage[top_aspect]["reviews"]))

    # Naming a "worst" category needs at least one other category to compare with.
    if "category" in valid.columns and valid["category"].nunique() > 1:
        worst = highest_signal_category(valid)
        if worst is not None and worst["unfavorable_rate"] >= NEGATIVE_ALERT_PERCENT:
            message = (f"{worst.name} có {format_number(worst['unfavorable'])}/{format_number(worst['scored'])} "
                       f"đánh giá có ý tiêu cực ({format_number(worst['unfavorable_rate'], 1)}%), "
                       f"so với {format_number(negative_rate, 1)}% của mọi ngành đang xem.")
            alerts.append(("Cao", "Ngành hàng nên đọc đánh giá trước", message,
                           {"kind": "category_unfavorable", "value": str(worst.name)}, int(worst["unfavorable"])))

    if "like_count" in valid.columns:
        high_like_neg = valid[signals["unfavorable"] & (pd.to_numeric(valid["like_count"], errors="coerce") >= 5)]
        if not high_like_neg.empty:
            alerts.append(("Cao", "Phản hồi có ý tiêu cực, nhiều lượt thích", f"Có {format_number(len(high_like_neg))} phản hồi có ý tiêu cực nhận từ 5 lượt thích trở lên. Nhiều người đọc đồng tình với các phản hồi này.", {"kind": "liked_unfavorable"}, len(high_like_neg)))

    # The list of reviews is what people came for, so only one row stays above it.
    alerts.sort(key=lambda alert: ("Cao", "Trung bình", "Thông tin").index(alert[0]))
    shown, more = alerts[:3], alerts[3:]
    if not alerts:
        render_empty_state("Chưa có gợi ý cần kiểm tra", "Các đánh giá đang xem chưa đạt ngưỡng cảnh báo mặc định. Bạn vẫn có thể đọc các nhận xét bên dưới.")
    else:
        with st.container(key="attention_actions"):
            _render_alert_cards(shown, 0)
    with st.expander(f"Xem thêm {len(more)} gợi ý và cách kiểm tra" if more else "Cách kiểm tra tiếp theo"):
        if more:
            with st.container(key="attention_more_actions"):
                _render_alert_cards(more, len(shown))
        st.markdown(
            "Đọc nguyên văn, đối chiếu theo sản phẩm và xác nhận nguyên nhân trước khi thay đổi cách đóng gói, vận chuyển hoặc chăm sóc khách hàng.\n\n"
            f"**Mức nhắc {NEGATIVE_ALERT_PERCENT}%** là mức nhóm đề tài tự chọn để gợi ý thứ tự đọc, dùng chung cho toàn bộ đánh giá và cho từng ngành hàng. "
            "Đây không phải tiêu chuẩn của ngành. Ngành có ít đánh giá thì tỷ lệ dễ dao động, nên hãy xem cả số lượng.")


def render_risk_explorer(view: pd.DataFrame, *, show_header: bool = True) -> None:
    from ui.presentation import format_number, status_label_vn
    from ui.review_workflow import review_browser_layout, review_browser_layout_targets
    from ui.review_decisions import SESSION, with_session_decisions

    if 'sentiment_status' in view:
        view = view.copy()
        if 'filter_status' in view:
            view['filter_status'] = reporting_status(view)
        if view['sentiment_status'].eq('needs_review').any():
            view = with_session_decisions(view, st.session_state.get(SESSION, {}))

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
            statuses = []
            if len(status_options) > 1:
                quality_target, followup_target, size_target = st.columns([1.4, 1.2, 0.8], vertical_alignment="bottom")
                statuses = quality_target.multiselect(
                    "Chất lượng dữ liệu", status_options, key="risk_review_statuses",
                    format_func=status_label_vn, placeholder="Tất cả chất lượng",
                )
            else:
                followup_target, size_target = st.columns([1.2, 0.8], vertical_alignment="bottom")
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
    if search and search.strip():
        table = table[search_mask(table["comment_text_raw"], search)]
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
            key=local_timestamps,
        )

    columns = ["sentiment_display", "sentiment_source", "session_assessment", "absa_sentiment_display",
               "absa_prediction_source", "created_at", "platform", "category", "product_name",
               "reviewer_name", "rating", "like_count", "filter_status", "comment_text_raw"]
    if 'routing_reason_vn' in table and table['routing_reason_vn'].fillna('').ne('').any():
        columns.append('routing_reason_vn')
    visible_columns = [column for column in columns if column in table]
    results_count = st.empty()
    if table.empty:
        st.info("Không tìm thấy nhận xét phù hợp. Hãy đổi từ khóa hoặc bỏ bớt điều kiện lọc.")
    with review_browser_layout(followup=followup_target, size=size_target, empty_notice_rendered=table.empty):
        visible_reviews = render_review_browser(table, visible_columns, key="all_reviews")
    results_count.caption(f"Tìm thấy **{format_number(len(visible_reviews))}** đánh giá phù hợp")
    if not visible_reviews.empty:
        with st.container(key="all_reviews_export"):
            st.download_button(
                "Tải danh sách đang xem",
                listing_csv(visible_reviews, visible_columns),
                "ket_qua_tra_cuu_danh_gia.csv",
                "text/csv", on_click="ignore",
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
        description="Huấn luyện, kiểm thử và chọn mô hình đoán cảm xúc chung của mỗi nhận xét.",
    )
    st.info("Trang này dành cho cảm xúc chung của cả nhận xét. Mô hình cảm xúc theo từng khía cạnh nằm ở Công cụ quản trị, mục Huấn luyện ABSA.")
    try:
        experiment = _selected_training_experiment()
    except (OSError, ValueError, KeyError) as exc:
        logger.exception("Không đọc được bộ huấn luyện đã chọn.")
        st.error("Chưa đọc được bộ huấn luyện đã chọn. " + reader_message(exc, "Chi tiết nằm trong nhật ký máy chủ."))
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
        ["Huấn luyện mô hình", "Tập kiểm thử", "Chọn mô hình đang dùng"],
        horizontal=True,
        key="sentiment_model_workflow",
    )
    if workflow == "Chọn mô hình đang dùng":
        from ui.sentiment_models import render_sentiment_models

        render_sentiment_models(
            root=ROOT, server=os.getenv("SQLSERVER_SERVER") or "localhost",
            database=os.getenv("SQLSERVER_DATABASE") or DEFAULT_DATABASE_NAME,
            candidate=st.session_state.get("sentiment_training_candidate"),
        )
        return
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
    st.markdown("##### Huấn luyện từ nhãn đã xác nhận" if confirmed else
                "##### Huấn luyện từ bộ CSV đã chọn" if experiment else "##### Huấn luyện từ nhãn thủ công")
    if confirmed:
        st.caption("training_data.csv · SQL Server dùng chung")
    elif experiment:
        st.caption("Dữ liệu huấn luyện: reviews_clean_ai_provisional_4237.csv · bản lưu trong dự án, nhãn có AI hỗ trợ.")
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
        st.info("Chưa có nhãn thủ công. Hãy vào Công cụ quản trị, mục Gán nhãn, trước khi huấn luyện.")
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
        logger.exception("Không thể chuẩn bị dữ liệu huấn luyện.")
        st.error("Chưa chuẩn bị được dữ liệu huấn luyện. " + reader_message(exc, "Chi tiết nằm trong nhật ký máy chủ."))
        return

    counts = data["label"].value_counts().reindex(LABELS, fill_value=0)
    st.caption(
        f"Nguồn huấn luyện: {format_number(audit_summary['training_samples'])} mẫu {'nhãn đã xác nhận thủ công' if confirmed else 'nhãn AI hỗ trợ' if experiment else 'gán nhãn thủ công hợp lệ'} · "
        f"{format_number(audit_summary['audit_issue_rows'])} dòng cần lưu ý sau rà soát"
    )
    if experiment:
        st.download_button("Tải dữ liệu huấn luyện đang dùng (.csv)", training_path.read_bytes(),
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
        st.caption("Dữ liệu có nhiều nhãn Tích cực hơn hẳn hai nhãn còn lại. Hãy xem kết quả của từng nhãn, đừng chỉ nhìn độ chính xác chung.")
    if confirmed:
        st.caption("Dữ liệu huấn luyện và dữ liệu kiểm thử được lưu riêng. Dữ liệu kiểm thử chỉ dùng để chấm điểm.")
    elif experiment:
        st.info("Chỉ số bên dưới được ước lượng trên chính dữ liệu huấn luyện, nhãn có AI hỗ trợ. Điểm trên dữ liệu chưa từng học nằm ở Tập kiểm thử.")
    elif audit_summary.get("independent_test_available") is False:
        st.info(
            "Chưa có tập kiểm thử độc lập đủ điều kiện. Các chỉ số dưới đây là ước lượng phát triển "
            "từ kiểm định chéo lặp có cân đối tỷ lệ các lớp; chưa chứng minh kết quả trên sản phẩm mới."
        )

    with st.expander("Cấu hình huấn luyện"):
        # A previous session may still carry the old two-fold lower bound.
        # Normalize it before Streamlit instantiates the updated slider so a
        # live browser session does not fail during the rerun.
        if int(st.session_state.get("training_cv_splits", 5)) < 3:
            st.session_state["training_cv_splits"] = 3
        c1, c2 = st.columns(2)
        with c1:
            n_splits = st.slider(
                "Số phần chia khi kiểm định chéo",
                min_value=3,
                max_value=5,
                value=5,
                step=1,
                key="training_cv_splits",
                help="Ít nhất 3 phần chia để mỗi vòng ngoài còn đủ mẫu cho vòng trong.",
            )
        with c2:
            n_repeats = st.slider(
                "Số lần lặp kiểm định chéo",
                min_value=1,
                max_value=5,
                value=3,
                step=1,
                key="training_cv_repeats",
            )

    training_ready = bool(counts.ge(3).all())
    if not training_ready:
        st.info("Cần bổ sung ít nhất 3 mẫu thủ công ở mỗi lớp Tích cực, Tiêu cực, Hỗn hợp trước khi huấn luyện. Đây chỉ là mức tối thiểu để chạy kiểm định, chưa bảo đảm đủ dữ liệu.")
    notice = st.session_state.pop("sentiment_training_notice", None)
    if notice:
        getattr(st, notice[0])(notice[1])
    st.button("Đánh giá và huấn luyện mô hình tốt nhất", type="primary", key="train_sentiment",
              disabled=not training_ready or jobs.requested("sentiment_training"),
              on_click=jobs.request, args=("sentiment_training",))

    def train():
        evaluation = evaluate_models(data, n_splits=n_splits, n_repeats=n_repeats, random_state=42)
        if experiment:
            return evaluation, save_ai_training_run(ROOT, data, evaluation, audit_summary, audit_issues)
        metadata = train_and_save_best_model(
            data, evaluation, model_path=MODEL_PATH, metadata_path=MODEL_METADATA_PATH,
            training_dataset_fingerprint=audit_summary["training_dataset_fingerprint"],
            audit_summary=audit_summary, random_state=42,
        )
        write_evaluation_artifacts(evaluation, output_dir=ROOT / "data/processed/evaluation",
                                   audit_summary=audit_summary, issues=audit_issues)
        return evaluation, metadata

    job = None
    if jobs.requested("sentiment_training"):
        with st.spinner("Đang so sánh các mô hình. Việc này mất vài phút, hãy giữ trang này mở…"):
            job = jobs.run_requested("sentiment_training", train)
    if job and job.error:
        st.session_state["sentiment_training_notice"] = (
            "error", "Chưa huấn luyện được, mô hình đang dùng không thay đổi. "
            + reader_message(job.error, "Chi tiết nằm trong nhật ký máy chủ."))
        st.rerun()
    elif job:
        evaluation, metadata = job.value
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
        st.session_state["sentiment_training_notice"] = (
            "success",
            f"Đã so sánh {format_number(len(evaluation['models']))} cấu hình và lưu mô hình tốt nhất: "
            f"{model_names.get(metadata['model_name'], metadata['model_name'])}. "
            "Báo cáo vẫn dùng mô hình cũ cho tới khi bạn đổi ở mục Chọn mô hình đang dùng.")
        st.rerun()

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
                st.success(f"Mô hình đang xem được huấn luyện từ {format_number(len(data))} mẫu của bộ dữ liệu này.")
            else:
                evaluation = None
                learned = int(metadata.get("training_samples") or 0)
                st.info(f"Mô hình đang dùng học từ {format_number(learned)} mẫu, bộ nhãn hiện có {format_number(len(data))} mẫu và đã khác lúc huấn luyện. "
                        "Kết quả kiểm định chéo cũ vì vậy không hiển thị. Điểm của mô hình đang dùng nằm ở Tập kiểm thử.")
        except (OSError, ValueError):
            evaluation = None
    if evaluation and previous_summary.get("training_dataset_fingerprint") != audit_summary["training_dataset_fingerprint"]:
        st.info("Tập nhãn đã thay đổi kể từ lần so sánh trước; hãy chạy lại đánh giá để xem chỉ số mới nhất.")
        evaluation = None
    if evaluation and (
        int(evaluation.get("n_splits", 0)) != int(n_splits)
        or int(evaluation.get("n_repeats", 0)) != int(n_repeats)
    ):
        st.info(
            "Cấu hình kiểm định chéo đã thay đổi. Hãy bấm «Đánh giá và huấn luyện mô hình tốt nhất» "
            "để cập nhật các chỉ số bên dưới."
        )
        evaluation = None
    if not evaluation:
        st.caption("Nhấn nút trên để đánh giá và huấn luyện lại theo cấu hình hiện tại.")
        return

    nested_metrics = evaluation.get("nested_selection", {}).get("outer_reporting_metrics")
    best = next(item for item in evaluation["models"] if item["name"] == evaluation["best_model"])
    metric_values = nested_metrics or best["metrics"]
    st.markdown("##### Kết quả kiểm định chéo")
    accuracy_col, f1_col = st.columns(2)
    with accuracy_col:
        render_kpi("Độ chính xác", f"{format_number(metric_values['accuracy_mean'] * 100, 1)}%", delta="Tỷ lệ đoán đúng, trung bình kiểm định chéo")
    with f1_col:
        render_kpi("Điểm F1 trung bình các nhãn", f"{format_number(metric_values['macro_f1_mean'] * 100, 1)}%", delta="Mỗi nhãn được tính ngang nhau")
    st.caption("Đây là ước lượng trên dữ liệu huấn luyện. Kết quả trên dữ liệu chưa từng học nằm ở Tập kiểm thử.")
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
                f"Tham số kỹ thuật được chọn để huấn luyện lại: C={nested_params['C']}; "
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
        description="Đọc nhận xét, chọn nhãn và lưu vào dữ liệu dùng chung.",
    )
    saved_notice = st.session_state.pop("training_annotation_notice", None)
    if saved_notice:
        st.success(saved_notice)
        # The save button is far below this message, so repeat it where it is visible.
        st.toast(saved_notice)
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
    st.caption("Danh sách này không gồm các sản phẩm được giữ riêng để kiểm thử mô hình.")
    refresh_col, status_col = st.columns([1, 4])
    if refresh_col.button("Làm mới nhãn", key="refresh_training_labels"):
        _rerun_annotation_panel()
    show_labeled = st.checkbox(
        "Hiện cả bình luận đã gán nhãn (để xem/sửa)",
        value=False,
        key="show_labeled_manual_reviews",
    )
    pending = manual_label_candidates(view, manual_labels, False, reserved=bundle["test"])
    candidates = manual_label_candidates(view, manual_labels, True, reserved=bundle["test"]) if show_labeled else pending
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
    everything = len(manual_label_candidates(view, manual_labels, True, reserved=bundle["test"]))
    status_col.caption(f"Đã gán **{format_number(everything - len(pending))}** trên {format_number(everything)} nhận xét · "
                       f"còn **{format_number(len(pending) - review_count)}** nhận xét chưa ai gán"
                       + (f" và {format_number(review_count)} nhãn cũ cần xem lại" if review_count else "")
                       + (f" · Danh sách bên dưới có {format_number(remaining_count)} nhận xét, gồm cả nhận xét đã gán" if show_labeled else ""))
    with st.expander("Hướng dẫn gán nhãn", expanded=False):
        st.markdown("Chỉ khen: **Tích cực** · Chỉ chê: **Tiêu cực** · Có cả khen và chê: **Hỗn hợp**. Không có cảm xúc hoặc chưa đủ thông tin: **Bỏ qua**. Đọc nội dung, không suy nhãn từ số sao.")
        st.markdown("Với từng khía cạnh khách có nhắc tới, chọn khen, chê hoặc vừa khen vừa chê. Để nguyên tất cả là Không nhắc tới nếu bạn chưa xét khía cạnh: "
                    "nhãn khi đó chỉ dùng cho cảm xúc chung, không đưa vào Huấn luyện ABSA.")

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
        existing_aspects = aspect_choices(existing_label)
        unsigned = [aspect.strip() for aspect in str((existing_label or {}).get("aspects_manual") or "").split(",")
                    if aspect.strip() in ASPECTS]
        if unsigned and not has_aspect_labels(existing_label):
            st.info("Nhãn cũ mới ghi khía cạnh được nhắc tới, chưa ghi khen hay chê: "
                    + ", ".join(map(aspect_label_vn, unsigned)) + ". Hãy chọn lại bên dưới.")

        # One form per review and version: the second click of a double click then
        # belongs to the saved review instead of submitting the next one empty.
        with st.form(f"manual_label_form_{editor_key}"):
            sentiment = st.selectbox(
                "Cảm xúc trong nội dung:",
                sentiment_options,
                index=sentiment_index,
                key=f"{editor_key}_sentiment",
            )
            st.markdown("Khách khen hay chê từng khía cạnh:")
            selected_aspects = {}
            for start in range(0, len(ASPECTS), 4):
                for column, aspect in zip(st.columns(4), ASPECTS[start:start + 4]):
                    choices = [name for name in ASPECT_CHOICE_NAMES
                               if name != UNRESOLVED or existing_aspects[aspect] == UNRESOLVED]
                    selected_aspects[aspect] = column.selectbox(
                        aspect_label_vn(aspect), choices, index=choices.index(existing_aspects[aspect]),
                        format_func=ASPECT_CHOICE_NAMES.get, key=f"{editor_key}_aspect_{aspect}",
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
                "aspects_manual": ", ".join([aspect for aspect, choice in selected_aspects.items() if choice != NOT_MENTIONED]
                                            or ([] if has_aspect_labels(existing_label) else unsigned)),
                "sentiment_source": "" if sentiment == EXCLUDE_CHOICE else "manual",
                "annotation_status": "excluded" if sentiment == EXCLUDE_CHOICE else "labelled",
                "label_schema": SCHEMA_ID,
                "labelled_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            try:
                user = current_user()
                record.update(aspect_label_fields(raw_text, selected_aspects, existing_label,
                                                  annotator=user.username if user else "", labelled_at=record["labelled_at"]))
                repository.save_training(record, expected_version)
                st.session_state.pop("training_annotation_editor", None)
                st.session_state.pop("model_lab_evaluation", None)
            except Exception as exc:
                logger.exception("Không thể lưu nhãn huấn luyện.")
                st.error("Chưa lưu được nhãn, phần bạn chọn vẫn được giữ. "
                         + reader_message(exc, "Hãy kiểm tra kết nối rồi thử lại."))
            else:
                st.session_state["training_annotation_notice"] = (
                    f"Đã lưu lựa chọn Bỏ qua cho đánh giá {platform} · {review_id}." if sentiment == EXCLUDE_CHOICE
                    else f"Đã lưu nhãn {sentiment} cho đánh giá {platform} · {review_id}.")
                _rerun_annotation_panel()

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



def render_filtered_research_report(frame: pd.DataFrame, aspects: dict, server: str, database: str, answers=None) -> None:
    st.caption("Báo cáo dùng chung bộ lọc với các trang người bán. Bạn có thể thay đổi phạm vi ngay tại đây.")
    view, _ = render_review_filters(frame, report_only=True)
    render_research_report(
        _analyze_scope(view, server, database, bamibert=answers),
        aspects,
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

    metrics = scope_metrics(view)
    attention = attention_summary(report_details)
    render_scope_counts(metrics, key="research")
    st.markdown("##### 1. Thống kê mô tả tổng thể dữ liệu")
    def amount(n):
        return f"{format_number(n)} đánh giá"

    indicators = [
        ("Số đánh giá đang xem", amount(metrics.total)),
        ("Đánh giá đủ điều kiện phân tích", amount(metrics.valid)),
        ("Đánh giá chưa đủ điều kiện trong bộ lọc này", amount(metrics.total - metrics.valid)),
        ("Điểm đánh giá trung bình trong bộ lọc này", f"{format_number(metrics.mean_rating, 2)} / 5"),
        ("Số đánh giá 1–2 sao đang xem", amount(metrics.low_stars)),
        ("Tỷ lệ đánh giá 1–2 sao trong bộ lọc này", f"{format_number(metrics.low_stars / metrics.total * 100, 1)}%"),
        ("Có kết quả cảm xúc chung", amount(metrics.overall)),
        *((f"Cảm xúc chung · {name}", amount(count))
          for name, count in sentiment_summary(valid)["Số lượng đánh giá"].items()),
        ("Được mô hình khía cạnh xử lý", amount(metrics.absa)),
        ("Có ý kiến theo khía cạnh", amount(metrics.with_opinions)),
        ("Số cặp khía cạnh và cảm xúc", f"{format_number(metrics.pairs)} cặp"),
        ("Có ý tiêu cực ở cảm xúc chung hoặc khía cạnh",
         f"{format_number(metrics.unfavorable)}/{format_number(metrics.scored)} đánh giá có kết quả" if metrics.scored else "Chưa có dự đoán"),
        ("Chỉ có ý tiêu cực ở khía cạnh", amount(metrics.aspect_only)),
        ("Số sao khác cảm xúc chung", amount(attention["mismatch_count"])),
        ("Đồng thời có ý tiêu cực và số sao khác cảm xúc chung", amount(attention["overlap_count"])),
        ("Đánh giá nên xem trước", amount(attention["count"])),
    ]
    report_rows = [{"Chỉ số nghiên cứu": label, "Giá trị": value} for label, value in indicators]
    report_df = pd.DataFrame(report_rows)
    st.dataframe(report_df, width="stretch", hide_index=True)

    if "category" in valid.columns and not valid.empty:
        st.markdown("##### 2. Số liệu theo ngành hàng")
        render_category_table(category_summary(valid), key="research_categories_csv")

    st.markdown("##### 3. Nội dung được nhận diện theo từ khóa")
    st.caption(f"Tỷ lệ tính trên {format_number(metrics.valid)} đánh giá hợp lệ. Mỗi khía cạnh tính tối đa một lần trong mỗi đánh giá.")
    coverage_rows = [
        {"Khía cạnh sản phẩm": aspect_label_vn(asp), "Số lượt xuất hiện": format_number(data["reviews"]), "Tỷ lệ được nhắc": f"{format_number(data['rate_percent'], 2)}%" if metrics.valid else "—"}
        for asp, data in summary.get("aspect_coverage", {}).items()
    ]
    cov_df = pd.DataFrame(coverage_rows)
    st.dataframe(cov_df, width="stretch", hide_index=True)

    st.download_button(
        "Tải bảng chỉ số tổng hợp (.csv)",
        report_df.to_csv(index=False).encode("utf-8-sig"),
        "bao_cao_khoa_hoc_customer_voice.csv",
        "text/csv", on_click="ignore",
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


def highest_signal_category(valid: pd.DataFrame):
    if "category" not in valid:
        return None
    grouped = signal_summary(valid, "category").dropna(subset=["unfavorable_rate"])
    if grouped.empty:
        return None
    return grouped.sort_values(["unfavorable_rate", "scored"], ascending=False, kind="stable").iloc[0]


def render_dynamic_executive_summary(
    view: pd.DataFrame, valid: pd.DataFrame, summary: dict, details: pd.DataFrame
) -> None:
    if view.empty or valid.empty:
        return

    # A mention can be praise, criticism or neutral; do not call it a complaint.
    coverage = summary.get("aspect_coverage", {})
    if any(item["reviews"] for item in coverage.values()):
        top_aspect_name = max(coverage, key=lambda k: coverage[k]["reviews"])
        top_aspect_cnt = coverage[top_aspect_name]["reviews"]
        card1_val = aspect_label_vn(top_aspect_name)
        card1_desc = f"Được nhắc trong <b>{format_number(top_aspect_cnt)}</b> trên {format_number(len(valid))} đánh giá, gồm cả lời khen lẫn lời chê."
    else:
        card1_val = "Chưa rõ"
        card1_desc = "Chưa phát hiện khía cạnh nào nổi bật."

    card2_val = "Chưa có thông tin"
    card2_desc = "Chưa có thông tin ngành hàng trong dữ liệu đang xem."
    worst = highest_signal_category(valid)
    if worst is not None:
        card2_val = f"{format_number(worst['unfavorable_rate'], 1)}% có ý tiêu cực"
        card2_desc = (f"Ngành hàng <b>{escape(str(worst.name))}</b> có "
                      f"{format_number(worst['unfavorable'])}/{format_number(worst['scored'])} đánh giá "
                      "có ý tiêu cực. Ngành có ít đánh giá thì tỷ lệ dễ dao động.")

    # 3. Sàn hài lòng hơn (Tính toán động từ dữ liệu nền tảng)
    if "platform" in valid.columns and valid["platform"].nunique() >= 2:
        plat_means = valid.groupby("platform")["rating"].mean()
        best_plat = plat_means.idxmax()
        worst_plat = plat_means.idxmin()
        diff = plat_means.max() - plat_means.min()
        card3_val = platform_label_vn(best_plat)
        card3_desc = f"Trung bình <b>{format_number(plat_means.max(), 2)} sao</b>, cao hơn {escape(platform_label_vn(worst_plat))} <b>{format_number(diff, 2)} sao</b> trong mẫu đang xem. Số lượng mẫu giữa các sàn có thể khác nhau."
    elif "platform" in valid.columns and valid["platform"].nunique() == 1:
        single_plat = str(valid["platform"].dropna().iloc[0])
        p_mean = valid["rating"].mean()
        card3_val = platform_label_vn(single_plat)
        card3_desc = f"Trung bình <b>{format_number(p_mean, 2)} sao</b> / 5 trong mẫu đang xem. Chưa có dữ liệu sàn khác để so sánh."
    else:
        card3_val = "Chưa có thông tin"
        card3_desc = "Chưa có thông tin nền tảng."

    counts = attention_summary(details)
    card4_val = f"{format_number(counts['count'])} đánh giá"
    attention_reason = "có ý tiêu cực" if "sentiment_predicted" in details else "chấm 1–2 sao"
    card4_desc = (f"Là các đánh giá {attention_reason} hoặc có số sao không khớp với nội dung. "
                  "Mỗi đánh giá chỉ đếm một lần.")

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
    st.session_state["review_content_scope"] = "scope"
    apply_review_scope(default_filters())


def sync_scope_dates() -> None:
    """Typing new dates means filtering by them; otherwise 'all time' clears them."""
    dates = st.session_state.get("scope_dates") or ()
    dates = tuple(dates) if isinstance(dates, (tuple, list)) else (dates,)
    if st.session_state.get("scope_period") != "Tất cả thời gian" or not dates:
        return
    if dates != tuple(st.session_state.get("review_scope", {}).get("dates") or ()):
        st.session_state["scope_period"] = "Chọn khoảng ngày"
    else:
        st.session_state["scope_dates"] = ()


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
    valid = valid_rows(frame)
    rates_table = product_reading_rates(valid.assign(_product_key=product_keys(valid)), "_product_key")
    has_sentiment = bool(rates_table["scored"].sum())
    enough = rates_table.loc[rates_table["scored"].ge(SUGGESTION_MIN_REVIEWS)]
    rates = enough["unfavorable_rate"]
    largest = counts.idxmax()
    suggestions = [("Nhiều đánh giá nhất", largest, "volume")]
    largest_is_worst = False
    if not rates.empty and rates.max() > 0:
        largest_is_worst = rates.idxmax() == largest
        # One product can lead both lists. Offer another product instead of two equal cards.
        others = rates.drop(largest) if largest_is_worst else rates
        if not others.empty and others.max() > 0:
            label = "Tỷ lệ có ý tiêu cực cao thứ hai" if largest_is_worst else "Tỷ lệ có ý tiêu cực cao nhất"
            suggestions.append((label, others.idxmax(), "negative"))
    # Each product appears once, so these labels describe it without claiming a first place.
    for label, reason in (("Số sao hay lệch với nội dung", "mismatch"), ("Được khen nhiều", "praised")):
        others = enough[f"{reason}_rate"].drop([product for _, product, _ in suggestions], errors="ignore")
        if not others.empty and others.max() > 0:
            suggestions.append((label, others.idxmax(), reason))
    st.markdown("### Chọn sản phẩm để bắt đầu")
    st.caption("Tìm tên trong ô phía trên hoặc mở một gợi ý trong phạm vi bộ lọc hiện tại.")
    with st.container(key="product_suggestions"):
        columns = st.columns(len(suggestions))
        for column, (label, product, reason) in zip(columns, suggestions):
            with column:
                with st.container(border=True, key=f"product_suggestion_{reason}"):
                    if reason == "volume":
                        value = f"{format_number(int(counts[product]))} đánh giá"
                    else:
                        measured, unit = {"negative": ("unfavorable", "có ý tiêu cực"), "mismatch": ("mismatch", "lệch số sao"),
                                          "praised": ("praised", "chỉ có lời khen")}[reason]
                        value = f"{format_number(float(enough.at[product, f'{measured}_rate']), 1)}% {unit}"
                    if reason == "volume":
                        detail = f"Chiếm {format_number(float(counts[product]) / len(frame) * 100, 1)}% đánh giá đang xem"
                        if largest_is_worst:
                            detail += f". Cũng là sản phẩm có tỷ lệ ý tiêu cực cao nhất: {format_number(float(rates[product]), 1)}%"
                    else:
                        detail = f"{format_number(enough.at[product, measured])}/{format_number(enough.at[product, 'scored'])} đánh giá có kết quả"
                    name, platform = product_label_parts(product, catalog.get(product, "Sản phẩm chưa có tên"))
                    chip = f'<div><span class="product-platform">{escape(platform)}</span></div>' if platform else ""
                    st.markdown(
                        f'<div class="product-suggestion"><span>{escape(label)}</span>'
                        f'<h3>{escape(name)}</h3>{chip}'
                        f'<strong>{escape(value)}</strong>'
                        f'<p>{detail}</p></div>',
                        unsafe_allow_html=True,
                    )
                    st.button("Xem sản phẩm", key=f"product_suggestion_{reason}_open", on_click=select_report_product, args=(product,), width="stretch")
    st.caption(SIGNAL_HELP)
    if not has_sentiment:
        st.caption("Chưa có kết quả cảm xúc để gợi ý sản phẩm theo tỷ lệ có ý tiêu cực.")
    elif rates.empty:
        st.caption(f"Chưa có sản phẩm nào đủ {SUGGESTION_MIN_REVIEWS} đánh giá có kết quả để gợi ý theo tỷ lệ.")
    else:
        st.caption(f"Gợi ý theo tỷ lệ chỉ xét sản phẩm có từ {SUGGESTION_MIN_REVIEWS} đánh giá có kết quả. Mỗi sản phẩm chỉ hiện một lần.")
        if rates.max() == 0:
            st.caption("Chưa ghi nhận ý tiêu cực ở các sản phẩm này.")


def render_review_filters(frame: pd.DataFrame, *, report_only: bool = False) -> tuple[pd.DataFrame, dict]:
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
    # The browser only draws these widgets once the filter is opened, and then falls back to
    # their built-in defaults. Send the kept values on every run so nothing unticks itself.
    for key in saved:
        st.session_state[key] = st.session_state[key]
    for key, options in (
        ("scope_product", catalog), ("scope_platform", platforms), ("scope_category", categories)
    ):
        if st.session_state[key] and st.session_state[key] not in options:
            st.session_state[key] = ALL

    product_page = not report_only and st.session_state.get("seller_page") == "Sản phẩm"
    if product_page:
        # The immediate picker must show the applied product, including after
        # a rejected form submission on another page left an unapplied draft.
        current_product = applied.get("product", ALL)
        st.session_state["scope_product"] = current_product if current_product in catalog else ALL
        with st.container(key="product_picker"):
            st.selectbox(
                "Sản phẩm", [ALL, *catalog], key="scope_product",
                format_func=lambda key: catalog.get(key, "Chọn hoặc gõ tên sản phẩm…"),
                placeholder="Chọn hoặc gõ tên sản phẩm…", on_change=on_product_picker_change,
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
            )
            st.caption("Nhập đủ ngày bắt đầu và ngày kết thúc để lọc theo khoảng ngày. "
                       "Muốn bỏ lọc ngày, chọn Tất cả thời gian rồi nhấn Áp dụng.")
            with st.expander("Bộ lọc nâng cao"):
                category = st.selectbox(
                    "Ngành hàng", [ALL, *categories], key="scope_category",
                    format_func=lambda value: value or "Tất cả ngành hàng",
                )
                ratings = st.slider("Số sao", 1, 5, key="scope_ratings")
                valid_only = st.checkbox("Chỉ xem đánh giá đủ nội dung phân tích", key="scope_valid_only")
            with st.container(key="review_filter_submit"):
                apply_col, reset_col = st.columns(2)
                apply = apply_col.form_submit_button("Áp dụng", type="primary", on_click=sync_scope_dates, width="stretch")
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
    queue_label = ''
    if (not report_only and st.session_state.get('seller_page') == 'Tất cả đánh giá' and 'sentiment_status' in frame
            and not st.session_state.get('review_evidence')):
        from ui.review_decisions import content_scope
        view, queue_label = content_scope(frame, applied)
    else:
        view = filter_reviews(frame, applied)
    if any(applied.get(field) and applied[field] not in choices for field, choices in (
            ("product", catalog), ("platform", platforms), ("category", categories))):
        st.warning("Có lựa chọn không còn trong dữ liệu. Hãy chọn lại hoặc đặt lại bộ lọc để xem phạm vi khác.")
    # Product, platform, time and content always appear, in this order.
    product_name, platform_text = "Tất cả sản phẩm", ""
    if applied.get("product"):
        product_name, platform_text = product_label_parts(
            applied["product"], catalog.get(applied["product"], "Sản phẩm không còn trong dữ liệu"))
    scope_parts = [product_name, applied.get("platform", ALL).capitalize() or platform_text or "Tất cả sàn"]
    if applied.get("dates"):
        scope_parts.append(" — ".join(format_date(value) for value in applied["dates"]))
    else:
        scope_parts.append("Tất cả thời gian")
    if applied.get("category"):
        scope_parts.append(applied["category"])
    if tuple(applied.get("ratings", (1, 5))) != (1, 5):
        scope_parts.append(f"{applied['ratings'][0]}–{applied['ratings'][1]} sao")
    scope_parts.append(queue_label or ("Đủ nội dung phân tích" if applied.get("valid_only", True) else "Gồm đánh giá chưa đủ nội dung"))
    if applied != default_filters():
        filter_actions.button("Đặt lại bộ lọc", key="reset_scope_quick", on_click=reset_review_scope)
    if not report_only and st.session_state.get("seller_page") == "Tổng quan":
        filter_actions.button("Xem đánh giá cần chú ý", type="primary", on_click=open_attention_list)
    with st.container(key="review_scope_summary"):
        chips = "".join(f'<span class="scope-chip" title="{escape(str(part), quote=True)}">{escape(str(part))}</span>' for part in scope_parts)
        st.markdown(f'<div class="scope-chips" aria-label="Bộ lọc đang áp dụng">{chips}</div>', unsafe_allow_html=True)
    if applied.get("dates"):
        before_dates = filter_reviews(frame, {**applied, "dates": ()})
        undated = int(review_dates(before_dates).isna().sum())
        if undated:
            st.caption(f"{format_number(undated)} đánh giá thiếu ngày không được đưa vào khoảng thời gian đã chọn.")
    return view, applied


def open_attention_list() -> None:
    """Open the entire overview count, even after previously filtering one tab."""
    from ui.review_workflow import reset_review_browser

    reset_review_browser("attention_reviews")
    st.session_state["attention_signal_view"] = "Tất cả"
    st.session_state["risk_signal_filter_selection"] = "Tất cả"
    open_seller_page("Đánh giá cần chú ý")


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
        "content_scope": st.session_state.get("review_content_scope", "scope"),
    }
    selected = st.session_state.get("review_scope", default_filters()).copy()
    selected["product"] = json.dumps([str(platform).strip().casefold(), "id", str(product_id).strip()], ensure_ascii=False)
    selected["platform"] = str(platform).strip().casefold()
    if st.session_state["product_return_context"]["content_scope"] in ("needs_review", "excluded"):
        selected["valid_only"] = False
    apply_review_scope(selected)
    st.session_state["seller_page"] = "Sản phẩm"
    st.session_state["admin_mode"] = False


def return_from_product() -> None:
    context = st.session_state.pop("product_return_context", {})
    apply_review_scope(context.get("scope", default_filters()))
    st.session_state["review_content_scope"] = context.get("content_scope", "scope")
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


def standard_model_scores(server: str, database: str) -> Optional[dict]:
    """Test scores of the model used by default, for the comparison with BamiBERT."""
    try:
        with SentimentBundleStore(server=server, database_name=database, initialize=False) as store:
            manifest = next((item["manifest"] for item in store.list_bundles() if item["active"]), None)
        absa = shared_absa_bundle(server, database)
    except Exception:
        logger.exception("Không đọc được điểm kiểm thử của mô hình tiêu chuẩn.")
        return None
    if manifest is None:
        return None
    return {"accuracy": manifest.get("test_accuracy"), "macro_f1": manifest.get("test_macro_f1"),
            "pair_f1": (absa or {}).get("report", {}).get("joint_pair_micro", {}).get("f1"),
            "rows": manifest.get("scored_test_rows")}


def render_admin_workspace(page, renderer, *args, **kwargs) -> None:
    """Give every admin tool the same visual shell and return action."""
    groups = {
        "Gán nhãn": "Dữ liệu và gán nhãn",
        "Tệp thu thập": "Dữ liệu và gán nhãn",
        "Huấn luyện / kiểm thử": "Mô hình và kiểm thử",
        "Huấn luyện ABSA": "Mô hình và kiểm thử",
        "Mô hình BamiBERT": "Mô hình và kiểm thử",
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


def current_user() -> Optional[User]:
    """Return the signed-in account; a reloaded page finds it again by its cookie."""
    token = st.session_state.get("login_token") or st.context.cookies.get(LOGIN_COOKIE)
    if not token:
        return None
    try:
        users = load_users()
    except (OSError, ValueError, json.JSONDecodeError):
        return None
    user = login_sessions.user(token, users)
    if user is not None:
        # Keep this tab on this account even if another tab signs in as someone else.
        st.session_state["login_token"] = token
    return user


def keep_login_after_reload() -> None:
    """Store this sign-in in the browser until it is closed; the server can still end it."""
    token = json.dumps(st.session_state["login_token"])
    st.html(
        f"<script>if (window.cvaLogin !== {token}) {{ window.cvaLogin = {token}; "
        f"document.cookie = '{LOGIN_COOKIE}=' + {token} + '; path=/; SameSite=Strict'"
        " + (location.protocol === 'https:' ? '; Secure' : ''); }</script>",
        unsafe_allow_javascript=True,
    )


def user_can(permission: str) -> bool:
    user = current_user()
    return user is None and not authentication_enabled() or (
        user is not None and has_permission(user.role, permission)
    )


def render_login() -> None:
    """Render the authentication boundary before any data is loaded."""
    with st.container(key="login_panel"):
        st.markdown(
            '<div class="login-brand">'
            '<p class="login-brand-name">Lắng nghe khách hàng</p>'
            '<p class="login-brand-tagline">Hiểu đánh giá, cải thiện bán hàng</p>'
            '<ul class="login-brand-points">'
            '<li>Xem cảm xúc của khách theo từng khía cạnh</li>'
            '<li>Biết đánh giá nào nên đọc trước</li>'
            '<li>So sánh theo sản phẩm, ngành hàng và sàn</li>'
            '</ul>'
            '<p class="login-brand-project">Đề tài nghiên cứu: Phân tích ý kiến người dùng thương mại điện tử</p>'
            '</div>', unsafe_allow_html=True,
        )
        with st.container(key="login_fields"):
            _render_login_panel()


def _render_login_panel() -> None:
    st.markdown("## Đăng nhập")
    st.caption("Dùng tài khoản do quản trị viên cấp.")
    try:
        users = load_users()
    except (OSError, ValueError, json.JSONDecodeError):
        logger.exception("Cấu hình tài khoản không hợp lệ.")
        st.error("Chưa đăng nhập được vì phần cấu hình tài khoản đang có lỗi. Hãy báo quản trị viên; chi tiết nằm trong nhật ký máy chủ.")
        return
    if not users:
        st.error("Chưa có tài khoản ứng dụng. Quản trị viên cần cấu hình CVA_USERS_JSON hoặc CVA_USERS_FILE.")
        return
    with st.form("login_form"):
        username = st.text_input("Tên tài khoản")
        password = st.text_input("Mật khẩu", type="password")
        submitted = st.form_submit_button("Đăng nhập", type="primary", use_container_width=True)
    if submitted:
        if not username.strip() or not password:
            st.error("Hãy nhập tên tài khoản và mật khẩu.")
            return
        wait = login_guard.start(username)
        if wait:
            minutes = max(1, -(-int(wait) // 60))
            st.error(f"Tên tài khoản này đã nhập sai nhiều lần. Hãy thử lại sau khoảng {minutes} phút.")
            return
        user = authenticate(username, password, users)
        if user is None:
            st.error("Tên tài khoản hoặc mật khẩu không đúng.")
        else:
            login_guard.succeeded(username)
            sign_out()
            st.session_state["login_token"] = login_sessions.start(user)
            st.rerun()


def sign_out() -> None:
    """Forget everything of this visit: filters, searches, open reviews and drafts."""
    for token in (st.session_state.get("login_token"), st.context.cookies.get(LOGIN_COOKIE)):
        login_sessions.end(token)
    st.session_state.clear()


def render_identity_sidebar() -> None:
    user = current_user()
    if user is None:
        return
    role_names = {"user": "Người dùng", "admin": "Quản trị viên (Admin)"}
    with st.container(key="sidebar_identity"):
        st.caption(user.username)
        st.caption(role_names.get(user.role, user.role))
        st.button("Đăng xuất", key="logout", use_container_width=True, on_click=sign_out)


def main() -> None:
    if authentication_enabled() and current_user() is None:
        render_login()
        return
    if st.session_state.get("login_token"):
        keep_login_after_reload()

    with st.sidebar:
        with st.container(key="sidebar_shell"):
            st.markdown(
                '<div class="brand-block">'
                '<div class="brand-wordmark">Lắng nghe<br>khách hàng</div>'
                '<div class="brand-kicker">Hiểu đánh giá, cải thiện bán hàng</div>'
                '</div>', unsafe_allow_html=True,
            )
            st.markdown('<p class="sidebar-section-label">KHÔNG GIAN NGƯỜI BÁN</p>', unsafe_allow_html=True)
            pages = ["Tổng quan", "Sản phẩm", "Đánh giá cần chú ý", "Tất cả đánh giá"]
            if user_can("collect_reviews"):
                pages.append("Thêm đánh giá")
            if st.session_state.get("seller_page") not in pages:
                st.session_state.pop("seller_page", None)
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
                bamibert.render_toggle(st.session_state.get("login_token", ""))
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
                    admin = False
                    admin_page = None
                    if user_can("admin_tools"):
                        with st.expander("Công cụ quản trị", expanded=admin_active):
                            admin = st.checkbox("Mở công cụ quản trị", key="admin_mode")
                            if admin:
                                admin_pages = [page for page, permission in ADMIN_PAGE_PERMISSIONS.items() if user_can(permission)]
                                admin_page = st.selectbox("Công cụ quản trị", admin_pages, key="admin_page")
                render_identity_sidebar()
                st.markdown(
                    '<div class="sidebar-footer">'
                    '<p class="sidebar-project-label">ĐỀ TÀI NGHIÊN CỨU</p>'
                    '<p class="sidebar-project-title">Phân tích ý kiến người dùng<br>thương mại điện tử</p>'
                    '</div>', unsafe_allow_html=True,
                )
    sql_server = os.getenv("SQLSERVER_SERVER") or "localhost"
    database_name = os.getenv("SQLSERVER_DATABASE") or DEFAULT_DATABASE_NAME

    if admin and not user_can(ADMIN_PAGE_PERMISSIONS.get(admin_page, "admin_tools")):
        st.error("Tài khoản hiện tại không có quyền thực hiện công cụ này.")
        return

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
                       sql_server=sql_server, database_name=database_name,
                       reporting=not admin or admin_page in ("Báo cáo đề tài", "Mô hình BamiBERT"))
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
                data = _classify_dashboard_reviews(df)
                if admin_page == "Mô hình BamiBERT":
                    render_admin_workspace(
                        admin_page, bamibert.render_admin, data,
                        analyze=lambda view, bamibert=None: _analyze_scope(view, sql_server, database_name, bamibert=bamibert),
                        standard_scores=lambda: standard_model_scores(sql_server, database_name),
                    )
                    return
                data, answers = _use_chosen_model(data)
                render_admin_workspace(admin_page, render_filtered_research_report, data, aspects, sql_server, database_name, answers)
            except Exception:
                logger.exception("Không thể tạo báo cáo bằng mô hình đã huấn luyện.")
                st.error("Chưa tải được mô hình cảm xúc. Nhấn Cập nhật dữ liệu rồi thử lại.")
        return

    try:
        with st.spinner("Đang phân tích cảm xúc bằng mô hình đã huấn luyện…"):
            df = _classify_dashboard_reviews(df)
        df, answers = _use_chosen_model(df)
    except Exception:
        logger.exception("Không thể dự đoán cảm xúc cho báo cáo.")
        st.error("Chưa tải được mô hình cảm xúc. Nhấn Cập nhật dữ liệu rồi thử lại; nếu vẫn lỗi, hãy báo quản trị viên.")
        return

    titles = {
        "Tổng quan": ("Tổng quan đánh giá", "Xem tình hình đánh giá và chọn phản hồi cần đọc trước."),
        "Sản phẩm": ("Sản phẩm — Khách hàng nói gì?", "Chọn sản phẩm để xem cảm xúc từng khía cạnh, số sao và nhận xét gốc."),
        "Đánh giá cần chú ý": ("Đánh giá cần chú ý", "Những đánh giá có lời chê, hoặc có số sao không khớp với nội dung khách viết."),
        "Tất cả đánh giá": ("Tất cả đánh giá", "Tìm nhận xét theo nội dung và tải danh sách phù hợp."),
    }
    if nav_page != "Tổng quan" or df.empty:
        render_page_header(*titles[nav_page])
    if df.empty:
        if user_can("collect_reviews"):
            st.info("Chưa có đánh giá thực tế để lập báo cáo. Hãy thêm đánh giá để bắt đầu.")
            st.button("Thêm đánh giá", type="primary", on_click=open_seller_page, args=("Thêm đánh giá",))
        else:
            st.info("Chưa có đánh giá thực tế để lập báo cáo. Hãy báo quản trị viên thêm đánh giá.")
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
    view = _analyze_scope(view, sql_server, database_name, bamibert=answers)
    render_model_provenance(view)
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
        render_scope_counts(scope_metrics(view), key="suggestions")
        return
    valid = valid_rows(view)
    if nav_page == "Tổng quan":
        render_overview_landscape(view, valid, aspects, show_header=False,
                                  ratings_note=hidden_ratings_note(df, applied, view))
        render_aspect_sentiments(valid, key="overview_absa")
        with st.container(key="overview_comparisons"):
            st.markdown("### So sánh trong phạm vi đang xem")
            category_tab, platform_tab = st.tabs(["Theo ngành hàng", "Theo sàn"])
            with category_tab:
                render_overview_category(view, valid)
            with platform_tab:
                render_overview_platform(view, valid)
    elif nav_page == "Sản phẩm":
        render_absa_product(view, aspects, show_header=False, ratings_note=hidden_ratings_note(df, applied, view))
        render_scope_counts(scope_metrics(view), key="product", view=view)
    elif nav_page == "Đánh giá cần chú ý":
        render_risk_alerts(view, aspects)
        render_risk_attention(view, aspects, show_header=False)
        render_scope_counts(scope_metrics(view), key="attention", view=view)
    elif nav_page == "Tất cả đánh giá":
        from ui.review_workflow import review_browser_layout

        subset = st.session_state.get("review_evidence", {}).get("label", "")
        if not subset:
            subset = {"needs_review": "Cần người nhận định", "excluded": "Đã loại khỏi phân tích"}.get(
                st.session_state.get("review_content_scope"), "")
        with review_browser_layout(toolbar=all_reviews_controls):
            render_risk_explorer(view, show_header=False)
        render_scope_counts(scope_metrics(view), key="reviews", subset=subset)

if __name__ == "__main__":
    main()
