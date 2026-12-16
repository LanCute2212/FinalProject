"""So sánh ba biểu diễn ABSA v3, chọn trọng số chỉ trên train rồi chấm cùng mặt nạ.
Chạy từ gốc dự án. Mã sử dụng các hàm đánh giá của dự án, không kết nối SQL.
"""
from encode_bami import ROOT, DATA, BASE, FINGERPRINT, sha, read, now, save, snapshot
from pathlib import Path
import os, sys, argparse, gc, csv, hashlib, time, warnings
import numpy as np, pandas as pd
from scipy import sparse
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import normalize
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits
from src.modeling.absa_data import load_absa_csv, validate_disjoint, apply_review_mask, ASPECTS
from src.modeling.absa_baseline import _fit_features, _fit_heads, _evaluate_arrays, POLARITIES

PROTOCOL={
    'A':'TF-IDF word(1,2) and char_wb(3,5), each L2 normalized, at most 30000 features per block',
    'B':'BamiBERT, last hidden layer mean on text tokens, subtract train centroid then row L2 normalization',
    'C':'column concatenation A + B with no further scaling or tuning',
    'labels':'ABSA v3. Seven presence and seven conditional polarity heads. Same masks, thresholds and product folds for all variants.',
    'heads':'project _fit_heads, logistic regression C=1, lbfgs, max_iter=1000, tol=0.001, random_state=42, presence threshold 0.5',
    'grouping':'3-fold GroupKFold by (platform,product_id), train only, sklearn defaults',
    'select':'maximize unweighted average over folds of macro-aspect pair F1, separately per representation, tie -> unweighted',
    'weights':['unweighted','balanced'], 'test_previously_evaluated':True, 'dashboard_changed':False,
    'dataset':FINGERPRINT,'reference':BASE.name,'encoder_updated':False,'random_state':42,
    'interpretation':'Offline comparison of representations and classifiers on the existing split. No external validation, label corrections, or deployment.'}
VARIANTS=['A','B','C'];WEIGHTS={'unweighted':None,'balanced':'balanced'}

def columns(y):
    return {'macro':y['joint_pair_macro_aspect_f1'],'micro':y['joint_pair_micro']['f1'],'exact':y['exact_match_accuracy_complete_rows']}

def get_embedding(out,split):
    rec=read(out/'encoder.json');p=out/(split+'_768.npy')
    assert rec['dataset']==FINGERPRINT and rec[split]['input_sha256']==sha(snapshot(split))
    assert rec[split]['embedding_sha256']==sha(p) and rec['source']==sha(Path(__file__).with_name('encode_bami.py'))
    z=np.load(p,allow_pickle=False);assert np.isfinite(z).all() and list(z.shape)==rec[split]['shape']
    return z

def matrices(df,z,hold,zv):
    # Same raw texts and known-label eligibility as the project's ABSA model.
    f,t=_fit_features(df); v=f.transform(np.asarray(hold.texts,dtype=str))
    eligible=(df.presence_mask.any(axis=1)|df.sentiment_mask.any(axis=1))&np.array([bool(str(t).strip()) for t in df.texts]);assert eligible.any()
    centroid=z[eligible].mean(axis=0,dtype=np.float64).astype(np.float32)
    z1=sparse.csr_matrix(normalize(z-centroid)); z2=sparse.csr_matrix(normalize(zv-centroid))
    for zc in [z1,z2]: assert np.all(zc.getnnz(axis=1)>0)
    yield 'A',t,v
    yield 'B',z1,z2
    yield 'C',sparse.hstack([t,z1],format='csr'),sparse.hstack([v,z2],format='csr')

def fit_score(tr,x,hold,xv,weight):
    model=_fit_heads(tr,None,x,class_weight=WEIGHTS[weight],random_state=42)
    pred=model._predict_features(xv)
    metrics=_evaluate_arrays(hold,pred)
    return metrics,pred,model.training_support

def export_table(file,cols,rows):
    with file.open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.writer(f);wr.writerow(cols);wr.writerows(rows)

