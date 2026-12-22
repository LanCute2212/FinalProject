"""Run a long action once for each deliberate click.

Streamlit reruns the page for every click. A second click on a training button
used to start the training again once the first had ended, or cut it off half
way. Here a click only records a request; the result is kept in the server
process, so a rerun picks up the finished result instead of repeating the work.
"""

from __future__ import annotations

import logging
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Callable
from uuid import uuid4

import streamlit as st


logger = logging.getLogger(__name__)
# A click made while the work was running arrives right after it ends.
_QUEUED_CLICK_SECONDS = 3.0
_KEPT_RESULTS = 20


@dataclass
class Job:
    done: bool = False
    value: Any = None
    error: Exception | None = None
    lock: threading.Lock = field(default_factory=threading.Lock)


_jobs: OrderedDict[str, Job] = OrderedDict()
_jobs_lock = threading.Lock()


def request(name: str) -> None:
    """Button callback: remember the click unless this work is already asked for."""
    finished = st.session_state.get(f"{name}_finished_at", float("-inf"))
    if time.monotonic() - finished < _QUEUED_CLICK_SECONDS:
        return
    st.session_state.setdefault(f"{name}_request", uuid4().hex)


def requested(name: str) -> bool:
    return bool(st.session_state.get(f"{name}_request"))


def run_requested(name: str, work: Callable[[], Any]) -> Job | None:
    """Do the requested work, or return its stored result. ``work`` must not draw widgets."""
    identifier = st.session_state.get(f"{name}_request")
    if not identifier:
        return None
    with _jobs_lock:
        job = _jobs.setdefault(identifier, Job())
        while len(_jobs) > _KEPT_RESULTS:
            _jobs.popitem(last=False)
    with job.lock:
        if not job.done:
            try:
                job.value = work()
            except Exception as error:
                logger.exception("The requested work did not finish: %s", name)
                job.error = error
            job.done = True
    st.session_state[f"{name}_finished_at"] = time.monotonic()
    st.session_state.pop(f"{name}_request", None)
    return job