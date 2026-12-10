"""v0.3 workbench: reproducible, conservative snapshot analytics; Python standard library."""
import sys, re, json, hashlib, collections, argparse, difflib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import audit as b
import audit_v02 as v

def dump(path,obj):
    Path(path).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
def stable_id(row):
    # Same logical question across snapshots; evidence hash changes when its evidence changes.
    fields=['kind','source_code','source_article','target_code','target_article','matched_text']
    return hashlib.sha256('\0'.join(str(row.get(k,'')) for k in fields).encode()).hexdigest()[:24]
def evidence_id(snapshot,row):
    return hashlib.sha256(json.dumps([snapshot,row],sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def chinese_int(s):
    s=s.replace(',','').replace('，','')
    if s.isdecimal():return int(s)
    # Supports standard integer Chinese amounts; rejects mixed/decimal or ambiguous shorthand.
    if not re.fullmatch(r'[零〇一二兩三四五六七八九十百千萬億]+',s):raise ValueError(s)
    total=0
    for unit,mult in [('億',100_000_000),('萬',10_000)]:
        if unit in s:
            prefix,s=s.split(unit,1)
            if not prefix or unit in s:raise ValueError(s)
            total+=b.integer(prefix)*mult
    return total+(b.integer(s) if s else 0)
NUM=r'[0-9零〇一二兩三四五六七八九十百千萬億]+'
COND=rf'(?:{NUM}(?:元|瓩)(?:以上|以下|未達|未滿|超過|未逾)|(?:未達|未滿|超過|不逾|不超過){NUM}(?:元|瓩))'
LINE=re.compile(rf'^(?P<label>[一二三四五六七八九十]+、|[0-9]+\.)\s*(?P<subject>裝置容量(?:在)?|營業額|實收資本額)(?:新臺幣(?:（下同）)?)?(?P<cond>{COND}(?:{COND})?)者[：:](?:每件|每年)?(?:新臺幣)?(?P<fee>{NUM})元。?$')
ATOM=re.compile(rf'(?:(?P<pre>未達|未滿|超過|不逾|不超過)(?P<n1>{NUM})(?P<u1>元|瓩)|(?P<n2>{NUM})(?P<u2>元|瓩)(?P<post>以上|以下|未達|未滿|超過|未逾))')

def parse_tier(line):
    line=re.sub(r'\s+','',line);m=LINE.fullmatch(line)
    if not m:return None
    lo=0;hi=None;units=set();at=0
    try:
        for a in ATOM.finditer(m['cond']):
            if a.start()!=at:return None
            at=a.end();op=a['pre'] or a['post'];n=chinese_int(a['n1'] or a['n2']);units.add(a['u1'] or a['u2'])
            if op in ('以上','超過'):lo=max(lo,n+(op=='超過'))
            else:
                val=n-(op in ('未達','未滿'));hi=val if hi is None else min(hi,val)
        if at!=len(m['cond']) or len(units)!=1 or (hi is not None and hi<lo):return None
        n=m['label'][:-1];idx=int(n) if n.isdecimal() else b.integer(n)
        return dict(index=idx,subject=m['subject'].rstrip('在'),unit=units.pop(),lo=lo,hi=hi,fee=chinese_int(m['fee']),text=line)
    except ValueError:return None

def matches(tiers,x):return [t for t in tiers if x>=t['lo'] and (t['hi'] is None or x<=t['hi'])]
def boundaries(tiers):
    # Integer domains only. Every change point is covered: do not sample randomly.
    cuts=sorted({0}|{t['lo'] for t in tiers}|{t['hi']+1 for t in tiers if t['hi'] is not None})
    out=[]
    for i,x in enumerate(cuts):
        a=matches(tiers,x);prev=matches(tiers,x-1) if x else []
        upper=cuts[i+1]-1 if i+1<len(cuts) else None
        kind='gap' if not a else 'overlap' if len(a)>1 else 'jump' if len(prev)==1 and prev[0]['fee']!=a[0]['fee'] else 'covered'
        out.append(dict(x=x,end=upper,kind=kind,fees=[t['fee'] for t in a],previous=[t['fee'] for t in prev]))
    return out

def models(laws):
    out=[]
    for code,l in laws.items():
        if l['status']=='廢':continue
        for a in l['articles']:
            if a['deleted']:continue
            group=[];groups=[];heading='';prev_line='';group_heading=''
            def flush():
                nonlocal group
                if len(group)>=2 and group[0]['index']==1 and all(t['index']==i+1 for i,t in enumerate(group)):
                    # Only complete-looking numbered groups. Suppress groups without both outer bounds.
                    if min(t['lo'] for t in group)==0 and any(t['hi'] is None for t in group):groups.append((group_heading,group))
                group=[]
            lines=a['text'].splitlines()
            for line in lines:
                t=parse_tier(line)
                if not t:flush();prev_line=line;continue
                if group and (t['index']!=group[-1]['index']+1 or (t['subject'],t['unit'])!=(group[-1]['subject'],group[-1]['unit'])):flush()
                if not group:group_heading=prev_line
                group.append(t)
            flush()
            for i,(head,tiers) in enumerate(groups):
                out.append(dict(id=f'{code}:{a["key"]}:auto{i+1}',code=code,article=a['label'],name=l['name'],url=l['url'],subject=tiers[0]['subject'],unit=tiers[0]['unit'],scope=head or '請核對完整條文',note='機械抽取完整外界級距，僅模擬整數輸入及固定金額；不判斷適用資格、例外或法律效力。',basis='mechanical',tiers=tiers,checks=boundaries(tiers)))
    # Actual annual fee case: final row mixes new registration with revenue; record modelling assumption.
    l=laws['J0150020'];a=next(a for a in l['articles'] if a['key']=='21');annual=a['text'].split('二、年費：',1)[1].split('（二）',1)[0];tiers=[]
    for line in annual.splitlines():
        t=parse_tier(line)
        if t:tiers.append(t)
    last='10.新報備及營業額五百萬元以下者：一萬元。'
    if last not in annual or len(tiers)!=9:raise ValueError('Annual fee source no longer matches model; re-review required')
    tiers.append(dict(index=10,subject='營業額',unit='元',lo=0,hi=5_000_000,fee=10_000,text=last))
    out.insert(0,dict(id='J0150020:21:annual-reviewed-model',code=l['code'],name=l['name'],article=a['label'],url=l['url'],subject='上一會計年度營業額',unit='元',scope='年費（一）已報備業者營業額級距；新報備與停止繳納例外不建模',basis='manual_assumption',note='按第10級「新報備及營業額五百萬元以下者」列舉兩類對象的讀法建模；若主管機關採不同解釋，結果可能不同。這不是繳費指示或已確認違法。',tiers=tiers,checks=boundaries(tiers)))
    return out

def snapshot_export(laws,day,codes=None):
    return dict(schema='tw-law-snapshot-v1',snapshot=str(day),complete=codes is None,laws={c:dict(name=l['name'],status=l['status'],changed=l['changed'],articles={a['key']:dict(label=a['label'],text=a['text'],deleted=a['deleted']) for a in l['articles']}) for c,l in laws.items() if codes is None or c in codes})
def diff_snapshots(old,new):
    if old.get('schema')!='tw-law-snapshot-v1' or new.get('schema')!='tw-law-snapshot-v1':raise ValueError('Unsupported schema')
    if old['snapshot']>=new['snapshot']:raise ValueError('Old snapshot must precede new snapshot')
    out=[]
    codes=set(old['laws'])&set(new['laws'])
    if old.get('complete') and new.get('complete'):codes=set(old['laws'])|set(new['laws'])
    for c in sorted(codes):
        l=old['laws'].get(c);r=new['laws'].get(c)
        if l is None or r is None:out.append(dict(code=c,kind='law_added' if l is None else 'law_absent_from_snapshot',old=l,new=r));continue
        if (l['name'],l['status'])!=(r['name'],r['status']):out.append(dict(code=c,kind='law_metadata_changed',old={k:l[k] for k in ['name','status']},new={k:r[k] for k in ['name','status']}))
        for n in sorted(set(l['articles'])|set(r['articles']),key=lambda x:(v.ordkey(x) is None,v.ordkey(x) or (0,0),x)):
            a=l['articles'].get(n);z=r['articles'].get(n)
            if a==z:continue
            if a is not None and z is not None and b.norm(a['text'])==b.norm(z['text']) and a['deleted']==z['deleted']:continue
            kind='article_added' if a is None else 'article_absent_from_snapshot' if z is None else 'article_marked_deleted' if z['deleted'] and not a['deleted'] else 'article_text_changed'
            out.append(dict(code=c,article=n,kind=kind,old=a,new=z))
    return dict(old_snapshot=old['snapshot'],new_snapshot=new['snapshot'],compared_laws=len(codes),changes=out,limit='Snapshot delta, not proof of effective date or article identity; incomplete exports compare only common laws.')

def build(paths,base=ROOT,output=None):
    laws,day,_,hashes=b.load(paths);p=base/'results';summary=json.loads((p/'summary.json').read_text())
    if summary['input_sha256']!=hashes or summary['snapshot']!=str(day):raise ValueError('Baseline/input mismatch; regenerate v0.2 first')
    rows=v.readcsv(p/'triaged_references.csv')+v.readcsv(p/'triaged_observations.csv');review={r['id']:r for r in v.readcsv(p/'reviewed_cases.csv')}
    idx={c:{a['label']:a for a in l['articles']} for c,l in laws.items()}
    for r in rows:
        r['stable_id']=stable_id(r);r['evidence_hash']=evidence_id(str(day),r);a=idx[r['source_code']].get(r['source_article']);r['original_text']=a['text'] if a else '';r['prior_review']=review.get(r['id'])
    refs=v.readcsv(p/'references.csv');fields=['source_code','source_article','target_code','target_article','resolution','mode','qualifier','matched_text','offset'];edges=[[r[k] for k in fields] for r in refs]
    # Preserve candidate-only whole-law references; these are not exhaustive bare citations.
    edges.extend([[r['source_code'],r['source_article'],r['target_code'],'','repealed_law_bare','candidate_only','',r['matched_text'],''] for r in rows if r['kind']=='repealed_law_bare'])
    lawmap={c:[l['name'],l['nature'],l['status'],l['changed'],l['effective'],l['url'],[a['key'] for a in l['articles'] if v.ordkey(a['key']) is not None and not a['deleted']]] for c,l in laws.items()}
    histories={c:[[str(d),raw] for d,_,raw in v.history(l)] for c,l in laws.items()}
    mods=models(laws);old_source='https://edu.law.moe.gov.tw/LawContentHistory.aspx?hid=2500';l=laws['H0070001'];new=next(a['text'] for a in l['articles'] if a['key']=='2');moved=next(a['text'] for a in l['articles'] if a['key']=='3')
    example=dict(code=l['code'],article='2',old_date='2016-05-11',new_date='2023-06-21',old='凡六歲至十五歲之國民，應受國民教育；已逾齡未受國民教育之國民，應受國民補習教育。\n六歲至十五歲國民之強迫入學，另以法律定之。',new=new,moved=moved,old_url=old_source,new_url=l['url'],note='2016-06-01僅修第8條、增第4-1條；沿革顯示下一次修法為2023-06-21全文修正。2023修法為公布日生效的第2、3條；強迫入學條例第1條仍引用舊第2條第2項。')
    data=dict(snapshot=str(day),summary=summary,cases=rows,edge_fields=fields,edges=edges,laws=lawmap,histories=histories,models=mods,version_example=example)
    out=output or base/'workbench-data.json';dump(out,data)
    report=dict(snapshot=str(day),cases=len(rows),edge_rows=len(edges),direct_reference_rows=len(refs),bare_candidate_edges=len(edges)-len(refs),laws=len(lawmap),history_events=sum(map(len,histories.values())),models=len(mods),model_counts=dict(collections.Counter(m['basis'] for m in mods)),boundary_counts=dict(collections.Counter(k['kind'] for m in mods for k in m['checks'])),version_examples=1)
    dump(base/'results/workbench_summary.json',report);dump(base/'results/interval_models.json',mods);print(json.dumps(report,ensure_ascii=False,indent=2));return data

if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('build');q.add_argument('zips',nargs=2)
    q=sub.add_parser('export');q.add_argument('zips',nargs=2);q.add_argument('--codes',nargs='+');q.add_argument('--out',required=True)
    q=sub.add_parser('diff');q.add_argument('old');q.add_argument('new');q.add_argument('--out',required=True)
    a=p.parse_args()
    if a.cmd=='build':build(a.zips)
    elif a.cmd=='export':
        laws,day,*_=b.load(a.zips)
        if a.codes and set(a.codes)-laws.keys():p.error('Unknown law code')
        dump(a.out,snapshot_export(laws,day,set(a.codes) if a.codes else None))
    else:dump(a.out,diff_snapshots(json.loads(Path(a.old).read_text()),json.loads(Path(a.new).read_text())))
