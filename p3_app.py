"""Local-only P3 results browser. The default view reads reports, never SQL or model weights."""
import hashlib
from html import escape
import json
from pathlib import Path
import subprocess
import sys
from threading import Lock

import streamlit as st

from ui.priority3_report import (ASPECTS, DATASETS, LABELS, NAMES, REASONS, SHORT, feedback_csv,
                                 html_table, match, overall, pct, read_reports)

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='Kiểm nghiệm P3 · 501 câu', page_icon='📊', layout='wide')
st.markdown("""<style>
.block-container {max-width:1250px;padding-top:3.4rem;padding-bottom:3rem}
[data-testid="stAppViewContainer"] {background:#f5f8fc}
[data-testid="stHeader"] {background:transparent}
h1 {font-size:2rem!important;letter-spacing:-.8px;padding:.15rem 0 .25rem!important}
h2 {font-size:1.28rem!important;letter-spacing:-.18px;padding-top:.32rem!important}
.eyebrow {color:#086958;font-size:.78rem;letter-spacing:.095em;font-weight:720}
.p3table {overflow-x:auto;border:1px solid #d9e3ef;background:white;border-radius:12px}
.p3table table {margin:0;width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
.p3table th,.p3table td {font-size:.91rem;line-height:1.38;padding:10px 14px;border:none;border-bottom:1px solid #e7edf5;text-align:right;white-space:nowrap;color:#1c3554}
.p3table th {font-size:.82rem;background:#e8eff7;color:#415675;font-weight:600}
.p3table tr:last-child td {border-bottom:none}
.p3table tr:hover td {background:#f0f9ff}
.p3table tr> :first-child {text-align:left;font-weight:600;position:sticky;left:0;background:#f7faff}
.p3table th:first-child {background:#e8eff7}
.p3grid {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.p3box {padding:16px 20px;border:1px solid #dbe5f0;background:white;border-radius:15px}
.p3box h3 {font-weight:650;font-size:1.03rem;padding:0 0 .5rem}
.p3bar {display:grid;grid-template-columns:28px 1fr 68px 80px;align-items:center;gap:9px;font-size:.89rem;line-height:2.05;font-variant-numeric:tabular-nums;text-align:right}
.p3bar strong {text-align:left}
.p3track {background:#eaf0f7;height:10px;border-radius:5px;overflow:hidden}
.p3fill {height:100%;border-radius:5px}
.p3quote {background:#fff;border-left:4px solid #148273;padding:16px 18px;border-radius:4px 12px 12px 4px;font-size:1.04rem;white-space:pre-wrap;overflow-wrap:anywhere}
.p3muted {font-size:.86rem;color:#52647b;line-height:1.55;margin-top:.55rem}
@media(max-width:790px){.p3grid{grid-template-columns:minmax(0,1fr)}.p3box{padding:12px}.p3bar{grid-template-columns:26px 1fr 62px 69px;gap:5px}.p3table td,.p3table th{padding:9px 8px;font-size:.8rem}.block-container{padding:3.2rem .9rem 2rem}h1{font-size:1.62rem!important}}
</style>""", unsafe_allow_html=True)


def html(content):
    st.markdown(content, unsafe_allow_html=True)


def table(headers, values):
    html(html_table(headers, values))


html('<div class="eyebrow">P3 &nbsp; / &nbsp; 15.12.2026 &nbsp; · &nbsp; THỬ NGHIỆM CỤC BỘ</div>')
st.title('Kiểm nghiệm 501 bình luận')
try:
    report, rows, csv_file = read_reports()
except (OSError, ValueError, KeyError) as error:
    st.error(f'Chưa đọc được kết quả đã kiểm tra. {error}')
    st.code(r'.\.venv\Scripts\python.exe scripts\evaluate_priority3.py', language='powershell')
    st.stop()
models = report['variants']
groups = report['groups']
state = st.session_state
state.setdefault('notes', {})
state.setdefault('page', 'Tổng quan')
MODES = ['Tất cả kết quả', 'Sai Overall', 'Sai ABSA', 'Sai ít nhất một phần', 'Đúng toàn bộ',
         'C và C+ khác Overall', 'C+ sửa đúng Overall', 'C+ làm sai Overall', 'Ví dụ giao hàng',
         'Cần người đọc', 'Bị loại', 'Không chấm Overall']
