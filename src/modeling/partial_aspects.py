"""Retain only explicit, attributable opinions in reviews awaiting a person.

A partial reading must have a literal span. It is not a probabilistic model
output. No inferred overall sentiment, normalization-based correction or gold
annotation is used here.
"""
from __future__ import annotations

import re


_MOD = r'(?:(?:rất|siêu|cực|quá|khá|hơi|thật|vô cùng|cực kỳ)\s+)?'
_DELIVERY = r'(?:giao(?:\s+hàng)?|ship(?:\s+hàng)?|vận\s+chuyển|chuyển\s+hàng)'
_PACK = r'(?:đóng\s+gói|gói\s+hàng|bọc\s+hàng|đóng\s+hàng|bao\s+gói)'
_SERVICE = r'(?:(?:shop|cửa\s+hàng|nhân\s+viên)\s+(?:tư\s+vấn|phản\s+hồi|hỗ\s+trợ)|dịch\s+vụ)'
_SHAPE = r'(?:mẫu\s+mã|thiết\s+kế|kiểu\s+dáng|ngoại\s+hình|màu\s+sắc)'
_PRICE = r'(?:giá(?:\s+cả)?)'
_QUALITY = r'(?:chất\s+lượng|chất\s+liệu|độ\s+hoàn\s+thiện)'


def _opinion(subject: str, polarity: str) -> str:
    return rf'{subject}\s+{_MOD}(?:{polarity})'


# Require a locally bound target and predicate. A bare adjective like "nhanh"
# or "tốt" cannot establish an aspect. Strong causal attribution outranks
# physical damage when the customer explicitly names the transport stage.
_RULES = {
    ('delivery', 'positive'): _opinion(_DELIVERY, r'nhanh|sớm|đúng hẹn|đúng hạn|đúng giờ'),
    ('delivery', 'negative'): _opinion(_DELIVERY, r'chậm|trễ|muộn|sai hẹn|ẩu') +
        r'|(?:hộp|hàng|sản phẩm|thùng|sách|đồ)\s+(?:bị\s+)?(?:móp|méo|vỡ|bể|hỏng|rách|ướt|hư|gãy)'
        rf'\s+(?:do|vì|trong)\s+(?:(?:lúc|khi|quá trình|khâu|bên)\s+)?{_DELIVERY}',
    ('packaging', 'positive'): _opinion(_PACK, r'kỹ(?: càng)?|kĩ(?: càng)?|chắc chắn|cẩn thận|chu đáo|đẹp|tốt'),
    ('packaging', 'negative'): _opinion(_PACK, r'ẩu|sơ sài|cẩu thả|qua loa|kém|tệ|lỏng lẻo'),
    ('price', 'positive'): _opinion(_PRICE, r'rẻ|hợp lý|hợp lí|hời|phải chăng'),
    ('price', 'negative'): _opinion(_PRICE, r'đắt|mắc|cao quá|quá cao|chát'),
    ('design', 'positive'): _opinion(_SHAPE, r'đẹp|gọn|tiện lợi|bắt mắt|tinh tế|sang trọng') +
        r'|(?:(?:sản phẩm|máy|hàng|thiết kế)\s+)?(?:đẹp\s+gọn|gọn\s+nhẹ|nhỏ\s+gọn|nhẹ\s+nhàng\s+tiện\s+dụng)'
        r'|(?:dây|tay cầm|quai|cán|ống|túi|áo|quần)\s+(?:dài|rộng|ngắn|cao)\s+(?:vừa đủ|vừa vặn)',
    ('design', 'negative'): _opinion(_SHAPE, r'xấu|bất tiện|thô|lỗi thời|rườm rà|cồng kềnh'),
    ('durability', 'positive'): _opinion(r'(?:độ bền|dùng lâu vẫn)', r'tốt|bền|như mới'),
    ('durability', 'negative'): _opinion(r'độ bền', r'kém|tệ') + r'|(?:dùng|xài)\s+(?:mới\s+)?\d+\s+(?:ngày|tuần|tháng)\s+đã\s+(?:hỏng|hư|gãy|bong|rỉ)',
    ('quality', 'positive'): _opinion(_QUALITY, r'tốt|tuyệt vời|xuất sắc|rất tốt') +
        r'|(?:ngủ ngon|ăn ngon|dễ ngủ|đỡ đau|dễ chịu|thoải mái|hiệu quả|sạch)\s+hơn(?:\s+(?:hẳn|nhiều|rõ rệt))?',
    ('quality', 'negative'): _opinion(_QUALITY, r'kém|tệ|tồi|xấu') + r'|(?:sản phẩm|máy|hàng)\s+bị\s+(?:hỏng|lỗi|hư)',
    ('service', 'positive'): _opinion(_SERVICE, r'tốt|nhanh|chu đáo|nhiệt tình|tận tâm|kỹ|kĩ'),
    ('service', 'negative'): _opinion(_SERVICE, r'chậm|tệ|kém|thờ ơ|thiếu trách nhiệm|cộc lốc') +
        r'|(?:giao|gửi)\s+(?:sai|nhầm|thiếu)\s+(?:hàng|mẫu|màu|size|kích cỡ|sản phẩm|phụ kiện)',
}
_PATTERNS = [(aspect, sign, re.compile(rf'(?<!\w)(?:{body})(?!\w)', re.I))
             for (aspect, sign), body in _RULES.items()]
_BOUNDARY = re.compile(r'[.,!?;:\n…]|\b(?:nhưng|tuy nhiên|mà còn|trái lại|có điều|còn về|còn)\b', re.I)
_DOUBT = re.compile(r'\b(?:không|ko|chưa|chả|chẳng|đâu có|k|chả thấy|đừng|nếu|ước gì|hy vọng|mong|'
                    r'nghe nói|quảng cáo|bảo là|hứa|giá mà|làm gì có|nói là|phải chi|tưởng|liệu|hình như|'
                    r'có lẽ|chưa chắc|chắc là|không biết|gọi là|ai bảo|đến nỗi)\b|[?*\"“”]', re.I)


def partial_opinions(raw: str) -> dict[str, dict[str, str]]:
    """Return literal positive/negative spans, leaving unresolved aspects blank."""
    result: dict[str, dict[str, str]] = {}
    start = 0
    for match in _BOUNDARY.finditer(raw + '.'):
        clause, start = raw[start:match.start()], match.end()
        if not clause.strip() or match[0] == '?' or _DOUBT.search(clause):
            continue
        for aspect, sign, pattern in _PATTERNS:
            hit = pattern.search(clause)
            if hit:
                result.setdefault(aspect, {}).setdefault(sign, hit[0])
    return result