def start(out):
    out.mkdir(exist_ok=True,parents=True);start_time=now();base_manifest=read(BASE/'run_manifest.json')
    assert base_manifest['dataset_fingerprint']==FINGERPRINT
    assert sha(BASE/'cv_report.json')==base_manifest['files']['cv_report.json']
    ref=read(BASE/'cv_report.json');assert ref['fold_count']==3
    protocol=dict(PROTOCOL,started=start_time,code_sha256={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'src/modeling/absa_data.py',ROOT/'src/modeling/absa_baseline.py',ROOT/'scripts/check_bamibert.py',ROOT/'requirements-bamibert.txt']},analysis_sha256=sha(Path(__file__)))
    save(out/'protocol.json',protocol)
    tr=load_absa_csv(snapshot('train'),expected_rows=4237);z=get_embedding(out,'train')
    assert tr.sentiment_mask.sum()==6350 and tr.presence_mask.sum()==29619 and len(set(tr.products))==38
    cv={name:{wt:[] for wt in WEIGHTS} for name in VARIANTS}; val_rows=[];folds=np.zeros(len(tr.texts),int)
    oof={name:{wt:np.full((len(tr.texts),7),'?',object) for wt in WEIGHTS} for name in VARIANTS}
    for k,(i,j) in enumerate(GroupKFold(n_splits=3).split(tr.texts,groups=tr.products),1):
        x=tr.subset(i);y=tr.subset(j);sp=ref['splits'][k-1];folds[j]=k
        assert not (set(x.products)&set(y.products))
        assert sorted(set(x.products))==sp['train_products'] and sorted(set(y.products))==sp['validation_products']
        assert len(i)==sp['train_rows'] and len(j)==sp['validation_rows']
        val_rows.append(dict(fold=k,training=len(i),validation=len(j),training_products=len(set(x.products)),validation_products=len(set(y.products))))
        for name,xa,xb in matrices(x,z[i],y,z[j]):
            for wt in WEIGHTS:
                start=time.perf_counter();met,pred,sup=fit_score(x,xa,y,xb,wt)
                oof[name][wt][j]=pred['sentiment']; row=dict(fold=k,**columns(met),features=int(xa.shape[1]));cv[name][wt].append(row)
                print('fold',k,name,wt,columns(met),round(time.perf_counter()-start,1),'s',flush=True)
                if name=='A':
                    archive=ref['candidate_results'][wt]['folds'][k-1]['metrics']
                    assert columns(met)==columns(archive),(k,wt,columns(met),columns(archive))
        del xa,xb;gc.collect()
    assert np.all(folds>0)
    means={name:{wt:{metric:float(np.mean([v[metric] for v in cv[name][wt]])) for metric in ('macro','micro','exact')} for wt in WEIGHTS} for name in VARIANTS}
    chosen={name:max(WEIGHTS,key=lambda wt:means[name][wt]['macro']) for name in VARIANTS}
    assert chosen['A']==ref['selected_candidate']; print('train-only choices',chosen,flush=True)
    selected=dict(decisions_recorded=now(),fold_sizes=val_rows,scores=cv,means=means,selected=chosen,full_train_features='see test_report.json')
    save(out/'cv_report.json',selected)
    export_table(out/'cv_scores.csv',['variant','weight','fold_1_macro','fold_2_macro','fold_3_macro','mean_macro','mean_micro','sample_sd_macro','selected'],[[name,wt,*[r['macro'] for r in cv[name][wt]],means[name][wt]['macro'],means[name][wt]['micro'],float(np.std([r['macro'] for r in cv[name][wt]],ddof=1)),chosen[name]==wt] for name in VARIANTS for wt in WEIGHTS])
    # Build a triage list from train out-of-fold predictions only. Never overwrite labels.
    oof_pred={name:oof[name][chosen[name]] for name in VARIANTS};assert all(np.all(v!='?') for v in oof_pred.values())
    train_disagreements(out,tr,folds,oof_pred)
    del x,y,oof;gc.collect()
    # Only now access held-out labels for scoring. Test embeddings used a fixed, independent encoder.
    te=load_absa_csv(snapshot('test'),expected_rows=300);zt=get_embedding(out,'test');disjoint=validate_disjoint(tr,te)
    for fn in ['test_review_mask.json','test_report.json','test_predictions.csv']:
        assert sha(BASE/fn)==base_manifest['files'][fn]
    refmask=read(BASE/'test_review_mask.json');assert sha(BASE/'test_review_mask.json')=='0e80ffbc8e3be32890aed5cd24be8c21572ea0e555af69c5d0b1f2697b8534bd'
    score,mask=apply_review_mask(te,refmask['review_aspects']);assert mask['masked_aspect_cells']==refmask['masked_aspect_cells']
    assert (te.sentiment_mask.sum(),score.sentiment_mask.sum(),score.complete.sum(),score.presence_mask.sum(),len(set(te.products)))==(407,403,268,2015,18)
    results={};preds={};meta=read(BASE/'test_report.json');archive=pd.read_csv(BASE/'test_predictions.csv',dtype=str,keep_default_na=False)
    assert list(archive[['platform','product_id','review_id']].itertuples(index=False,name=None))==te.keys
    for name,xa,xb in matrices(tr,z,te,zt):
        met,pred,sup=fit_score(tr,xa,score,xb,chosen[name]);preds[name]=pred['sentiment']
        results[name]={'weight':chosen[name],'features':int(xa.shape[1]),'metrics':met,'training_support':sup}
        if name=='A':
            assert columns(met)==columns(meta) and met['joint_pair_micro']==meta['joint_pair_micro']
            for h,a in enumerate(ASPECTS):
                assert np.array_equal(preds[name][:,h],archive['pred_'+a+'_sentiment'].to_numpy())
                assert np.array_equal(score.presence_mask[:,h],archive['score_'+a+'_known'].eq('True').to_numpy())
        print('test',name,met['joint_pair_micro'],columns(met),flush=True)
    save(out/'test_report.json',dict(started=start_time,completed=now(),snapshot=FINGERPRINT,mask_sha256=sha(BASE/'test_review_mask.json'),products_disjoint=disjoint,train=tr.summary,test_before=te.summary,test_after=score.summary,results=results,baseline_reproduced_2100_cells=True,previously_evaluated_test=True))
    export_table(out/'test_cells.csv',['test_row_1based','product_group','aspect','scored','complete','gold','A','B','C'],[[i+1,sorted(set(te.products)).index(te.products[i])+1,a,int(score.presence_mask[i,h]),int(score.complete[i]),score.sentiment_y[i,h] if score.presence_mask[i,h] else 'MASKED',*[preds[k][i,h] for k in VARIANTS]] for i in range(len(te.texts)) for h,a in enumerate(ASPECTS)])
    export_table(out/'aspect_f1.csv',['aspect','support','A','B','C'],[[a,results['A']['metrics']['per_aspect'][a]['joint_pair']['support'],*[results[k]['metrics']['per_aspect'][a]['joint_pair']['f1'] for k in VARIANTS]] for a in ASPECTS])
    print('Done',now(),flush=True)