SCOPES = {'all': 'Tất cả 501 câu', 'test': '300 câu test', 'hard': '201 câu khó',
          'regression': '83 câu thật', 'challenge': '118 câu đối chứng'}


def jump(mode, scope='all', group='', variant='C_context'):
    state.update(page='Đối chiếu từng câu', mode=mode, scope=scope, group=group, variant=variant, query='')
    state.pop('row_id', None)


def graph(scope, title, footnote):
    bars = []
    best = max(m[scope]['correct'] for m in models.values())
    for name, m in models.items():
        s = m[scope]
        color = '#0e8374' if s['correct'] == best else '#4277cc' if name.startswith('C') else '#91a9c5'
        bars.append(f'''<div class="p3bar"><strong>{SHORT[name]}</strong>
          <div class="p3track"><div class="p3fill" style="background:{color};width:{s['accuracy']:.4%}"></div></div>
          <span>{s['correct']}/{s['scored']}</span><b>{pct(s['accuracy'])}</b></div>''')
    return f'<div class="p3box"><h3>{title}</h3>{"".join(bars)}<div class="p3muted">{footnote}</div></div>'


def overview():
    html('<div class="p3grid">' + graph('test', '300 câu test · Accuracy',
         '283 câu có nhãn Overall. 17 câu được loại khỏi điểm Overall theo nhãn gốc.') +
         graph('hard', '201 câu khó · Accuracy',
         '165 câu có nhãn Overall. 25 câu cần người đọc và 11 câu bị loại được chấm riêng.') + '</div>')
    table(['Phương án', 'Macro-F1 test', 'ABSA F1 test', 'Macro-F1 khó', 'ABSA F1 khó', 'Đạt đủ câu khó'],
          [[NAMES[n], pct(m['test']['macro_f1']), pct(m['test']['absa']['f1']), pct(m['hard']['macro_f1']),
            pct(m['hard']['absa']['f1']), f"{m['hard']['full_ok']}/201"] for n, m in models.items()])
    st.caption('A dùng TF-IDF và Logistic Regression. B và C+ thêm quy tắc ngữ cảnh. '
               'Đạt đủ cần đúng Overall và toàn bộ khía cạnh, hoặc đúng cách xử lý và khía cạnh đã xác nhận với câu không chấm Overall.')
    st.markdown('**C đạt điểm Overall cao nhất trên test. C+ dẫn đầu ở câu khó.** '
                'So với C, ngữ cảnh sửa đúng 5 câu khó, làm sai 1 câu khó và 4 câu test.')
    a, b, c, d = st.columns(4)
    a.button('Xem 300 câu test', on_click=jump, args=(MODES[0], 'test'), width='stretch')
    b.button('Xem 201 câu khó', on_click=jump, args=(MODES[0], 'hard'), width='stretch')
    c.button('5 câu C+ sửa đúng', on_click=jump, args=(MODES[6],), width='stretch')
    d.button('5 câu C+ làm sai', on_click=jump, args=(MODES[7],), width='stretch')
    st.header('Hai cách hiểu về giao hàng')
    examples = [r for r in rows if r['source'] == 'user_example']
    for r in examples:
        html('<div class="p3quote">' + escape(r['text']) + '</div>')
        table(['Mã', 'Nhãn chuẩn', *SHORT.values()], [[r['id'], overall(r), *[overall(r, n) for n in NAMES]]])
    st.button('Xem khía cạnh và lý do của hai câu', on_click=jump, args=(MODES[8],))
    st.caption('Chưa thay mô hình chính. Bộ 201 câu gồm các lỗi đã biết và câu đối chứng, chưa phải nghiệm thu độc lập.')


