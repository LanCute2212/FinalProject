"""Trained ABSA predictions and consistent per-aspect views for the dashboard."""
from __future__ import annotations

import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui.charts as charts
from src.modeling.absa_data import ASPECTS, POLARITIES
from src.modeling.absa_runtime import absa_prediction_rows, load_active_absa
from src.modeling.bamibert_runtime import apply_aspects
from src.modeling.review_runtime import PARTIAL_SOURCE, ROUTING_INPUTS, predict_review_aspects
from src.storage.sql_server_store import DEFAULT_DATABASE_NAME
from ui.charts import SENTIMENT_COLORS, apply_saas_theme
from ui.components import clamp_typed_page
from ui.presentation import format_number, platform_label_vn, spreadsheet_safe
from ui.reporting import aspect_label_vn


SENTIMENT_NAMES = {"positive": "Tích cực", "negative": "Tiêu cực", "mixed": "Hỗn hợp"}
# The chart, its legend and the table all read from criticism to praise.
DISPLAY_POLARITIES = ("negative", "mixed", "positive")
INPUT_COLUMNS = (*ROUTING_INPUTS, "product_id", "review_id", "sentiment_status")


@st.cache_resource(ttl=15, show_spinner=False)
def shared_absa_bundle(server: str, database: str):
    return load_active_absa(server=server, database=database)


@st.cache_data(show_spinner=False, max_entries=6)
def _predict_inputs(inputs, model_sha256, _bundle):
    # model_sha256 participates in the key; the loaded estimator is not hashed.
    del model_sha256
    return predict_review_aspects(inputs, _bundle, use_bamibert=False)


def aspect_prediction_display(row) -> str:
    pairs = [f"{aspect_label_vn(a)}: {SENTIMENT_NAMES[row.get(f'pred_{a}_sentiment')]}"
             for a in ASPECTS if row.get(f"pred_{a}_sentiment") in SENTIMENT_NAMES]
    if pairs and row.get("absa_prediction_status") == "predicted":
        prefix = "Phần đã rõ · " if row.get("absa_prediction_source") == PARTIAL_SOURCE else ""
        return prefix + " · ".join(pairs)
    return {
        "needs_review": "Chưa đủ căn cứ xác định khía cạnh",
        "excluded": "Đã loại khỏi phân tích",
        "predicted": "Chưa phát hiện ý kiến thuộc 7 khía cạnh",
        "no_vocabulary": "Nội dung dùng từ mô hình chưa từng gặp",
        "not_eligible": "Không đủ nội dung để phân tích theo khía cạnh",
        "unavailable": "Chưa bật mô hình theo khía cạnh",
    }.get(row.get("absa_prediction_status"), "Chưa có dự đoán theo khía cạnh")


def attach_absa_predictions(
    frame: pd.DataFrame, *, server=None, database=None, bamibert: dict | None = None,
) -> pd.DataFrame:
    """Attach by position; source and overall labels remain independent.

    ``bamibert`` holds prepared BamiBERT answers; reviews without one keep the standard result.
    """
    bundle = shared_absa_bundle(server or os.getenv("SQLSERVER_SERVER") or "localhost",
                                database or os.getenv("SQLSERVER_DATABASE") or DEFAULT_DATABASE_NAME)
    inputs = frame.loc[:, [c for c in INPUT_COLUMNS if c in frame]].reset_index(drop=True)
    digest = bundle["model_sha256"] if bundle else "unavailable"
    predictions = _predict_inputs(inputs, digest, bundle)
    if bamibert:
        predictions = apply_aspects(predictions, prepared=bamibert)
    result = frame.copy(deep=True)
    output_columns = [c for c in predictions if c not in INPUT_COLUMNS]
    for column in output_columns:
        result[column] = predictions[column].to_numpy()
    shown = [c for c in ("absa_prediction_status", "absa_prediction_source", *(f"pred_{a}_sentiment" for a in ASPECTS))
             if c in predictions]
    result["absa_sentiment_display"] = [aspect_prediction_display(row) for row in predictions[shown].to_dict("records")]
    result.attrs["absa_model_info"] = ({"run_id": bundle["run_id"], "report": bundle["report"]}
                                        if bundle else {})
    return result


