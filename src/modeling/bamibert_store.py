"""Prepared BamiBERT results on this computer, and who may use them.

BamiBERT needs seconds per batch on a CPU, so report pages never run it. A separate
process (scripts/prepare_bamibert.py) works through a queue and stores each answer
here; pages only look answers up. Results are tied to one checkpoint and one exact
text, so another checkpoint or an edited review can never reuse an old answer.
Nothing here is written to the shared SQL Server.
"""
from __future__ import annotations

from contextlib import closing
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from threading import RLock, Thread
import time

from src.modeling import bamibert_runtime as runtime


STORE_NAME = "prepared_results.sqlite"
LOG_NAME = "prepare.log"
# A working process reports every few seconds; a killed one must not block a restart.
STALE_SECONDS = 60
LINGER_SECONDS = 180
_LOCK = RLock()
_loaded: dict[tuple[str, str], tuple[int, dict]] = {}
_process: subprocess.Popen | None = None


text_key = runtime.text_key


def model_key() -> str:
    """The approved checkpoint. The preparing process verifies the files themselves."""
    try:
        manifest = runtime.load_manifest()
    except ValueError:  # problems() tells the administrator.
        return ""
    return str((manifest or {}).get("checkpoint_sha256") or "")


def store_path() -> Path:
    return runtime.MODEL_DIR / STORE_NAME


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(store_path(), timeout=30, isolation_level=None)
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("CREATE TABLE IF NOT EXISTS results (model TEXT, text_sha TEXT, label TEXT, aspects TEXT, truncated INTEGER, PRIMARY KEY (model, text_sha))")
    connection.execute("CREATE TABLE IF NOT EXISTS queue (model TEXT, text_sha TEXT, text TEXT, PRIMARY KEY (model, text_sha))")
    connection.execute("CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT)")
    return connection


def _read(name: str, default=None):
    if not store_path().is_file():
        return default
    with closing(_connect()) as connection:
        row = connection.execute("SELECT value FROM settings WHERE name = ?", (name,)).fetchone()
    return json.loads(row[0]) if row else default


def _write(connection, name: str, value) -> None:
    connection.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (name, json.dumps(value, ensure_ascii=False)))


# --- Requirements and permission -------------------------------------------------

def problems() -> list[str]:
    """What still has to be installed here, in words an administrator can act on."""
    try:
        manifest = runtime.load_manifest()
    except ValueError as error:
        return [str(error)]
    found = []
    if manifest is None:
        return ["Chưa có tệp phê duyệt mô hình (deployment_manifest.json). Chạy scripts/deploy_bamibert.py --write."]
    if manifest.get("deployment_ready") is not True or manifest.get("runtime_enabled") is not True:
        found.append("Mô hình chưa được phê duyệt trong deployment_manifest.json.")
    missing = [name for name in manifest.get("base_files", {}) if not (runtime.MODEL_DIR / name).is_file()]
    if missing:
        found.append(f"Thiếu tệp {', '.join(missing)} trong models/bamibert. Chạy scripts/check_bamibert.py --download.")
    if not (runtime.RUN_DIR / "best.pt").is_file():
        found.append("Thiếu tệp đã huấn luyện checkpoints/priority3/bami_v1/best.pt. Chép tệp này từ máy đã huấn luyện.")
    libraries = [name for name in ("torch", "transformers") if importlib.util.find_spec(name) is None]
    if libraries:
        found.append(f"Chưa cài {', '.join(libraries)}. Chạy pip install -r requirements-bamibert.txt.")
    return found


def permission() -> str:
    """``off`` and ``on`` come from the environment and beat the switch in the website."""
    flag = os.getenv(runtime.ENVIRONMENT_FLAG, "").strip().casefold()
    if flag in {"0", "false", "off", "no"}:
        return "off"
    if flag in {"1", "true", "on", "yes"}:
        return "on"
    return "switch"


def allowed() -> bool:
    state = permission()
    return state == "on" or (state == "switch" and bool(_read("allowed", False)))


def set_allowed(value: bool) -> None:
    with closing(_connect()) as connection:
        _write(connection, "allowed", bool(value))


def ready() -> bool:
    """A complete preparation has finished for the checkpoint in use."""
    key = model_key()
    return bool(key) and _read("ready_model") == key


def offered() -> bool:
    """Whether people may switch their own view to BamiBERT now."""
    return allowed() and ready()


