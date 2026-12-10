"""Seller collection workflow; background work never calls Streamlit APIs."""

from __future__ import annotations

from dataclasses import asdict
import logging
from pathlib import Path
import queue
import threading
from typing import Callable, MutableMapping

import pandas as pd
import streamlit as st

from src.crawler.product_links import parse_product_link
from ui.presentation import display_review_table, format_number, review_csv_bytes


logger = logging.getLogger(__name__)
# Protect read/merge/write of the existing CSV files between browser threads.
# This lock is process local; SQL remains the shared source across app instances.
collection_write_lock = threading.RLock()


def product_preparation_context(history: pd.DataFrame, incoming: pd.DataFrame) -> pd.DataFrame:
    """Replace fetched identities while retaining their previous canonical order.

    Duplicate detection keeps the first matching text. Re-appending a fetched
    canonical row after its old duplicates would otherwise invalidate that row
    while leaving every unfetched duplicate unchanged in storage.
    """
    identity = ["platform", "product_id", "review_id"]
    positions, priorities = {}, {}
    for position, row in enumerate(history.to_dict("records")):
        key = tuple(row[column] for column in identity)
        positions[key] = position
        flag = str(row.get("is_duplicate", "")).strip().casefold()
        priorities[key] = 0 if flag in {"false", "0", "0.0"} else 2 if flag in {"true", "1", "1.0"} else 1
    incoming_keys = set(incoming[identity].itertuples(index=False, name=None))
    if not history.empty:
        history = history.loc[[key not in incoming_keys for key in history[identity].itertuples(index=False, name=None)]]
    context = pd.concat([history, incoming], ignore_index=True)
    keys = list(context[identity].itertuples(index=False, name=None))
    order = sorted(range(len(context)), key=lambda i: (
        priorities.get(keys[i], 1), positions.get(keys[i], len(positions) + i),
    ))
    return context.iloc[order].reset_index(drop=True)


def collection_running(state: MutableMapping) -> bool:
    job = state.get("collection_job")
    return bool(job and not job.get("done", False))


def start_collection_job(state: MutableMapping, worker: Callable, kwargs: dict,
                         thread_factory: Callable | None = None) -> bool:
    """Start once per browser; a completed but unread queue still counts as running."""
    if collection_running(state):
        return False
    events = queue.Queue()
    job = {"events": events, "logs": [], "done": False, "result": None,
           "stage": "Đang kết nối với nguồn đánh giá…", "cache_cleared": False}
    thread = (thread_factory or threading.Thread)(target=worker, kwargs={**kwargs, "log_queue": events}, daemon=True)
    job["thread"] = thread
    state["collection_job"] = job
    try:
        thread.start()
    except Exception:
        state.pop("collection_job", None)
        raise
    return True


def drain_collection_events(job: dict) -> bool:
    """Read all pending messages without interpreting log text as a success signal."""
    was_done = job.get("done", False)
    while True:
        try:
            event = job["events"].get_nowait()
        except queue.Empty:
            break
        if isinstance(event, dict):
            if event.get("type") == "progress":
                job["stage"] = str(event.get("message", "Đang xử lý…"))
            elif event.get("type") == "result":
                job["result"] = event
        elif event == "__DONE__":
            job["done"] = True
        else:
            job["logs"].append(str(event))
    if not job.get("done") and not job["thread"].is_alive():
        job["done"] = True
    if job.get("done") and job.get("result") is None:
        job["result"] = {
            "type": "result", "status": "failed", "analysis_ready": False,
            "error": "Luồng xử lý kết thúc mà chưa trả về kết quả xác nhận.",
            "collected": 0, "requested": 0, "inserted": None, "updated": None,
            "not_received": 0, "duplicates_in_batch": 0,
        }
    return not was_done and job.get("done", False)


def _draft_signature(draft: dict) -> tuple:
    return tuple(draft.get(key) for key in ("url", "name", "category", "maximum", "preprocess"))


