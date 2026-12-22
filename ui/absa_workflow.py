"""Admin controls for the trained, shared ABSA baseline."""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
import streamlit as st

from src.modeling.absa_workflow import train_shared_absa
from src.modeling.absa_data import ASPECTS, dataset_from_frame
from src.storage.absa_store import AbsaAnnotationStore
from src.storage.sql_server_store import DEFAULT_DATABASE_NAME
from src.modeling.absa_runtime import clear_absa_runtime_cache
from ui import jobs
from ui.components import render_kpi, render_page_header
from ui.messages import reader_message
from ui.presentation import format_number, format_time, version_label
from ui.reporting import aspect_label_vn


logger = logging.getLogger(__name__)
SENTIMENT_COLUMNS = {"positive": "Tích cực", "negative": "Tiêu cực", "mixed": "Hỗn hợp"}


def _store(server, database):
    return AbsaAnnotationStore(
        server=server or "localhost", database_name=database or DEFAULT_DATABASE_NAME,
        initialize=False, check_database=False,
    )


def _score(report):
    pair = report.get("joint_pair_micro", {}) if isinstance(report, dict) else {}
    return pair.get("f1")


def _metric_text(report):
    value = _score(report)
    return "Chưa có" if value is None else f"{format_number(value * 100, 1)}%"


def _finish(kind, message):
    """Results are shown after the rerun; a message drawn before it would vanish."""
    st.session_state["absa_notice"] = (kind, message)
    st.rerun()


def _clear_prediction_caches():
    from ui.trained_absa import shared_absa_bundle
    clear_absa_runtime_cache()
    shared_absa_bundle.clear()
    st.cache_data.clear()


