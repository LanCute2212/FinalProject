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
import pyodbc
cn=pyodbc.connect('Driver={ODBC Driver 18 for SQL Server};Server=localhost;Database=customer_voice_analytics;Trusted_Connection=yes;TrustServerCertificate=yes',readonly=True,timeout=6,autocommit=True)
c=cn.cursor()

def data(f):
 with f.open('r',encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def norm(s):return str(s if s!=None else '').replace('\r\n','\n').replace('\r','\n')
def key(r):return tuple(r[k] for k in ('platform','product_id','review_id'))
def record(file,sql,fields,flags=()):
 csvrows=data(file); rows={key(r):r for r in csvrows}; db={key(r):r for r in sql};same=rows.keys()&db.keys();flag=lambda a:str(a).casefold() in ('true','1','1.0'); stats={};
 for f in fields:
  val=flag if f in flags else norm
  stats[f]=sum(val(rows[k].get(f))!=val(db[k].get(f)) for k in same)
 v=dict(file=file.as_posix(),sha256=sha(file),csv=len(csvrows),sql=len(sql),csv_repeated=len(csvrows)-len(rows),sql_repeated=len(sql)-len(db),both=len(same),csv_only=len(rows.keys()-same),sql_only=len(db.keys()-same),diff=stats)
 if flags:
  v['csv_platform']=Counter(k[0] for k in rows);v['csv_flags']={f:sum(flag(r[f]) for r in csvrows) for f in flags};v['csv_intersection']=sum(flag(r['is_spam']) and flag(r['is_duplicate']) for r in csvrows)
  v['sql_new']=Counter(k[0] for k in db.keys()-same);v['sql_new_flags']={f:sum(flag(db[k][f]) for k in db.keys()-same) for f in flags}
 else:
  v['same_order']=list(rows)==list(db);v['key_blank']=sum(any(i=='' for i in k) for k in rows)
 if '_annotation_version' in fields:
  v['sql_version_minus_csv']=dict(Counter(int(db[k]['_annotation_version'])-int(rows[k]['_annotation_version']) for k in same))
 if 'text_model' in fields and 'comment_text_raw' in csvrows[0]:
  v['csv_raw_vs_sql_text_diff']=sum(norm(rows[k]['comment_text_raw'])!=norm(db[k]['text']) for k in same)
 return v
def query(q):
 r=c.execute(q);cols=[k[0] for k in r.description];return [dict(zip(cols,t)) for t in r]
csv.field_size_limit(32*1024*1024)
out=[]
for ds,n in [('train','training_data'),('test','test_data')]:
 basic=query('SELECT platform,product_id,review_id,sentiment_manual,sentiment_source,annotation_status,[text],text_model FROM dbo.'+n+' ORDER BY sample_order')
 for f in [T/(n+'.csv'),B/(n+'.csv')]:out.append(record(f,basic,'annotation_status sentiment_manual sentiment_source text text_model'.split()))
 rows=query('SELECT * FROM dbo.absa_'+n+' ORDER BY sample_order');flds=[k for k in rows[0] if k.startswith('absa_') or k=='aspect_sentiment']; assert len(flds)==45
 for r in rows:r['_annotation_key']=r['annotation_key'];r['_annotation_version']=r['annotation_version']
 out.append(record(Z/(ds+'_data.csv'),rows,flds+['_annotation_key','_annotation_version']))
flags=['is_spam','is_duplicate','is_valid_for_analysis'];fields=['platform','product_id','review_id','comment_text_raw','comment_text_clean','comment_text_segmented','filter_status','raw_payload']+flags
review=query('select '+','.join(fields)+' from dbo.reviews');out.append(record(T/'reviews_processed.csv',review,fields[3:],flags))
cn.close()
print(json.dumps(out,indent=2,ensure_ascii=False))