def train_disagreements(out,train,folds,oof):
    ab=oof['A']!=oof['B'];ac=oof['A']!=oof['C'];unknown=~train.presence_mask
    candidates=[]
    for i,j in zip(*np.where(unknown)):
        candidates.append([i+1,int(folds[i]),ASPECTS[j],int(ab[i,j]),int(ac[i,j]),*[oof[k][i,j] for k in VARIANTS]])
    candidates.sort(key=lambda row:(-(row[3]+row[4]),row[0],row[2]))
    export_table(out/'train_review.csv',['train_row_1based','fold','aspect','A_ne_B','A_ne_C','A','B','C'],candidates)
    save(out/'train_review.json',dict(train_cells=int(unknown.size),unknown=int(unknown.sum()),unknown_reviews=int(np.any(unknown,axis=1).sum()),any_difference=int((unknown&(ab|ac)).sum()),any_difference_reviews=int((unknown&(ab|ac)).any(axis=1).sum()),A_vs_B=int((unknown&ab).sum()),A_vs_C=int((unknown&ac).sum()),equal_all=int((unknown&~ab&~ac).sum()),label_edits=0,restriction='Train-only out-of-fold predictions after train CV. Prioritize human inspection. No assertion of label correctness. Every unresolved cell still requires review.'))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True,type=Path)
    warnings.filterwarnings('error',category=ConvergenceWarning)
    with threadpool_limits(limits=1):start(p.parse_args().out)