def _remember_draft() -> None:
    state = st.session_state
    state["collection_draft"] = {
        "url": state.get("collection_url", ""),
        "name": state.get("collection_name", ""),
        "category": state.get("collection_category", ""),
        "maximum": state.get("collection_maximum", 100),
        "preprocess": state.get("collection_preprocess", True),
    }


def _render_result(result: dict, open_product: Callable) -> None:
    status = result.get("status")
    if result.get("source_warning"):
        st.warning(result["source_warning"])
    if status == "failed":
        st.error("Chưa hoàn tất lượt thu thập. Thông tin đã nhập được giữ lại để bạn thử lại.")
    elif status == "partial":
        if result.get("source_warning") and result.get("analysis_ready"):
            st.warning("Đã lưu và phân tích phần đánh giá nhận được; nguồn bị gián đoạn trước khi hoàn tất.")
        elif result.get("analysis_ready"):
            st.warning("Nội dung đã được lưu và chuẩn bị để phân tích, nhưng chưa xác nhận cập nhật được lịch sử lượt chạy. Bạn có thể mở sản phẩm; nhờ người quản trị kiểm tra phần chi tiết.")
        elif result.get("preprocessing_requested") and not result.get("preprocessing_ok") and result.get("sql_saved"):
            st.warning("Đã lưu đánh giá gốc, nhưng chưa hoàn tất việc chuẩn bị nội dung để phân tích. Bạn có thể thử lại; các đánh giá đã có sẽ được cập nhật, không thêm bản sao theo mã.")
        else:
            st.warning("Một phần dữ liệu đã được lưu, nhưng chưa xác nhận tất cả các bước đã hoàn tất. Thông tin đã nhập được giữ lại; hãy kiểm tra phần chi tiết hoặc thử lại.")
    elif status == "no_reviews":
        st.warning("Lượt này không nhận được đánh giá nào. Có thể sản phẩm chưa có đánh giá phù hợp hoặc sàn đang giới hạn truy cập; chưa thể kết luận sản phẩm không có đánh giá.")
    elif result.get("analysis_ready"):
        st.success("Đã thu thập, lưu và chuẩn bị xong nội dung để phân tích.")
    else:
        st.success("Đã lưu đánh giá gốc. Lượt này chưa chuẩn bị nội dung để phân tích.")

    cols = st.columns(3)
    cols[0].metric("Nhận được", format_number(result.get("collected", 0)))
    cols[1].metric("Mới thêm", format_number(result["inserted"]) if result.get("inserted") is not None else "Chưa xác định")
    cols[2].metric("Đã có, cập nhật lại", format_number(result["updated"]) if result.get("updated") is not None else "Chưa xác định")
    shortfall = result.get("not_received", 0)
    st.caption(
        f"Yêu cầu tối đa {format_number(result.get('requested', 0))} đánh giá; "
        f"còn {format_number(shortfall)} so với mức yêu cầu. "
        "Chênh lệch này không phải số đánh giá bị mất hoặc tổng đánh giá còn lại trên sàn."
    )
    st.caption("Đã có nghĩa là trùng mã đánh giá trong cùng sản phẩm/sàn, có thể có nội dung được cập nhật. "
               f"Trùng mã trong lượt nhận: {format_number(result.get('duplicates_in_batch', 0))}.")
    if result.get("analysis_ready"):
        st.button("Mở sản phẩm vừa thêm", type="primary", key="collection_open_product",
                  on_click=open_product, args=(result["platform"], result["product_id"]))
    elif result.get("collected", 0) and status != "failed":
        st.info("Chưa mở báo cáo mới vì nội dung chưa được chuẩn bị hoặc chưa xác nhận lưu thành công.")

    records = result.get("preview", [])
    if records:
        with st.expander("Xem đánh giá nhận được trong lượt này"):
            preview = pd.DataFrame(records)
            columns = [c for c in ("created_at", "rating", "sentiment_display", "reviewer_name", "comment_text_raw", "comment_text") if c in preview]
            st.dataframe(display_review_table(preview[columns]), hide_index=True, width="stretch")
            st.caption("Hiển thị tối đa 20 đánh giá của đúng lượt vừa chạy.")


