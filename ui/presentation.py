"""Vietnamese labels and formatting for display copies and downloaded tables.

Stored review fields and model inputs keep their original names and values.
Only the returned display copy is translated or formatted here.
"""

from __future__ import annotations

import math
import re
from numbers import Integral
from typing import Any

import pandas as pd
from src.sentiment_schema import LEGACY_NEUTRAL

from ui.reporting import ASPECT_LABELS_VN, aspect_label_vn


MISSING_INFORMATION = "Chưa có thông tin"


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def format_number(value: Any, decimals: int = 0) -> str:
    """Format a finite number with Vietnamese thousands and decimal separators."""
    if _is_missing(value):
        return MISSING_INFORMATION
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return MISSING_INFORMATION
    if not math.isfinite(number):
        return MISSING_INFORMATION
    if decimals == 0 and isinstance(value, Integral):
        formatted = f"{int(value):,}"
    else:
        formatted = f"{number:,.{decimals}f}"
    return formatted.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def platform_label_vn(value: Any) -> str:
    """Write a marketplace name the same way in cards, charts and tables."""
    if _is_missing(value):
        return "Chưa rõ sàn"
    return str(value).strip().casefold().capitalize() or "Chưa rõ sàn"


def format_date(value: Any) -> str:
    """Format an available date without inventing one for a missing timestamp."""
    if _is_missing(value) or not str(value).strip():
        return "Chưa có ngày"
    try:
        if isinstance(value, str) and re.match(r"^\d{1,2}/\d{1,2}/\d{4}$", value.strip()):
            timestamp = pd.to_datetime(value.strip(), format="%d/%m/%Y", errors="coerce")
        else:
            timestamp = pd.to_datetime(value, errors="coerce")
        if pd.isna(timestamp):
            return "Chưa có ngày"
        if timestamp.tzinfo is not None:
            timestamp = timestamp.tz_convert("Asia/Ho_Chi_Minh")
        return timestamp.strftime("%d/%m/%Y")
    except (TypeError, ValueError, OverflowError):
        return "Chưa có ngày"


def format_time(value: Any) -> str:
    """Show a stored moment in Vietnam time; stored moments without a zone are UTC."""
    text = "" if _is_missing(value) else str(value).strip()
    if not text:
        return "chưa rõ thời gian"
    timestamp = pd.to_datetime(text, errors="coerce")
    if pd.isna(timestamp):
        return "chưa rõ thời gian"
    if len(text) <= 10:
        return timestamp.strftime("%d/%m/%Y")
    if timestamp.tzinfo is None:
        timestamp = timestamp.tz_localize("UTC")
    return timestamp.tz_convert("Asia/Ho_Chi_Minh").strftime("%H:%M %d/%m/%Y")


def version_label(created_at: Any, score: Any, code: str, active: bool, *, measure: str) -> str:
    """Name a saved model by when it was made and how it scored, not by its hash."""
    parts = [f"Bản {format_time(created_at)}"]
    if score is not None:
        parts.append(f"{measure} {format_number(float(score) * 100, 1)}%")
    parts.append(f"mã {code[:8]}")
    if active:
        parts.append("đang dùng")
    return " · ".join(parts)


STATUS_LABELS_VN = {
    "NEEDS_REVIEW": "Cần người nhận định",
    "EXCLUDED": "Đã loại khỏi phân tích",
    "PREDICTED": "Đã dự đoán",
    "NOT_ELIGIBLE": "Không đủ điều kiện phân tích",
    "NO_VOCABULARY": "Nội dung ngoài vốn từ mô hình",
    "PENDING_PREPARATION": "Chờ chuẩn bị nội dung",
    "VALID": "Đủ điều kiện phân tích",
    "VALID_RATING": "Số sao hợp lệ",
    "DUPLICATE_REVIEW": "Đánh giá trùng",
    "EMPTY_DATA": "Chưa có dữ liệu",
    "EMPTY_TEXT": "Không có nội dung",
    "DEFAULT_PLATFORM_TEMPLATE": "Nội dung theo mẫu có sẵn",
    "COIN_FARMING_SPAM": "Nội dung nhận thưởng, không nhận xét sản phẩm",
    "REPETITIVE_CHAR_NOISE": "Nội dung lặp ký tự",
    "INVALID_RATING": "Số sao không hợp lệ",
    "MISSING_RATING": "Chưa có số sao",
    "NO_MEANINGFUL_TEXT": "Chưa có nội dung có nghĩa",
    "ONE_WORD_REVIEW": "Nhận xét chỉ có một từ",
    "SUFFICIENT_TEXT": "Có nội dung để phân tích",
    "HIGH_RATING_WITH_NEGATIVE_SIGNAL": "Nhiều sao, có lời chê cần đọc lại",
    "LOW_RATING_WITH_POSITIVE_SIGNAL": "Ít sao, có lời khen cần đọc lại",
    "NONE": "Chưa có dấu hiệu cần đọc lại",
}


