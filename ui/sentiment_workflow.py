"""Independent test annotation and experimental predictions for the Model Lab."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

from scripts.reserve_sentiment_holdout import reserve_reviews
from src.modeling.holdout_workflow import (
    SENTIMENT_CHOICES, annotation_progress, load_reserved_test,
    save_holdout_results, update_reserved_test_label,
)
from src.modeling.sentiment_holdout import evaluate_holdout, predict_holdout
from ui.presentation import format_number
from src.storage.annotation_store import clean_annotations
from src.sentiment_schema import LABEL_NAMES, EXCLUDE_CHOICE, SCHEMA_ID, compatible_model


def _signature(paths) -> str:
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.name.encode())
        digest.update(path.read_bytes() if path.exists() else b"missing")
    return digest.hexdigest()


def render_independent_test(*, training_path: Path, test_path: Path, processed_path: Path,
                            reference_path: Path, model_path: Path, metadata_path: Path,
                            output_dir: Path, repository=None) -> None:
    st.markdown("##### Tập kiểm thử độc lập")
    st.caption("1. Giữ riêng tập kiểm thử → 2. Gán nhãn huấn luyện → 3. Huấn luyện → 4. Cho máy dự đoán tập kiểm thử.")
    try:
        reserved = repository.load_bundle()["test"] if repository else load_reserved_test(test_path)
    except (OSError, ValueError) as exc:
        st.error(f"Chưa đọc được tập kiểm thử: {exc}")
        return
    if reserved.empty:
        st.info("Tạo tập kiểm thử trước khi gán thêm nhãn huấn luyện. Các sản phẩm được giữ riêng sẽ không xuất hiện trong danh sách gán nhãn huấn luyện.")
        count = st.number_input("Số nhận xét kiểm thử", min_value=3, max_value=3000, value=300, step=3, key="holdout_count")
        if st.button("Tạo tập kiểm thử độc lập", key="reserve_holdout"):
            try:
                def read(path):
                    return pd.read_csv(path, encoding="utf-8-sig", dtype=dict.fromkeys(("platform", "product_id", "review_id"), "string")) if path.exists() else pd.DataFrame()
                with st.spinner("Đang chọn mẫu từ các sản phẩm chưa dùng để huấn luyện…"):
                    selected = reserve_reviews(read(processed_path), read(training_path), read(reference_path), count=int(count))
                    if repository:
                        repository.create_test(selected)
                    else:
                        test_path.parent.mkdir(parents=True, exist_ok=True)
                        selected.to_csv(test_path, encoding="utf-8-sig", index=False, mode="x")
                st.rerun()
            except (OSError, ValueError) as exc:
                st.error(f"Chưa tạo được tập kiểm thử: {exc}")
        return

    progress = annotation_progress(reserved)
    if repository:
        st.caption("Tập kiểm thử và nhãn chuẩn được lưu trên SQL Server dùng chung.")
        st.button("Tải lại nhãn kiểm thử", key="refresh_holdout_labels")
    products = reserved[["platform", "product_id"]].drop_duplicates().shape[0] if "product_id" in reserved else 0
    st.write(f"Đã giữ riêng **{format_number(progress['total'])} nhận xét** của **{format_number(products)} sản phẩm**.")
    st.caption(f"Nhãn chuẩn: {progress['labelled']} đã gán · {progress['pending']} chưa gán · {progress['excluded']} đã loại. Máy có thể dự đoán khi chưa có nhãn chuẩn; chỉ chấm độ chính xác sau khi gán xong.")

    # Annotation never displays ratings or machine predictions.
    with st.expander("Gán nhãn chuẩn kiểm thử để đối chiếu kết quả"):
        st.caption("Đọc nội dung và tự chọn nhãn trước khi xem dự đoán. Nhãn này chỉ dùng chấm điểm, được lưu riêng với nhãn huấn luyện.")
        include_done = st.checkbox("Hiện cả mẫu đã gán hoặc đã loại", key="holdout_show_done")
        pending = ~reserved["annotation_status"].eq("excluded") & (
            ~reserved["sentiment_manual"].isin(SENTIMENT_CHOICES) | ~reserved["sentiment_source"].eq("manual")
            | reserved["annotation_status"].eq("needs_review")
        )
        opened = st.session_state.get("test_annotation_editor") if repository else None
        if opened:
            pending |= reserved["platform"].eq(opened["identity"][0]) & reserved["review_id"].eq(opened["identity"][1])
        candidates = reserved if include_done else reserved.loc[pending]
        if candidates.empty:
            st.success("Đã xử lý toàn bộ mẫu kiểm thử.")
        else:
            index = st.selectbox("Chọn nhận xét kiểm thử", candidates.index.tolist(),
                                 format_func=lambda idx: f"{reserved.at[idx, 'platform']} · {reserved.at[idx, 'review_id']}",
                                 key="holdout_review")
            row = reserved.loc[index]
            if repository:
                identity = (str(row["platform"]), str(row["review_id"]))
                editor = st.session_state.get("test_annotation_editor")
                if not editor or editor["identity"] != identity:
                    editor = {"identity": identity, "record": row.to_dict()}
                    st.session_state["test_annotation_editor"] = editor
                if int(row["_annotation_version"]) != int(editor["record"]["_annotation_version"]):
                    st.warning("Nhãn kiểm thử đã được cập nhật ở phiên khác. Tải lại nhãn trước khi lưu.")
                if st.button("Tải lại nhãn kiểm thử đang chọn", key="reload_test_annotation"):
                    st.session_state["test_annotation_editor"] = {"identity": identity, "record": row.to_dict()}
                    st.rerun()
                row = pd.Series(editor["record"])
            st.text(str(row["text"]))
            choices = ("Chọn nhãn", *SENTIMENT_CHOICES, EXCLUDE_CHOICE)
            current = EXCLUDE_CHOICE if row["annotation_status"] == "excluded" else row["sentiment_manual"]
            with st.form(f"holdout_label_{index}"):
                sentiment = st.selectbox("Nhãn chuẩn kiểm thử", choices, index=choices.index(current) if current in choices else 0,
                                         key=f"test_sentiment_{row.get('_annotation_key', index)}_{row.get('_annotation_version', 0)}")
                submitted = st.form_submit_button("Lưu nhãn kiểm thử")
            if submitted:
                try:
                    if repository:
                        repository.save_test(row, sentiment, excluded=sentiment == choices[-1],
                                             labelled_at=datetime.now(timezone.utc).isoformat(),
                                             expected_version=int(row["_annotation_version"]))
                        st.session_state.pop("test_annotation_editor", None)
                    else:
                        update_reserved_test_label(
                            test_path, platform=row["platform"], review_id=row["review_id"],
                            sentiment=sentiment, excluded=sentiment == choices[-1],
                            labelled_at=datetime.now(timezone.utc).isoformat(),
                        )
                    st.rerun()
                except Exception as exc:
                    st.error(f"Chưa lưu được nhãn: {exc}")

    st.download_button("Tải tập kiểm thử (.csv)", clean_annotations(reserved).to_csv(index=False).encode("utf-8-sig"),
                       "manual_labels_test_independent.csv", "text/csv", key="download_holdout")
    st.caption("Dự đoán dưới đây là thử nghiệm của mô hình đã lưu. Kết quả không tự bật mô hình vào báo cáo vận hành.")
    ready = False
    if model_path.exists() and metadata_path.exists():
        try:
            ready = compatible_model(json.loads(metadata_path.read_text(encoding="utf-8-sig")))
        except (OSError, ValueError):
            pass
    if not ready:
        st.info("Hãy bổ sung nhãn Hỗn hợp và huấn luyện mô hình theo bộ nhãn mới trước khi dự đoán. Mô hình Trung tính cũ không dùng cho Hỗn hợp.")
    predict = st.button("Cho máy dự đoán tập kiểm thử", key="predict_holdout", disabled=not ready)
    score = st.button("Chấm điểm bằng nhãn chuẩn kiểm thử", key="score_holdout",
                      disabled=not ready or bool(progress["pending"]) or not progress["labelled"])
    paths = (training_path, test_path, processed_path, reference_path, model_path, metadata_path)
    signature = _signature(paths)
    if predict or score:
        try:
            with st.spinner("Đang chạy mô hình đã học trên tập kiểm thử…"):
                report, outcomes = (evaluate_holdout if score else predict_holdout)(
                    training_path, test_path, model_path, metadata_path,
                    processed_path=processed_path, reference_path=reference_path,
                )
                save_holdout_results(report, outcomes, output_dir)
            st.session_state["holdout_result"] = (signature, report, outcomes)
        except Exception as exc:
            st.session_state.pop("holdout_result", None)
            st.error(f"Chưa chạy được kiểm thử: {exc}")
    result = st.session_state.get("holdout_result")
    if result and ready and result[0] == signature and result[1].get("label_schema") == SCHEMA_ID:
        _, report, outcomes = result
        st.success(f"Đã dự đoán {len(outcomes)} nhận xét. Kết quả được lưu riêng, không sửa nhãn chuẩn.")
        if report["scored"]:
            st.write(f"Độ chính xác: **{report['accuracy']:.1%}** · F1 trung bình các lớp: **{report['macro_f1']:.3f}**")
            classes = LABEL_NAMES
            st.dataframe(pd.DataFrame(report["per_class"]).T.rename(index=classes, columns={"precision": "Độ chuẩn xác", "recall": "Tỷ lệ tìm đúng", "f1": "F1", "support": "Số mẫu"}))
            st.caption("Ma trận nhầm lẫn: hàng là nhãn chuẩn, cột là dự đoán.")
            st.dataframe(pd.DataFrame(report["confusion_matrix"], index=list(classes.values()), columns=list(classes.values())))
        st.download_button("Tải kết quả máy dự đoán (.csv)", outcomes.to_csv(index=False).encode("utf-8-sig"),
                           "ket_qua_kiem_thu.csv", "text/csv", key="download_holdout_predictions")
        with st.expander("Xem dự đoán của máy"):
            shown = outcomes[["review_id", "text", "sentiment_predicted"]].copy()
            shown["sentiment_predicted"] = shown["sentiment_predicted"].map(LABEL_NAMES)
            st.dataframe(shown.rename(columns={"review_id": "Mã đánh giá", "text": "Nhận xét", "sentiment_predicted": "Máy dự đoán"}), hide_index=True)