def render_collection(worker: Callable, open_product: Callable, *, sql_server: str,
                      database_name: str, output_dir: str, clear_data_cache: Callable,
                      load_history: Callable) -> None:
    """Paste → verify locally → confirm → collect → inspect a truthful result."""
    state = st.session_state
    draft = state.get("collection_draft", {"url": "", "name": "", "category": "",
                                            "maximum": 100, "preprocess": True})
    running = collection_running(state)
    st.markdown("##### 1. Dán liên kết sản phẩm")
    st.text_input("Liên kết sản phẩm Tiki hoặc Shopee", value=draft["url"],
                  key="collection_url", on_change=_remember_draft, disabled=running,
                  placeholder="https://tiki.vn/ten-san-pham-p185076264.html")
    st.slider("Số đánh giá tối đa cần lấy", 10, 500, value=draft["maximum"], step=10,
              key="collection_maximum", on_change=_remember_draft, disabled=running)
    st.checkbox("Chuẩn bị nội dung để phân tích sau khi thu thập", value=draft["preprocess"],
                key="collection_preprocess", on_change=_remember_draft, disabled=running)
    with st.expander("Bổ sung tên và ngành hàng nếu cần"):
        st.text_input("Tên sản phẩm (tùy chọn)", value=draft["name"], key="collection_name",
                      on_change=_remember_draft, disabled=running)
        st.text_input("Ngành hàng (tùy chọn)", value=draft["category"], key="collection_category",
                      on_change=_remember_draft, disabled=running)
    _remember_draft()
    draft = state["collection_draft"]
    if st.button("Kiểm tra liên kết", key="collection_check", disabled=running):
        try:
            link = parse_product_link(draft["url"])
            state["collection_confirmation"] = {"signature": _draft_signature(draft), "link": asdict(link)}
            state.pop("collection_link_error", None)
        except ValueError as exc:
            state.pop("collection_confirmation", None)
            state["collection_link_error"] = str(exc)
    if state.get("collection_link_error"):
        st.error(state["collection_link_error"])

    confirmation = state.get("collection_confirmation")
    confirmed = bool(confirmation and confirmation["signature"] == _draft_signature(draft))
    if confirmation and not confirmed and not running:
        st.info("Thông tin đã thay đổi. Hãy kiểm tra lại liên kết trước khi xác nhận thu thập.")
    if confirmed:
        link = confirmation["link"]
        st.markdown("##### 2. Xác nhận sản phẩm")
        st.write(f"**Sàn:** {'Tiki' if link['platform'] == 'tiki' else 'Shopee'}")
        st.write(f"**Sản phẩm:** {draft['name'].strip() or 'Sản phẩm số ' + link['product_id']}")
        st.link_button("Mở liên kết để đối chiếu", link["canonical_url"])
        st.caption("Đã nhận diện địa chỉ sản phẩm từ liên kết; chưa xác nhận sản phẩm tồn tại hoặc số đánh giá trên sàn. Tên Tiki được lấy khi thu thập nếu bạn để trống.")
        if st.button("Xác nhận và bắt đầu thu thập", type="primary", key="collection_start", disabled=running):
            kwargs = dict(platform=link["platform"], product_id=link["product_id"], shop_id=link["shop_id"],
                          product_name=draft["name"].strip(), category=draft["category"].strip(),
                          max_reviews=draft["maximum"], output_dir=output_dir,
                          run_preprocess=draft["preprocess"], sql_server=sql_server, database_name=database_name)
            try:
                if start_collection_job(state, worker, kwargs):
                    state.pop("collection_history", None)
                    st.rerun()
            except Exception:
                logger.exception("Không khởi động được lượt thu thập")
                st.error("Chưa khởi động được lượt thu thập. Hãy thử lại; thông tin đã nhập vẫn được giữ.")

    job = state.get("collection_job")
    if job:
        @st.fragment(run_every="2s" if not job.get("done") else None)
        def show_job() -> None:
            just_finished = drain_collection_events(job)
            if just_finished and not job["cache_cleared"]:
                clear_data_cache()
                job["cache_cleared"] = True
                st.rerun(scope="app")
            st.markdown("##### 3. Kết quả lượt gần nhất")
            if not job.get("done"):
                st.info(job["stage"])
                st.caption("Bạn có thể chuyển trang và quay lại. Lượt chạy tiếp tục trên máy chủ; không cần nhấn thu thập thêm lần nữa.")
            else:
                _render_result(job["result"], open_product)
                if st.button("Kiểm tra để thu thập lại", key="collection_retry"):
                    state.pop("collection_confirmation", None)
                    st.rerun(scope="app")
            if job["logs"] or (job.get("result") or {}).get("error"):
                with st.expander("Chi tiết thực thi (dành cho quản trị)"):
                    details = "\n".join(job["logs"])
                    error = (job.get("result") or {}).get("error")
                    st.code(details + ("\n" + str(error) if error else ""), language="text")
        show_job()

    with st.expander("Lịch sử thu thập dùng chung"):
        st.caption("Lịch sử lưu trong cơ sở dữ liệu chung. Làm mới để xem lượt chạy từ phiên khác.")
        if st.button("Tải lại lịch sử gần đây", key="collection_history_refresh"):
            try:
                state["collection_history"] = load_history()
                state.pop("collection_history_error", None)
            except Exception:
                logger.exception("Không tải được lịch sử thu thập")
                state["collection_history_error"] = True
        if state.get("collection_history_error"):
            st.warning("Chưa tải được lịch sử. Hãy thử lại khi kết nối dữ liệu ổn định.")
        history = state.get("collection_history")
        if isinstance(history, pd.DataFrame):
            if history.empty:
                st.info("Chưa có lượt thu thập được lưu.")
            else:
                shown = history.copy()
                statuses = {"running": "Đang thực hiện", "completed": "Đã lưu", "no_reviews": "Không nhận được đánh giá", "failed": "Chưa hoàn tất"}
                if "status" in shown:
                    shown["status"] = shown["status"].map(statuses).fillna("Chưa xác định")
                names = {"platform": "Sàn", "product_id": "Mã sản phẩm", "product_name": "Sản phẩm",
                         "requested_reviews": "Yêu cầu tối đa", "reviews_collected": "Nhận được",
                         "reviews_upserted": "Đã lưu hoặc cập nhật", "status": "Kết quả",
                         "started_at": "Bắt đầu", "completed_at": "Kết thúc"}
                shown = shown[[column for column in names if column in shown]].rename(columns=names)
                for column in ("Bắt đầu", "Kết thúc"):
                    if column in shown:
                        shown[column] = pd.to_datetime(shown[column], errors="coerce", utc=True).dt.tz_convert("Asia/Ho_Chi_Minh").dt.strftime("%d/%m/%Y %H:%M").fillna("—")
                st.dataframe(shown, width="stretch", hide_index=True)

    with st.expander("Tệp gốc trên máy chủ (dành cho quản trị)"):
        if st.checkbox("Hiện các tệp đã lưu", key="collection_show_files"):
            files = sorted(Path(output_dir).glob("*.csv"))
            if not files:
                st.info("Chưa có tệp gốc trên máy chủ này.")
            else:
                selected = st.selectbox("Chọn tệp gốc", files, format_func=lambda path: path.name, key="collection_raw_file")
                try:
                    raw = pd.read_csv(selected, encoding="utf-8-sig")
                    st.caption(f"Tệp chứa {format_number(len(raw))} đánh giá; không phải tất cả đều đã được chuẩn bị để phân tích.")
                    st.download_button("Tải tệp gốc dưới dạng bảng tiếng Việt", review_csv_bytes(raw),
                                       selected.name, "text/csv", key="collection_download_raw")
                except Exception:
                    logger.exception("Không đọc được tệp gốc đã chọn")
                    st.warning("Chưa đọc được tệp này. Hãy thử lại hoặc chọn tệp khác.")
