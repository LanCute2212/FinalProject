"""Trích đặc trưng BamiBERT ngoại tuyến từ văn bản. Không đọc SQL, không sửa tệp nguồn."""
from pathlib import Path
import sys, hashlib, json, os, time, gc, platform, datetime
ROOT=Path.cwd()
if not (ROOT/'src/modeling/absa_data.py').exists(): raise SystemExit('Chạy từ thư mục gốc dự án.')
sys.path.insert(0,str(ROOT))
for k in ['HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY','HF_HUB_DISABLE_PROGRESS_BARS']:
    os.environ[k]='1'
os.environ.update(TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='3',MKL_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1')
from scripts.check_bamibert import MODEL_DIR, MODEL_ID, REVISION, WEIGHTS_SHA256, FILES, SAMPLE
from src.modeling.absa_data import raw_texts
import pandas as pd, numpy as np
from importlib.metadata import version
from argparse import ArgumentParser

FINGERPRINT='e2bcfe7a5ed80655cabde78fce0ecfe571fa316944479eb8448e69303cf3dcd8'
DATA=ROOT/'data/processed/absa'/FINGERPRINT
BASE=ROOT/'data/processed/evaluation/absa/baseline_20261211_061436_5f1c089d'
MAX_LEN=256
BATCH=12

def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def now():return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).isoformat(timespec='seconds')
def save(p,d):Path(p).write_text(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def snapshot(split):
    file=DATA/(split+'_data.csv'); manifest=read(DATA/'manifest.json')
    expected=[h for p,h in manifest['source_hashes'].items() if p.endswith(split+'_data_result.csv')][0]
    assert manifest['dataset_fingerprint']==FINGERPRINT and sha(file)==expected
    return file

def encode(split,tokenizer,model,out):
    import torch
    start=time.perf_counter(); file=snapshot(split)
    frame=pd.read_csv(file,encoding='utf-8-sig',dtype=str,keep_default_na=False,usecols=lambda c:c in ('text','comment_text_raw'))
    texts=list(map(str,raw_texts(frame))); n=len(texts); assert n=={'train':4237,'test':300}[split]
    assert all(s.strip() for s in texts)
    lens=np.asarray([len(z) for z in tokenizer(texts,add_special_tokens=True,truncation=False,return_attention_mask=False,verbose=False)['input_ids']])
    print(split,n,'lengths',np.percentile(lens,[0,50,90,95,99,100]),'truncated',int((lens>MAX_LEN).sum()),flush=True)
    order=np.argsort(lens,kind='stable'); output=np.empty((n,768),dtype=np.float32)
    valid_counts=np.zeros(n,int)
    with torch.inference_mode():
        for start_idx in range(0,n,BATCH):
            ids=order[start_idx:start_idx+BATCH]; texts_batch=[texts[ii] for ii in ids]
            inp=tokenizer(texts_batch,padding=True,truncation=True,max_length=MAX_LEN,return_special_tokens_mask=True,return_tensors='pt')
            keep=inp.pop('special_tokens_mask').eq(0) & inp['attention_mask'].bool()
            valid_counts[ids]=keep.sum(1).cpu().numpy();assert np.all(valid_counts[ids]>0)
            hidden=model(**inp).last_hidden_state
            mean=(hidden*keep.unsqueeze(-1)).sum(dim=1)/keep.sum(dim=1,keepdim=True)
            output[ids]=mean.cpu().numpy()
            if start_idx%240==0 or start_idx+BATCH>=n:
                print(split,min(start_idx+BATCH,n),'/',n,round(time.perf_counter()-start,1),'s',flush=True)
    assert np.all(np.isfinite(output)) and np.all(np.linalg.norm(output,axis=1)>0)
    assert np.array_equal(valid_counts,np.minimum(lens,MAX_LEN)-2)
    f=out/(split+'_768.npy');np.save(f,output,allow_pickle=False)
    return dict(rows=n,shape=list(output.shape),median_tokens_incl_special=float(np.median(lens)),max_tokens_incl_special=int(lens.max()),tokens_over_limit=int((lens>MAX_LEN).sum()),input_sha256=sha(file),embedding_sha256=sha(f),elapsed_seconds=round(time.perf_counter()-start,2))

def main():
    parser=ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);out=parser.parse_args().out
    out.mkdir(parents=True,exist_ok=True)
    info=dict(start=now(),encoder=MODEL_ID,revision=REVISION,dataset=FINGERPRINT,arch='RoBERTa',max_length=MAX_LEN,batch=BATCH,seed=42,mode='frozen, eval, CPU, float32, last hidden layer mean excluding padding and added special tokens',python=platform.python_version(),packages={k:version(k) for k in ('torch','transformers','numpy','scipy','pandas','scikit-learn','tokenizers','safetensors')},model_files={name:sha(MODEL_DIR/name) for name in FILES},source=sha(Path(__file__)))
    assert info['model_files']['model.safetensors']==WEIGHTS_SHA256 and REVISION=='57bc1340debbe4e348ec549047a763caebe4a977'
    print(info['start'],info['encoder'],'weight hash OK',flush=True)
    import torch
    torch.set_num_threads(3);torch.set_num_interop_threads(1);torch.manual_seed(42)
    from transformers import AutoTokenizer, AutoModel, logging
    logging.set_verbosity_error()
    tok=AutoTokenizer.from_pretrained(MODEL_DIR,local_files_only=True)
    model,load=AutoModel.from_pretrained(MODEL_DIR,local_files_only=True,add_pooling_layer=False,use_safetensors=True,output_loading_info=True)
    for key in ('missing_keys','mismatched_keys','error_msgs'):assert not load[key]
    assert not [key for key in load['unexpected_keys'] if not key.startswith('lm_head.')]
    model.eval().requires_grad_(False)
    with torch.inference_mode():
        sample=model(**tok([SAMPLE],return_tensors='pt')).last_hidden_state
        assert torch.isfinite(sample).all() and tuple(sample.shape)==(1,11,768)
    print('sample OK, encoding',flush=True);info['sample_shape']=list(sample.shape)
    for split in ('train','test'):
        info[split]=encode(split,tok,model,out)
        info['end']=now();save(out/'encoder.json',info)
    print('encoded',info['end'],flush=True)
if __name__=='__main__':main()
