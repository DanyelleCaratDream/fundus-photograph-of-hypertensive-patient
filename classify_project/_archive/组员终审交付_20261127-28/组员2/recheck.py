from pathlib import Path
import json,csv,hashlib,collections,platform
import numpy as np
from sklearn.metrics import accuracy_score,balanced_accuracy_score,f1_score,cohen_kappa_score,confusion_matrix
import torch
B=Path(__file__).resolve().parent/'materials'
O=Path(__file__).resolve().parent/'output'
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def csvout(n,rows):
 with (O/n).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def metrics(y,p):return dict(acc=accuracy_score(y,p),balanced_acc=balanced_accuracy_score(y,p),macro_f1=f1_score(y,p,average='macro',zero_division=0),qwk=cohen_kappa_score(y,p,weights='quadratic',labels=range(4)),severe_recall=float(np.mean(p[y==3]==3)))
rows=[];data={};checks=[];exposure=[]
for series in ['t3_pilot','t3_dedup_sens_20261118','t4_dedupB_20261125']:
 for p in sorted((B/'artifacts'/series).glob('A*.json')):
  d=load(p)
  for r in d['runs']:
   pred=load(p.parent/'predictions'/f"{p.stem[:2]}_seed{r['seed']}.json");im=sorted(pred['images'],key=lambda x:x['path']);y=np.array([x['y_true'] for x in im]);yp=np.array([np.argmax(x['logits']) for x in im]);assert all(x['y_pred']==v for x,v in zip(im,yp));assert len(im)==pred['n'];m=metrics(y,yp)
   errors={k:float(v-r[k]) for k,v in m.items()};assert max(abs(v) for v in errors.values())<1e-12
   row=dict(series=series,arm=p.stem[:2],seed=r['seed'],n=len(im),**m,max_record_error=max(abs(v) for v in errors.values()));rows.append(row);data[series,p.stem[:2],r['seed']]=(y,yp,[x['path'].replace('\\','/') for x in im])
   if 'exposure' in r:
    its=r['exposure']['items'];cnt=np.array([x['count'] for x in its]);expected=np.zeros(len(its),int);eps=r.get('epoch_stats')
    if r.get('fixed_draws'):
     for ep in range(1,d['epochs']+1):
      g=torch.Generator().manual_seed(r['seed']*100003+ep);ids=torch.randperm(len(its),generator=g)[:r['fixed_draws']].numpy();expected[ids]+=1
      if eps:
       ee=eps[ep-1];assert ee['synth']==sum(its[int(i)]['is_synth'] for i in ids);assert ee['drawn']==len(ids)
    else:expected[:]=d['epochs']
    assert np.array_equal(expected,cnt)
    syn=sum(x['count'] for x in its if x['is_synth']);exposure.append(dict(series=series,arm=p.stem[:2],seed=r['seed'],pool=len(its),draws=int(cnt.sum()),synth_draws=syn,synth_fraction=syn/int(cnt.sum()),steps=r['optimizer_steps'],best_epoch=r['best_epoch'],count_reconstruction='PASS'))
csvout('冻结预测独立复算.csv',rows);csvout('曝光与预算复核.csv',exposure)
# Shared image-level class-stratified bootstrap; frozen seed predictions, no training.
ci=[]
for series in ['t3_pilot','t3_dedup_sens_20261118','t4_dedupB_20261125']:
 y,_,paths=data[series,'A0',42];available=sorted(set(k[1] for k in data if k[0]==series));rng_seed=20261118 if series=='t3_dedup_sens_20261118' else 20261117;rng=np.random.default_rng(rng_seed);samples=[]
 for i in range(1000):samples.append(np.concatenate([rng.choice(np.flatnonzero(y==c),sum(y==c),replace=True) for c in range(4)]))
 for arm in available[1:]:
  ds=[metrics(data[series,'A0',s][0],data[series,arm,s][1])['qwk']-metrics(data[series,'A0',s][0],data[series,'A0',s][1])['qwk'] for s in [42,52,62]]
  boot=[]
  for ids in samples:
   boot.append(np.mean([cohen_kappa_score(y[ids],data[series,arm,s][1][ids],weights='quadratic',labels=range(4))-cohen_kappa_score(y[ids],data[series,'A0',s][1][ids],weights='quadratic',labels=range(4)) for s in [42,52,62]]))
  low,high=np.quantile(boot,[.025,.975]);ci.append(dict(series=series,contrast=arm+'-A0',seed42=ds[0],seed52=ds[1],seed62=ds[2],mean=np.mean(ds),positive_seeds=sum(x>0 for x in ds),CI_low=low,CI_high=high,B=1000,rng_seed=rng_seed))
