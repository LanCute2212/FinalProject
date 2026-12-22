"""Tell readers when a review is probably not Vietnamese.

The sentiment models learned from Vietnamese reviews only. The check changes no
prediction; it only decides whether to show a caution beside one.
"""

from __future__ import annotations

import re
import unicodedata


FOREIGN_TEXT_NOTICE = ("Nhận xét này có vẻ không viết bằng tiếng Việt. Mô hình chỉ học từ nhận xét tiếng Việt "
                       "nên kết quả cảm xúc có thể sai. Hãy đọc nguyên văn trước khi dùng.")
# Common English words. Words that are also Vietnamese without accents, such as
# "to", "on", "do", "me" or "the", count only next to clearly English ones.
_ENGLISH_ONLY = frozenset("""
is are was were this that with very good not and product broken quality bad nice great fast delivery it my for
you of but have has recommend love item works working work order ordered received package packaging price cheap
expensive buy bought again seller service perfect excellent terrible awful poor never always would will than
thanks thank really beautiful small large size color colour money waste happy use used using after before
arrived slow quick well like looks look they we your all just only one time book phone shipping damaged stopped
disappointed satisfied worth original fake description described wrong missing return refund
""".split())
_ALSO_VIETNAMESE = frozenset("the a i to on in so no do me at be he an as or if can".split())
_VIETNAMESE_MARK = re.compile(
    "[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", re.IGNORECASE)


def has_vietnamese_mark(text: str) -> bool:
    return bool(_VIETNAMESE_MARK.search(text))


def likely_foreign(text) -> bool:
    text = unicodedata.normalize("NFC", str(text or ""))
    if has_vietnamese_mark(text):
        return False
    letters = [character for character in text if character.isalpha()]
    if len(letters) < 2:
        return False
    # Vietnamese uses Latin letters only (up to the Latin Extended Additional block).
    if sum(ord(character) > 0x1EFF for character in letters) * 2 > len(letters):
        return True
    if sum(0x0370 <= ord(character) < 0x1E00 for character in letters) * 2 > len(letters):
        return True
    words = re.findall(r"[a-z]+", text.lower())
    certain = {word for word in words if word in _ENGLISH_ONLY}
    english = sum(word in _ENGLISH_ONLY or word in _ALSO_VIETNAMESE for word in words)
    return len(certain) >= 2 and english * 2 >= len(words)