def details(row, *, live=False):
    html('<div class="p3quote">' + escape(row['text']) + '</div>')
    if not live:
        source = {'user_example': 'Ví dụ người dùng', 'pilot_adjudicated': 'Mẫu đã phân xử',
                  'manual': 'Nhãn thủ công', 'ai_review': 'AI đề xuất, người dùng đã duyệt',
                  'ai_synthetic': 'Đối chứng do AI tạo, người dùng đã duyệt',
                  'assistant_adjudicated': 'Trợ lý phân xử', '': 'Không có nhãn Overall'}
        st.caption('  ·  '.join(str(item) for item in [row['id'], DATASETS[row['dataset']], groups.get(row['group']),
                  row['pair_id'], source.get(row['source'], row['source'])] if item))
        selected = row['models'][state.variant]
        wrong = [ASPECTS[a] for a in row['known'] if row['aspects'].get(a) != selected['aspects'].get(a)]
        if selected['overall_ok'] is False:
            wrong.insert(0, 'Overall')
        if wrong:
            st.warning(f"{SHORT[state.variant]} khác nhãn chuẩn ở {', '.join(wrong)}.")
        elif selected['full_ok'] is True:
            st.success(f'{SHORT[state.variant]} khớp toàn bộ yêu cầu đã chốt cho câu này.')
        else:
            st.caption('Có phần chưa đủ nhãn để kết luận toàn bộ câu.')
    if row['route'] != 'predicted':
        route_reasons = {'missing_context':'Thiếu ngữ cảnh', 'unclear_word':'Từ chưa rõ nghĩa',
                         'fragment':'Câu bị ngắt', 'no_opinion':'Chưa có ý kiến đánh giá', 'off_topic':'Lạc đề',
                         'unclear_intent':'Chưa rõ ý định', 'noise':'Chuỗi ký tự vô nghĩa', 'advertising':'Quảng cáo',
                         'seller_reply':'Phản hồi của nhà bán', 'missing_reference':'Thiếu đối tượng tham chiếu',
                         'unrecognized':'Chưa nhận ra từ trong câu', 'reward':'Nội dung nhận thưởng'}
        st.info(f"{LABELS[row['route']]} · {route_reasons.get(row['reason'], row['reason'])}. Overall để trống.")
    if row['truncated']:
        st.warning('Câu vượt 192 token. BamiBERT giữ phần đầu và phần cuối.')
    values = [['Overall', *([] if live else [overall(row)]), *[overall(row, n) for n in NAMES]]]
    for aspect, title in ASPECTS.items():
        gold = LABELS[row['aspects'].get(aspect, '')] if aspect in row['known'] else 'Không chấm'
        values.append([title, *([] if live else [gold]),
                       *[LABELS[m['aspects'].get(aspect, '')] for m in row['models'].values()]])
    table(['Nội dung', *([] if live else ['Chuẩn']), *SHORT.values()], values)
    st.caption('A · Hiện tại   /   B · Hiện tại + ngữ cảnh   /   C · BamiBERT   /   C+ · BamiBERT + ngữ cảnh. '
               'Dấu — là không có ý kiến được gán cho khía cạnh đó.')
    if row['evidence']:
        table(['Bằng chứng được giữ', 'Cảm xúc', 'Trích đoạn'],
              [[ASPECTS[a], LABELS[s], fragment] for a, signs in row['evidence'].items() for s, fragment in signs.items()])
    for name, trace in row['trace'].items():
        if trace:
            with st.expander('Lý do điều chỉnh của ' + SHORT[name], expanded=name == 'C_context'):
                for item in trace:
                    st.text(' · '.join(x for x in (REASONS.get(item['reason'], item['reason']),
                            ASPECTS.get(item['aspect'], ''), LABELS.get(item['sentiment']) if item['sentiment'] else '',
                            '“' + item['span'] + '”') if x))
    feedback(row)


def feedback(row):
    key = row['id']
    with st.expander('Ghi nhận xét cho câu này'):
        saved = state.notes.get(key, {})
        choices = [*NAMES, 'same', 'none', 'unsure']
        labels = {**NAMES, 'same': 'Các bản tương đương', 'none': 'Chưa bản nào đúng', 'unsure': 'Chưa chắc'}
        with st.form('note_' + key):
            preference = st.radio('Bạn thấy phương án nào phù hợp nhất?', choices,
                                  index=choices.index(saved.get('preferred', 'unsure')), format_func=labels.get, horizontal=True)
            note = st.text_area('Nhận xét hoặc nhãn đề xuất', value=saved.get('note', ''), max_chars=2000)
            if st.form_submit_button('Lưu trong phiên'):
                state.notes[key] = dict(id=key, text=row['text'], preferred=preference, note=note,
                                        **{n: json.dumps(m, ensure_ascii=False) for n, m in row['models'].items()})
                st.success('Đã lưu trong phiên. Tải CSV trước khi đóng hoặc tải lại trang.')
        st.caption('Không thay đổi nhãn gốc, SQL hay trọng số. Nhận xét sẽ mất khi phiên kết thúc.')


