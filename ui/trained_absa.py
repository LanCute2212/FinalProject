"""Trained ABSA predictions and consistent per-aspect views for the dashboard."""
from __future__ import annotations

import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui.charts as charts
from src.modeling.absa_data import ASPECTS, POLARITIES
from src.modeling.absa_runtime import apply_absa_model, absa_prediction_rows, load_active_absa
from src.storage.sql_server_store import DEFAULT_DATABASE_NAME
from ui.charts import SENTIMENT_COLORS, apply_saas_theme
from ui.presentation import format_number
from ui.reporting import aspect_label_vn


SENTIMENT_NAMES = {"positive": "Tích cực", "negative": "Tiêu cực", "mixed": "Hỗn hợp"}
INPUT_COLUMNS = ("comment_text_raw", "comment_text", "text", "platform", "product_id", "review_id",
                 "is_valid_for_text_analysis", "is_valid_for_analysis", "is_spam")


@st.cache_resource(ttl=15, show_spinner=False)
def shared_absa_bundle(server: str, database: str):
    return load_active_absa(server=server, database=database)


@st.cache_data(show_spinner=False, max_entries=6)
def _predict_inputs(inputs, model_sha256, _bundle):
    # model_sha256 participates in the key; the loaded estimator is not hashed.
    del model_sha256
    return apply_absa_model(inputs, _bundle)


def aspect_prediction_display(row) -> str:
    pairs = [f"{aspect_label_vn(a)}: {SENTIMENT_NAMES[row.get(f'pred_{a}_sentiment')]}"
             for a in ASPECTS if row.get(f"pred_{a}_sentiment") in SENTIMENT_NAMES]
    if pairs and row.get("absa_prediction_status") == "predicted":
        return " · ".join(pairs)
    return {
        "predicted": "Chưa phát hiện ý kiến thuộc 7 khía cạnh",
        "no_vocabulary": "Nội dung ngoài vốn từ mô hình ABSA",
        "not_eligible": "Không đủ điều kiện phân tích ABSA",
        "unavailable": "Chưa có mô hình ABSA đang sử dụng",
    }.get(row.get("absa_prediction_status"), "Chưa có dự đoán ABSA")


def attach_absa_predictions(frame: pd.DataFrame, *, server=None, database=None) -> pd.DataFrame:
    """Attach by position; source and overall labels remain independent."""
    bundle = shared_absa_bundle(server or os.getenv("SQLSERVER_SERVER") or "localhost",
                                database or os.getenv("SQLSERVER_DATABASE") or DEFAULT_DATABASE_NAME)
    inputs = frame.loc[:, [c for c in INPUT_COLUMNS if c in frame]].reset_index(drop=True)
    predictions = _predict_inputs(inputs, bundle["model_sha256"] if bundle else "unavailable", bundle)
    result = frame.copy(deep=True)
    output_columns = [c for c in predictions if c not in INPUT_COLUMNS]
    for column in output_columns:
        result[column] = predictions[column].to_numpy()
    result["absa_sentiment_display"] = [aspect_prediction_display(row) for row in predictions.to_dict("records")]
    result.attrs["absa_model_info"] = ({"run_id": bundle["run_id"], "report": bundle["report"]}
                                        if bundle else {})
    return result


def aspect_sentiment_counts(frame: pd.DataFrame) -> pd.DataFrame:
    """Each review contributes at most one pair to each aspect."""
    rows = absa_prediction_rows(frame)
    counts = pd.crosstab(rows["aspect"], rows["sentiment"]) if not rows.empty else pd.DataFrame()
    counts = counts.reindex(index=ASPECTS, columns=POLARITIES, fill_value=0).fillna(0).astype(int)
    counts.index.name = "aspect"
    return counts


