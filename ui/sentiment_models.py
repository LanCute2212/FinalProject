"""Choose which overall-sentiment model the reports use, and go back if needed."""

from __future__ import annotations

import hashlib
import logging
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from scripts.publish_sentiment_dashboard import prepare
from src.modeling.ai_experiment import ai_experiment_paths
from src.modeling.sentiment_runtime import check_bundle
from src.storage.sentiment_bundle_store import SentimentBundleStore
from src.storage.sql_server_store import DEFAULT_DATABASE_NAME
from ui import jobs
from ui.messages import reader_message
from ui.presentation import format_number, format_time, version_label


logger = logging.getLogger(__name__)


def _store(server, database):
    return SentimentBundleStore(server=server or "localhost", database_name=database or DEFAULT_DATABASE_NAME,
                                initialize=False)


def _percent(value) -> str:
    return "Chưa có" if value is None else f"{format_number(float(value) * 100, 1)}%"


def _clear_prediction_caches() -> None:
    from ui.trained_sentiment import shared_sentiment_paths

    shared_sentiment_paths.clear()
    st.cache_data.clear()


def _finish(kind: str, message: str) -> None:
    """Results are shown after the rerun; a message drawn before it would vanish."""
    st.session_state["sentiment_model_notice"] = (kind, message)
    st.rerun()


def _new_candidate(root: Path, candidate, known: set[str]):
    """The latest trained model on this computer, unless it is already shared."""
    try:
        paths = candidate or ai_experiment_paths(root)
        if not paths:
            return None, ""
        digest = hashlib.sha256(Path(paths["model"]).read_bytes()).hexdigest()
    except (OSError, ValueError, KeyError):
        logger.warning("Could not read the locally trained model", exc_info=True)
        return None, ""
    return (None, "") if digest in known else (paths, digest)


def _render_candidate(root, server, database, paths, digest, active) -> None:
    st.markdown("##### Mô hình mới huấn luyện, chưa đưa vào báo cáo")
    st.caption(f"Mã mô hình: {digest[:8]}. Chấm điểm trước để so sánh với bản đang dùng. Báo cáo chưa thay đổi ở bước này.")
    st.button("Chấm điểm mô hình mới", key="score_sentiment_candidate", on_click=jobs.request, args=("sentiment_scoring",),
              disabled=jobs.requested("sentiment_scoring"))
    if jobs.requested("sentiment_scoring"):
        def score():
            with tempfile.TemporaryDirectory(prefix="sentiment_candidate_") as directory:
                files, manifest, report = prepare(root, output=Path(directory), candidate=paths)
            check_bundle(files, manifest)
            return {"digest": digest, "files": files, "manifest": manifest, "report": report}

        with st.spinner("Đang chấm điểm trên tập kiểm thử…"):
            job = jobs.run_requested("sentiment_scoring", score)
        if job.error:
            _finish("error", "Chưa chấm được mô hình mới, báo cáo không thay đổi. "
                    + reader_message(job.error, "Chi tiết nằm trong nhật ký máy chủ."))
        st.session_state["sentiment_scored_candidate"] = job.value
        st.rerun()
    scored = st.session_state.get("sentiment_scored_candidate")
    if not scored or scored["digest"] != digest:
        return
    manifest, report = scored["manifest"], scored["report"]
    comparison = [("Mô hình mới", manifest)] + ([("Đang dùng trên báo cáo", active["manifest"])] if active else [])
    st.dataframe(pd.DataFrame([{
        "Mô hình": name, "Độ chính xác": _percent(item.get("test_accuracy")),
        "F1 trung bình các nhãn": _percent(item.get("test_macro_f1")),
        "Mẫu huấn luyện": format_number(item.get("train_rows")), "Mẫu đã chấm": format_number(item.get("scored_test_rows")),
    } for name, item in comparison]), hide_index=True, width="stretch")
    current = active["manifest"].get("test_accuracy") if active else None
    if current is not None and manifest.get("test_accuracy") is not None and manifest["test_accuracy"] < current:
        st.warning("Mô hình mới đoán đúng ít hơn bản đang dùng. Nên giữ bản đang dùng.")
    if active and active["manifest"].get("scored_test_rows") != report["test_samples"]:
        st.caption("Hai mô hình được chấm trên số mẫu khác nhau, nên chỉ so sánh tương đối.")
    with st.popover("Đưa mô hình mới vào báo cáo", key="publish_sentiment_confirm"):
        st.markdown("Mọi trang báo cáo sẽ dùng mô hình mới và số liệu cảm xúc có thể thay đổi. Bản đang dùng vẫn được lưu để quay lại.")
        st.button("Xác nhận đưa vào báo cáo", key="publish_sentiment", type="primary",
                  on_click=jobs.request, args=("sentiment_publish",), disabled=jobs.requested("sentiment_publish"))
    if jobs.requested("sentiment_publish"):
        def publish():
            with _store(server, database) as store:
                return store.publish(scored["files"], {**manifest, "runtime_enabled": True, "user_authorized": True})

        with st.spinner("Đang lưu mô hình…"):
            job = jobs.run_requested("sentiment_publish", publish)
        if job.error:
            _finish("error", "Chưa đưa được mô hình mới vào báo cáo, bản cũ vẫn được dùng. "
                    + reader_message(job.error, "Chi tiết nằm trong nhật ký máy chủ."))
        _clear_prediction_caches()
        # Training and testing go back to the shared copy, which now is this model.
        for name in ("sentiment_scored_candidate", "sentiment_training_candidate", "sentiment_selected_bundle"):
            st.session_state.pop(name, None)
        _finish("success", "Báo cáo đã chuyển sang mô hình mới. Muốn quay lại, chọn bản cũ trong danh sách bên dưới.")


