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
import pyodbc, pandas as pd
from ui.reporting import public_review_rows
from ui.filters import valid_review_mask
from src.storage.sql_server_store import SQLServerStore
from src.modeling.sentiment_runtime import apply_sentiment_model
from src.modeling.absa_runtime import apply_absa_model,load_active_absa,absa_prediction_rows
import shutil
con=pyodbc.connect('Driver={ODBC Driver 18 for SQL Server};Server=localhost;Database=customer_voice_analytics;Trusted_Connection=yes;TrustServerCertificate=yes',readonly=True,timeout=10,autocommit=True)
st=SQLServerStore(connection=con,initialize=False);frame=st.load_reviews_dataframe(include_raw_payload=False);con.close()
pub=public_review_rows(frame);sel=pub.loc[valid_review_mask(pub)].copy();paths=dict(model=B/'sentiment_model.joblib', metadata=B/'sentiment_model_metadata.json',approval=B/'deployment_manifest.json');assert sha(paths['model'])=='bdfb3d114b42ec4c4ebe9ad0dc75633d03cc474aa8fc626bb5c8c98b63167eae'
sen=apply_sentiment_model(sel,paths);model=load_active_absa(server='localhost',database='customer_voice_analytics');assert model and model['run_id']=='2bcf793869d7f3d3b2aef8f68d1b227cbcabef0508453eb1355251aa03b6c9f6', 'Lựa chọn ABSA đã đổi. Cần đối chiếu lại.';result=apply_absa_model(sel,model);pairs=absa_prediction_rows(result)
ops={'rows':len(frame),'real':len(pub),'valid_real':len(sel),'sentiment':dict(Counter(sen.sentiment_status)),'absa':dict(Counter(result.absa_prediction_status)),'pair_count':len(pairs),'with_pairs':int(pairs.source_position.nunique()),'pairs_by_aspect':dict(Counter(pairs.aspect)),'aspect_polarity':{str(k):dict(Counter(g.sentiment))for k,g in pairs.groupby('aspect')},'sentiment_sha256':sha(paths['model']),'absa_run_id':model['run_id']}
ops['predicted_empty']=ops['absa']['predicted']-ops['with_pairs']
print(json.dumps(ops,indent=2,ensure_ascii=False))