def render_aspect_sentiments(frame: pd.DataFrame, *, key: str, details=True) -> None:
    overview = key == "overview_absa"
    product = key == "product_absa"
    if not overview and not product:
        st.markdown("##### Cảm xúc theo từng khía cạnh")
    statuses = frame.get("absa_prediction_status", pd.Series("unavailable", index=frame.index))
    if not statuses.isin(("predicted", "no_vocabulary")).any():
        if overview:
            st.info("Chưa có kết quả cảm xúc theo khía cạnh trong phạm vi đang chọn.")
            with st.expander("Độ tin cậy mô hình", expanded=False):
                if statuses.eq("unavailable").any():
                    st.caption("Chưa có mô hình ABSA đang sử dụng. Người quản trị có thể kiểm tra tại mục Huấn luyện ABSA.")
                else:
                    st.caption("Chưa có nội dung đủ điều kiện phân tích khía cạnh trong bộ lọc này.")
        elif product:
            st.info("Chưa có kết quả cảm xúc theo khía cạnh cho sản phẩm đang chọn.")
            with st.expander("Độ tin cậy mô hình", expanded=False):
                if statuses.eq("unavailable").any():
                    st.caption("Chưa có mô hình ABSA đang sử dụng. Người quản trị có thể kiểm tra tại mục Huấn luyện ABSA.")
                else:
                    st.caption("Chưa có nội dung đủ điều kiện phân tích khía cạnh trong bộ lọc này.")
        elif statuses.eq("unavailable").any():
            st.info("Chưa có mô hình ABSA đang sử dụng. Chọn mô hình tại Quản trị → Huấn luyện ABSA.")
        else:
            st.info("Chưa có nội dung đủ điều kiện phân tích khía cạnh trong bộ lọc này.")
        return
    counts = aspect_sentiment_counts(frame)
    predicted = int(statuses.eq("predicted").sum())
    pairs = int(counts.to_numpy().sum())
    model_info = frame.attrs.get("absa_model_info", {})
    excluded = len(frame) - predicted
    labels = [aspect_label_vn(a) for a in counts.index]
    if overview:
        chart_counts = counts.rename(index=aspect_label_vn, columns=SENTIMENT_NAMES)
        figure = charts.chart_absa_stacked_matrix(chart_counts, height=400)
        figure.update_layout(meta={"streamlit_key": f"{key}_chart"})
        charts.render_chart_card(
            "Cảm xúc theo từng khía cạnh",
            "Tỷ lệ trong từng khía cạnh, xếp theo tỷ lệ tiêu cực. n là số nhận xét có ý kiến; hàng có n < 10 được làm mờ.",
            figure,
        )
        st.caption("Một đánh giá có thể nhắc nhiều khía cạnh. Hỗn hợp nghĩa là vừa khen vừa chê cùng một khía cạnh.")
        with st.expander("Độ tin cậy mô hình", expanded=False):
            st.caption(f"Mô hình ABSA dự đoán {format_number(pairs)} cặp khía cạnh–cảm xúc từ "
                       f"{format_number(predicted)} đánh giá.")
            if model_info:
                score = model_info.get("report", {}).get("joint_pair_micro", {}).get("f1")
                score_text = f" · Pair-F1 trên test: {format_number(score * 100, 2)}%" if score is not None else ""
                st.caption(f"Baseline TF-IDF + Logistic Regression · Phiên bản {str(model_info.get('run_id', ''))[:12]}{score_text}.")
            if excluded:
                st.caption(f"{format_number(excluded)} đánh giá chưa có dự đoán ABSA do điều kiện nội dung hoặc vốn từ.")
            st.caption("Kết quả là dự đoán. Nhóm có ít nhận xét và cảm xúc Hỗn hợp cần đọc đối chiếu với bình luận gốc.")
    elif product:
        chart_counts = counts.rename(index=aspect_label_vn, columns=SENTIMENT_NAMES)
        figure = charts.chart_absa_stacked_matrix(chart_counts, height=400)
        figure.update_layout(meta={"streamlit_key": f"{key}_chart"})
        charts.render_chart_card(
            "Cảm xúc của sản phẩm theo khía cạnh",
            "Tỷ lệ ý kiến trong từng khía cạnh, xếp theo tỷ lệ tiêu cực. n là số nhận xét có ý kiến; nhóm n < 10 được làm mờ.",
            figure,
        )
        st.caption("Một đánh giá có thể nhắc nhiều khía cạnh. Hỗn hợp nghĩa là vừa khen vừa chê cùng một khía cạnh.")
        with st.expander("Độ tin cậy mô hình", expanded=False):
            st.caption(f"Mô hình ABSA dự đoán {format_number(pairs)} cặp khía cạnh–cảm xúc từ "
                       f"{format_number(predicted)} đánh giá.")
            if model_info:
                score = model_info.get("report", {}).get("joint_pair_micro", {}).get("f1")
                score_text = f" · Pair-F1 trên test: {format_number(score * 100, 2)}%" if score is not None else ""
                st.caption(f"Baseline TF-IDF + Logistic Regression · Phiên bản {str(model_info.get('run_id', ''))[:12]}{score_text}.")
            if excluded:
                st.caption(f"{format_number(excluded)} đánh giá chưa có dự đoán ABSA do điều kiện nội dung hoặc vốn từ.")
            st.caption("Kết quả là dự đoán. Nhóm có ít nhận xét và cảm xúc Hỗn hợp cần đọc đối chiếu với bình luận gốc.")
    else:
        st.caption(f"Mô hình ABSA dự đoán {format_number(pairs)} cặp khía cạnh–cảm xúc từ "
                   f"{format_number(predicted)} đánh giá. Một đánh giá có thể góp vào nhiều khía cạnh. "
                   "Hỗn hợp nghĩa là vừa khen vừa chê trên cùng khía cạnh.")
        if model_info:
            score = model_info.get("report", {}).get("joint_pair_micro", {}).get("f1")
            score_text = f" · Pair-F1 trên test: {format_number(score * 100, 2)}%" if score is not None else ""
            st.caption(f"Baseline TF-IDF + Logistic Regression · Phiên bản {model_info['run_id'][:12]}{score_text}. "
                       "Kết quả là dự đoán; các lớp Hỗn hợp ít mẫu cần đọc đối chiếu.")
        if excluded:
            st.caption(f"{format_number(excluded)} đánh giá chưa có dự đoán ABSA do điều kiện nội dung hoặc vốn từ.")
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
    if product:
        show_table = st.checkbox("Xem dạng bảng", key=f"{key}_show_table")
        if show_table:
            table = counts.rename(columns=SENTIMENT_NAMES).copy()
            table.index = labels
            table.index.name = "Khía cạnh"
            st.dataframe(table.style.format(format_number), width="stretch")
    else:
        with st.expander("Xem số lượng theo khía cạnh"):
            table = counts.rename(columns=SENTIMENT_NAMES).copy()
            table.index = labels
            table.index.name = "Khía cạnh"
            st.dataframe(table.style.format(format_number) if overview else table, width="stretch")
    if not details or not pairs:
        return
    rows = absa_prediction_rows(frame)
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
        columns = [c for c in ("review_id", "product_name", "aspect", "sentiment_label", "text") if c in rows]
        display = rows[columns].copy()
        display["aspect"] = display["aspect"].map(aspect_label_vn)
        display = display.rename(columns={"review_id": "Mã đánh giá", "product_name": "Sản phẩm",
                                           "aspect": "Khía cạnh", "sentiment_label": "Cảm xúc dự đoán",
                                           "text": "Nguyên văn bình luận"})
        st.caption(f"{format_number(len(display))} cặp phù hợp. Nội dung hiển thị là toàn bình luận gốc.")
        max_page = max(1, (len(display) + 49) // 50)
        if int(st.session_state.get(f"{key}_page", 1)) > max_page:
            st.session_state[f"{key}_page"] = 1
        page = st.number_input("Trang kết quả", min_value=1, max_value=max_page,
                                value=1, key=f"{key}_page")
        start = (int(page) - 1) * 50
        st.dataframe(display.iloc[start:start + 50], hide_index=True, width="stretch")
        st.download_button("Tải cảm xúc theo khía cạnh", display.to_csv(index=False).encode("utf-8-sig"),
                           "cam_xuc_theo_khia_canh.csv", "text/csv", key=f"{key}_download")
