from pathlib import Path as P
import csv,sys,hashlib,json,collections,io
import pyodbc,pandas as pd,joblib
sys.path.insert(0,str(P.cwd()))
from src.modeling.absa_runtime import apply_absa_model,absa_prediction_rows
from src.modeling.sentiment_runtime import apply_sentiment_model
from ui.reporting import aspect_label_vn
q=P(__file__).resolve().parent
conn=pyodbc.connect('DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE=customer_voice_analytics;Trusted_Connection=yes;TrustServerCertificate=yes',readonly=True,autocommit=True);c=conn.cursor()
run,metadata,artifact=c.execute('select run_id,metadata_json,model_bytes from dbo.absa_model_runs where runtime_enabled=1').fetchone();assert run==hashlib.sha256(artifact).hexdigest()=='2bcf793869d7f3d3b2aef8f68d1b227cbcabef0508453eb1355251aa03b6c9f6'
m=dict(run_id=run,model_sha256=run,runtime_enabled=True,metadata=json.loads(metadata),model=joblib.load(io.BytesIO(artifact)))
fields='platform product_id review_id product_name comment_text_raw comment_text comment_text_clean comment_text_segmented is_valid_for_analysis is_spam'.split();rows=[list(r) for r in c.execute('SELECT '+','.join(fields)+" FROM dbo.reviews WHERE platform=N'tiki' AND is_valid_for_analysis=1")];conn.close()
df=pd.DataFrame(rows,columns=fields);z=apply_absa_model(df,m);pairs=absa_prediction_rows(z);statuses=collections.Counter(z.absa_prediction_status);count=collections.Counter(pairs['source_position']);emitted=len(count);without=statuses['predicted']-emitted;cnt=collections.Counter(count.values())
report=dict(rows=len(df),distinct_review_ids=int(df.review_id.nunique()),pairs=len(pairs),absa_status=dict(statuses),reviews_with_pairs=emitted,unique_ids_emitted=int(pairs.review_id.nunique()),predicted_with_no_pair=without,number_of_pairs_per_review={0:without,**cnt},aspect=dict(collections.Counter(aspect_label_vn(a) for a in pairs['aspect'])),model_sha256=run,polarity=dict(collections.Counter(pairs.sentiment_label_VN)))
ref=q/'download.json';expected=json.loads(ref.read_text('utf8'));assert expected['n']==len(pairs) and expected['ids']==emitted and expected['byaspect']==report['aspect'] and expected['polarity']==report['polarity'];print(report);f=q/'van-hanh.json';
if f.exists():f=q/'van-hanh-kiem-lai.json'
f.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
