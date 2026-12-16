"""Recalculate the three ABSA scores from exported cells, independently of src/.
Run from any location using Python + NumPy. The default input is this script's folder.
"""
from pathlib import Path
import argparse, csv, json, itertools, math, collections
import numpy as np

def csvrows(path):
    with path.open('r',encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def read(path): return json.loads(path.read_text('utf-8-sig'))
def check(x,y): assert math.isclose(x,y,abs_tol=1e-12), (x,y)
def f1(tp,fp,fn): return 2*tp/(2*tp+fp+fn)
def run(out):
    report=read(out/'test_report.json')['results']
    cells=csvrows(out/'test_cells.csv')
    aspects=csvrows(out/'aspect_f1.csv'); asp=[x['aspect'] for x in aspects]
    grouped=collections.defaultdict(list)
    for r in cells:grouped[int(r['test_row_1based'])].append(r)
    assert len(cells)==2100 and sorted(grouped)==list(range(1,301))
    assert len(asp)==len(set(asp))==7
    for i,g in grouped.items():
        assert sorted(x['aspect'] for x in g)==sorted(asp) and len(set(x['product_group'] for x in g))==1
        assert all((x['complete']=='1')==all(y['scored']=='1' for y in g) for x in g)
        assert all((x['scored']=='0')==(x['gold']=='MASKED') for x in g)
    used=[x for x in cells if int(x['scored'])];groups=sorted(set(int(x['product_group']) for x in cells))
    assert len(used)==2015 and sum(bool(x['gold']) for x in used)==403 and len(groups)==18
    complete={i for i,g in grouped.items() if g[0]['complete']=='1'};assert len(complete)==268
    result={'scored_cells':len(used),'complete_reviews':len(complete),'groups':len(groups),'scores':{}}
    counts={};correct={}
    for key in 'ABC':
        def count(sub):
            tp=sum(x['gold']==x[key] and bool(x[key]) for x in sub)
            return tp,sum(bool(x[key]) for x in sub)-tp,sum(bool(x['gold']) for x in sub)-tp
        ref=report[key]['metrics']; pairs=ref['joint_pair_micro'];tp,fp,fn=count(used)
        assert [tp,fp,fn]==[pairs[k] for k in ('true_positive','false_positive','false_negative')]
        check(tp/(tp+fp),pairs['precision']);check(tp/(tp+fn),pairs['recall']);check(f1(tp,fp,fn),pairs['f1'])
        vals=[]
        for a in aspects:
            c=count([x for x in used if x['aspect']==a['aspect']]);vals.append(f1(*c));check(vals[-1],float(a[key]));assert c[0]+c[2]==int(a['support'])
        macro=sum(vals)/7;check(macro,ref['joint_pair_macro_aspect_f1'])
        correct[key]={i for i in complete if all(x[key]==x['gold'] for x in grouped[i])}
        assert len(correct[key])==ref['exact_match_correct_rows'];check(len(correct[key])/268,ref['exact_match_accuracy_complete_rows'])
        counts[key]=np.array([count([x for x in used if int(x['product_group'])==i]) for i in groups]);assert counts[key].sum(axis=0).tolist()==[tp,fp,fn]
        result['scores'][key]=dict(tp=tp,fp=fp,fn=fn,precision=tp/(tp+fp),recall=tp/(tp+fn),micro=f1(tp,fp,fn),macro=macro,exact=len(correct[key]))
    a=correct['A'];c=correct['C'];result['A_C_exact']={'both_correct':len(a&c),'only_A':len(a-c),'only_C':len(c-a),'neither':len(complete-(a|c))}
    diff=[x for x in used if x['A']!=x['C']]
    result['A_C_cells']={'different':len(diff),'only_C_right':sum(x['C']==x['gold'] for x in diff),'only_A_right':sum(x['A']==x['gold'] for x in diff),'both_wrong':sum(x['gold'] not in (x['A'],x['C']) for x in diff)}
    result['C_minus_A_pp']={s:100*(result['scores']['C'][s]-result['scores']['A'][s]) for s in ['precision','recall','micro','macro']}
    # Paired exploratory cluster bootstrap. Each draw repeats whole products, keeping the
    # same groups for every model. It does not account for training or threshold selection.
    rng=np.random.default_rng(42);draws=rng.multinomial(18,np.full(18,1/18),size=10000)
    micro={key:f1(*(draws@ct).T) for key,ct in counts.items()}
    result['paired_bootstrap']={'draws':len(draws),'seed':42,'unit':'product group','method':'multinomial, paired test clusters, empirical percentiles 2.5 and 97.5. Fixed predictions. Exploratory only.',
    'micro_delta_pp':{k+'_minus_A':np.percentile(100*(micro[k]-micro['A']),[2.5,97.5]).tolist() for k in 'BC'}}
    cv=csvrows(out/'cv_scores.csv'); assert len(cv)==6
    for k in 'ABC':
        options=[x for x in cv if x['variant']==k];assert len(options)==2
        for x in options:check(sum(float(x[f'fold_{j}_macro']) for j in [1,2,3])/3,float(x['mean_macro']))
        best=max(options,key=lambda x: float(x['mean_macro']));assert best['weight']=='balanced' and best['selected']=='True'
    tr=csvrows(out/'train_review.csv');rr=read(out/'train_review.json');dis=[x for x in tr if len(set(x[k] for k in 'ABC'))>1]
    assert len(tr)==len(set((r['train_row_1based'],r['aspect']) for r in tr))==rr['unknown']==40
    assert len(dis)==rr['any_difference']==13 and len(set(x['train_row_1based'] for x in dis))==rr['any_difference_reviews']==12
    for k in 'BC':assert sum(x['A']!=x[k] for x in tr)==rr['A_vs_'+k]
    result['out_of_fold_review']=rr
    return result
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);args=parser.parse_args()
    v=run(args.out); txt=json.dumps(v,ensure_ascii=False,allow_nan=False,indent=2)+'\n'; print(txt)
    (args.out/'verification.json').write_text(txt,encoding='utf8')