def status_label_vn(value: Any) -> str:
    """Translate recognized status codes without exposing unexpected raw codes."""
    if _is_missing(value) or not str(value).strip():
        return "Chưa xác định"
    code = str(value).strip().upper()
    if code.startswith("SPAM:"):
        code = code.split(":", 1)[1].strip()
    return STATUS_LABELS_VN.get(code, "Cần kiểm tra")


COLUMN_LABELS_VN = {
    "session_assessment": "Nhận định của bạn trong phiên",
    "sentiment_display": "Cảm xúc mô hình dự đoán",
    "absa_sentiment_display": "Cảm xúc theo từng khía cạnh",
    "sentiment_status": "Trạng thái phân tích cảm xúc",
    "sentiment_model_sha256": "Phiên bản mô hình cảm xúc",
    "bamibert_model_run_id": "Phiên bản BamiBERT",
    "bamibert_truncated": "BamiBERT cắt câu dài",
    "review_id": "Mã đánh giá",
    "shop_id": "Mã cửa hàng",
    "product_id": "Mã sản phẩm",
    "product_name": "Sản phẩm",
    "category": "Ngành hàng",
    "rating": "Số sao",
    "comment_text": "Nội dung nhận xét",
    "comment_text_raw": "Nội dung nhận xét",
    "text": "Nội dung nhận xét",
    "created_at": "Ngày đánh giá",
    "updated_at": "Ngày cập nhật",
    "crawled_at": "Ngày thu thập",
    "reviewer_name": "Khách hàng",
    "like_count": "Lượt thích",
    "platform": "Sàn",
    "filter_status": "Trạng thái dữ liệu",
    "spam_reason": "Lý do lọc nội dung",
    "low_information_reason": "Mức thông tin của nhận xét",
    "rating_validation_status": "Trạng thái số sao",
    "rating_text_contradiction": "Dấu hiệu số sao khác nội dung",
    "loai_tin_hieu": "Lý do nên xem trước",
    "unfavorable_source": "Nguồn ý tiêu cực",
    "followup_status": "Trạng thái theo dõi",
    "matched_keywords": "Từ khóa tìm thấy",
    "aspect_keywords": "Từ khóa của nội dung",
    "sentiment": "Cảm xúc",
    "sentiment_name": "Nhóm theo số sao",
    "sentiment_manual": "Cảm xúc do người gán nhãn",
    "sentiment_actual": "Cảm xúc đã xác nhận",
    "sentiment_predicted": "Cảm xúc mô hình dự đoán",
    "sentiment_source": "Nguồn gán nhãn",
    "absa_prediction_source": "Nguồn mô hình khía cạnh",
    "label": "Cảm xúc đã xác nhận",
    "prediction": "Cảm xúc mô hình dự đoán",
    "aspects": "Nội dung được nhắc",
    "aspects_manual": "Nội dung do người gán nhãn",
    "annotation_status": "Trạng thái gán nhãn",
    "legacy_sentiment_manual": "Nhãn cũ cần đối chiếu",
    "review_reason": "Lý do cần xem lại",
    "routing_reason_vn": "Lý do xử lý nội dung",
    "aspect": "Nội dung được nhắc",
    "word_count": "Số từ",
    "char_count": "Số ký tự",
    "is_spam": "Nội dung bị lọc",
    "is_duplicate": "Đánh giá trùng",
    "low_information": "Ít thông tin",
    "rating_is_valid": "Số sao hợp lệ",
    "is_valid_for_analysis": "Đủ điều kiện phân tích",
    "is_valid_for_text_analysis": "Đủ nội dung phân tích",
    "labelled_at": "Ngày gán nhãn",
    "annotated_at": "Ngày xác nhận nhãn",
    "source": "Nguồn dữ liệu",
    "url": "Liên kết",
    "product_url": "Liên kết sản phẩm",
}
_INTERNAL_COLUMNS = frozenset({
    "raw_payload", "comment_text_clean", "comment_text_segmented", "text_model",
    "label_history", "label_schema", "bamibert_changed_from_baseline",
    "bamibert_aspects_changed_from_baseline",
})
_DATE_COLUMNS = frozenset({
    "created_at", "updated_at", "crawled_at", "labelled_at", "annotated_at",
})
_STATUS_COLUMNS = frozenset({
    "sentiment_status",
    "filter_status", "spam_reason", "low_information_reason",
    "rating_validation_status", "rating_text_contradiction",
})
_BOOLEAN_COLUMNS = frozenset({
    "is_spam", "is_duplicate", "low_information", "rating_is_valid",
    "is_valid_for_analysis", "is_valid_for_text_analysis",
})
_SENTIMENT_COLUMNS = frozenset({
    "sentiment", "sentiment_manual", "sentiment_actual", "sentiment_predicted",
    "label", "prediction",
})
_SENTIMENT_LABELS = {
    "negative": "Tiêu cực", "neutral": "Trung tính", "positive": "Tích cực",
    "mixed": "Hỗn hợp", "tiêu cực": "Tiêu cực", "trung tính": "Trung tính",
    "tích cực": "Tích cực", "hỗn hợp": "Hỗn hợp",
    "chưa rõ cảm xúc": "Chưa rõ cảm xúc",
}
_SOURCE_LABELS = {
    "review_routing": "Phân loại nội dung",
    "manual": "Người gán nhãn", "model": "Mô hình", "rating": "Theo số sao",
    "heuristic": "Quy tắc", "keyword": "Từ khóa",
    "trained_bamibert": "BamiBERT",
    "trained_model": "Mô hình tiêu chuẩn",
    "trained_absa_baseline": "ABSA TF-IDF + Logistic Regression",
}