def render_absa_training(*, root: Path, server: str, database: str) -> None:
    render_page_header(
        "Huấn luyện ABSA", "Huấn luyện mô hình đoán khen hay chê theo từng khía cạnh, rồi chọn bản dùng trên báo cáo.",
    )
    notice = st.session_state.pop("absa_notice", None)
    if notice:
        getattr(st, notice[0])(notice[1])
    try:
        with _store(server, database) as store:
            bundle = store.load_absa_bundle()
            runs = store.list_model_runs(limit=20)
            active = store.active_model_run(include_model=False)
    except Exception:
        logger.exception("Could not read the shared ABSA data")
        st.error("Chưa đọc được dữ liệu và mô hình theo khía cạnh. Hãy kiểm tra kết nối dữ liệu rồi tải lại trang; chi tiết nằm trong nhật ký máy chủ.")
        return
    train, test = bundle.get("train"), bundle.get("test")
    if train is None or test is None or train.empty or test.empty:
        st.error(f"Chưa đủ nhãn theo khía cạnh: có {format_number(len(train) if train is not None else 0)} mẫu huấn luyện "
                 f"và {format_number(len(test) if test is not None else 0)} mẫu kiểm thử. Cần có cả hai loại mẫu.")
        return
    try:
        train_data, test_data = dataset_from_frame(train), dataset_from_frame(test)
    except ValueError as exc:
        logger.exception("The shared ABSA labels are not ready for training")
        st.error("Nhãn theo khía cạnh cần được kiểm tra trước khi huấn luyện. " + reader_message(exc, "Chi tiết nằm trong nhật ký máy chủ."))
        return
    with st.container(key="admin_absa_summary"):
        c1, c2, c3 = st.columns(3)
        with c1:
            render_kpi("Mẫu huấn luyện", format_number(len(train)), delta="Nhận xét để mô hình học")
        with c2:
            render_kpi("Mẫu kiểm thử", format_number(len(test)), delta="Để riêng, chỉ dùng chấm điểm")
        with c3:
            render_kpi("Mô hình đang dùng", "Có" if active else "Chưa chọn", delta="Trên các trang báo cáo")
    st.caption("Chỉ tính nhận xét đã có nhãn theo khía cạnh, nên số mẫu có thể ít hơn trang Huấn luyện / kiểm thử.")
    training_panel = st.container(key="admin_absa_training")
    models_panel = st.container(key="admin_absa_models")
    with st.container(key="admin_absa_quality"):
        quality = st.expander("Độ tin cậy mô hình", expanded=False)
    with quality:
        st.caption("Dữ liệu và mô hình được dùng chung cho mọi máy trong nhóm. Huấn luyện không làm thay đổi nhãn đã lưu.")
        st.info("Mô hình chỉ học từ mẫu huấn luyện. Mẫu kiểm thử được chấm sau cùng, nên điểm cho biết mô hình đoán tốt tới đâu với nhận xét chưa từng thấy. "
                "Những khía cạnh còn chờ xem lại không được tính vào điểm.")
        if train is not None and not train.empty:
            unfinished = int((train["absa_complete"].astype("string").str.casefold() != "true").sum())
            st.caption(f"{format_number(unfinished)} mẫu huấn luyện chưa gán xong mọi khía cạnh. Khía cạnh chưa gán được bỏ qua, không tính là chê.")
        st.markdown("#### Phân bố nhãn đã xác nhận theo từng khía cạnh")
        rows = []
        for split, dataset in (("Huấn luyện", train_data), ("Kiểm thử", test_data)):
            for aspect in ASPECTS:
                rows.append({"Tập": split, "Khía cạnh": aspect_label_vn(aspect), **{SENTIMENT_COLUMNS.get(name, name): count for name, count in dataset.summary["support"][aspect].items()}})
        distribution = pd.DataFrame(rows)
        st.dataframe(distribution.style.format(format_number, subset=distribution.select_dtypes("number").columns), hide_index=True, width="stretch")
    with training_panel:
        st.markdown("### Huấn luyện mô hình")
        st.caption("Tạo một bản mới từ nhãn đã lưu. Báo cáo vẫn dùng bản cũ cho tới khi bạn bật bản mới ở bên dưới.")
        st.button("Huấn luyện mô hình mới", type="primary", key="train_absa_shared",
                  on_click=jobs.request, args=("absa_training",), disabled=jobs.requested("absa_training"))
        if jobs.requested("absa_training"):
            def train_once():
                with _store(server, database) as store:
                    return train_shared_absa(store, output_root=root)

            with st.spinner("Đang huấn luyện và chấm điểm. Việc này mất vài phút, hãy giữ trang này mở…"):
                job = jobs.run_requested("absa_training", train_once)
            if job.error:
                _finish("error", "Chưa huấn luyện được, mô hình đang dùng không thay đổi. "
                        + reader_message(job.error, "Chi tiết nằm trong nhật ký máy chủ."))
            st.session_state["absa_train_result"] = job.value
            st.rerun()
        result = st.session_state.get("absa_train_result")
        if result:
            st.success(f"Đã huấn luyện xong. Điểm F1 trên mẫu kiểm thử: {_metric_text(result['test_report'])}, mã {result['run_id'][:8]}. "
                       "Muốn dùng bản này, chọn nó trong Mô hình đã lưu rồi bật.")
    with models_panel:
        st.markdown("### Mô hình đã lưu")
        if not runs:
            st.info("Chưa có mô hình nào được lưu. Hãy huấn luyện để tạo bản đầu tiên.")
            return
        by_run = {row["run_id"]: row for row in runs}
        options = list(by_run)
        # Prefer the active model on first visit; retained choices must still exist.
        if st.session_state.get("absa_selected_run") not in options:
            st.session_state["absa_selected_run"] = active["run_id"] if active and active["run_id"] in options else options[0]
        selected = st.selectbox("Chọn mô hình để xem hoặc bật", options, key="absa_selected_run",
                                format_func=lambda run_id: version_label(
                                    by_run[run_id].get("created_at"), _score(by_run[run_id].get("report", {})), run_id,
                                    bool(active and active["run_id"] == run_id), measure="F1"))
        current = next(row for row in runs if row["run_id"] == selected)
        report = current.get("report", {})
        if current.get("runtime_enabled"):
            st.caption("Các trang báo cáo đang dùng bản này.")
        else:
            st.caption("Bản này chưa được dùng. Bấm Bật mô hình đã chọn để dùng trên báo cáo.")
        actions = st.container(key="admin_absa_actions", horizontal=True)
        if actions.button("Bật mô hình đã chọn", key="activate_absa", disabled=bool(current.get("runtime_enabled"))):
            try:
                with _store(server, database) as store:
                    store.select_active_model_run(selected, reason="Admin chọn mô hình ABSA trong Công cụ quản trị")
            except Exception as exc:
                logger.exception("Could not activate the ABSA model")
                _finish("error", "Chưa bật được mô hình, bản cũ vẫn được dùng. " + reader_message(exc, "Hãy kiểm tra kết nối dữ liệu rồi thử lại."))
            _clear_prediction_caches()
            st.session_state.pop("absa_train_result", None)
            _finish("success", f"Đã bật bản {format_time(current.get('created_at'))}. Các trang báo cáo dùng bản này từ bây giờ.")
        if active:
            with actions.popover("Tắt mô hình theo khía cạnh", key="disable_absa_confirm"):
                st.markdown("Các trang báo cáo sẽ không còn cảm xúc theo từng khía cạnh, và số đánh giá có ý tiêu cực sẽ giảm. "
                            "Cảm xúc chung không đổi. Bạn có thể bật lại bất cứ lúc nào.")
                confirmed = st.button("Xác nhận tắt", key="disable_absa", type="primary")
            if confirmed:
                try:
                    with _store(server, database) as store:
                        store.disable_active_model(reason="Admin tắt mô hình ABSA trong Công cụ quản trị")
                except Exception as exc:
                    logger.exception("Could not disable the ABSA model")
                    _finish("error", "Chưa tắt được mô hình, báo cáo không thay đổi. " + reader_message(exc, "Hãy kiểm tra kết nối dữ liệu rồi thử lại."))
                _clear_prediction_caches()
                _finish("success", "Đã tắt mô hình theo khía cạnh. Cảm xúc chung vẫn hoạt động như cũ.")
    with quality:
        st.markdown("#### Kết quả của mô hình đang chọn")
        st.caption(f"Bản {format_time(current.get('created_at'))} · mã {selected[:8]} · điểm F1 trên mẫu kiểm thử: {_metric_text(report)}")
        st.write("Điểm F1 tính trên việc đoán đúng cả khía cạnh lẫn khen hay chê, cân bằng giữa đoán đúng và không bỏ sót; càng gần 100% càng tốt. "
                 "Khi nhận xét dùng từ mô hình chưa từng gặp, mô hình bỏ qua thay vì đoán bừa.")
        if report.get("per_aspect"):
            rows = []
            for aspect, values in report["per_aspect"].items():
                rows.append({"Khía cạnh": aspect_label_vn(aspect), "Số mẫu có nhắc tới": values.get("joint_pair", {}).get("support", 0),
                             "Điểm F1": values.get("joint_pair", {}).get("f1")})
            st.dataframe(pd.DataFrame(rows).style.format({
                "Số mẫu có nhắc tới": format_number,
                "Điểm F1": lambda value: "Chưa có" if pd.isna(value) else f"{format_number(value * 100, 1)}%",
            }), hide_index=True, width="stretch")
