"""Admin controls for the trained, shared ABSA baseline."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from src.modeling.absa_workflow import train_shared_absa
from src.modeling.absa_data import ASPECTS, dataset_from_frame
from src.storage.absa_store import AbsaAnnotationStore
from src.storage.sql_server_store import DEFAULT_DATABASE_NAME
from src.modeling.absa_runtime import clear_absa_runtime_cache
from ui.presentation import format_number
from ui.reporting import aspect_label_vn


def _store(server, database):
    return AbsaAnnotationStore(server=server or "localhost", database_name=database or DEFAULT_DATABASE_NAME, initialize=False)


def _metric_text(report):
    pair = report.get("joint_pair_micro", {}) if isinstance(report, dict) else {}
    value = pair.get("f1")
    return "Chưa có" if value is None else f"{value * 100:.2f}%"


def render_absa_training(*, root: Path, server: str, database: str) -> None:
    st.title("Huấn luyện ABSA — cảm xúc theo khía cạnh")
    st.caption("Bộ dữ liệu và mô hình được dùng chung qua SQL Server. Nhãn đã lưu không bị thay đổi khi huấn luyện.")
    try:
        with _store(server, database) as store:
            bundle = store.load_absa_bundle()
            runs = store.list_model_runs(limit=20)
            active = store.active_model_run(include_model=False)
    except Exception as exc:
        st.error(f"Không đọc được dữ liệu ABSA trên SQL: {exc}")
        return
    train, test = bundle.get("train"), bundle.get("test")
    if train is None or test is None or train.empty or test.empty:
        st.error(f"Thiếu dữ liệu ABSA trên SQL: train={len(train) if train is not None else 0}, test={len(test) if test is not None else 0}.")
        return
    try:
        train_data, test_data = dataset_from_frame(train), dataset_from_frame(test)
    except ValueError as exc:
        st.error(f"Dữ liệu cần kiểm tra trước khi huấn luyện: {exc}")
        return
    c1, c2, c3 = st.columns(3)
    c1.metric("Tập train", format_number(len(train)))
    c2.metric("Tập test", format_number(len(test)))
    c3.metric("Mô hình đang dùng", "Có" if active else "Chưa chọn")
    st.info("Huấn luyện chọn trọng số bằng CV theo sản phẩm chỉ trên train. Test chỉ chấm sau khi chọn xong; các ô needs_review vẫn được mask.")
    if train is not None and not train.empty:
        pending = int((train["absa_complete"].astype("string").str.casefold() != "true").sum())
        st.caption(f"Train có {format_number(pending)} hàng còn pending và được mask ở đúng khía cạnh; không tự coi là tiêu cực.")
    with st.expander("Phân bố nhãn đã xác nhận theo từng khía cạnh"):
        rows = []
        for split, dataset in (("Train", train_data), ("Test", test_data)):
            for aspect in ASPECTS:
                rows.append({"Tập": split, "Khía cạnh": aspect_label_vn(aspect), **dataset.summary["support"][aspect]})
        st.dataframe(rows, hide_index=True, width="stretch")
    if st.button("Huấn luyện baseline ABSA từ SQL", type="primary", key="train_absa_shared"):
        try:
            with _store(server, database) as store:
                with st.spinner("Đang CV theo sản phẩm, fit train-only và chấm test…"):
                    result = train_shared_absa(store, output_root=root)
            st.session_state["absa_train_result"] = result
            st.success(f"Đã lưu mô hình {result['run_id'][:12]}… vào SQL. Mô hình chưa được bật trên dashboard.")
            st.rerun()
        except Exception as exc:
            st.error(f"Huấn luyện ABSA thất bại: {exc}")
    result = st.session_state.get("absa_train_result")
    if result:
        st.success(f"Lần chạy vừa hoàn tất · test pair-F1 {_metric_text(result['test_report'])} · runtime chưa tự bật")
    st.markdown("#### Mô hình đã lưu")
    if not runs:
        st.warning("Chưa có artifact ABSA. Hãy huấn luyện từ SQL trước.")
        return
    options = [row["run_id"] for row in runs]
    selected = st.selectbox("Chọn artifact để xem hoặc bật", options, key="absa_selected_run")
    current = next(row for row in runs if row["run_id"] == selected)
    report = current.get("report", {})
    st.caption(f"Run `{selected[:16]}…` · tạo {current.get('created_at', 'chưa rõ')} · Pair-F1 test: {_metric_text(report)}")
    if current.get("runtime_enabled"):
        st.success("Artifact này đang được dùng để dự đoán trên trang người dùng.")
    else:
        st.caption("Artifact này chỉ được lưu nghiên cứu cho đến khi quản trị viên bật rõ ràng.")
    if st.button("Bật mô hình đã chọn trên dashboard", key="activate_absa", disabled=bool(current.get("runtime_enabled"))):
        try:
            with _store(server, database) as store:
                store.select_active_model_run(selected, reason="Admin chọn mô hình ABSA trong Công cụ quản trị")
            clear_absa_runtime_cache()
            st.cache_data.clear()
            st.success("Đã bật mô hình ABSA. Các trang người dùng sẽ hiển thị cảm xúc theo khía cạnh sau khi tải lại dữ liệu.")
            st.rerun()
        except Exception as exc:
            st.error(f"Chưa bật được mô hình: {exc}")
    if active:
        if st.button("Tắt mô hình ABSA trên dashboard", key="disable_absa"):
            try:
                with _store(server, database) as store:
                    store.disable_active_model(reason="Admin tắt mô hình ABSA trong Công cụ quản trị")
                clear_absa_runtime_cache()
                st.cache_data.clear()
                st.success("Đã tắt dự đoán ABSA; mô hình cảm xúc toàn bình luận vẫn giữ nguyên.")
                st.rerun()
            except Exception as exc:
                st.error(f"Chưa tắt được mô hình: {exc}")
    with st.expander("Hỗ trợ lớp và giới hạn hiện tại"):
        st.write("Dự đoán chỉ phát cặp khía cạnh–cảm xúc khi mô hình có đủ vốn từ; không tự tạo evidence hoặc sửa nhãn gốc.")
        if report.get("per_aspect"):
            rows = []
            for aspect, values in report["per_aspect"].items():
                rows.append({"Khía cạnh": aspect_label_vn(aspect), "Support": values.get("joint_pair", {}).get("support", 0),
                             "Pair-F1": values.get("joint_pair", {}).get("f1")})
            st.dataframe(rows, hide_index=True, width="stretch")