def _boolean_label(value: Any) -> str:
    if _is_missing(value):
        return "Chưa xác định"
    normalized = str(value).strip().casefold()
    if normalized in {"true", "1", "1.0", "có"}:
        return "Có"
    if normalized in {"false", "0", "0.0", "không"}:
        return "Không"
    return "Chưa xác định"


def _aspect_list_label(value: Any) -> str:
    if _is_missing(value) or not str(value).strip():
        return "Chưa ghi nhận"
    return ", ".join(aspect_label_vn(item.strip()) for item in str(value).split(",") if item.strip())


def _column_label(column: Any) -> str:
    name = str(column)
    if name in COLUMN_LABELS_VN:
        return COLUMN_LABELS_VN[name]
    if name.startswith("aspect_"):
        aspect = name.removeprefix("aspect_")
        if aspect.endswith("_matches"):
            return f"Từ khóa — {aspect_label_vn(aspect.removesuffix('_matches'))}"
        return f"Nhắc đến {aspect_label_vn(aspect)}"
    if name in ASPECT_LABELS_VN:
        return aspect_label_vn(name)
    # Existing Vietnamese headings may be passed through this helper again.
    if any(ord(character) > 127 for character in name):
        return name
    return "Thông tin bổ sung"


def _table_datetime(value: Any) -> pd.Timestamp:
    """Keep local date/time sortable instead of sorting formatted date strings."""
    if _is_missing(value) or not str(value).strip():
        return pd.NaT
    try:
        if isinstance(value, str) and re.match(r"^\d{1,2}/\d{1,2}/\d{4}$", value.strip()):
            timestamp = pd.to_datetime(value.strip(), format="%d/%m/%Y", errors="coerce")
        else:
            timestamp = pd.to_datetime(value, errors="coerce")
        if pd.isna(timestamp):
            return pd.NaT
        if timestamp.tzinfo is not None:
            timestamp = timestamp.tz_convert("Asia/Ho_Chi_Minh").tz_localize(None)
        return timestamp
    except (TypeError, ValueError, OverflowError):
        return pd.NaT


