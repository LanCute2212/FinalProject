"""Decide whether a review can be scored, using the original wording only.

This is an inference policy, not a fourth sentiment label. It never rewrites the
customer's text, training data, or historical preparation flags.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import re
import unicodedata


@dataclass(frozen=True)
class ReviewDecision:
    status: str
    reason: str = ''


ANALYZE = ReviewDecision('analyze')
REASONS = {
    'empty': 'Không có nội dung nhận xét.',
    'noise': 'Chỉ có ký tự rời rạc, chuỗi lặp hoặc chữ không đọc được.',
    'advertising': 'Có lời mời chào hoặc quảng cáo, chưa thấy trải nghiệm mua hàng.',
    'seller_reply': 'Đây có vẻ là lời người bán gửi cho khách hàng.',
    'off_topic': 'Nội dung ngoài phạm vi đánh giá sản phẩm hoặc giao dịch.',
    'reward': 'Nội dung nhận thưởng hoặc minh họa, chưa thấy ý kiến về giao dịch.',
    'no_opinion': 'Chỉ có thông báo, thông tin hoặc câu hỏi, chưa thấy nhận xét khen hay chê.',
    'fragment': 'Câu có vẻ bị ngắt hoặc còn thiếu một phần có thể làm thay đổi ý nghĩa.',
    'unclear_word': 'Có từ khó đọc hoặc có nhiều cách hiểu dẫn đến nhận định khác nhau.',
    'missing_context': 'Thiếu ngữ cảnh để xác định đối tượng hoặc ý khen chê.',
    'missing_reference': 'Cần xem hình ảnh hoặc biết rõ đối tượng đang được nói đến.',
    'unclear_intent': 'Chưa rõ người viết đang khen, nói đùa hay phàn nàn.',
    'unrecognized': 'Mô hình chưa nhận ra từ trong câu. Hãy đọc nguyên văn để tự nhận định.',
}


def _pattern(body: str) -> re.Pattern:
    return re.compile(r'(?<!\w)(?:' + body + r')(?!\w)')


# An invitation is different from a shopper describing a discount they used.
_LINK = re.compile(r'(?:https?://|www\.|(?:bit\.ly|t\.me|zalo\.me)/)\S+', re.I)
_CONTACT = _pattern(r'(?:\+?84|0)(?:[ .-]?\d){8,10}|inbox|zalo|hotline|liên hệ ngay|đặt hàng ngay|gọi ngay|liên hệ số')
_PROMO = _pattern(r'khuyến m[aã]i|giảm(?: giá)?|ưu đãi|nhận quà|miễn phí|tặng|mã sale|voucher|coupon|'
                  r'chiết khấu|sale|freeship|số lượng có hạn|free|discount|promo|cashback|\d+\s?[km]')
_INVITE = _pattern(r'nhập mã|sử dụng mã|nhấn (?:vào|link)|bấm (?:vào|link)|đăng k[íý]|tải (?:app|ứng dụng)|'
                   r'mua ngay|đặt ngay|truy cập|chốt đơn|nhanh tay|săn mã|click|sign up|order now|call now|buy now|'
                   r'nhap ma|dang ky|bam vao|tai app|dat ngay|nhan ngay|san ma|goi ngay|lien he ngay')
_AD_MARK = re.compile(r'^\s*\[(?:qc|quảng cáo|ad|ads|sms)\]')
_TRADE = _pattern(r'cần (?:pass|bán|thanh l[ýí])|mua ngay|giá sỉ|tuyển (?:ctv|đại lý|cộng tác viên)|việc nhẹ lương cao|'
                  r'kiếm tiền (?:tại nhà|online)|thu nhập (?:cao|khủng)|bán sỉ|tuyển dụng|tuyển nhân viên')
_BUYER = _pattern(r'(?:mình|tôi|tớ|em|tui|tao|m) (?:đã |vừa |mới |từng |có |thử )?(?:mua|dùng|thử|nhận|đặt|nhập|xài|được|thấy)|'
                  r'(?:đã|vừa|mới) (?:mua|dùng|nhận|xài|thử)|mua về|dùng được|xài được|nhận được hàng|mua lần|đặt lần')
_SELLER = _pattern(r'(?:cảm ơn|cám ơn|tri ân|xin chào|kính chào) (?:quý |các |bạn |anh chị )?(?:khách|khách hàng)|'
                   r'(?:shop|cửa hàng|bên em|chúng tôi) (?:xin )?(?:cảm ơn|cám ơn|xin lỗi) (?:bạn|anh|chị|quý)|'
                   r'(?:quý khách|khách yêu) (?:đã|vui lòng|hãy|cần|có thể)')
_REWARD = _pattern(r'(?:nhận|lấy|kiếm|xin|săn) (?:thêm )?(?:xu|điểm thưởng)|(?:viết|ghi|nhập|cho) (?:cho )?đủ (?:\d+ )?(?:chữ|k[íý] tự)|'
                   r'(?:hình ảnh|ảnh|video|clip) (?:và video )?(?:chỉ )?(?:mang tính|không liên quan|minh hoạ|minh họa)|'
                   r'mang tính (?:chất )?minh ho[ạa]|(?:nhan|lay|kiem|xin) xu')
_SPORTS = _pattern(r'(?:đội|trận|hiệp|cầu thủ|tỉ số|tỷ số|vô địch|giải đấu|mùa giải|uefa|fifa|bóng đá|bàn thắng|ghi bàn)')
_RESULT = _pattern(r'(?:thắng|thua|ghi|gỡ|dẫn|hòa|hoà) (?:được )?(?:\d+|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|đậm|trận|rồi)|'
                   r'ghi bàn|phạt đền|đá luân lưu|chung kết|mùa giải|vòng loại|\d+\s*[-:]\s*\d+')
_NEWS = _pattern(r'được sáng tác|sáng tác|bản nhạc|giải vô địch|lễ khai mạc|lịch thi đấu|cập nhật t[ỉỷ] số')
_WEATHER = re.compile(r'(?:(?:hôm nay|ngày mai|sáng nay|chiều nay|hôm qua|thời tiết|dự báo thời tiết) )?'
                      r'(?:trời|thời tiết) (?:hôm nay |ngày mai |ở \w+ )?(?:rất |thật |đang |có |sẽ |quá )?'
                      r'(?:đẹp|mưa|nắng|lạnh|nóng|nhiều mây|mát mẻ|âm u|lạnh giá)(?: (?:quá|thật|lắm|nhỉ|ghê|to|rào|có mưa))*[.!?]*')
_MEDICAL_NOTICE = _pattern(r'(?:không phải (?:là )?thuốc|không (?:có (?:tác dụng|giá trị) )?thay thế (?:cho )?thuốc)')
_PURCHASE = _pattern(r'sản phẩm|đơn hàng|giao hàng|đóng gói|mua về|đã mua|đã dùng|dùng thử|mình mua|tôi mua|shop giao|'
                     r'cuốn sách|quyển sách|đôi giày|áo đấu|trái bóng|quả bóng|chất lượng|dùng để|đọc xong|'
                     r'sách|áo|quần|giày|găng tay|phụ kiện|đĩa nhạc|loa|tai nghe|nhờ có|mặc|đeo|bền|giá rẻ')
_EXPERIENCE = _pattern(r'(?:mình|tôi|tớ|em|tui|tao) (?:đã |vừa |mới |có |cũng |từng )?(?:thấy|dùng|nhận|mua|đặt|xài|thử|nhập|tiếc|ưng|thích|ghét|chê|thất vọng|bị)|'
                       r'(?:hàng|máy|shop|sản phẩm|sp|giá|dịch vụ|giao|ship|đóng gói|đóng hàng|dùng|xài|đọc|chạy|mặc|mang|đeo|'
                       r'sách|chất lượng|nội dung|hàng về|vận chuyển|sử dụng|đóng|gói|thiết kế|màu|âm thanh|mùi|phản hồi|trả lời|tư vấn) '
                       r'(?:(?:không|rất|quá|cực|khá|hơi|siêu|cũng|chưa|thật|tương đối|vẫn) )?'
                       r'(?:được|đc|dc|ổn|ok\w*|ôk\w*|đẹp|tốt|kém|ổn áp|sớm|nhanh|chậm|trễ|muộn|kỹ|kĩ|ẩu|hời|rẻ|cao|đắt|tệ|bền|êm|chắc|hay|dở|sai|đúng|thiếu|lỗi|hỏng|rất tốt)|'
                       r'chất lượng (?:sản phẩm )?(?:rất )?(?:tốt|kém|ổn|tệ|chán|tuyệt vời|tạm được)|'
                       r'hài lòng|thất vọng|không (?:hợp|vừa|hoạt động|sử dụng được|dùng được|nhận được|đúng|như mô tả|đáng|chấp nhận)|'
                       r'(?:bị|bị lỗi|đã|vừa) (?:vỡ|rách|lỗi|bể|kẹt|lem|hư|hỏng|móp|xước|bong|tuột|gãy|rò|rỉ|mất|sai|thiếu)|'
                       r'(?:giống|đúng|khác) (?:mẫu|mô tả|hẹn|hình)|đáng tiền|lãng phí|phí tiền|giao sai|hàng giả|hàng nhái|hết hạn|khó dùng|lừa đảo')
# Preserve a complete opinion alongside an unrelated clause, including very short reviews.
_STANDALONE = re.compile(r'(?:^|[.!?,;:\n])\s*(?:rất |quá |khá |siêu |không |hơi )?'
                         r'(?:đẹp|ok(?:e|ie|ay)?|tuyệt(?: vời)?|tốt|xịn|hay|dở|tệ|ổn|ưng|thích|chán|ngon|lỗi|thơm|bền|rẻ|đắt|êm)'
                         r'(?: (?:lắm|quá|ạ|nha|nhé|luôn|ghê|thật)){0,3}\s*(?:[.!?,;:\n]|$)')


def has_opinion(text: str) -> bool:
    return bool(_EXPERIENCE.search(text) or _STANDALONE.search(text) or _OTHER_OPINION.search(text))


_RECEIPT = re.compile(r'(?:(?:mình |tôi |em )?(?:vừa |đã |mới )?(?:nhận|nhận được|lấy) (?:được )?(?:hàng|đơn hàng|sản phẩm)'
                      r'(?: rồi| ạ| nhé| nha| hôm nay| hôm qua)*[ .!\n,;]*)+')
_UNTRIED = re.compile(r'(?:(?:mới|vừa|đã) nhận (?:được )?hàng[ ,]+)?(?:mình |tôi )?chưa (?:sử dụng|dùng|thử|xài|trải nghiệm)'
                      r'(?:[, ]+(?:qua|nên|thì|bao giờ|chưa|không|biết|đánh giá|được|chất lượng|ra sao|thế nào|như thế nào|ạ|nữa|còn))*[.!?]*')
_NEUTRAL = re.compile(r'(?:(?:chất lượng|dùng|hàng|sản phẩm|sp|cũng|thấy|máy) ){0,3}'
                      r'(?:tạm ổn|tạm được|bình thường|bình thường thôi)(?: (?:ạ|thôi|nhé|nha|à|mà|ha|nhỉ)){0,2}[.!]*')
_FACT = re.compile(r'(?:(?:mình |tôi |em )?(?:đã |vừa )?(?:mua|đặt|chọn) (?:bản |loại |cái )?màu '
                   r'(?:trắng|đen|đỏ|vàng|hồng|nâu|xám|tím|cam|xanh(?: dương| lá)?)|'
                   r'(?:giá|giá mua|giá bán)[: ]+\d+(?:[.,]\d+)* ?(?:k|đồng|đ|vnd|vnđ)|'
                   r'(?:đặt|mua|chọn) (?:cỡ|size) (?:\d+|s|m|l|xl|xxl))(?: ạ| nhé)?[.!]*')
_QUESTION = re.compile(r'^(?:shop ơi[ !,]+|shop |bên (?:mình|shop) )?(?:cho (?:(?:mình|tôi|em) )?hỏi|xin hỏi|mình muốn hỏi|'
                       r'làm sao để|bạn nào biết|còn hàng|có (?:bán|giao|size|màu|xuất|hỗ trợ|được đổi)|'
                       r'mua ở đâu|giá bao nhiêu|bao giờ có|khi nào có|hàng (?:về|bao giờ|khi nào)|sản phẩm (?:có|này có))\b')
_YES_NO = re.compile(r'\b(?:có (?:bền|tốt|đẹp|dễ|hợp|vừa|dùng|thay|đổi|bán|hàng|giúp|cần|phải|phù hợp|ship|giao)|'
                     r'còn (?:hàng|màu|size)|hỗ trợ|bảo hành|giao hàng)\b[^.,!?]{0,56}\b(?:không|ko|k|chưa)'
                     r'(?: (?:ạ|b|shop|vậy|bạn|nhỉ|nhé|nha|ơi|anh|chị))*[?! ]*$')
_QUERY = _pattern(r'ở đâu|thế nào|làm sao|bao nhiêu|khi nào|bao giờ|mấy (?:ngày|tháng|năm)|cách nào|'
                  r'(?:không|ko|chưa)(?=(?: (?:ạ|b|shop|vậy|bạn|nhỉ|nhé|nha|ơi|anh|chị))*[.?! ]*$)')
_COMPLAINT = _pattern(r'không (?:giao|nhận|được|gửi|trả lời|phản hồi|có|lên|dùng|mở)|chưa (?:giao|nhận|gửi|thấy|có|được|phản hồi)|'
                      r'(?:ko|k) (?:có|gửi|giao|được|dùng|nhận)|lỗi|vỡ|hỏng|hư|chậm|tệ|bực|trễ|sai|thiếu|móp|rách|gãy|'
                      r'không hài lòng|tại sao|sao lại|sao mà|bị|đợi|chờ|quên|nhưng|liên tục|không thể|phàn nàn|không giống|'
                      r'không hiệu quả|không tốt|không đẹp|không ngon|không dùng được')
_OTHER_OPINION = _pattern(r'rất tốt|rất hay|rất đẹp|ưng ý|đáng mua|nhận hàng|đã nhận|xài được|giống hình|dễ thương|hàng chính hãng|'
                         r'tuyệt vời|tuyệt hảo|thất vọng|ngon|xuất sắc|mượt|đúng giờ|dễ dùng|dễ sử dụng|trầy|xước|quăn|'
                         r'tong mau|nhin dep|dung tot|hang dep|hang tot|rat tot|dung duoc|rat dep|kém chất lượng')


def _non_review(text: str) -> str:
    if any(rule.fullmatch(text) for rule in (_RECEIPT, _UNTRIED, _NEUTRAL, _FACT)):
        return 'no_opinion'
    if _WEATHER.fullmatch(text):
        return 'off_topic'
    # A seller can praise their own service and a question can contain words
    # like “tốt”. Check their role before taking such words as an opinion.
    buyer = _BUYER.search(text)
    complaint = _COMPLAINT.search(text)
    if _SELLER.match(text) and not _pattern(r'tôi|mình|tui|nhưng').search(text):
        return 'seller_reply'
    if (not complaint and not buyer and len(text.split()) <= 22 and not re.search(r'[.?!]\s*\w', text)
            and ((_QUESTION.search(text) and (_QUERY.search(text) or '?' in text))
                 or (_YES_NO.search(text) and not re.search(r'[,;]|\b(?:còn|mà) .*\bchưa biết\b', text)))):
        return 'no_opinion'
    link = _LINK.search(text)
    invite, contact = _INVITE.search(text), _CONTACT.search(text)
    promotion = (_PROMO.search(text) or _pattern(r'giam gia|uu dai|mien phi|khuyen mai|nhan qua').search(text))
    if _LINK.fullmatch(text) or (_AD_MARK.match(text) and not complaint):
        return 'advertising'
    # “Mua ngay lúc sale” in a review can describe when the buyer bought it.
    # Look for a call to action rather than treating a discount as evidence.
    if (not buyer and not complaint and
            ((invite and (link or contact)) or (contact and _TRADE.search(text)))):
        return 'advertising'
    if has_opinion(text):
        return ''
    if invite and promotion and not buyer and not complaint:
        return 'advertising'
    if _SELLER.search(text) and not buyer and not complaint:
        return 'seller_reply'
    if promotion and (contact or link) and not buyer and not complaint and not _PURCHASE.search(text):
        return 'advertising'
    if _REWARD.search(text) and not complaint:
        return 'reward'
    if _MEDICAL_NOTICE.search(text) and _pattern(r'thay thế|chữa bệnh|điều trị').search(text):
        return 'off_topic'
    if not _PURCHASE.search(text) and _SPORTS.search(text) and (_RESULT.search(text) or _NEWS.search(text)):
        return 'off_topic'
    return ''


_VOWELS = frozenset('aeiouy')


def _gibberish(words: list[str]) -> bool:
    """Look for strong structural noise. Preserve acronyms, emojis and short typos."""
    if not words:
        return False
    if all(w.isdecimal() for w in words):
        return len(''.join(words)) >= 3
    if len(words) == 1 and len(words[0]) >= 6 and len(set(words[0])) <= 2:
        return not (_VOWELS & set(words[0])) or len(set(words[0])) == 1
    if any(not w.isascii() or not w.isalpha() for w in words):
        return False
    if any(w in {'ok', 'okie', 'gud', 'good', 'tot', 'dep', 'ko', 'k', 'sp', 'shop', 'rat', 'giao', 'hang', 'ship'} for w in words):
        return False
    # In a single word require a longer run to avoid treating common codes as noise.
    consonants = re.compile('[bcdfghjklmnpqrstvwxz]{4}')
    odd = sum(bool(consonants.search(w)) or (len(w) >= 3 and not _VOWELS.intersection(w)) for w in words)
    return (len(words) == 1 and len(words[0]) >= 7 and bool(odd)) or (odd >= 2 and odd * 4 >= len(words) * 3)


# Cases where restoring a missing accent, complement or referent can flip polarity.
_DEGREE = r'(?:rất|hơi|khá|cực|quá|siêu|hết sức|vô cùng|thật|cũng)'
_UNRESOLVED = _pattern(r'(?:âm thanh|tiếng|nghe|loa|máy|may|chạy|hoạt động|mùi|hương|dùng|xài|chất lượng) '
                       rf'(?:{_DEGREE} )?(?:on|on lắm|kho|hoi)(?=\s*(?:[.,!?;]|$|quá|lắm|ạ|nha|nhé))')
_ODD_CAPITAL = re.compile(r'\b(?i:dùng|sử dụng|hoạt động|chạy|nghe|máy|loa|âm thanh)\s+'
                          r'(?i:rất|hơi|khá|thật|quá|cực|cũng|siêu)\s+(?:Ồn|Ổn)\b')
_MISSING_OBJECT = re.compile(r'\b(?:tốn|tiêu hao|tiêu thụ|ảnh hưởng đến|phụ thuộc vào|so với|muốn nói là|khác với)\s*(?:[.,!?;]|$)')
_UNFINISHED = re.compile(r'\b(?:nhưng(?: mà)?|tuy nhiên|có điều|ngoại trừ|chỉ là|mặc dù|hơi|rất|vì|do|tại vì|'
                       r'nhất là|sau khi|mỗi khi|thì|mà còn|(?<!thiết )bị|gần như|đang|(?<!ký )(?<!tương )(?<!thứ )tự|'
                       r'đúng là|cảm giác như|chẳng|(?:mình|tôi|em|nó|máy|sản phẩm|nhưng) (?:không|ko|chưa|chẳng|lại|có|là))$')
_SHORT = re.compile(rf'(?:{_DEGREE} )?(?:nhanh|chậm|to|bé|nhỏ|lớn|dài|ngắn|dày|mỏng|cao|thấp|nặng|nhẹ|rộng|hẹp|cứng|mềm|'
                    r'vừa|ít|nhiều|lạ|bình|vậy|on|chất lượng|giá cả|giao hàng|đóng gói|dịch vụ|mùi|màu|kích thước|sản phẩm|'
                    r'như hình|như ảnh|như vậy|thế này|thế kia|cái này|cái kia|hàng|shop|không|chưa|bình thường hay không)'
                    r'(?: (?:ạ|á|đấy|nha|nhé|ghê|quá|thật|vậy|lắm|luôn|ấy|dữ)){0,4}')
_PHOTO = _pattern(r'(?:bị|lỗi|tình trạng|thành ra|bị tình trạng|bị lỗi|bị vấn đề) (?:như |y như |ở |trên |trong )'
                  r'(?:(?:ở |trong |trên )?(?:hình|ảnh|video|clip)|này|vậy|thế này)|(?:bị|tình trạng|vấn đề) (?:này|vậy|thế này)')
_UNSPECIFIED = _pattern(r'(?:cái|chiếc|con|bên|hộp|chai|quyển|bộ) (?:này|kia|đó|ấy)')
_TRAILING_PARTICLES = re.compile(r'\s+(?:ạ|nhé|nha|ấy|á|đó|thôi|à|ha)$')
_UNCLEAR_MASK = re.compile(r'(?:\b(?:hơi|quá|rất|không|bị|hàng|cực|khá|thật|siêu|nhưng)\s*\*{3,}|'
                           r'\*{3,}\s*(?:nhái|giả|tệ|dở|tốt|đẹp|xấu|chán|thật|đảo|hỏng|kém|lắm|quá)\b)')
_REPEATED_MODIFIER = re.compile(r'\b(cũng|hơi|vẫn|khá|rất|cực|siêu) \1 (?:lắm|quá|ấy|ạ|nhỉ|thật|nha)\b')


def _uncertainty(text: str, words: list[str], original: str) -> str:
    phrase = ' '.join(words)
    tail = _TRAILING_PARTICLES.sub('', phrase)
    if (_SHORT.fullmatch(phrase) and phrase not in {'rất chất lượng', 'quá chất lượng'}) or (
            len(words) == 1 and len(phrase) <= 2 and phrase not in {'ok', 'êm', 'ổn', 'ôk', 'đc', 'dc', 'tệ', 'dở', 'rẻ', 'hư'}):
        return 'missing_context'
    unresolved_reference = _PHOTO.search(text) and not _pattern(
        r'chập chờn|trầy|xước|bong|nhăn|rách|bể|vỡ|mất nguồn|rỉ nước|rò nước|hư|gãy|không chạy').search(text)
    if len(words) <= 24 and (unresolved_reference or len(set(_UNSPECIFIED.findall(text))) >= 2):
        return 'missing_reference'
    if _UNCLEAR_MASK.search(text) or _REPEATED_MODIFIER.search(phrase):
        return 'unclear_word'
    if _UNRESOLVED.search(text) or _ODD_CAPITAL.search(original) or _MISSING_OBJECT.search(text):
        return 'unclear_word'
    if re.search(r'\b(?:sách|giấy|bìa|vỏ|hộp|gói|bao bì|thùng|bọc|túi) (?:béo|mập|ngon|đói|khát) (?:hết|cả|luôn)\b', phrase):
        return 'unclear_word'
    if not tail:
        return ''
    if (_UNFINISHED.search(tail) and not tail.endswith(('lý do', 'tự do', 'đều bị', 'mới bị'))
            and not (text.endswith('?') and tail.endswith((' không', ' ko', ' chưa')))):
        return 'fragment'
    if (len(words) >= 2 and re.fullmatch(r'[bcdfghjlmnprstvwxz]', words[-1])
            and not re.search(r'[:;=]-?[dpv]$', text)
            and (len(words) <= 3 or re.search(r'[,;:]\s*\w\s*$', text))):
        return 'fragment'
    # A lone, unaccented word after a contrast can be a truncated clause. Avoid
    # guessing a correction, but let common complete judgements through.
    contrast = re.search(r'\b(?:nhưng|tuy nhiên|có điều|chỉ tiếc) (\w+)$', tail)
    if contrast and (contrast[1] in {'mình', 'tôi', 'em', 'tui', 'nó'} or (
            contrast[1].isascii() and contrast[1] not in {
                'ok', 'oke', 'okie', 'okay', 'on', 'dep', 'tot', 'te', 're', 'dat', 'mac', 'ben',
                'cham', 'nhanh', 'kem', 'xau', 'ngon', 'ngan', 'hai', 'hay', 'xinh', 'xiu', 'good', 'bad',
            })):
        return 'fragment'
    if re.search(r'\b(?:đúng là|hơi|nhưng|có điều|rất|thật là|chỉ là|thì (?:nó|máy|hàng))\s*\.{2,}\s*$', text):
        return 'fragment'
    if re.search(r'\b(?:nhưng|tuy nhiên|có điều|còn) (?:còn|thiết kế|giá|bao bì|chất lượng|shop|độ bền|mùi|vị|máy|màu)$', tail):
        return 'fragment'
    if re.search(r'\b(?:không|chẳng|chả) biết (?:nói|diễn tả|nhận xét|đánh giá)(?: thế nào| sao)?$', tail):
        return 'unclear_intent'
    if len(words) <= 5 and re.search(r'\b(?:chống|chữa|trị|phòng|ngăn ngừa) (?:điếc|mù|ung thư|bệnh|tăng cân|mất ngủ)\b', phrase):
        return 'missing_context'
    if (_pattern(r'nhờ|cảm ơn|cám ơn|ngon hơn|tốt hơn|hay hơn|tuyệt quá').search(phrase)
            and _pattern(r'ám ảnh|trễ giờ|muộn giờ|bị phạt|nghỉ việc|mất việc|muộn làm|trễ làm').search(phrase)
            and not _pattern(r'nhưng|không còn|không bị|hết bị|chưa từng|khỏi|đỡ').search(phrase)):
        return 'unclear_intent'
    return ''


@lru_cache(maxsize=16384)
def decide_review(raw: str) -> ReviewDecision:
    """Route on original text. Normalization below is for comparisons only."""
    original = unicodedata.normalize('NFC', raw).strip()
    text = re.sub(r'\s+', ' ', original.casefold().replace('…', '...'))
    if text in {'', 'nan', 'none', 'null', 'na', 'n/a'}:
        return ReviewDecision('excluded', 'empty')
    words = re.findall(r'[^\W_]+', text)
    if not words:
        if any(unicodedata.category(c) == 'So' for c in text):
            return ReviewDecision('needs_review', 'missing_context')
        return ReviewDecision('excluded', 'noise')
    if _gibberish(words):
        return ReviewDecision('excluded', 'noise')
    reason = _non_review(text)
    if reason:
        return ReviewDecision('excluded', reason)
    reason = _uncertainty(text, words, original)
    return ReviewDecision('needs_review', reason) if reason else ANALYZE
