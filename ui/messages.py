"""Explain a failure to a reader without showing paths, SQL or library text."""

from __future__ import annotations

import json
import re
import unicodedata

from ui.language import has_vietnamese_mark


_TECHNICAL = re.compile(r"[A-Za-z]:[\\/]|\\\\|/\w+/\w+|\[\w+\]|SELECT |ODBC|Traceback", re.IGNORECASE)


def reader_message(error: Exception, fallback: str) -> str:
    """Use the application's own Vietnamese explanation when there is one.

    Checks in this project raise ``ValueError`` with a sentence written for
    people. Everything else (drivers, files, libraries) keeps its details in the
    server log, so call ``logger.exception`` next to this function.
    """
    if isinstance(error, (ValueError, RuntimeError)) and not isinstance(error, (json.JSONDecodeError, UnicodeError)):
        text = unicodedata.normalize("NFC", str(error)).strip()
        if text and len(text) <= 300 and has_vietnamese_mark(text) and not _TECHNICAL.search(text):
            return text
    return fallback