def _review_table_copy(frame: pd.DataFrame, *, preserve_sort_types: bool) -> pd.DataFrame:
    """Translate display copies with separate on-screen and export value types."""
    columns = [column for column in frame.columns if column not in _INTERNAL_COLUMNS]
    if "comment_text_raw" in columns and "comment_text" in columns:
        columns.remove("comment_text")
    result = frame.loc[:, columns].copy(deep=True)
    labels: list[str] = []
    label_counts: dict[str, int] = {}
    for column in columns:
        series = result[column]
        if column in _DATE_COLUMNS:
            if preserve_sort_types:
                result[column] = pd.to_datetime(series.map(_table_datetime), errors="coerce")
            else:
                result[column] = series.map(format_date)
        elif column in _STATUS_COLUMNS:
            result[column] = series.map(status_label_vn)
        elif column in _BOOLEAN_COLUMNS or (
            str(column).startswith("aspect_") and not str(column).endswith("_matches")
        ) or pd.api.types.is_bool_dtype(series.dtype):
            result[column] = series.map(_boolean_label)
        elif column == "annotation_status":
            result[column] = series.map(lambda value: {"pending": "Chờ gán nhãn", "needs_review": "Cần xem lại", "labelled": "Đã gán nhãn", "excluded": "Đã bỏ qua"}.get(str(value), "Chưa xác định"))
        elif column == "sentiment_manual":
            result[column] = series.map(lambda value: "Trung tính (nhãn cũ, cần xem lại)" if str(value).strip().casefold() in LEGACY_NEUTRAL else _SENTIMENT_LABELS.get(str(value).strip().casefold(), "Chưa gán nhãn"))
        elif column in _SENTIMENT_COLUMNS:
            result[column] = series.map(
                lambda value: "Chưa gán nhãn" if _is_missing(value) else
                _SENTIMENT_LABELS.get(str(value).strip().casefold(), "Chưa gán nhãn")
            )
        elif column == "sentiment_name":
            rating_groups = {"tiêu cực": "1–2 sao", "trung tính": "3 sao", "tích cực": "4–5 sao"}
            result[column] = series.map(
                lambda value: rating_groups.get(str(value).strip().casefold(), "Chưa có số sao")
            )
        elif column in {"sentiment_source", "absa_prediction_source", "source"}:
            result[column] = series.map(
                lambda value: "Chưa xác định" if _is_missing(value) else
                _SOURCE_LABELS.get(str(value).strip().casefold(), "Nguồn khác")
            )
        elif column in {"aspects", "aspects_manual", "aspect"}:
            result[column] = series.map(_aspect_list_label)
        elif column not in {"review_id", "product_id", "shop_id"} and (
            pd.api.types.is_numeric_dtype(series.dtype)
            or column in {"rating", "like_count", "word_count", "char_count"}
        ):
            numbers = pd.to_numeric(series, errors="coerce")
            if preserve_sort_types:
                result[column] = numbers
            else:
                available = numbers.dropna()
                decimals = 0 if available.empty or available.mod(1).eq(0).all() else 2
                result[column] = series.map(lambda value: format_number(value, decimals))
        label = _column_label(column)
        label_counts[label] = label_counts.get(label, 0) + 1
        labels.append(label if label_counts[label] == 1 else f"{label} ({label_counts[label]})")
    result.columns = labels
    return result