def browse():
    state.setdefault('variant', 'C_context')
    left, right = st.columns([1, 2])
    scope = left.selectbox('Bộ dữ liệu', list(SCOPES), format_func=SCOPES.get, key='scope')
    query = right.text_input('Tìm theo mã, cặp hoặc nội dung', key='query', placeholder='Ví dụ R76, NG03, giao hàng…').strip().casefold()
    a, b, c = st.columns(3)
    name = a.selectbox('Phương án để lọc lỗi', list(NAMES), format_func=NAMES.get, key='variant')
    mode = b.selectbox('Kết quả', MODES, key='mode')
    options = {'': 'Tất cả các nhóm', **groups}
    group = c.selectbox('Nhóm câu khó', list(options), format_func=options.get, key='group', disabled=scope == 'test')
    filtered = [r for r in rows if (scope in ('all', r['dataset']) or scope == 'hard' and r['dataset'] != 'test')
                and (not group or scope == 'test' or r['group'] == group) and match(r, mode, name)
                and query in (r['id']+' '+r['pair_id']+' '+r['text']).casefold()]
    items = {r['id']: r for r in filtered}
    if not items:
        st.info('Không có câu phù hợp với bộ lọc này.')
        st.button('Xóa bộ lọc', on_click=jump, args=(MODES[0],))
        return
    ids = list(items)
    if state.get('row_id') not in items:
        state.row_id = ids[0]
    def move(step):
        state.row_id = ids[(ids.index(state.row_id) + step) % len(ids)]
    def label(i):
        return i + '  ·  ' + ' '.join(items[i]['text'].split())[:105]
    select, prev, nxt = st.columns([6, 1, 1], vertical_alignment='bottom')
    key = select.selectbox(f'{len(ids)} câu phù hợp · chọn câu để xem', ids, format_func=label, key='row_id')
    prev.button('← Trước', on_click=move, args=(-1,), width='stretch', disabled=len(ids) < 2)
    nxt.button('Sau →', on_click=move, args=(1,), width='stretch', disabled=len(ids) < 2)
    row = items[key]
    if row['pair_id']:
        sibling = next(r for r in rows if r['pair_id'] == row['pair_id'] and r['id'] != key)
        with st.expander('Câu cùng cặp ' + sibling['id']):
            st.text(sibling['text'])
            table(['Mã', 'Chuẩn', *SHORT.values()], [[sibling['id'], overall(sibling), *[overall(sibling,n) for n in NAMES]]])
            if row['pair_id'] == 'MV02':
                st.caption('Cặp này yêu cầu bằng chứng cấp bộ phận nên được loại khỏi điểm cặp.')
    details(row)
    with st.expander('Danh sách theo bộ lọc'):
        st.dataframe([{'Mã': r['id'], 'Bình luận': r['text'], 'Chuẩn': overall(r),
                       **{SHORT[n]: overall(r, n) for n in NAMES}} for r in filtered], hide_index=True, width='stretch')


