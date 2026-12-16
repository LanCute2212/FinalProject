"""Trained ABSA predictions and consistent per-aspect views for the dashboard."""
from __future__ import annotations

import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui.charts as charts
from src.modeling.absa_data import ASPECTS, POLARITIES
from src.modeling.absa_runtime import absa_prediction_rows, load_active_absa
from src.modeling.review_runtime import PARTIAL_SOURCE, ROUTING_INPUTS, predict_review_aspects
from src.storage.sql_server_store import DEFAULT_DATABASE_NAME
from ui.charts import SENTIMENT_COLORS, apply_saas_theme
from ui.presentation import format_number
from ui.reporting import aspect_label_vn


SENTIMENT_NAMES = {"positive": "Tích cực", "negative": "Tiêu cực", "mixed": "Hỗn hợp"}
INPUT_COLUMNS = (*ROUTING_INPUTS, "product_id", "review_id", "sentiment_status")


@st.cache_resource(ttl=15, show_spinner=False)
def shared_absa_bundle(server: str, database: str):
    return load_active_absa(server=server, database=database)


@st.cache_data(show_spinner=False, max_entries=6)
def _predict_inputs(inputs, model_sha256, _bundle, bamibert_max_rows=None, use_bamibert=True):
    # model_sha256 participates in the key; the loaded estimator is not hashed.
    del model_sha256
    return predict_review_aspects(
        inputs, _bundle, bamibert_max_rows=bamibert_max_rows, use_bamibert=use_bamibert,
    )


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
        "no_vocabulary": "Nội dung ngoài vốn từ mô hình ABSA",
        "not_eligible": "Không đủ điều kiện phân tích ABSA",
        "unavailable": "Chưa có mô hình ABSA đang sử dụng",
    }.get(row.get("absa_prediction_status"), "Chưa có dự đoán ABSA")


def attach_absa_predictions(
    frame: pd.DataFrame, *, server=None, database=None, bamibert_max_rows: int | None = None,
    use_bamibert: bool = True,
) -> pd.DataFrame:
    """Attach by position; source and overall labels remain independent."""
    bundle = shared_absa_bundle(server or os.getenv("SQLSERVER_SERVER") or "localhost",
                                database or os.getenv("SQLSERVER_DATABASE") or DEFAULT_DATABASE_NAME)
    inputs = frame.loc[:, [c for c in INPUT_COLUMNS if c in frame]].reset_index(drop=True)
    digest = bundle["model_sha256"] if bundle else "unavailable"
    if bamibert_max_rows is None and use_bamibert is True:
        # Keep the small public helper compatible with existing integrations.
        predictions = _predict_inputs(inputs, digest, bundle)
    else:
        predictions = _predict_inputs(inputs, digest, bundle, bamibert_max_rows, use_bamibert)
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
    return _counts_from_pairs(absa_prediction_rows(frame))


def _counts_from_pairs(rows: pd.DataFrame) -> pd.DataFrame:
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
    partial = frame.get('absa_prediction_source', pd.Series('', index=frame.index)).eq(PARTIAL_SOURCE)
    if partial.any():
        st.caption(f"Có {format_number(int(partial.sum()))} đánh giá chờ nhận định chỉ giữ những ý có bằng chứng rõ theo quy tắc.")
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
            "Cảm xúc của sản phẩm theo khía cạnh" if product else "Cảm xúc theo từng khía cạnh",
            "Tỷ lệ tính riêng cho từng khía cạnh. n là số đánh giá có ý kiến về khía cạnh đó. Hàng có n dưới 10 được làm mờ.",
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
    st.caption(f"Có {format_number(pairs)} cặp khía cạnh–cảm xúc trong {format_number(with_opinion)} đánh giá. "
               "Một đánh giá có thể nhắc nhiều khía cạnh. Hỗn hợp nghĩa là vừa khen vừa chê cùng một khía cạnh.")
    with st.expander("Độ tin cậy mô hình", expanded=False):
        st.caption(f"Đã xử lý {format_number(predicted)}/{format_number(len(frame))} đánh giá. "
                   f"Trong số đã xử lý, {format_number(predicted - with_opinion)} đánh giá chưa phát hiện ý kiến thuộc 7 khía cạnh.")
        bamibert_rows = frame.get(
            "absa_prediction_source", pd.Series("", index=frame.index)
        ).eq("trained_bamibert")
        if bamibert_rows.any():
            run_id = (
                frame.loc[bamibert_rows, "absa_model_run_id"].iloc[0]
                if "absa_model_run_id" in frame else "bami_v1"
            )
            st.caption(f"BamiBERT · phiên bản {str(run_id)[:12]}.")
        elif model_info:
            score = model_info.get("report", {}).get("joint_pair_micro", {}).get("f1")
            score_text = f" · Pair-F1 trên test {format_number(score * 100, 2)}%" if score is not None else ""
            st.caption(f"Baseline TF-IDF + Logistic Regression · Phiên bản {str(model_info.get('run_id', ''))[:12]}{score_text}.")
        if len(frame) > predicted:
            st.caption(f"{format_number(len(frame) - predicted)} đánh giá chưa có dự đoán ABSA.")
        st.caption("Đây là kết quả dự đoán. Nên đọc bình luận gốc để kiểm tra các nhóm ít mẫu và cảm xúc Hỗn hợp.")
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
        st.caption(f"{format_number(len(display))} cặp phù hợp từ {format_number(rows['source_position'].nunique())} đánh giá. "
                   "Tệp tải xuống bao gồm toàn bộ các trang đang lọc.")
        if display.empty:
            st.info("Không có cặp khía cạnh và cảm xúc nào phù hợp.")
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
        page = st.number_input("Trang kết quả", min_value=1, max_value=max_page, key=f"{key}_page")
        start = (int(page) - 1) * 50
        st.dataframe(display.iloc[start:start + 50], hide_index=True, width="stretch")
        st.download_button("Tải cảm xúc theo khía cạnh", display.to_csv(index=False).encode("utf-8-sig"),
                           "cam_xuc_theo_khia_canh.csv", "text/csv", key=f"{key}_download", on_click="ignore")