# --- Results ---------------------------------------------------------------------

def prepared() -> dict[str, tuple[str, dict[str, str], bool]]:
    """All answers of the current checkpoint, reading only rows added since last time."""
    key, path = model_key(), store_path()
    if not key or not path.is_file():
        _loaded.clear()
        return {}
    with _LOCK, closing(_connect()) as connection:
        last, values = _loaded.get((str(path), key), (0, {}))
        rows = connection.execute(
            "SELECT rowid, text_sha, label, aspects, truncated FROM results WHERE model = ? AND rowid > ? ORDER BY rowid",
            (key, last)).fetchall()
        if rows:
            # Pages may still be reading the previous dictionary.
            values = {**values, **{sha: (label, json.loads(aspects), bool(cut)) for _, sha, label, aspects, cut in rows}}
            last = rows[-1][0]
        _loaded[(str(path), key)] = (last, values)
        return values


def missing_texts(texts) -> list[str]:
    known = prepared()
    unique = dict.fromkeys(str(text) for text in texts if str(text).strip())
    return [text for text in unique if text_key(text) not in known]


def save_results(connection, model: str, results: dict[str, tuple[str, dict, bool]]) -> None:
    """Store answers and take them off the queue together, so a stop loses nothing."""
    connection.execute("BEGIN IMMEDIATE")
    try:
        for text, (label, aspects, truncated) in results.items():
            sha = text_key(text)
            connection.execute("INSERT OR IGNORE INTO results VALUES (?, ?, ?, ?, ?)",
                               (model, sha, label, json.dumps(aspects), int(truncated)))
            connection.execute("DELETE FROM queue WHERE model = ? AND text_sha = ?", (model, sha))
        connection.execute("COMMIT")
    except Exception:
        connection.execute("ROLLBACK")
        raise


# --- Preparing -------------------------------------------------------------------

def enqueue(texts, *, complete: bool = False) -> int:
    """Queue the texts without an answer. ``complete`` marks the set that makes BamiBERT ready."""
    # Texts of similar length share a batch, which saves most of the padding. The last
    # ones queued go first, so the time left is estimated from the slow, long texts.
    model, waiting = model_key(), sorted(missing_texts(texts), key=len)
    if not model:
        raise ValueError("Chưa có mô hình BamiBERT được phê duyệt.")
    with closing(_connect()) as connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.executemany("INSERT OR IGNORE INTO queue VALUES (?, ?, ?)",
                               [(model, text_key(text), text) for text in waiting])
        if complete:
            _write(connection, "complete_model", model)
        if complete and not waiting:
            _write(connection, "ready_model", model)
        connection.execute("COMMIT")
    return len(waiting)


def queued() -> int:
    if not store_path().is_file():
        return 0
    with closing(_connect()) as connection:
        return connection.execute("SELECT COUNT(*) FROM queue WHERE model = ?", (model_key(),)).fetchone()[0]


def worker() -> dict:
    """State of the preparing process: idle, running, stopped or failed."""
    state = _read("worker") or {"status": "idle"}
    if state["status"] == "running":
        ended_here = _process is not None and _process.pid == state.get("launcher") and _process.poll() is not None
        if ended_here or time.time() - state.get("seen", 0) > STALE_SECONDS:
            if state.get("step") == "waiting":  # It had finished and was only standing by.
                return {**state, "status": "idle"}
            return {**state, "status": "failed", "error": "Tiến trình chuẩn bị đã dừng đột ngột. Bấm chuẩn bị để chạy tiếp phần còn lại."}
    return state


def running() -> bool:
    return worker()["status"] == "running"


def claim_worker() -> bool:
    """Only one process prepares at a time, whoever started it."""
    if running():
        state = _read("worker")
        if state.get("pid") not in (None, os.getpid()):
            return False
    with closing(_connect()) as connection:
        connection.execute("BEGIN IMMEDIATE")
        previous = connection.execute("SELECT value FROM settings WHERE name = 'worker'").fetchone()
        state = json.loads(previous[0]) if previous else {}
        fresh = state.get("status") == "running" and time.time() - state.get("seen", 0) <= STALE_SECONDS
        if fresh and state.get("pid") not in (None, os.getpid()):
            connection.execute("ROLLBACK")
            return False
        _write(connection, "worker", {"status": "running", "pid": os.getpid(), "launcher": state.get("launcher") if fresh else None,
                                      "started": time.time(), "seen": time.time(), "done": 0, "step": "loading"})
        connection.execute("COMMIT")
    return True


