"""Bounded, content-addressed caches for derived reports and aspect matches.

Only deterministic analysis outputs are cached. Customer metadata and mutable
Streamlit/session state are reconstructed from the caller's current dataframe.
"""

from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
import threading
from typing import Callable, Mapping

import pandas as pd

from ui.filters import valid_review_mask


_REPORT_CACHE_MAXSIZE = 4
_report_cache: OrderedDict[str, tuple[pd.DataFrame, dict]] = OrderedDict()
_report_lock = threading.RLock()


def _aspect_payload(aspects: Mapping[str, list[str]]) -> str:
    return json.dumps(
        [(str(name), [str(word) for word in words]) for name, words in aspects.items()],
        ensure_ascii=False,
        separators=(",", ":"),
    )


def _signature(frame: pd.DataFrame, aspects_json: str) -> tuple[str, str]:
    text_column = "comment_text_clean" if "comment_text_clean" in frame else "comment_text_raw"
    if text_column not in frame:
        raise ValueError("File đầu vào cần có cột comment_text_clean hoặc comment_text_raw.")
    if "rating" not in frame:
        raise ValueError("File đầu vào cần có cột rating.")

    digest = hashlib.sha256()
    for column, series in (
        (text_column, frame[text_column]),
        ("rating", frame["rating"]),
    ):
        digest.update(column.encode("utf-8"))
        digest.update(str(series.dtype).encode("ascii", errors="backslashreplace"))
        digest.update(pd.util.hash_pandas_object(series.reset_index(drop=True), index=False).values.tobytes())
    valid = valid_review_mask(frame).to_numpy(dtype=bool)
    digest.update(valid.tobytes())
    digest.update(len(frame).to_bytes(8, byteorder="little", signed=False))
    digest.update(text_column.encode("utf-8"))
    digest.update(aspects_json.encode("utf-8"))
    for column in ("sentiment_predicted", "sentiment_model_sha256"):
        if column in frame:
            digest.update(column.encode())
            digest.update(pd.util.hash_pandas_object(frame[column].reset_index(drop=True), index=False).values.tobytes())
    return digest.hexdigest(), text_column


def clear_report_cache() -> None:
    """Clear only in-process derived report data (primarily useful in tests)."""
    with _report_lock:
        _report_cache.clear()


def report_cache_info() -> dict[str, int]:
    with _report_lock:
        return {"size": len(_report_cache), "maxsize": _REPORT_CACHE_MAXSIZE}


def cached_report(
    frame: pd.DataFrame,
    aspects: Mapping[str, list[str]],
    builder: Callable[[pd.DataFrame, dict], tuple[pd.DataFrame, dict]],
) -> tuple[pd.DataFrame, dict]:
    """Return fresh review metadata with cached, exact-content analysis columns."""
    if not isinstance(frame, pd.DataFrame):
        raise TypeError("frame phải là pandas.DataFrame.")
    aspects_json = _aspect_payload(aspects)
    content_key, text_column = _signature(frame, aspects_json)
    key = hashlib.sha256(f"{id(builder)}:{content_key}".encode("ascii")).hexdigest()
    with _report_lock:
        cached = _report_cache.get(key)
        if cached is not None:
            _report_cache.move_to_end(key)

    if cached is None:
        source = pd.DataFrame({
            text_column: frame[text_column].to_numpy(copy=True),
            "rating": frame["rating"].to_numpy(copy=True),
            "is_valid_for_analysis": valid_review_mask(frame).to_numpy(dtype=bool),
        })
        if "sentiment_predicted" in frame:
            source["sentiment_predicted"] = frame["sentiment_predicted"].to_numpy(copy=True)
        derived, summary = builder(source, dict(json.loads(aspects_json)))
        columns = ["rating", "text_length_words", "rating_text_contradiction"]
        columns.extend(
            column for column in derived.columns
            if column.startswith("aspect_") and column.endswith("_matches")
        )
        cached = (derived.loc[:, columns].reset_index(drop=True).copy(deep=True), deepcopy(summary))
        with _report_lock:
            existing = _report_cache.get(key)
            if existing is None:
                _report_cache[key] = cached
                _report_cache.move_to_end(key)
                while len(_report_cache) > _REPORT_CACHE_MAXSIZE:
                    _report_cache.popitem(last=False)
            else:
                cached = existing
                _report_cache.move_to_end(key)

    derived, summary = cached
    result = frame.copy(deep=True)
    result["is_valid_for_analysis"] = valid_review_mask(frame).to_numpy(dtype=bool)
    for column in derived.columns:
        result[column] = derived[column].to_numpy(copy=True)
    return result, deepcopy(summary)


@lru_cache(maxsize=8192)
def _match_one_text(
    text: str,
    aspects_signature: tuple[tuple[str, tuple[str, ...]], ...],
    matcher: Callable,
) -> tuple[tuple[str, str, str], ...]:
    aspect_map = {name: list(words) for name, words in aspects_signature}
    rows = matcher(text, aspect_map)
    return tuple(
        (str(row["aspect"]), str(row["sentiment"]), str(row["matched_keywords"]))
        for row in rows
    )


def cached_aspect_rows(
    texts,
    aspects: Mapping[str, list[str]],
    matcher: Callable,
) -> list[tuple[tuple[str, str, str], ...]]:
    """Analyse each distinct exact text once and return fresh immutable rows.

    The matcher and every configured aspect/keyword are part of the key; edits
    to a dictionary can never reuse results produced by the old vocabulary.
    """
    signature = tuple(
        (str(name), tuple(str(word) for word in words)) for name, words in aspects.items()
    )
    return [
        _match_one_text("" if pd.isna(text) else str(text), signature, matcher)
        for text in texts
    ]


def clear_aspect_cache() -> None:
    _match_one_text.cache_clear()


def aspect_cache_info() -> dict[str, int]:
    info = _match_one_text.cache_info()
    return {"hits": info.hits, "misses": info.misses, "size": info.currsize, "maxsize": info.maxsize}
