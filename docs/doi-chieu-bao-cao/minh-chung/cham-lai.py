"""Đối chiếu cục bộ từ thư mục gốc Customer Voice Analytics. Không được tự động huấn luyện hay ghi lên DB."""
from pathlib import Path
from collections import Counter
import csv,sys,hashlib,json
ROOT=Path.cwd()
if not (ROOT/'app.py').is_file():
    raise SystemExit('Chạy từ thư mục gốc dự án có app.py.')
sys.path.insert(0,str(ROOT))
T=Path('data/processed')
B=Path('models/shared/133684a30797b2a4fe6b9f3269bf54023e5c2e5d30f3edff60dc448c6c3ac36b')
Z=Path('data/processed/absa/e2bcfe7a5ed80655cabde78fce0ecfe571fa316944479eb8448e69303cf3dcd8')

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def j(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))
import pandas as pd, joblib
from src.sentiment_schema import LABEL_MAP, LABELS
from sklearn.metrics import f1_score,accuracy_score
from src.modeling.sentiment_runtime import apply_sentiment_model
from src.preprocessing import tokenizer
import importlib.metadata as md
import platform
env={n:md.version(n) for n in ['scikit-learn','underthesea','pyvi','streamlit','pandas','numpy','pyodbc','joblib']};env['Python']=platform.python_version();env['USE_PYVI']=tokenizer.USE_PYVI;env['USE_UNDERTHESEA']=tokenizer.USE_UNDERTHESEA;
paths=dict(model=B/'sentiment_model.joblib', metadata=B/'sentiment_model_metadata.json',approval=B/'deployment_manifest.json'); assert sha(paths['model'])==j(paths['approval'])['model_sha256']==j(paths['metadata'])['model_sha256']
if sha(paths['model'])!='bdfb3d114b42ec4c4ebe9ad0dc75633d03cc474aa8fc626bb5c8c98b63167eae' or sha(B/'test_data.csv')!='ef7ed7bd6a6bc980ec0f3285fdaaaffb65609f77a62e87580a491713766179d7':
    raise SystemExit('Tệp mô hình hoặc tập kiểm tra đã đổi. Cần chốt lại phiên bản trước khi so sánh.')
test=pd.read_csv(B/'test_data.csv',dtype=str,keep_default_na=False);s=test.loc[test.annotation_status.eq('labelled')];truth=s.sentiment_manual.map(LABEL_MAP);res=apply_sentiment_model(s[['text','text_model']],paths);guesses=res.sentiment_predicted;direct=joblib.load(paths['model']).predict(s.text_model)
r={'env':env,'differs':[], 'model_sha256':sha(paths['model']),'holdout_sha256':sha(B/'test_data.csv')}
for label,preds in [('direct',direct),('runtime',guesses)]:
 r[label]=dict(correct=int(truth.eq(preds).sum()),scored=len(s),accuracy=accuracy_score(truth,preds),macro_f1=f1_score(truth,preds,labels=list(LABELS),average='macro'),f1=dict(zip(LABELS,f1_score(truth,preds,labels=list(LABELS),average=None))))
for idx in s.index[guesses.ne(direct)]:r['differs'].append([s.at[idx,'review_id'],truth.at[idx],direct[s.index.get_loc(idx)],guesses.at[idx],res.at[idx,'sentiment_status']])
print(json.dumps(r,indent=2,ensure_ascii=False))