def render_sentiment_models(*, root: Path, server: str, database: str, candidate=None) -> None:
    st.markdown("### Mô hình đang dùng trên báo cáo")
    notice = st.session_state.pop("sentiment_model_notice", None)
    if notice:
        getattr(st, notice[0])(notice[1])
    try:
        with _store(server, database) as store:
            bundles = store.list_bundles()
    except Exception:
        logger.exception("Could not list the shared sentiment models")
        st.error("Chưa đọc được danh sách mô hình. Hãy kiểm tra kết nối dữ liệu rồi tải lại trang.")
        return
    active = next((item for item in bundles if item["active"]), None)
    if active:
        manifest = active["manifest"]
        st.markdown(f"Bản lưu lúc **{format_time(active['published_at'])}**, đoán đúng **{_percent(manifest.get('test_accuracy'))}** "
                    f"trên {format_number(manifest.get('scored_test_rows'))} nhận xét kiểm thử mà mô hình chưa từng học.")
    else:
        st.warning("Chưa chọn mô hình nào, nên các trang báo cáo chưa đoán được cảm xúc.")
    paths, digest = _new_candidate(root, candidate, {item["manifest"].get("model_sha256") for item in bundles})
    if paths:
        _render_candidate(root, server, database, paths, digest, active)
    st.markdown("##### Các bản đã lưu")
    if not bundles:
        st.info("Chưa có bản nào được lưu.")
        return
    options = {item["bundle_id"]: item for item in bundles}
    if st.session_state.get("sentiment_selected_bundle") not in options:
        st.session_state["sentiment_selected_bundle"] = (active or bundles[0])["bundle_id"]
    chosen = st.selectbox(
        "Chọn bản để xem hoặc dùng lại", list(options), key="sentiment_selected_bundle",
        format_func=lambda name: version_label(options[name]["published_at"], options[name]["manifest"].get("test_accuracy"),
                                               name, options[name]["active"], measure="độ chính xác"),
    )
    selected = options[chosen]["manifest"]
    st.caption(f"Học từ {format_number(selected.get('train_rows'))} nhận xét · độ chính xác {_percent(selected.get('test_accuracy'))} · "
               f"F1 trung bình các nhãn {_percent(selected.get('test_macro_f1'))}. F1 cân bằng giữa đoán đúng và không bỏ sót.")
    if options[chosen]["active"]:
        st.caption("Đây là bản đang dùng." if len(options) > 1 else
                   "Đây là bản duy nhất và đang được dùng. Khi có bản mới, bạn có thể quay lại bản này tại đây.")
        return
    with st.popover("Dùng bản này cho báo cáo", key="activate_sentiment_confirm"):
        st.markdown("Mọi trang báo cáo sẽ chuyển sang bản này và số liệu cảm xúc có thể thay đổi. Bản hiện tại vẫn được lưu.")
        if st.button("Xác nhận chuyển", key="activate_sentiment", type="primary"):
            try:
                with _store(server, database) as store:
                    store.activate_bundle(chosen)
            except Exception as error:
                logger.exception("Could not switch the shared sentiment model")
                _finish("error", "Chưa chuyển được, bản cũ vẫn được dùng. "
                        + reader_message(error, "Hãy kiểm tra kết nối dữ liệu rồi thử lại."))
            _clear_prediction_caches()
            _finish("success", f"Báo cáo đã chuyển sang bản lưu lúc {format_time(options[chosen]['published_at'])}.")