def metrics():
    a, b = st.columns(2)
    scope = a.selectbox('Xem điểm trên bộ', list(DATASETS), format_func=DATASETS.get)
    name = b.selectbox('Phân tích chi tiết', list(NAMES), format_func=NAMES.get, index=3)
    score = models[name][scope]
    table(['Phương án', 'Overall đúng', 'Accuracy', 'Macro-F1', 'ABSA F1', 'Khớp toàn bộ ABSA'],
          [[NAMES[n], f"{v['correct']}/{v['scored']}", pct(v['accuracy']), pct(v['macro_f1']), pct(v['absa']['f1']),
            f"{v['exact_absa']}/{v['complete']}"] for n, m in models.items() for v in [m[scope]]])
    st.header('Ma trận nhầm lẫn Overall')
    table(['Chuẩn / dự đoán', *[LABELS[k] for k in report['labels']], 'Không gán', 'F1'],
          [[LABELS[k], *[v[s] for s in report['labels']], v['withheld'], pct(score['f1'][k])] for k, v in score['confusion'].items()])
    st.header('Khía cạnh và cảm xúc')
    table(['Khía cạnh', 'Cặp chuẩn', 'Đúng', 'Thừa', 'Thiếu', 'Sai cảm xúc', 'F1'],
          [[title, s['support'], s['tp'], s['extra'], s['missing'], s['wrong_polarity'], pct(s['f1'])]
           for title, s in [*[(ASPECTS[k], v) for k, v in score['aspects'].items()], ('Tổng', score['absa'])]])
    st.caption('Sai cảm xúc trên một khía cạnh được tính một cặp thừa và một cặp thiếu khi tính F1. Ba cột lỗi trong bảng tách riêng từng loại.')
    st.header('12 nhóm của bộ 201 câu khó')
    table(['Nhóm', 'Số câu', 'Overall đúng', 'Accuracy', 'ABSA F1', 'Đạt đủ'],
          [[groups[k], s['rows'], f"{s['correct']}/{s['scored']}", pct(s['accuracy']), pct(s['absa']['f1']),
            f"{s['full_ok']}/{s['rows']}"] for k, s in models[name]['groups'].items()])
    st.caption(f"{NAMES[name]} đạt cả hai vế ở {models[name]['pair_ok']}/{models[name]['observable']} cặp quan sát được. "
               'MV02 yêu cầu mức chi tiết cao hơn đầu ra bảy khía cạnh.')
    col1, col2 = st.columns([2, 1], vertical_alignment='bottom')
    group = col1.selectbox('Chọn nhóm muốn đọc', list(groups), format_func=groups.get)
    col2.button('Đọc các câu trong nhóm', on_click=jump, args=(MODES[0], 'hard', group, name), width='stretch')


@st.cache_resource(show_spinner=False)
def live_model(version):
    from scripts.priority3_runtime import LiveComparison
    return LiveComparison()


def trial():
    st.caption('Chỉ tải mô hình khi bạn bấm phân tích. Lần đầu cần đọc bộ mô hình P2 từ SQL và nạp BamiBERT trên máy.')
    presets = [r['text'] for r in rows if r['source'] == 'user_example'] + ['Sữa rửa mặt ổn, mùi hơi kho', 'to']
    state.setdefault('raw', presets[0])
    def preset(value):
        state.raw = value
    for col, label, value in zip(st.columns(4), ['Nói quá', 'Mỉa mai', 'Câu bị ngắt', 'Thiếu ngữ cảnh'], presets):
        col.button(label, on_click=preset, args=(value,), width='stretch')
    raw = st.text_area('Bình luận cần thử', key='raw', height=110, max_chars=10000)
    if st.button('Phân tích 4 phương án', type='primary', disabled=not raw.strip()):
        state.pop('trial_result', None)
        try:
            with st.spinner('Đang kiểm tra mô hình và phân tích bình luận…'):
                from scripts.priority3_runtime import aspects
                pred, trace, truncated = live_model(report['run_sha256']).predict(raw)
                a = pred['A']
                state.trial_result = dict(text=raw, route=a['sentiment_status'], reason=a['sentiment_reason'],
                    trace=trace, evidence=json.loads(a['review_evidence_json'] or '{}'), truncated=truncated,
                    id='live-' + hashlib.sha256(raw.encode()).hexdigest()[:16], known=[],
                    models={n: dict(overall=r['sentiment_predicted'], aspects=aspects(r)) for n, r in pred.items()})
        except Exception as exc:
            st.error('Không chạy được phép thử trực tiếp. Kết quả 501 câu vẫn xem được.')
            st.text(str(exc))
    if state.get('trial_result', {}).get('text') == raw:
        details(state.trial_result, live=True)


@st.cache_resource
def check_lock():
    return Lock()


