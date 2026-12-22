"""Admin controls for the trained, shared ABSA baseline."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.modeling.absa_workflow import train_shared_absa
from src.modeling.absa_data import ASPECTS, dataset_from_frame
from src.storage.absa_store import AbsaAnnotationStore
from src.storage.sql_server_store import DEFAULT_DATABASE_NAME
from src.modeling.absa_runtime import clear_absa_runtime_cache
from ui.components import render_kpi, render_page_header
from ui.presentation import format_number
from ui.reporting import aspect_label_vn


def _store(server, database):
    return AbsaAnnotationStore(
        server=server or "localhost", database_name=database or DEFAULT_DATABASE_NAME,
        initialize=False, check_database=False,
    )


def _metric_text(report):
    pair = report.get("joint_pair_micro", {}) if isinstance(report, dict) else {}
    value = pair.get("f1")
    return "Chưa có" if value is None else f"{value * 100:.2f}%"


def _clear_prediction_caches():
    from ui.trained_absa import shared_absa_bundle
    clear_absa_runtime_cache()
    shared_absa_bundle.clear()
    st.cache_data.clear()


def render_absa_training(*, root: Path, server: str, database: str) -> None:
    render_page_header(
        "Huấn luyện ABSA", "Quản lý mô hình cảm xúc theo khía cạnh và chọn phiên bản dùng trên báo cáo.",
    )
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
    with st.container(key="admin_absa_summary"):
        c1, c2, c3 = st.columns(3)
        with c1:
            render_kpi("Tập train", format_number(len(train)), delta="Mẫu dùng để huấn luyện")
        with c2:
            render_kpi("Tập test", format_number(len(test)), delta="Mẫu dùng để kiểm thử")
        with c3:
            render_kpi("Mô hình đang dùng", "Có" if active else "Chưa chọn", delta="Trên các trang báo cáo")
    training_panel = st.container(key="admin_absa_training")
    models_panel = st.container(key="admin_absa_models")
    with st.container(key="admin_absa_quality"):
        quality = st.expander("Độ tin cậy mô hình", expanded=False)
    with quality:
        st.caption("Bộ dữ liệu và mô hình được dùng chung qua SQL Server. Nhãn đã lưu không bị thay đổi khi huấn luyện.")
        st.info("Huấn luyện chọn trọng số bằng CV theo sản phẩm chỉ trên train. Test chỉ chấm sau khi chọn xong; các ô needs_review vẫn được mask.")
        if train is not None and not train.empty:
            pending = int((train["absa_complete"].astype("string").str.casefold() != "true").sum())
            st.caption(f"Train có {format_number(pending)} hàng còn pending và được mask ở đúng khía cạnh; không tự coi là tiêu cực.")
        st.markdown("#### Phân bố nhãn đã xác nhận theo từng khía cạnh")
        rows = []
        for split, dataset in (("Train", train_data), ("Test", test_data)):
            for aspect in ASPECTS:
                rows.append({"Tập": split, "Khía cạnh": aspect_label_vn(aspect), **dataset.summary["support"][aspect]})
        distribution = pd.DataFrame(rows)
        st.dataframe(distribution.style.format(format_number, subset=distribution.select_dtypes("number").columns), hide_index=True, width="stretch")
    with training_panel:
        st.markdown("### Huấn luyện mô hình")
        st.caption("Tạo một phiên bản mới từ nhãn đã lưu, sau đó chọn mô hình để sử dụng trên báo cáo.")
        if st.button("Huấn luyện baseline ABSA từ SQL", type="primary", key="train_absa_shared"):
            try:
                with _store(server, database) as store:
                    with st.spinner("Đang CV theo sản phẩm, fit train-only và chấm test…"):
                        result = train_shared_absa(store, output_root=root)
                st.session_state["absa_train_result"] = result
                st.success("Đã lưu mô hình mới. Bạn có thể chọn phiên bản để sử dụng trên báo cáo.")
                st.rerun()
            except Exception as exc:
                st.error(f"Huấn luyện ABSA thất bại: {exc}")
        result = st.session_state.get("absa_train_result")
        if result:
            st.success("Lượt huấn luyện vừa hoàn tất. Xem kết quả kiểm thử trong Độ tin cậy mô hình.")
            with quality:
                st.caption(f"Lượt vừa hoàn tất: {result['run_id'][:12]}… · Pair-F1 test {_metric_text(result['test_report'])}.")
    with models_panel:
        st.markdown("### Mô hình đã lưu")
        if not runs:
            st.info("Chưa có mô hình ABSA đã lưu. Hãy huấn luyện để tạo phiên bản đầu tiên.")
            return
        options = [row["run_id"] for row in runs]
        # Prefer the active model on first visit; retained choices must still exist.
        if st.session_state.get("absa_selected_run") not in options:
            st.session_state["absa_selected_run"] = active["run_id"] if active and active["run_id"] in options else options[0]
        selected = st.selectbox("Chọn mô hình để xem hoặc bật", options, key="absa_selected_run",
                                format_func=lambda run_id: run_id[:12] + (" · đang dùng" if active and active["run_id"] == run_id else ""))
        current = next(row for row in runs if row["run_id"] == selected)
        report = current.get("report", {})
        if current.get("runtime_enabled"):
            st.success("Mô hình này đang được dùng để dự đoán trên các trang báo cáo.")
        else:
            st.caption("Mô hình này đã được lưu. Bấm Bật mô hình đã chọn để sử dụng trên báo cáo.")
        actions = st.container(key="admin_absa_actions", horizontal=True)
        if actions.button("Bật mô hình đã chọn trên dashboard", key="activate_absa", disabled=bool(current.get("runtime_enabled"))):
            try:
                with _store(server, database) as store:
                    store.select_active_model_run(selected, reason="Admin chọn mô hình ABSA trong Công cụ quản trị")
                _clear_prediction_caches()
                st.success("Đã bật mô hình ABSA. Các trang người dùng sẽ hiển thị cảm xúc theo khía cạnh sau khi tải lại dữ liệu.")
                st.rerun()
            except Exception as exc:
                st.error(f"Chưa bật được mô hình: {exc}")
        if active:
            if actions.button("Tắt mô hình ABSA trên dashboard", key="disable_absa"):
                try:
                    with _store(server, database) as store:
                        store.disable_active_model(reason="Admin tắt mô hình ABSA trong Công cụ quản trị")
                    _clear_prediction_caches()
                    st.success("Đã tắt dự đoán ABSA; mô hình cảm xúc toàn bình luận vẫn giữ nguyên.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Chưa tắt được mô hình: {exc}")
    with quality:
        st.markdown("#### Kết quả của mô hình đang chọn")
        st.caption(f"Run `{selected[:16]}…` · tạo {current.get('created_at', 'chưa rõ')} · Pair-F1 test: {_metric_text(report)}")
        st.write("Dự đoán chỉ phát cặp khía cạnh–cảm xúc khi mô hình có đủ vốn từ; không tự tạo evidence hoặc sửa nhãn gốc.")
        if report.get("per_aspect"):
            rows = []
            for aspect, values in report["per_aspect"].items():
                rows.append({"Khía cạnh": aspect_label_vn(aspect), "Support": values.get("joint_pair", {}).get("support", 0),
                             "Pair-F1": values.get("joint_pair", {}).get("f1")})
            st.dataframe(pd.DataFrame(rows).style.format({"Support": format_number}), hide_index=True, width="stretch")