def aspect_sentiment_counts(frame: pd.DataFrame) -> pd.DataFrame:
    """Each review contributes at most one pair to each aspect."""
    return _counts_from_pairs(absa_prediction_rows(frame))


def _counts_from_pairs(rows: pd.DataFrame) -> pd.DataFrame:
    counts = pd.crosstab(rows["aspect"], rows["sentiment"]) if not rows.empty else pd.DataFrame()
    counts = counts.reindex(index=ASPECTS, columns=POLARITIES, fill_value=0).fillna(0).astype(int)
    counts.index.name = "aspect"
    return counts


def _counts_table(counts: pd.DataFrame) -> pd.DataFrame:
    """Give the table the same row and column order as the chart above it."""
    table = counts.loc[:, list(DISPLAY_POLARITIES)].rename(index=aspect_label_vn, columns=SENTIMENT_NAMES)
    table = table.iloc[charts.negative_share_order(table)]
    table.index.name = "Khía cạnh"
    return table


def _change_result_page(key: str, delta: int, max_page: int) -> None:
    current = int(st.session_state.get(key, 1))
    st.session_state[key] = min(max(1, current + delta), max_page)


def render_aspect_sentiments(frame: pd.DataFrame, *, key: str, details=True) -> None:
    overview = key == "overview_absa"
    product = key == "product_absa"
    if not overview and not product:
        st.markdown("##### Cảm xúc theo từng khía cạnh")
    statuses = frame.get("absa_prediction_status", pd.Series("unavailable", index=frame.index))
    partial = frame.get('absa_prediction_source', pd.Series('', index=frame.index)).eq(PARTIAL_SOURCE)
    if partial.any():
        st.caption(f"Có {format_number(int(partial.sum()))} đánh giá chờ nhận định chỉ giữ những ý có bằng chứng rõ theo quy tắc.")
    if not statuses.isin(("predicted", "no_vocabulary")).any():
        if overview:
            st.info("Chưa có kết quả cảm xúc theo khía cạnh trong phạm vi đang chọn.")
            with st.expander("Độ tin cậy mô hình", expanded=False):
                if statuses.eq("unavailable").any():
                    st.caption("Chưa bật mô hình theo khía cạnh. Quản trị viên có thể bật ở Công cụ quản trị, mục Huấn luyện ABSA.")
                else:
                    st.caption("Chưa có nội dung đủ điều kiện phân tích khía cạnh trong bộ lọc này.")
        elif product:
            st.info("Chưa có kết quả cảm xúc theo khía cạnh cho sản phẩm đang chọn.")
            with st.expander("Độ tin cậy mô hình", expanded=False):
                if statuses.eq("unavailable").any():
                    st.caption("Chưa bật mô hình theo khía cạnh. Quản trị viên có thể bật ở Công cụ quản trị, mục Huấn luyện ABSA.")
                else:
                    st.caption("Chưa có nội dung đủ điều kiện phân tích khía cạnh trong bộ lọc này.")
        elif statuses.eq("unavailable").any():
            st.info("Chưa bật mô hình theo khía cạnh. Quản trị viên có thể bật ở Công cụ quản trị, mục Huấn luyện ABSA.")
        else:
            st.info("Chưa có nội dung đủ điều kiện phân tích khía cạnh trong bộ lọc này.")
        return
    rows = absa_prediction_rows(frame)
    counts = _counts_from_pairs(rows)
    predicted = int(statuses.eq("predicted").sum())
    pairs = len(rows)
    with_opinion = rows["source_position"].nunique()
    model_info = frame.attrs.get("absa_model_info", {})
    labels = [aspect_label_vn(a) for a in counts.index]
    if overview or product:
        chart_counts = counts.rename(index=aspect_label_vn, columns=SENTIMENT_NAMES)
        figure = charts.chart_absa_stacked_matrix(chart_counts, height=400)
        figure.update_layout(meta={"streamlit_key": f"{key}_chart"})
        charts.render_chart_card(
            "Cảm xúc theo từng khía cạnh",
            "Mô hình đọc nội dung để đoán khách khen hay chê từng khía cạnh, nên số ở đây khác biểu đồ đếm từ khóa. "
            "n là số đánh giá có ý kiến về khía cạnh đó; hàng có n dưới 10 được làm mờ.",
            figure,
        )
    else:
        figure = go.Figure()
        for sentiment in POLARITIES:
            name = SENTIMENT_NAMES[sentiment]
            figure.add_trace(go.Bar(name=name, y=labels, x=counts[sentiment], orientation="h",
                                    marker_color=SENTIMENT_COLORS[name],
                                    hovertemplate="%{y}<br>" + name + ": %{x} đánh giá<extra></extra>"))
        apply_saas_theme(figure, height=380)
        figure.update_layout(barmode="stack", xaxis_title="Số cặp khía cạnh–cảm xúc", yaxis_title=None,
                             legend_title_text="Cảm xúc của khía cạnh", margin=dict(l=135, r=20, t=25, b=50))
        figure.update_yaxes(autorange="reversed", automargin=True)
        st.plotly_chart(figure, width="stretch", key=f"{key}_chart")
    silent = (f"{format_number(predicted - with_opinion)} đánh giá còn lại không nhắc tới khía cạnh nào trong 7 khía cạnh đang theo dõi. "
              if predicted > with_opinion else "")
    st.caption(f"{format_number(with_opinion)}/{format_number(predicted)} đánh giá đã phân tích nêu tổng cộng {format_number(pairs)} ý kiến về khía cạnh. " + silent +
               "Ví dụ, “hàng đẹp nhưng giao chậm” là 2 ý kiến: khen thiết kế và chê giao hàng. "
               "Hỗn hợp nghĩa là vừa khen vừa chê cùng một khía cạnh.")
    with st.expander("Độ tin cậy mô hình", expanded=False):
        st.caption(f"Mô hình đã phân tích {format_number(predicted)}/{format_number(len(frame))} đánh giá.")
        if len(frame) > predicted:
            st.caption(f"{format_number(len(frame) - predicted)} đánh giá chưa có kết quả theo khía cạnh.")
        bamibert_rows = frame.get(
            "absa_prediction_source", pd.Series("", index=frame.index)
        ).eq("trained_bamibert")
        if bamibert_rows.any():
            run_id = (
                frame.loc[bamibert_rows, "absa_model_run_id"].iloc[0]
                if "absa_model_run_id" in frame else "bami_v1"
            )
            st.caption("Kết quả do mô hình BamiBERT tạo ra.",
                       help=f"Mô hình BamiBERT, phiên bản {str(run_id)[:12]}.")
        elif model_info:
            score = model_info.get("report", {}).get("joint_pair_micro", {}).get("f1")
            technical = f"Mô hình TF-IDF + Logistic Regression, phiên bản {str(model_info.get('run_id', ''))[:12]}."
            if score is not None:
                st.caption(f"Khi kiểm tra trên các đánh giá đã có đáp án, mô hình đạt {format_number(score * 100, 2)}% "
                           "ở việc nhận đúng cả khía cạnh lẫn cảm xúc. Càng gần 100% càng chính xác.",
                           help="Chỉ số Pair-F1 trên tập kiểm thử. " + technical)
            else:
                st.caption("Kết quả do mô hình tiêu chuẩn tạo ra.", help=technical)
        st.caption("Đây là kết quả dự đoán. Nên đọc bình luận gốc để kiểm tra các nhóm ít mẫu và cảm xúc Hỗn hợp.")
    with st.expander("Xem số lượng theo khía cạnh"):
        table = _counts_table(counts)
        st.dataframe(table.style.format(format_number) if overview or product else table, width="stretch")
    if not details or not pairs:
        return
    with st.expander("Đọc đánh giá và cảm xúc của từng khía cạnh"):
        left, right = st.columns(2)
        selected_aspect = left.selectbox("Khía cạnh", ["all", *ASPECTS],
                                         format_func=lambda a: "Tất cả khía cạnh" if a == "all" else aspect_label_vn(a),
                                         key=f"{key}_aspect")
        selected_sentiment = right.selectbox("Cảm xúc khía cạnh", ["all", *POLARITIES],
                                             format_func=lambda s: "Tất cả cảm xúc" if s == "all" else SENTIMENT_NAMES[s],
                                             key=f"{key}_sentiment")
        if selected_aspect != "all":
            rows = rows.loc[rows["aspect"].eq(selected_aspect)]
        if selected_sentiment != "all":
            rows = rows.loc[rows["sentiment"].eq(selected_sentiment)]
        if "category" in frame:
            rows = rows.copy()
            rows["category"] = frame["category"].iloc[rows["source_position"].to_numpy()].to_numpy()
        columns = [c for c in ("platform", "product_id", "review_id", "product_name", "category", "aspect", "sentiment_label", "text") if c in rows]
        display = rows[columns].copy()
        display["aspect"] = display["aspect"].map(aspect_label_vn)
        display = display.rename(columns={"platform": "Sàn", "product_id": "Mã sản phẩm", "category": "Ngành hàng",
                                           "review_id": "Mã đánh giá", "product_name": "Sản phẩm",
                                           "aspect": "Khía cạnh", "sentiment_label": "Cảm xúc dự đoán",
                                           "text": "Nguyên văn bình luận"})
        st.caption(f"{format_number(len(display))} ý kiến phù hợp từ {format_number(rows['source_position'].nunique())} đánh giá; "
                   "mỗi dòng là một ý kiến. Tệp tải xuống bao gồm toàn bộ các trang đang lọc.")
        if display.empty:
            st.info("Không có ý kiến nào phù hợp với lựa chọn này.")
            return
        from ui.review_workflow import review_scope_fingerprint
        selection = (selected_aspect, selected_sentiment, review_scope_fingerprint(rows))
        if st.session_state.get(f"{key}_scope") != selection:
            st.session_state[f"{key}_scope"] = selection
            if f"{key}_page" in st.session_state:
                st.session_state[f"{key}_page"] = 1
        max_page = max(1, (len(display) + 49) // 50)
        if int(st.session_state.get(f"{key}_page", 1)) > max_page:
            st.session_state[f"{key}_page"] = 1
        page_key = f"{key}_page"
        with st.container(horizontal=True, vertical_alignment="bottom", key=f"{key}_pagination"):
            current = int(st.session_state.get(page_key, 1))
            st.button("Trang trước", key=f"{key}_previous", disabled=current <= 1,
                      on_click=_change_result_page, args=(page_key, -1, max_page))
            st.session_state[page_key] = current
            page = st.number_input("Đến trang", step=1, key=page_key, width=150,
                                   on_change=clamp_typed_page, args=(page_key, max_page))
            st.button("Trang sau", key=f"{key}_next", disabled=current >= max_page,
                      on_click=_change_result_page, args=(page_key, 1, max_page))
        start = (int(page) - 1) * 50
        stop = min(start + 50, len(display))
        st.caption(f"Trang {format_number(int(page))} / {format_number(max_page)} · dòng {format_number(start + 1)}–{format_number(stop)} "
                   f"trong {format_number(len(display))}. Nhấp đúp vào ô bình luận để đọc toàn bộ nội dung dài.")
        # Put the original text first; exported columns keep their previous order.
        order = [name for name in ("Nguyên văn bình luận", "Khía cạnh", "Cảm xúc dự đoán", "Sản phẩm", "Ngành hàng",
                                   "Sàn", "Mã sản phẩm", "Mã đánh giá") if name in display]
        if product:
            # The page header already names this one product; the download keeps every key.
            order = [name for name in order if name not in ("Sản phẩm", "Ngành hàng", "Sàn", "Mã sản phẩm", "Mã đánh giá")]
        visible = display.iloc[start:stop][order].copy()
        if "Sàn" in visible:
            visible["Sàn"] = visible["Sàn"].map(platform_label_vn)
        st.dataframe(visible, hide_index=True, width="stretch", row_height=80,
                     column_config={"Nguyên văn bình luận": st.column_config.TextColumn(width=480),
                                    "Sản phẩm": st.column_config.TextColumn(width=240)})
        st.download_button("Tải cảm xúc theo khía cạnh", spreadsheet_safe(display).to_csv(index=False).encode("utf-8-sig"),
                           "cam_xuc_theo_khia_canh.csv", "text/csv", key=f"{key}_download", on_click="ignore")