def protocol():
    st.header('Phạm vi và cách chấm')
    st.markdown('''- **Test** gồm 300 câu. 283 câu có nhãn Overall, kể cả 2 câu hệ thống chuyển người đọc. Trong 17 câu không có nhãn Overall, P2 dự đoán 9, chuyển người đọc 4 và loại 4. Chúng được giữ trong báo cáo để đối chiếu.
- **ABSA test** chấm 2.015 ô đã rõ trên cả 300 câu, trong đó có 403 cặp đã xác nhận. 85 ô được bỏ qua. Chỉ 268 câu đủ nhãn để tính khớp toàn bộ khía cạnh.
- **Bộ khó** gồm 83 câu thật và 118 câu đối chứng. Chấm Overall và ABSA trên 62 + 103 câu. Kiểm tra riêng 11 câu loại và 25 câu cần đọc, kể cả 8 cặp khía cạnh có bằng chứng. Cả bốn bản giữ quyết định của P2.
- **Chạy mô hình** đã xử lý 501 câu, trong đó 455 câu đi qua BamiBERT. 31 câu cần người đọc và 15 câu bị loại không nhận nhãn Overall. Một câu test dài được giữ 192 token đầu và cuối cộng lại.
- **Ngưỡng đã duyệt** là Accuracy từ 77,09% và Macro-F1 từ 75,66% trên test. Cả bốn bản đạt hai ngưỡng. Việc triển khai cần người dùng xác nhận riêng.''')
    train = report['training']
    st.header('Huấn luyện và chọn vòng')
    st.caption(f"Học trên {train['split']['fit']['rows']:,} câu. Chọn vòng {train['best']['epoch']} trên {train['split']['validation']['rows']} câu validation. "
               'Các điểm bên dưới chỉ thuộc validation.')
    import pandas as pd
    history = pd.DataFrame(train['history']).set_index('epoch')
    st.line_chart(history[['accuracy', 'macro_f1', 'pair_micro_f1']].rename(columns={
        'accuracy':'Accuracy', 'macro_f1':'Macro-F1', 'pair_micro_f1':'ABSA F1'}), height=240)
    with st.expander('Xem các vòng và thông tin kiểm tra'):
        st.dataframe(history[['train_loss', 'accuracy', 'macro_f1', 'pair_micro_f1', 'threshold']], width='stretch')
        st.code(report['checkpoint_sha256'])
    st.header('Chạy lại cùng 501 câu')
    st.caption('Đọc mô hình cục bộ và kiểm tra từng tệp đã lưu. Có thể mất vài phút. Không ghi đè dữ liệu hoặc huấn luyện lại.')
    st.code(r'.\.venv\Scripts\python.exe scripts\evaluate_priority3.py --check', language='powershell')
    if st.button('Chạy lại và đối chiếu 501 câu'):
        lock = check_lock()
        if not lock.acquire(blocking=False):
            st.info('Đang có lượt kiểm tra khác chạy trên trang này.')
            return
        try:
            with st.spinner('Đang chạy 300 câu test và 201 câu khó…'):
                result = subprocess.run([sys.executable, '-X', 'utf8', '-u', 'scripts/evaluate_priority3.py', '--check'],
                    cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace',
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if result.returncode == 0:
                st.success('Đã chạy lại 501 câu. Tất cả tệp kết quả khớp.')
            else:
                st.error('Không xác nhận được lượt chạy lại. Các tệp kết quả cũ vẫn được giữ nguyên.')
                st.text(result.stderr[-1600:])
            st.code(result.stdout[-1800:])
        finally:
            lock.release()


pages = {'Tổng quan': overview, 'Đối chiếu từng câu': browse, 'Chi tiết điểm': metrics,
         'Thử câu mới': trial, 'Cách chấm và chạy lại': protocol}
nav, download = st.columns([4,1], vertical_alignment='center')
nav.segmented_control('Chọn trang', list(pages), key='page', label_visibility='collapsed', required=True, wrap=True)
download.download_button('Tải CSV 501 câu', csv_file, file_name='P3_501_cau.csv', mime='text/csv',
                         on_click='ignore', width='stretch', type='primary')
pages[state.page]()
if state.notes:
    st.download_button(f'Tải {len(state.notes)} nhận xét trong phiên', feedback_csv(state.notes.values()),
                       file_name='P3_nhan_xet.csv', mime='text/csv', on_click='ignore')
