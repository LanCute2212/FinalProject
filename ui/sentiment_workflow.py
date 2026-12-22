"""Independent test annotation and experimental predictions for the Model Lab."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

from scripts.reserve_sentiment_holdout import reserve_reviews
from src.modeling.holdout_workflow import (
    SENTIMENT_CHOICES, accepted_test_label_sources, annotation_progress, load_reserved_test,
    save_holdout_results, update_reserved_test_label,
)
from src.modeling.sentiment_holdout import evaluate_holdout, predict_holdout
from src.modeling.experimental_holdout import (
    evaluate_experimental_holdout, predict_experimental_holdout,
)
from ui.messages import reader_message
from ui.presentation import format_number, spreadsheet_safe
from ui.components import render_kpi
from src.storage.annotation_store import clean_annotations
from src.sentiment_schema import LABEL_NAMES, EXCLUDE_CHOICE, SCHEMA_ID, compatible_model


logger = logging.getLogger(__name__)


def _signature(paths) -> str:
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.name.encode())
        digest.update(path.read_bytes() if path.exists() else b"missing")
    return digest.hexdigest()


def _test_binding(frame: pd.DataFrame) -> str:
    """Bind saved predictions to current identities, model text and human labels."""
    columns = ["platform", "product_id", "review_id", "text", "text_model",
               "sentiment_manual", "sentiment_source", "annotation_status", "label_schema",
               "adjudication_user_authorized"]
    canonical = frame.reindex(columns=columns).astype("string").fillna("")
    canonical["adjudication_user_authorized"] = canonical["adjudication_user_authorized"].str.strip().str.casefold().isin(("true", "1", "yes"))
    canonical = canonical.sort_values(["platform", "review_id"], kind="stable")
    return hashlib.sha256(canonical.to_json(orient="records", force_ascii=False).encode()).hexdigest()


def _saved_result(output_dir, reserved, model_path, metadata_path, metadata):
    """Load a result only while its model, texts and human decisions still match."""
    snapshot_path = output_dir / "test_snapshot.csv"
    if not snapshot_path.exists() or not metadata.get("model_sha256"):
        return None
    try:
        snapshot = pd.read_csv(snapshot_path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
        if _test_binding(snapshot) != _test_binding(reserved):
            return None
        model_hash = hashlib.sha256(model_path.read_bytes()).hexdigest()
        metadata_hash = hashlib.sha256(metadata_path.read_bytes()).hexdigest()
        if model_hash != metadata["model_sha256"]:
            return None
        for name in ("test", "predictions"):
            report_path, outcomes_path = output_dir / f"{name}_report.json", output_dir / f"{name}.csv"
            if not report_path.exists() or not outcomes_path.exists():
                continue
            report = json.loads(report_path.read_text(encoding="utf-8-sig"))
            if (report.get("model_sha256") != model_hash
                    or report.get("metadata_sha256") != metadata_hash
                    or report.get("label_schema") != SCHEMA_ID
                    or report.get("training_dataset_fingerprint") != metadata.get("training_dataset_fingerprint")
                    or report.get("test_snapshot_sha256") != hashlib.sha256(snapshot_path.read_bytes()).hexdigest()):
                continue
            if report.get("scored") and annotation_progress(reserved)["pending"]:
                continue
            outcomes = pd.read_csv(outcomes_path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
            return report, outcomes
    except (OSError, ValueError, KeyError):
        pass
    return None


def render_independent_test(*, training_path: Path, test_path: Path, processed_path: Path,
                            reference_path: Path, model_path: Path, metadata_path: Path,
                            output_dir: Path, repository=None) -> None:
    st.markdown("### Tập kiểm thử độc lập")

    try:
        reserved = repository.load_bundle()["test"] if repository else load_reserved_test(test_path)
    except (OSError, ValueError) as exc:
        logger.exception("Could not read the independent test set")
        st.error("Chưa đọc được tập kiểm thử. " + reader_message(exc, "Hãy kiểm tra kết nối dữ liệu rồi tải lại trang."))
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
                logger.exception("Could not create the independent test set")
                st.error("Chưa tạo được tập kiểm thử. " + reader_message(exc, "Hãy kiểm tra kết nối dữ liệu rồi thử lại."))
        return

    progress = annotation_progress(reserved)
    if repository:
        st.caption("Tập kiểm thử và nhãn chuẩn được lưu trong dữ liệu dùng chung.")
        st.button("Tải lại nhãn kiểm thử", key="refresh_holdout_labels")
    products = reserved[["platform", "product_id"]].drop_duplicates().shape[0] if "product_id" in reserved else 0
    with st.container(key="admin_holdout_summary"):
        total_col, labelled_col, pending_col = st.columns(3)
        with total_col:
            render_kpi("Mẫu kiểm thử", format_number(progress["total"]), delta=f"Từ {format_number(products)} sản phẩm")
        with labelled_col:
            render_kpi("Đã gán nhãn", format_number(progress["labelled"]), delta="Nhãn chuẩn dùng để đối chiếu")
        with pending_col:
            render_kpi("Còn chờ gán", format_number(progress["pending"]), delta=f"Đã loại {format_number(progress['excluded'])} mẫu")
    accepted = accepted_test_label_sources(reserved)
    labelled = (~reserved["annotation_status"].isin(("excluded", "needs_review"))
                & reserved["sentiment_manual"].isin(SENTIMENT_CHOICES) & accepted)
    assistant_count = int((labelled & reserved["sentiment_source"].eq("assistant_adjudicated")).sum())
    if assistant_count:
        manual_count = int((labelled & reserved["sentiment_source"].eq("manual")).sum())
        st.caption(f"Nguồn nhãn đối chiếu: {manual_count} nhãn do người gán · {assistant_count} nhãn do trợ lý phân xử theo ủy quyền của bạn.")

    # Annotation never displays ratings or machine predictions.
    with st.expander("Gán nhãn chuẩn kiểm thử để đối chiếu kết quả"):
        st.caption("Đọc nội dung và tự chọn nhãn trước khi xem dự đoán. Nhãn này chỉ dùng chấm điểm, được lưu riêng với nhãn huấn luyện.")
        include_done = st.checkbox("Hiện cả mẫu đã gán hoặc đã loại", key="holdout_show_done")
        pending = ~reserved["annotation_status"].eq("excluded") & (
            ~reserved["sentiment_manual"].isin(SENTIMENT_CHOICES) | ~accepted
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
                    logger.exception("Could not save a test label")
                    st.error("Chưa lưu được nhãn, phần bạn chọn vẫn được giữ. " + reader_message(exc, "Hãy kiểm tra kết nối rồi thử lại."))

    with st.container(key="admin_holdout_actions"):
        st.markdown("### Chạy kiểm thử")
        st.caption("Dự đoán bằng mô hình đã huấn luyện; chấm điểm sau khi hoàn tất nhãn chuẩn.")
        buttons = st.container(key="admin_holdout_action_buttons", horizontal=True)
        st.download_button("Tải tập kiểm thử (.csv)", clean_annotations(reserved).to_csv(index=False).encode("utf-8-sig"),
                           "test_data.csv", "text/csv", key="download_holdout")
    quality = st.expander("Độ tin cậy mô hình kiểm thử", expanded=False)

    ready = False
    metadata = {}
    if model_path.exists() and metadata_path.exists():
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8-sig"))
            ready = compatible_model(metadata)
        except (OSError, ValueError):
            pass
    experimental = metadata.get("label_source") == "ai_assisted"
    if experimental:
        with quality:
            st.caption(f"Mô hình đã học từ {format_number(metadata.get('training_samples', 0))} mẫu, nhãn có AI hỗ trợ. Tập kiểm thử riêng dùng để đối chiếu.")
    with quality:
        st.caption("Tập kiểm thử được giữ riêng với dữ liệu huấn luyện. Dự đoán và kết quả chấm điểm được lưu riêng với nhãn chuẩn.")
    if not ready:
        st.info("Hãy bổ sung nhãn Hỗn hợp và huấn luyện mô hình theo bộ nhãn mới trước khi dự đoán. Mô hình Trung tính cũ không dùng cho Hỗn hợp.")
    predict = buttons.button("Cho máy dự đoán tập kiểm thử", key="predict_holdout", disabled=not ready, type="primary")
    score = buttons.button("Chấm điểm bằng nhãn chuẩn kiểm thử", key="score_holdout",
                           disabled=not ready or bool(progress["pending"]) or not progress["labelled"])
    paths = (training_path, test_path, processed_path, reference_path, model_path, metadata_path)
    signature = _signature(paths)
    if predict or score:
        try:
            with st.spinner("Đang chạy mô hình đã học trên tập kiểm thử…"):
                runner = (evaluate_experimental_holdout if score else predict_experimental_holdout) if experimental else (evaluate_holdout if score else predict_holdout)
                report, outcomes = runner(
                    training_path, test_path, model_path, metadata_path,
                    processed_path=processed_path, reference_path=reference_path,
                )
                output_dir.mkdir(parents=True, exist_ok=True)
                if experimental:
                    (output_dir / "test_snapshot.csv").write_bytes(test_path.read_bytes())
                save_holdout_results(report, outcomes, output_dir)
            st.session_state["holdout_result"] = (signature, report, outcomes)
        except Exception as exc:
            st.session_state.pop("holdout_result", None)
            logger.exception("The independent test did not finish")
            st.error("Chưa chạy được kiểm thử. " + reader_message(exc, "Chi tiết nằm trong nhật ký máy chủ."))
    result = st.session_state.get("holdout_result")
    if ready and (not result or result[0] != signature):
        persisted = _saved_result(output_dir, reserved, model_path, metadata_path, metadata)
        if persisted:
            result = (signature, *persisted)
            st.session_state["holdout_result"] = result
    if result and ready and result[0] == signature and result[1].get("label_schema") == SCHEMA_ID:
        _, report, outcomes = result
        with st.container(key="admin_holdout_results"):
            st.markdown("### Kết quả kiểm thử")
            st.success(f"Đã dự đoán {format_number(len(outcomes))} nhận xét. Kết quả được lưu riêng, không sửa nhãn chuẩn.")
            if report["scored"]:
                accuracy_col, f1_col = st.columns(2)
                with accuracy_col:
                    render_kpi("Độ chính xác", f"{format_number(report['accuracy'] * 100, 1)}%", delta="Trên tập kiểm thử độc lập")
                with f1_col:
                    render_kpi("F1 trung bình các lớp", f"{format_number(report['macro_f1'] * 100, 1)}%", delta="Trung bình ba lớp cảm xúc")
                classes = LABEL_NAMES
                with st.expander("Chỉ số từng lớp và ma trận nhầm lẫn"):
                    metrics = pd.DataFrame(report["per_class"]).T.rename(index=classes, columns={"precision": "Độ chuẩn xác", "recall": "Tỷ lệ tìm đúng", "f1": "F1", "support": "Số mẫu"})
                    st.dataframe(metrics.style.format({"Số mẫu": format_number}))
                    st.caption("Ma trận nhầm lẫn: hàng là nhãn chuẩn, cột là dự đoán.")
                    st.dataframe(pd.DataFrame(report["confusion_matrix"], index=list(classes.values()), columns=list(classes.values())).style.format(format_number))
            st.download_button("Tải kết quả máy dự đoán (.csv)", spreadsheet_safe(outcomes).to_csv(index=False).encode("utf-8-sig"),
                               "ket_qua_kiem_thu.csv", "text/csv", key="download_holdout_predictions")
            with st.expander("Xem dự đoán của máy"):
                shown = outcomes[["review_id", "text", "sentiment_predicted"]].copy()
                shown["sentiment_predicted"] = shown["sentiment_predicted"].map(LABEL_NAMES)
                st.dataframe(shown.rename(columns={"review_id": "Mã đánh giá", "text": "Nhận xét", "sentiment_predicted": "Máy dự đoán"}), hide_index=True)
