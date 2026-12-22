"""BamiBERT as an opt-in model: prepare it, allow it, and let each person switch it on.

The standard model stays the default. Pages only read answers prepared by a separate
process, so switching costs nothing and every page of one visit uses the same model.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Callable

import pandas as pd
import streamlit as st

from src.modeling import bamibert_runtime as runtime
from src.modeling import bamibert_store as store
from src.modeling.bamibert_runtime import eligible_texts
from ui.filters import default_filters, filter_reviews
from ui.messages import reader_message
from ui.presentation import format_number
from ui.reporting import attention_summary, model_provenance, overall_labels, scope_metrics


logger = logging.getLogger(__name__)
TOGGLE = "bamibert_dashboard_enabled"
TEST_REPORT = runtime.ROOT / "docs" / "full-check" / "2026-12-16-priority-5-bamibert" / "independent_test_report.json"
TYPED_WAIT_SECONDS = 90
_switched_on: set[str] = set()
UNREADABLE = "Chưa đọc được kết quả BamiBERT nên trang đang dùng mô hình tiêu chuẩn. Hãy báo quản trị viên."


# --- Each person's switch ----------------------------------------------------------

def render_toggle(login: str = "") -> None:
    """Shown once an administrator allowed BamiBERT and its answers are complete.

    ``login`` identifies this sign-in, so reloading the page keeps the choice.
    """
    try:
        offered = store.offered()
    except Exception:
        logger.exception("Could not read the BamiBERT settings")
        return
    if offered:
        if TOGGLE not in st.session_state:
            st.session_state[TOGGLE] = login in _switched_on
        chosen = st.checkbox(
            "Dùng mô hình BamiBERT", key=TOGGLE,
            help="Đọc nội dung theo ngữ cảnh, chính xác hơn mô hình tiêu chuẩn trên bộ đánh giá kiểm tra. "
                 "Số liệu cảm xúc trên mọi trang sẽ đổi theo. Chỉ áp dụng cho lượt truy cập của bạn, tắt lúc nào cũng được.",
        )
        if login and chosen:
            _switched_on.add(login)
        else:
            _switched_on.discard(login)


def session_answers(frame: pd.DataFrame) -> dict | None:
    """Prepared answers if this visitor switched BamiBERT on, otherwise ``None``.

    Reviews collected after the last preparation are queued here and keep the
    standard result, with a visible note, until their answer arrives.
    """
    if not st.session_state.get(TOGGLE):
        return None
    try:
        if not store.offered():
            return None
        answers = store.prepared()
        waiting = store.missing_texts(eligible_texts(frame))
        working = bool(waiting) and store.prepare_new(waiting)
    except Exception:
        logger.exception("Could not read the prepared BamiBERT results")
        st.warning(UNREADABLE)
        return None
    if working:
        _render_waiting(waiting)
    elif waiting:
        st.warning(f"{format_number(len(waiting))} nội dung mới chưa có kết quả BamiBERT nên tạm dùng mô hình tiêu chuẩn. "
                   "Việc tính đang dừng; quản trị viên có thể chạy tiếp ở Công cụ quản trị, mục Mô hình BamiBERT.")
    return answers


@st.fragment(run_every=5)
def _render_waiting(texts: list[str]) -> None:
    left = len(store.missing_texts(texts))
    if not left or not store.running():
        st.rerun()
    st.info(f"BamiBERT đang đọc {format_number(left)} nội dung mới, tạm dùng mô hình tiêu chuẩn cho các đánh giá này. "
            "Trang tự cập nhật khi xong.")


def typed_answers(frame: pd.DataFrame) -> dict | None:
    """Answers for a sentence typed by hand, waiting for the preparing process if needed."""
    if not st.session_state.get(TOGGLE) or not store.offered():
        return None
    texts = eligible_texts(frame)
    if store.missing_texts(texts) and store.prepare_new(texts):
        deadline = time.monotonic() + TYPED_WAIT_SECONDS
        while store.missing_texts(texts) and store.running() and time.monotonic() < deadline:
            time.sleep(0.3)
    return store.prepared()


# --- Administration ----------------------------------------------------------------

def _act(action: Callable, *args) -> None:
    """Button callback: report a failure after the rerun instead of losing it."""
    try:
        action(*args)
    except Exception as error:
        logger.exception("The BamiBERT action did not finish")
        st.session_state["bamibert_notice"] = "Chưa thực hiện được. " + reader_message(
            error, "Chi tiết nằm trong nhật ký máy chủ.")


def _start(texts: list[str]) -> None:
    store.enqueue(texts, complete=True)
    store.start_worker()


def _percent(value) -> str:
    return "Chưa có" if value is None else f"{format_number(float(value) * 100, 1)}%"


def _minutes(seconds: float) -> str:
    return "dưới 1 phút" if seconds < 60 else f"khoảng {format_number(round(seconds / 60))} phút"


def _test_scores() -> dict | None:
    """Scores of this exact checkpoint on the independent test, or nothing."""
    try:
        report = json.loads(TEST_REPORT.read_text(encoding="utf-8"))
        if report["artifacts"]["checkpoint_sha256"] != store.model_key():
            return None
        return {"accuracy": report["metrics"]["overall_accuracy"], "macro_f1": report["metrics"]["overall_macro_f1"],
                "pair_f1": report["metrics"]["absa_pair_micro_f1"], "rows": report["dataset"]["overall_scored"]}
    except (OSError, ValueError, KeyError, TypeError):
        logger.warning("Could not read the BamiBERT test report", exc_info=True)
        return None


def _render_scores(standard: dict | None) -> None:
    st.markdown("##### Độ chính xác trên bộ kiểm thử")
    rows = [(name, scores) for name, scores in (("Tiêu chuẩn (đang là mặc định)", standard), ("BamiBERT", _test_scores())) if scores]
    if not rows:
        st.caption("Chưa có điểm kiểm thử của mô hình đang cài.")
        return
    st.dataframe(pd.DataFrame([{
        "Mô hình": name, "Đoán đúng cảm xúc chung": _percent(item["accuracy"]),
        "F1 trung bình các nhãn": _percent(item["macro_f1"]), "F1 theo khía cạnh": _percent(item["pair_f1"]),
        "Đánh giá đã chấm": format_number(item["rows"]),
    } for name, item in rows]), hide_index=True, width="stretch")
    st.caption("F1 cân bằng giữa đoán đúng và không bỏ sót. Các đánh giá kiểm thử không được dùng để huấn luyện mô hình.")


@st.fragment(run_every=2)
def _render_progress(texts: list[str]) -> None:
    left = len(store.missing_texts(texts))
    state = store.worker()
    if not left or state["status"] != "running":
        st.rerun()
    done = len(texts) - left
    st.progress(done / len(texts), text=f"Đã đọc {format_number(done)}/{format_number(len(texts))} nội dung")
    if store.paused():
        st.caption("Đang dừng sau nhóm hiện tại…")
        return
    elapsed = max(state.get("seen", 0) - state.get("started", 0), 1)
    remaining = f" Còn {_minutes(left * elapsed / state['done'])}." if state.get("done") else " Đang nạp mô hình…"
    st.caption("Bạn có thể rời trang này hoặc đóng trình duyệt, việc tính vẫn tiếp tục." + remaining)
    st.button("Tạm dừng", key="bamibert_pause", on_click=_act, args=(store.request_stop,))


def _render_preparation(texts: list[str]) -> bool:
    """Draw the preparing step and say whether BamiBERT may be offered."""
    left, state = len(store.missing_texts(texts)), store.worker()
    if texts and not left and not store.ready():
        store.enqueue(texts, complete=True)
    ready = store.ready()
    st.markdown("##### Bước 1. Tính sẵn kết quả")
    if not texts:
        st.info("Chưa có đánh giá nào đủ điều kiện để phân tích.")
        return ready
    if not left:
        st.success(f"Đã có kết quả BamiBERT cho toàn bộ {format_number(len(texts))} nội dung.")
        return ready
    if state["status"] == "running":
        _render_progress(texts)
        return ready
    if state["status"] == "failed":
        st.error("Lần tính gần nhất bị dừng. " + reader_message(
            RuntimeError(state.get("error", "")), f"Chi tiết nằm trong tệp models/bamibert/{store.LOG_NAME}."))
    done = len(texts) - left
    if done:
        st.progress(done / len(texts), text=f"Đã đọc {format_number(done)}/{format_number(len(texts))} nội dung")
    st.caption("BamiBERT đọc từng nội dung một lần ở nền rồi lưu lại, nên các trang vẫn mở nhanh. "
               "Kết quả được lưu trên máy chủ này và giữ nguyên khi khởi động lại website.")
    problems = store.problems()
    for problem in problems:
        st.error(problem)
    st.button(f"{'Tính tiếp' if done else 'Tính kết quả cho'} {format_number(left)} nội dung" + (" còn lại" if done else ""),
              key="bamibert_prepare", type="primary", disabled=bool(problems), on_click=_act, args=(_start, texts))
    return ready


def _save_permission() -> None:
    _act(lambda: store.set_allowed(st.session_state["bamibert_allowed"]))


def _render_permission(ready: bool) -> None:
    st.markdown("##### Bước 2. Cho phép người dùng bật")
    state = store.permission()
    # The stored value is the truth: another administrator may have changed it.
    st.session_state["bamibert_allowed"] = store.allowed()
    st.toggle("Cho phép dùng BamiBERT", key="bamibert_allowed", on_change=_save_permission,
              disabled=state != "switch" or not (ready or store.allowed()))
    if state != "switch":
        st.caption(f"Máy chủ đang đặt {runtime.ENVIRONMENT_FLAG}, nên công tắc này bị khóa ở trạng thái "
                   f"{'bật' if state == 'on' else 'tắt'}. Xóa biến đó và khởi động lại website để dùng công tắc.")
    elif not ready:
        st.caption("Cần tính xong kết quả ở bước 1 trước.")
    elif store.allowed():
        st.caption("Thanh bên trái của mọi tài khoản có thêm ô “Dùng mô hình BamiBERT”, mặc định tắt. "
                   "Ai bật thì chỉ số liệu của người đó thay đổi. Tắt công tắc này là mọi người trở lại mô hình tiêu chuẩn.")
    else:
        st.caption("Đang tắt: mọi người dùng mô hình tiêu chuẩn. Có thể xem trước số liệu thay đổi ra sao ở bảng bên dưới.")


def _headline(view: pd.DataFrame) -> dict[str, int]:
    metrics, labels = scope_metrics(view), overall_labels(view)
    attention = attention_summary(view)
    return {
        "Tích cực": int(labels.eq("positive").sum()), "Hỗn hợp": int(labels.eq("mixed").sum()),
        "Tiêu cực": int(labels.eq("negative").sum()), "Đánh giá có ý tiêu cực": metrics.unfavorable,
        "Số sao không khớp nội dung": attention["mismatch_count"], "Đánh giá cần chú ý": attention["count"],
        "Ý kiến theo khía cạnh": metrics.pairs,
    }


def _render_changes(frame: pd.DataFrame, analyze: Callable) -> None:
    st.markdown("##### Số liệu thay đổi thế nào khi bật")
    with st.spinner("Đang so sánh hai mô hình…"):
        scope = filter_reviews(frame, default_filters())
        answers = store.prepared()
        standard = analyze(scope)
        deeper = analyze(runtime.apply_overall(scope, prepared=answers), bamibert=answers)
        before, after = _headline(standard), _headline(deeper)
    st.dataframe(pd.DataFrame([{
        "Chỉ số": name, "Tiêu chuẩn": format_number(value), "BamiBERT": format_number(after[name]),
        "Chênh lệch": f"{'+' if after[name] > value else ''}{format_number(after[name] - value)}",
    } for name, value in before.items()]), hide_index=True, width="stretch")
    changed = model_provenance(deeper)["overall_changed"]
    st.caption(f"Tính trên {format_number(len(scope))} đánh giá của bộ lọc mặc định. "
               f"{format_number(changed)} đánh giá đổi cảm xúc chung.")


def render_admin(frame: pd.DataFrame, analyze: Callable, standard_scores: Callable[[], dict | None]) -> None:
    """``frame`` holds every classified review; ``analyze`` attaches the per-aspect results."""
    from ui.components import render_page_header

    render_page_header("Mô hình BamiBERT", "Mô hình tùy chọn, đọc theo ngữ cảnh. Mặc định mọi trang vẫn dùng mô hình tiêu chuẩn.")
    notice = st.session_state.pop("bamibert_notice", None)
    if notice:
        st.error(notice)
    if not store.model_key():
        for problem in store.problems():
            st.error(problem)
        return
    try:
        ready = _render_preparation(eligible_texts(frame))
        _render_permission(ready)
    except Exception:
        logger.exception("Could not read the BamiBERT store")
        st.error("Chưa đọc được tệp kết quả BamiBERT trong models/bamibert. Hãy kiểm tra quyền ghi thư mục rồi tải lại trang.")
        return
    _render_scores(standard_scores())
    if ready:
        _render_changes(frame, analyze)