"""P3 offline clause-level corrections for two independently produced predictions.

No IDs, benchmark tables, star ratings or category metadata. Resolve an opinion
only if its target and local predicate are sufficiently clear. Each trace points
to the original, unmodified review. The P2 decision always takes precedence.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import re
import unicodedata

from src.modeling.absa_data import ASPECTS
from src.sentiment_schema import LABELS

POS, NEG, BOTH = 'positive', 'negative', 'mixed'


@dataclass(frozen=True)
class Reading:
    aspect: str
    sentiment: str
    reason: str
    span: str


@dataclass(frozen=True)
class Resolution:
    overall: str
    aspects: dict[str, str]
    trace: tuple[Reading, ...]


def rx(terms):
    return re.compile(r'(?<!\w)(?:' + terms + r')(?!\w)')


# The clause is the maximum scope for a polarity change. A stated consequence
# can resolve irony across adjacent clauses only with the same target.
_BREAK = re.compile(r'[,;.!?…\n]+|\b(?:nhưng(?: mà)?|tuy nhiên|trái lại|trong khi(?: đó)?|'
                    r'có điều|chỉ tiếc(?: là)?|bù lại|còn về|thế mà|mà còn|ngược lại|hóa ra|hoá ra|'
                    r'thực (?:sự|tế)(?: thì)?|thật ra|rốt cuộc|cuối cùng|mới biết)\b', re.I)
_OTHER = rx(r'(?:máy|hàng|chai|cuốn|shop|loại|sản phẩm|đơn|lần|hãng|bên) (?:cũ|khác|trước|kia|ngày trước)|'
            r'(?:nghe|thấy) (?:người ta|nhiều người|mọi người|bạn|họ) (?:kêu|nói|bảo|chê|khen)|'
            r'(?:shop|họ|người ta|bạn mình|quảng cáo|nhà bán) (?:thì )?(?:nói|bảo|kêu|hứa|ghi|quảng cáo)|'
            r'quảng cáo (?:rằng|là)|theo (?:lời|quảng cáo)|(?:cứ |còn )?tưởng(?: là)?|cứ ngỡ|ngỡ là')
_CURRENT = rx(r'(?:máy|hàng|chai|cuốn|shop|loại|sản phẩm|đơn|lần|cái|chiếc|bên) (?:này|mới)|'
              r'(?:còn|riêng|với|đến lượt) (?:mình|tôi)|mình thấy|tôi thấy|mình dùng|tôi dùng')
_UNTRIED = rx(r'chưa (?:hề |kịp |có dịp )?(?:dùng|thử|xài|sử dụng|trải nghiệm|mở|đọc)|'
              r'(?:chưa|không) (?:rõ|biết|dám đánh giá|thể nhận xét)|chờ (?:dùng|xài|thử)|'
              r'(?:mong|mong là|hy vọng|hi vọng|ước gì|giá mà|nếu như|nếu|giả sử|phải chi)')
_NEUTRAL = rx(r'(?:chỉ |vừa |đã |mới )?(?:nhận được hàng|nhận hàng|đặt hàng)|'
              r'(?:giao |nhận )?(?:đúng hàng|đủ bộ|đủ hàng|đúng mẫu|đủ số lượng|đầy đủ)|'
              r'(?:đang |muốn |định )?(?:hỏi|bảo hành|đổi trả)|hình ảnh (?:minh họa|không liên quan)')
_DISCOURSE = rx(r'buồn|giận|chán|ghét|tức|làm ăn kiểu gì|bắt đền|kỳ vậy|kì vậy|than phiền|bực|chịu thua')
_NEGATE = re.compile(r'(?:^| )(?:không|chẳng|chả|đâu(?: có)?|chưa|ko|khong|k|kh|hong|hông|kô)'
                     r'(?: (?:còn|bị|hề|có|được|thấy|làm|gây|đến mức|đến nỗi|quá|rất|là|thật sự|phải|mấy|gì)){0,4} *$')
_NO_NEGATE = rx(r'không (?:chỉ|những|phải (?:là )?không)|chẳng những|không ngờ|chưa bao giờ (?:thấy|gặp)')
_QUESTION = rx(r'bao lâu|bao giờ|ở đâu|thế nào|làm sao|cho (?:mình |tôi |em )?hỏi|có được|có thể')
_BAD_RESULT = rx(r'(?:chưa|không|ko|k|chả|chẳng) (?:thấy|nhận|tới|đến|giao|có hàng|có phản hồi|trả lời)|'
                 r'(?:làm|khiến|bị) (?:trễ|lỡ|muộn|mất|hỏng)|quá (?:hạn|hẹn)|trễ (?:hẹn|lịch)|'
                 r'quá ngày|mất cả|dài cổ|mỏi cổ|mỏi mòn|chờ mãi|đợi mãi')
_WAIT = rx(r'(?:(?:phải|mất|đợi|chờ|sau|tận|hẳn|hơn|suốt|gần|cả|tới|đến|ròng rã) ){0,5}'
           r'(?:\d+|một|hai|ba|bốn|năm|vài|mấy|nửa|cả|hàng|nhiều) ?(?:ngày|tuần|tháng|năm|tiếng|giờ)')
_DELAY = rx(r'đợi|chờ|mãi|tận|ròng rã|mất|suốt|cả|tới|hơn|mới (?:nhận|có|giao|tới|đến|thấy|được|trả lời)')
_PRAISE_TIME = rx(r'không (?:phải |cần )?(?:chờ|đợi)|sớm hơn|trước (?:hạn|hẹn|ngày)|'
                  r'(?:vừa|mới|chỉ|chưa (?:đầy|đến)) [^,;.!?]{0,35}(?:đã|là) (?:nhận|có|tới|đến|giao|thấy)|'
                  r'(?:hôm (?:qua|trước)|sáng|tối qua) (?:vừa |mới )?(?:đặt|mua).{0,32}(?:nay|sau|chiều).{0,12}(?:đã|nhận)')
_RUSH = rx(r'(?:(?:đỡ|trở tay|trở mình|xoay|chuẩn bị|phản ứng|nhận|trở tay còn) )?(?:không|ko|k|chưa|chẳng) kịp|'
           r'chưa (?:kịp|chuẩn bị)|như (?:tên (?:lửa|bắn)|chớp|gió)|thần tốc|tốc độ ánh sáng')
_DEADLINE = rx(r'(?:giao|ship|đến|tới|vận chuyển|nhận|hàng về)(?: hàng)? (?:quá |rất |siêu |cực |thật |hơi |khá |là |cũng )*'
               r'(?:nhanh|sớm|thần tốc|hoả tốc|hỏa tốc|đúng hẹn|đúng hạn|đúng giờ|đúng lịch)|'
               r'(?:nhanh|sớm) (?:hơn|như|đến|thật)|giao trong (?:ngày|vài tiếng)')
_FULFIL = rx(r'(?:giao|gửi|nhận|đóng|soạn|đưa) (?:hàng )?(?:không đúng|nhầm|sai|thiếu|lộn) '
             r'(?:màu|size|cỡ|kích cỡ|loại|món|quà|hàng|sản phẩm|mẫu|phụ kiện|sách|phiên bản|số lượng)|'
             r'(?:shop|người bán) (?:quên|bỏ sót|gửi thiếu|giao thiếu)|(?:thiếu|không có) quà (?:tặng|như|đã)')
_BREAKAGE = rx(r'hỏng|hư|bong|tróc|gãy|rỉ|rò|sập nguồn|chai pin|tuột|chết|liệt|mất tác dụng|tạch|không (?:lên|chạy|hoạt động)|xuống cấp|bung')
_USE_TIME = rx(r'(?:dùng|xài|sử dụng|giặt|mặc|đeo|chạy|dán|mang)(?: được| mới| khoảng| gần| có| qua| tầm| hơn| chưa| chưa tới){0,3} '
               r'(?:\d+|một|hai|ba|vài|ít|mấy|mỗi|nhiều|nửa|cả|thời gian|một thời gian) ?(?:lần|ngày|tuần|tháng|năm|hôm|bữa|thời gian)?|'
               r'(?:mỗi|cứ|sau mỗi) (?:lần |khi )?(?:giặt|dùng|xài)|(?:hôm|ngày) sau|sau (?:khi )?một thời gian|càng (?:ngày|dùng) càng')

# Lexical anchors identify targets, independent predicates identify polarities.
_TARGETS = {
    'delivery': r'giao(?: hàng| nhận)?|hàng về|ship(?: hàng|per)?|vận chuyển|giao nhận|chuyển hàng|nhận hàng|bên vận chuyển|tài xế|thời gian giao',
    'service': r'tư vấn|phản hồi|chăm sóc|hỗ trợ|đổi trả|bảo hành|hoàn tiền|thái độ|dịch vụ|trả lời|liên hệ|nhân viên|xử lý đơn|chuẩn bị đơn',
    'packaging': r'đóng(?: gói| hàng| hộp)|gói(?: hàng| ghém)?|lớp bọc|bọc|chống (?:sốc|va đập)|thùng|hộp|niêm phong|bao bì|lớp xốp|đệm',
    'price': r'giá(?: cả| tiền| bán)?|phí (?:ship|giao hàng|vận chuyển)|số tiền|tiền (?:ship|vận chuyển|bỏ ra)|mức giá|chi phí',
    'design': r'thiết kế|kiểu dáng|mẫu mã|hình dáng|dáng|màu(?: sắc| vỏ| áo)?|vẻ ngoài|ngoại hình|bìa|họa tiết|kích thước|font chữ|cỡ chữ|bố cục|tay cầm',
    'durability': r'độ bền|tuổi thọ|khả năng giữ màu|độ bám màu',
    'quality': r'chất lượng|chất liệu|giấy|ruột sách|dịch thuật|bản dịch|in ấn|nội dung|chữ in|bản in|công dụng|tác dụng|hiệu quả|chức năng|công năng|'
               r'hiệu năng|vận hành|giữ nhiệt|giữ (?:nóng|lạnh)|âm thanh|loa|pin|mùi|vị|vải|đường may|độ ẩm|lên màu|kiềm dầu|làm sạch|dưỡng ẩm|chống thấm|chạy|dùng|sử dụng|xài',
}
_TARGET = re.compile(r'(?<!\w)(?:' + '|'.join(f'(?P<{a}>{body})' for a, body in _TARGETS.items()) + r')(?!\w)')
_WORDS = {
    ('delivery', POS): r'siêu tốc|thần tốc|hỏa tốc|đúng (?:hẹn|giờ|lịch|hạn)|trước (?:hẹn|hạn)|sớm(?: hơn)?|kịp (?:lúc|thời)',
    ('delivery', NEG): r'trễ(?: hẹn)?|chậm trễ|muộn(?: hơn)?|sai hẹn|quá hạn|thất hẹn',
    ('price', POS): r'rẻ(?: hơn)?|giá tốt|hợp (?:lý|lí)|phải chăng|vừa túi tiền|hời|xứng đáng|đáng (?:đồng |số |giá )?tiền|tiết kiệm',
    ('price', NEG): r'đắt(?: đỏ)?|mắc|đội giá|chát|lãng phí|phí tiền|tốn tiền|đắt hơn|quá cao',
    ('packaging', POS): r'kỹ(?: càng)?|kĩ(?: càng)?|cẩn thận|kín đáo|chắc chắn|chỉn chu|kín',
    ('packaging', NEG): r'qua loa|ẩu(?: tả)?|sơ sài|cẩu thả|lỏng lẻo|không (?:hề |có )?(?:bọc|chống sốc|đóng gói|lót|chèn)',
    ('service', POS): r'uy tín|đáng tin(?: cậy)?|tận tình|nhiệt tình|có tâm|tận tâm|chu đáo|thân thiện|giữ (?:lời|cam kết)|lịch sự|chuyên nghiệp',
    ('service', NEG): r'vô trách nhiệm|cộc (?:lốc|cằn)|thô lỗ|khó chịu|thờ ơ|lừa đảo|đùn đẩy|vô tâm|thiếu trách nhiệm|từ chối (?:đổi|bảo hành)|'
                      r'(?:không|chẳng|chả|ko|k) (?:hề |chịu |thèm )?(?:tư vấn|trả lời|phản hồi|hỗ trợ|bảo hành|đổi|hoàn tiền|giữ lời)|bơ luôn',
    ('durability', POS): r'bền(?: bỉ)?|vẫn (?:như mới|hoạt động tốt|chạy tốt|tốt)|giữ màu (?:lâu|tốt|cả ngày)',
    ('durability', NEG): r'kém bền|nhanh (?:hư|hỏng|bong|phai)|mau (?:hỏng|hư|bong)|chai pin|xuống cấp',
    ('design', POS): r'đẹp(?: mắt)?|dễ thương|nhỏ gọn|gọn nhẹ|gọn gàng|tinh tế|vừa vặn|xinh(?: xắn)?|bắt mắt|dễ cầm|tiện dụng|sang trọng',
    ('design', NEG): r'xấu|cồng kềnh|bất tiện|thô kệch|khó cầm|cấn tay|khó vệ sinh|rườm rà',
    ('quality', POS): r'hoạt động tốt|chạy tốt|mượt(?: mà)?|ngon|êm(?: ái)?|hiệu quả|dễ (?:dùng|sử dụng|hiểu|chịu|ngủ)|sạch(?: hơn)?|'
                      r'đỡ (?:đau|mụn|khô|nhờn)|mềm(?: mại)?|thơm|chắc tay|dày dặn|sắc nét|in (?:đẹp|rõ|nét)|dùng được|chống nước tốt',
    ('quality', NEG): r'khô (?:da|môi)|khô căng|kích ứng|nổi mụn|dị ứng|nổi mẩn|rát(?: da)?|ngứa|rò (?:nước|rỉ)|rỉ nước|giữ nhiệt kém|'
                      r'bị lỗi|hết hiệu quả|không (?:thể |hề |còn )?(?:hoạt động|dùng được|sử dụng được|chạy được|lên nguồn|giữ nhiệt|có tác dụng)|'
                      r'lủng củng|tối nghĩa|sáo rỗng|khó (?:dùng|sử dụng|hiểu)|nhòe|nhoè|sai chính tả|nhòe chữ|mờ tịt|ồn(?: ào)?|'
                      r'móp|méo|nứt|xước|trầy|vỡ|bể|rách|gãy|hư|hỏng|lỗi|bung|bong|kẹt|lem|tuột|thiếu trang|mất trang|mùi hắc|hôi|dở',
    ('general', POS): r'không (?:có |còn )?gì (?:để |phải )?(?:chê|phàn nàn|chê trách)|không (?:thể|có gì để) chê|'
                      r'đáng (?:để )?mua|hài lòng|ưng ý|ưng bụng|ưng|thích|rất ổn|quá ổn|khá ổn|ổn áp|rất ok|khá ok|'
                      r'xuất sắc|tuyệt(?: vời)?|chất lượng cao|tốt|đỉnh|tuyệt hảo|tuyệt đỉnh|hay|hoàn hảo|ok lắm|nhanh(?: chóng)?|ổn hơn mong đợi',
    ('general', NEG): r'thất vọng|bực mình|tồi(?: tệ)?|kinh khủng|tệ(?: hại)?|tồi tệ|kém|chán|khó chịu|chậm|không đáng mua|phí công|ghét',
}
_PREDICATES = [(a, s, rx(body)) for (a, s), body in _WORDS.items()]
_SYMPTOMS = rx(r'ngứa|rụng tóc|gàu|gầu|mụn|nổi mụn|đau|rát|khô da|khô môi|kích ứng|dị ứng|mẩn đỏ|nổi mẩn|nhờn')
_RELIEF = rx(r'giảm|đỡ|hết|bớt|sạch|khỏi|khắc phục|loại bỏ|không còn|ngăn ngừa|chữa được')
_WISH = rx(r'(?:cần|nên|mong|đề nghị|hi vọng|hy vọng|ước gì|phải chi|giá mà)')
_CLEAR_DELAY = rx(r'(?:nhận|giao|đặt|chuyển) (?:được )?(?:hàng|đơn|sản phẩm|bưu phẩm)|ship|giao|tới tay|mới có hàng|mới nhận|đợi mãi|chờ mãi')
_DAMAGE = rx(r'móp|méo|nứt|xước|trầy|vỡ|bể|rách|gãy|hư|hỏng|lỗi|bung|bong|kẹt|tuột|ướt')
_OBJECT = rx(r'máy|sản phẩm|hàng|sách|bình|nắp|chai|lọ|đồ|sp|giày|áo|túi|quạt|điện thoại|màn hình|kính|quần|dây|vỏ')
_ATTRIBUTION = rx(r'(?:do|vì|khi|lúc|trong|trong lúc|trong quá trình) (?:bên |khâu )?(?:ship|giao hàng|vận chuyển)')


def _normalize(span):
    text = unicodedata.normalize('NFC', span).casefold().replace('_', ' ')
    return ' '.join(re.sub('[“”‘’"\x27«»]', ' ', text).split())


def _opposite(sign):
    return NEG if sign == POS else POS


def _negated(text, start):
    left = text[:start].rstrip()
    if _NO_NEGATE.search(left):
        left = _NO_NEGATE.sub(' ', left)
    # A contrast about who did something is not a negated evaluation.
    return bool(_NEGATE.search(left) or re.search(r'(?:không|ko|chưa|chẳng) (?:rửa|giặt|chạy|lau|đánh|gội|làm)$', left))


def _delay(text):
    if _PRAISE_TIME.search(text) or rx(r'chưa (?:tới|đầy|đến)|khỏi (?:chờ|đợi)|chỉ (?:mất|cần)').search(text):
        return False
    if _BAD_RESULT.search(text):
        return True
    for match in _WAIT.finditer(text):
        duration = match[0]
        if not _DELAY.search(text):
            continue
        if re.search(r'tuần|tháng|năm', duration):
            return True
        if 'ngày' in duration and (rx(r'tận|mãi|cả|ròng rã|suốt|hàng|mấy|nhiều|chục').search(duration)
                                  or re.search(r'\b(?:[5-9]|\d{2,}) ?ngày', duration)):
            return True
    return False


def _clauses(raw):
    start = 0
    for match in _BREAK.finditer(raw):
        span = raw[start:match.start()].strip()
        if span:
            yield span, '?' in match[0]
        start = match.end()
    if raw[start:].strip():
        yield raw[start:].strip(), False


def _local_predicates(text):
    # Prefer the longest expression at a given position (e.g. "không hoạt động").
    candidates = [(m.start(), -m.end(), a, s, m[0]) for a, s, rule in _PREDICATES for m in rule.finditer(text)]
    end = 0
    for start, stop, target, sign, word in sorted(candidates):
        if start < end:
            continue
        end = -stop
        yield start, target, sign, word


def _local_target(text, start, anchors, inherited):
    preceding = [m for m in anchors if m.end() <= start and len(text[m.end():start].split()) <= 6]
    if preceding:
        last = preceding[-1]
        if last[0] == 'giá' and text[:last.start()].rstrip().endswith('đánh'):
            return ''
        return last.lastgroup
    if not anchors and len(text.split()) <= 6:
        return inherited
    return ''


def _bind(word, suggested, anchor, text, start):
    """Return an aspect or 'general' for genuine praise with no specific target."""
    before = text[:start].rstrip()
    if suggested == 'general':
        if word in ('nhanh', 'nhanh chóng', 'chậm'):
            if anchor in ('delivery', 'service', 'quality'):
                return anchor
            return ''
        if word in ('tốt', 'rất ok', 'rất ổn', 'khá ổn') and anchor == 'quality' and re.search(r'(?:dùng|sử dụng|xài) (?:rất )?$', text[:start]):
            return 'general'
        if word in ('hài lòng', 'ưng', 'ưng ý', 'thích', 'đáng mua', 'ghét', 'thất vọng', 'chán'):
            return 'general'
        if word == 'hay' and (text[start:].startswith(('hay bị', 'hay là', 'hay không')) or 'hay bị' in text):
            return ''
        if anchor in ('quality', 'service', 'price', 'delivery', 'packaging', 'design', 'durability'):
            return anchor
        if word == 'hay' and rx(r'sách|truyện|đọc|cuốn|phim|tác giả').search(before):
            return 'quality'
        return 'general'
    if suggested == 'quality':
        if word == 'mềm' and anchor == 'price':
            return 'price'
        if word == 'bong' and before.endswith('sạch'):
            return ''
        if word == 'sạch' and (before.endswith('làm') or text[start:].startswith('sạch bong')):
            return ''
        if _DAMAGE.fullmatch(word):
            if _ATTRIBUTION.search(text):
                return 'delivery'
            last = list(_OBJECT.finditer(before))
            if anchor == 'packaging' and (not last or rx(r'hộp|thùng|bọc|bao bì').search(before[last[-1].end():])):
                return 'packaging'
        if word == 'dở' and anchor == 'service':
            return anchor
        if word == 'hiệu quả' and re.search(r'hiệu quả (?:thì |cũng )?(?:kém|thấp|tệ|chưa|không)', text):
            return ''
        return 'quality'
    if suggested == 'durability' and word.startswith('vẫn ') and not _USE_TIME.search(text) and anchor != 'durability':
        return 'general'
    if suggested == 'design' and anchor in ('packaging', 'quality'):
        if anchor == 'packaging' or rx(r'lên màu|chất lượng in|chữ in|in ấn').search(before):
            return anchor
    if suggested == 'packaging':
        if anchor == 'service' and word in ('kĩ', 'kỹ', 'cẩn thận', 'chỉn chu'):
            return 'service'
        if anchor not in ('packaging', 'delivery') and not word.startswith('không'):
            return 'quality' if word == 'chắc chắn' and _OBJECT.search(before) else ''
    if suggested == 'service' and anchor == 'delivery' and rx(r'shipper|tài xế|người giao|anh giao|nhân viên giao').search(before):
        return 'delivery'
    if suggested == 'service' and word in ('khó chịu', 'thân thiện', 'nhiệt tình', 'chu đáo', 'chuyên nghiệp'):
        if not anchor and not rx(r'shop|người bán|tư vấn|bên bán|cửa hàng').search(text):
            return 'general'
        if anchor == 'quality' and word == 'khó chịu':
            return 'quality'
    if suggested == 'price' and word in ('hợp lý', 'hợp lí', 'quá cao', 'mắc') and anchor != 'price':
        return ''
    if suggested == 'delivery' and anchor not in ('delivery', '') and word in ('sớm', 'muộn', 'trễ'):
        return ''
    return suggested


def _merge(values):
    signs = set(values)
    return BOTH if len(signs) > 1 else next(iter(signs))


def _resolve_delivery(raw, pieces):
    """Find a claimed speed and its stated outcome, bounded by a topic change."""
    overrides = {}
    for i, (span, text, question) in enumerate(pieces):
        if _OTHER.search(text) or _UNTRIED.search(text) or (question and _QUESTION.search(text)):
            continue
        speed = _DEADLINE.search(text)
        if speed and not rx(r'giao|ship|hàng|vận chuyển|nhận|tới|đến').search(text):
            continue
        if not speed and not (_PRAISE_TIME.search(text) and rx(r'đặt|giao|nhận|mua|ship').search(text)):
            continue
        if speed and (_negated(text, speed.start()) or rx(r'không nhanh|chưa nhanh|không sớm|không đúng hẹn').search(text)):
            continue
        first, last = i, i
        joined = text
        if i:
            prior = pieces[i - 1][1]
            if (_delay(prior) and (_WAIT.search(prior) or _BAD_RESULT.search(prior))
                    and not _OTHER.search(prior) and not _CURRENT.search(text)
                    and not any(a.lastgroup != 'delivery' for a in _TARGET.finditer(prior))):
                first = i - 1
                joined = prior + ' ' + text
        for j in range(i + 1, min(i + 3, len(pieces))):
            following = pieces[j][1]
            if (_OTHER.search(following) or _CURRENT.search(following) or _UNTRIED.search(following)
                    or any(m.lastgroup != 'delivery' for m in _TARGET.finditer(following))
                    or rx(r'dùng|đổi|sau đó|lần sau|lần hai|lần thứ|hôm sau').search(following)):
                break
            if not (_RUSH.search(following) or _WAIT.search(following) or _BAD_RESULT.search(following)
                    or _PRAISE_TIME.search(following) or _DELAY.search(following)):
                break
            joined += ' ' + following
            last = j
        if _delay(joined):
            sign, reason = NEG, 'promise_contradicted_by_delay'
        elif _RUSH.search(joined) or _PRAISE_TIME.search(joined):
            sign, reason = POS, 'early_arrival_or_hyperbole'
        elif speed and rx(r'giao|ship|vận chuyển|nhận hàng|chuyển hàng|hàng về').search(text):
            sign, reason = POS, 'explicit_arrival'
        else:
            continue
        offset = raw.index(pieces[first][0], sum(len(s[0]) for s in pieces[:first]))
        stop = offset
        for segment, _, _ in pieces[first:last + 1]:
            stop = raw.index(segment, stop) + len(segment)
        overrides[i] = Reading('delivery', sign, reason, raw[offset:stop])
    return overrides


def resolve(raw: str, overall: str, aspects: dict[str, str], *, status='predicted') -> Resolution:
    """Resolve explicit local opinions without changing review eligibility or source data."""
    original = Resolution(overall, dict(aspects), ())
    if status != 'predicted' or overall not in LABELS or not raw.strip():
        return original
    pieces = [(span, _normalize(span), question) for span, question in _clauses(raw)]
    if not pieces or len(pieces) > 15 or len(raw.split()) > 55 or len(raw) > 1100:
        return original
    delivery = _resolve_delivery(raw, pieces)
    readings = []
    unresolved = False
    inherited = ''
    used_earlier = False
    for i, (span, text, question) in enumerate(pieces):
        if not text:
            continue
        anchors = list(_TARGET.finditer(text))
        if _OTHER.search(text) and not _CURRENT.search(text):
            readings.append(Reading('', '', 'other_target_or_reported_claim', span))
            inherited = ''
            continue
        if _WISH.search(text) and rx(r'kỹ|kĩ|cẩn thận|nhanh|sớm|tốt|chắc chắn').search(text) and 'hơn' in text:
            unresolved = True
            continue
        if (_UNTRIED.search(text) and not rx(r'chưa (?:giao|trả lời|phản hồi)|không (?:thấy|có) tác dụng').search(text)):
            readings.append(Reading('', '', 'untried_or_hypothetical', span))
            inherited = ''
            continue
        if question and (_QUESTION.search(text) or text.endswith(('không', 'ko', 'chưa', 'không ạ'))):
            readings.append(Reading('', '', 'question', span))
            inherited = ''
            continue
        claims = []
        if i in delivery:
            claims.append(delivery[i])
        fulfil = _FULFIL.search(text)
        if fulfil and not _negated(text, fulfil.start()):
            claims.append(Reading('service', NEG, 'order_fulfilment', span))
        if rx(r'(?:đúng|giống|đúng như|khác|sai) (?:với )?(?:mô tả|quảng cáo|giới thiệu)').search(text) and not anchors:
            sign = NEG if rx(r'không|chẳng|ko|sai|khác').search(text) else POS
            claims.append(Reading('service', sign, 'listing_accuracy', span))
        used = bool(_USE_TIME.search(text)) and not rx(r'chưa dùng|để (?:đó|nguyên)|mới (?:khui|mở)').search(text)
        wear = bool(_BREAKAGE.search(text) and (used or used_earlier) and 'sạch bong' not in text)
        used_earlier = used
        if wear:
            sign = POS if _negated(text, _BREAKAGE.search(text).start()) else NEG
            claims.append(Reading('durability', sign, 'change_after_use', span))
        if not claims and (_CLEAR_DELAY.search(text) and _delay(text)
                           and not any(a.lastgroup == 'service' for a in anchors)):
            claims.append(Reading('delivery', NEG, 'delayed_arrival', span))
        for start, suggested, sign, predicate in _local_predicates(text):
            anchor = _local_target(text, start, anchors, inherited)
            aspect = _bind(predicate, suggested, anchor, text, start)
            if not aspect or (wear and aspect == 'quality' and _BREAKAGE.search(predicate)):
                continue
            if aspect == 'delivery' and i in delivery and (predicate.startswith(('nhanh', 'sớm', 'đúng', 'thần tốc'))):
                continue
            if predicate == 'kinh khủng' and claims:
                continue
            if _SYMPTOMS.fullmatch(predicate):
                local = text[max(0, start-30):start + len(predicate) + 14]
                if _RELIEF.search(local) and not rx(r'không (?:giảm|hết|đỡ)|ko (?:giảm|hết|đỡ)').search(local):
                    claims.append(Reading('quality', POS, 'symptom_relief', span))
                    continue
                if rx(r'trước đây|trước kia|trước khi|lúc trước|bình thường|ngưng|từng bị').search(text):
                    continue
            negated = _negated(text, start)
            if negated:
                sign = _opposite(sign)
            if predicate in ('ghét', 'chán') and delivery and _DISCOURSE.search(text) and not anchors:
                continue
            reason = 'scoped_negation' if negated else 'explicit_predicate'
            if rx(r'không|chẳng|ko|chả|k').match(predicate):
                reason = 'negated_expression'
            claims.append(Reading(aspect, sign, reason, span))
        if not claims:
            if _NEUTRAL.search(text) or (delivery and (_RUSH.search(text) or _DISCOURSE.search(text) or _PRAISE_TIME.search(text)
                                                       or _DELAY.search(text) or _BAD_RESULT.search(text))):
                readings.append(Reading('', '', 'non_evaluative_clause', span))
            elif not (used or rx(r'cảm ơn|cám ơn|nói chung|nhìn chung').fullmatch(text)):
                unresolved = True
            inherited = anchors[-1].lastgroup if anchors else ''
            continue
        readings.extend(claims)
        distinct = {r.aspect for r in claims} - {'general'}
        inherited = next(iter(distinct)) if len(distinct) == 1 else ''
    scoped = [r for r in readings if r.sentiment]
    if not scoped:
        return original
    targeted = defaultdict(set)
    for reading in scoped:
        if reading.aspect in ASPECTS:
            targeted[reading.aspect].add(reading.sentiment)
    derived = {a: _merge(s) for a, s in targeted.items()}
    signs = {r.sentiment for r in scoped}
    explicit_conflict = len(signs) > 1
    has_scope = any(r.reason != 'explicit_predicate' for r in readings)
    # Leave uncertain long reviews to the underlying model. For fully resolved
    # short clauses remove unsupported targets rather than mirroring Overall.
    if unresolved and not has_scope:
        return original
    if len(raw.split()) > 28 and not any(r.reason == 'promise_contradicted_by_delay' for r in scoped):
        return original
    short = len(raw.split()) <= 28 and len(pieces) <= 6
    complete = short and not unresolved
    new_aspects = dict(aspects)
    if complete and (has_scope or len(derived) > 1 or explicit_conflict or len(raw.split()) <= 8):
        new_aspects.clear()
    new_aspects.update(derived)
    new_overall = overall
    if (explicit_conflict and (complete or has_scope)) or (complete and (has_scope or overall != BOTH or len(raw.split()) <= 8)):
        new_overall = _merge(signs)
    if new_overall == overall and new_aspects == aspects:
        return original
    return Resolution(new_overall, new_aspects, tuple(readings))