def report_worker(**changes) -> None:
    with closing(_connect()) as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT value FROM settings WHERE name = 'worker'").fetchone()
        _write(connection, "worker", {**(json.loads(row[0]) if row else {}), "seen": time.time(), **changes})
        connection.execute("COMMIT")


def keep_alive(every: float = 10) -> None:
    """Report from a side thread, so a slow load on a busy computer is not taken for a crash."""
    def beat():
        while True:
            time.sleep(every)
            try:
                report_worker()
            except sqlite3.Error:
                pass  # The next beat tries again; the work itself reports real failures.

    Thread(target=beat, daemon=True).start()


def paused() -> bool:
    """An administrator stopped the work; new reviews must not start it again."""
    return bool(_read("stop", False))


def request_stop() -> None:
    with closing(_connect()) as connection:
        _write(connection, "stop", True)


def prepare_new(texts) -> bool:
    """Queue texts met while someone uses BamiBERT. False when an administrator must act first."""
    if paused() or worker()["status"] == "failed":
        return False
    if enqueue(texts):
        start_worker()
    return True


def start_worker() -> bool:
    """Prepare the queue in a separate low-priority process, unless one already does."""
    global _process
    with _LOCK:
        if running():
            return False
        with closing(_connect()) as connection:
            _write(connection, "stop", False)
        flags = (subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name == "nt" else 0
        with (runtime.MODEL_DIR / LOG_NAME).open("w", encoding="utf-8") as log:
            _process = subprocess.Popen(
                [sys.executable, str(runtime.ROOT / "scripts" / "prepare_bamibert.py"),
                 "--linger", str(LINGER_SECONDS)],
                cwd=runtime.ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=flags,
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            )
        # Shown until the process itself reports; the two ids differ behind a virtual environment.
        with closing(_connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT value FROM settings WHERE name = 'worker'").fetchone()
            state = json.loads(row[0]) if row else {}
            if state.get("status") == "running" and time.time() - state.get("started", 0) < 30:
                _write(connection, "worker", {**state, "launcher": _process.pid})
            else:
                _write(connection, "worker", {"status": "running", "pid": None, "launcher": _process.pid, "started": time.time(),
                                              "seen": time.time(), "done": 0, "step": "loading"})
            connection.execute("COMMIT")
        return True


def run_queue(predict, *, batch: int = 48, linger: float = 0) -> int:
    """Work through the queue with ``predict(texts) -> {text: answer}``; used by the script.

    ``linger`` keeps the loaded model for that many quiet seconds, so the next typed
    sentence is answered at once. The newest texts go first for the same reason.
    """
    model, done, quiet_since, reported = model_key(), 0, None, 0.0
    while not paused():
        with closing(_connect()) as connection:
            texts = [row[0] for row in connection.execute(
                "SELECT text FROM queue WHERE model = ? ORDER BY rowid DESC LIMIT ?", (model, batch))]
        if texts:
            quiet_since = None
            answers = predict(texts)
            with closing(_connect()) as connection:
                save_results(connection, model, answers)
            done += len(texts)
            report_worker(done=done, step="predicting")
            continue
        now = time.time()
        quiet_since = quiet_since or now
        finished = now - quiet_since >= linger
        if finished or now - reported > 10:
            if _report_empty_queue(model, finished) and finished:
                return done
            reported = now
        time.sleep(0.3)
    report_worker(status="stopped")
    return done


def _report_empty_queue(model: str, finished: bool) -> bool:
    """Mark a complete set as ready. False if texts were queued in the meantime."""
    with closing(_connect()) as connection:
        connection.execute("BEGIN IMMEDIATE")
        empty = not connection.execute("SELECT 1 FROM queue WHERE model = ? LIMIT 1", (model,)).fetchone()
        if empty:
            values = {name: json.loads(value) for name, value in connection.execute("SELECT name, value FROM settings")}
            if values.get("complete_model") == model:
                _write(connection, "ready_model", model)
            _write(connection, "worker", {**values.get("worker", {}), "seen": time.time(),
                                          "status": "idle" if finished else "running", "step": "waiting"})
        connection.execute("COMMIT")
    return empty
