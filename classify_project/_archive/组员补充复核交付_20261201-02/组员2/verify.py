from pathlib import Path
import csv,json,hashlib,re,collections
ROOT=Path(__file__).resolve().parent
B=ROOT/'materials';O=ROOT/'output';O.mkdir(exist_ok=True)
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def write(n,rr):
 with (O/n).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
checks=[]
for r in rows(B/'MANIFEST_SHA256.csv'):
 p=B/r['相对路径'];checks.append(dict(path=r['相对路径'],bytes_match=len(p.read_bytes())==int(r['字节']),sha256_match=hashlib.sha256(p.read_bytes()).hexdigest()==r['SHA256']))
assert all(x['bytes_match'] and x['sha256_match'] for x in checks);write('材料哈希核验.csv',checks)
rr=rows(B/'01_材料/removal_list_46.csv');names=[r['文件名'] for r in rr];assert len(rr)==len(set(names))==46
text=(B/'01_材料/46张移除_MANIFEST.md').read_text(encoding='utf8');mdnames=[]
for l in text.splitlines():
 if l.startswith('|'):
  cells=[x.strip() for x in l.split('|')[1:-1]]
  if cells and re.search(r'\.(?:jpg|png)$',cells[0],re.I):mdnames.append(cells[0])
assert len(mdnames)==len(set(mdnames))==46 and set(names)==set(mdnames)
audit=rows(B/'历史旁证/cross_split_audit_2026-11-06.csv') if (B/'历史旁证/cross_split_audit_2026-11-06.csv').exists() else []
reconcile=[]
for idx,r in enumerate(rr,2):
 network=r['文件名'].startswith('HRSRC_')
 exact=[]
 for j,a in enumerate(audit,2):
  if a['file_a']=='train/severe/'+r['文件名'] and a['duplicate_type']=='exact' and a['md5_a']==a['md5_b']:exact.append(f"历史旁证/cross_split_audit_2026-11-06.csv:{j}; {a['file_b']}; MD5={a['md5_a']}")
 reconcile.append(dict(CSV行=idx,文件名=r['文件名'],批次=r['批次'],文书同名记录='匹配',来源归类='HRSRC前缀（网络来源文书记载）' if network else '非HRSRC前缀（原池来源待完整名单确认）',来源边界='无初始两池完整名单，不作目录级来源证明',补录=idx>=38,对应=r['对应/原因'],已有证据=r['证据'],历史独立记录='; '.join(exact),核销边界='历史CSV记录支持MD5相同，未重算图像MD5' if exact else ('仅近似关系及MSE记载，缺图像/完整目标名/计算输出' if idx>=38 else '仅清单/文书一致；未核实际目录')))
write('B17_46张逐行对账.csv',reconcile)
assert sum(r['补录'] for r in reconcile)==10
# Explicitly count the three exact and seven approximate supplement claims.
new=rr[-10:];assert sum(r['对应/原因'].startswith('≡') for r in new)==3;assert sum(r['对应/原因'].startswith('≈') for r in new)==7
metrics=[]
for p in sorted((B/'01_材料/传统ML_metrics').glob('*.json')):
 d=json.loads(p.read_text(encoding='utf8'));metrics.append(dict(文件=str(p.relative_to(B)),字段数=len(d),字段列表=';'.join(d),明确样本量字段=any(k.lower() in ['n','n_real','n_fake','n_samples','num_samples','num_images','sample_count'] for k in d),备注='未依据比例小数反推样本量；不能确认300/60'))
assert len(metrics)==10 and not any(r['明确样本量字段'] for r in metrics);write('传统ML_字段核对.csv',metrics)
write('B27_五epoch耗时复算.csv',[dict(非确定性秒=12.3,确定性秒=x,倍数=x/12.3,增量秒=x-12.3,平均每epoch增量秒=(x-12.3)/5,边界='5-epoch探索性可行性记录；warn_only=True；不外推正式30epoch严格模式') for x in [20.8,25.3]])
(O/'计算摘要.json').write_text(json.dumps(dict(CSV行数=len(rr),CSV唯一文件名=len(set(names)),MD表格文件名数=len(mdnames),两者集合相同=set(names)==set(mdnames),批次=dict(collections.Counter(r['批次'] for r in rr)),来源按文书记载=dict(collections.Counter(r['来源归类'] for r in reconcile)),补录精确=3,补录近似=7,图像目录核验='未完成：本包不含图像目录',B10='只复核报告哈希表存在与边界；未重算参数哈希',B27倍数=[20.8/12.3,25.3/12.3]),ensure_ascii=False,indent=2),encoding='utf8')
print('PASS: source hashes; 46 CSV/MD names match; supplement 3 exact + 7 near claims; 10 ML JSON lack explicit sample counts')