csvout('配对差与区间复核.csv',ci)
# Removal manifests and duplicate graph.
split={}
for n in ['removal_list_frozen.csv','removal_list_B_frozen.csv']:
 rr=list(csv.DictReader((B/'artifacts/splits'/n).open(encoding='utf-8-sig')));split[n]=dict(n=len(rr),unique=len(set(x['file'] for x in rr)),split_counts=dict(collections.Counter(x['split'] for x in rr)),class_split=dict(collections.Counter(x['split']+'/'+x['class'] for x in rr)),sha256=hashlib.sha256((B/'artifacts/splits'/n).read_bytes()).hexdigest());split[n]['test_map']={x['file']:x['sha256'] for x in rr if x['split']=='test'}
split['test_removal_maps_equal']=split['removal_list_frozen.csv']['test_map']==split['removal_list_B_frozen.csv']['test_map']
split['test_prediction_path_labels_equal']=data['t3_dedup_sens_20261118','A0',42][2]==data['t4_dedupB_20261125','A0',42][2] and np.array_equal(data['t3_dedup_sens_20261118','A0',42][0],data['t4_dedupB_20261125','A0',42][0])
r=list(csv.DictReader((B/'artifacts/splits/cross_split_audit_2026-11-06.csv').open(encoding='utf-8-sig')));split['duplicates']=dict(total=len(r),types=dict(collections.Counter(x['duplicate_type'] for x in r)),split_pairs=dict(collections.Counter('/'.join(sorted([x['split_a'],x['split_b']])) for x in r)))
remaining={x['file_a'] for x in r if 'test' not in [x['split_a'],x['split_b']]}|{x['file_b'] for x in r if 'test' not in [x['split_a'],x['split_b']]}
graph=collections.defaultdict(set)
for x in r:
 if 'test' not in [x['split_a'],x['split_b']]:graph[x['file_a']].add(x['file_b']);graph[x['file_b']].add(x['file_a'])
seen=set();groups=[]
for k in graph:
 if k in seen:continue
 stack=[k];g=set()
 while stack:
  v=stack.pop()
  if v in g:continue
  g.add(v);stack.extend(graph[v]-g)
 seen|=g;groups.append(sorted(g))
split['train_val_groups']=groups
same=[]
for arm in ['A0','A1','A2']:
 p=B/f'artifacts/t3_pilot/{arm}_20261117.json';q=B/f'artifacts/t3_pilot/run1_no_dump/{arm}_20261117.json';same.append(dict(arm=arm,byte_equal=p.read_bytes()==q.read_bytes(),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
split['two_round_comparison']=same
dump('split与哈希复核.json',split)
csvout('输入SHA256.csv',[dict(path=str(p.relative_to(B)).replace('\\','/'),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(B.rglob('*')) if p.is_file()])
dump('复核环境.json',dict(Python=platform.python_version(),numpy=np.__version__,torch=torch.__version__,scope='仅冻结预测与抽样重建；不导入训练代码、不训练；图像层bootstrap固定seed预测'))
print(json.dumps(ci,ensure_ascii=False,indent=2));print('PASS: metrics, exposure reconstruction, manifests')