def display_review_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Return Vietnamese text values for previews and backwards-compatible exports."""
    return _review_table_copy(frame, preserve_sort_types=False)


def review_table_data(frame: pd.DataFrame) -> pd.DataFrame:
    """Return Vietnamese headings with numbers and datetimes kept sortable.

    Use ``review_table_style`` and ``review_table_columns`` when displaying this
    copy. Missing/invalid dates stay NaT rather than becoming a synthetic date.
    Stored review values and the Vietnamese CSV export remain unchanged.
    """
    return _review_table_copy(frame, preserve_sort_types=True)


OVERALL_COLUMN = "Cảm xúc chung (dự đoán)"
REASON_COLUMN = "Vì sao cần chú ý"
_SENTIMENT_CELL_STYLES = {
    "Tiêu cực": "color: #9f2435; background-color: #fdecee; font-weight: 600",
    "Hỗn hợp": "color: #7a4a04; background-color: #fff4df; font-weight: 600",
    "Tích cực": "color: #06603f; background-color: #e5f6ee; font-weight: 600",
}


def review_table_style(data: pd.DataFrame):
    """Apply Vietnamese number display without converting numeric sort values."""
    formatters = {}
    identifiers = {COLUMN_LABELS_VN[column] for column in ("review_id", "product_id", "shop_id")}
    for column in data:
        series = data[column]
        if column in identifiers or not pd.api.types.is_numeric_dtype(series.dtype):
            continue
        available = series.dropna()
        decimals = 0 if available.empty or available.mod(1).eq(0).all() else 2
        formatters[column] = lambda value, digits=decimals: format_number(value, digits)
    style = data.style.format(formatters)
    if OVERALL_COLUMN in data:
        style = style.map(lambda value: _SENTIMENT_CELL_STYLES.get(value, ""), subset=[OVERALL_COLUMN])
    return style


def review_table_columns(data: pd.DataFrame) -> dict[str, Any]:
    """Configure native table dates and widths; keep Styler numeric formatting.

    ``NumberColumn(format='localized')`` uses the browser's locale, which is
    not necessarily Vietnamese. Do not override the numeric Styler formats.
    ``data`` must be the translated copy returned by ``review_table_data``.
    """
    import streamlit as st

    config = {}
    identifiers = {COLUMN_LABELS_VN[column] for column in ("review_id", "product_id", "shop_id")}
    for column in data:
        series = data[column]
        if pd.api.types.is_datetime64_any_dtype(series.dtype):
            config[column] = st.column_config.DatetimeColumn(
                column, format="DD/MM/YYYY", width=130,
                help="Ngày theo giờ Việt Nam. Ô trống là đánh giá chưa có ngày hợp lệ.",
            )
        elif column in identifiers and pd.api.types.is_numeric_dtype(series.dtype):
            config[column] = st.column_config.NumberColumn(column, format="plain", width="small")
        elif pd.api.types.is_numeric_dtype(series.dtype):
            config[column] = st.column_config.Column(column, width="small")
        elif column == "Nội dung nhận xét":
            config[column] = st.column_config.TextColumn(
                column, width="large", help="Nhấp đúp vào ô để đọc đầy đủ nhận xét.",
            )
        elif column == OVERALL_COLUMN:
            config[column] = st.column_config.TextColumn(column, width=175)
        elif column in {"Sản phẩm", "Ngành hàng", "Lý do nên xem trước", REASON_COLUMN,
                        "Cảm xúc theo từng khía cạnh", "Sản phẩm / Ngành hàng"}:
            config[column] = st.column_config.TextColumn(column, width=240)
    return config


# A plain signed number is not a formula, so it stays usable in a spreadsheet.
_FORMULA_START = re.compile(r"^(?![+-]?[\d.,]+%?$)[=+\-@\t\r\n]")


def spreadsheet_safe(frame: pd.DataFrame) -> pd.DataFrame:
    """Copy a table for download so no customer text runs as a spreadsheet formula.

    Excel and similar programs execute a cell starting with ``=``, ``+``, ``-``
    or ``@``. A leading apostrophe makes them show the text instead.
    """
    result = frame.copy()
    for position, column in enumerate(frame.columns):
        series = frame.iloc[:, position]
        if pd.api.types.is_numeric_dtype(series.dtype) or pd.api.types.is_datetime64_any_dtype(series.dtype):
            continue
        result.isetitem(position, series.map(
            lambda value: "'" + value if isinstance(value, str) and _FORMULA_START.match(value) else value))
    return result


def review_csv_bytes(frame: pd.DataFrame) -> bytes:
    """Download the same Vietnamese headings and values that the user reads."""
    return spreadsheet_safe(display_review_table(frame)).to_csv(index=False).encode("utf-8-sig")
