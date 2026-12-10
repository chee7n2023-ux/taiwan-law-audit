#!/usr/bin/env python3
"""Expanded snapshot audit. Results are candidates, not legal judgments."""
import argparse, collections as C, csv, datetime as dt, json, re
from pathlib import Path
import audit as b
N=b.N; NUM=b.NUM
TOKEN=re.compile(rf'第({NUM}(?:[、,及與或至~～]{NUM})*)條(?:之({N}))?')
QUAL=re.compile(rf'第({N})(項|款|目)(?:之({N}))?')
SEP=re.compile(r'[、,及與或至~～]'); RANGE='至~～'
REN=re.compile(r'原名稱[:：]([^;；()（）:：]{2,100})[;；]新名稱[:：]([^;；()（）:：]{2,100})')
EVENT=re.compile(r'(?m)^\s*\d+\.\s*(?:中華民國|民國)')
HDATE=re.compile(rf'^\d+\.(?:中華民國|民國)({N})年({N})月({N})日')
ADATE=re.compile(rf'(中華民國|民國|西元|公元)({N})年({N})月({N})日')
HIST=re.compile(b.HIST.pattern+r'|施行期間|適用期間|原名稱|原稱|原名|舊制|修法前|溯及|溯自|自.{0,30}起施行|自.{0,30}日起生效')
DVERB=re.compile(r'申請|申報|申領|登記|辦理|提出|補正|繳納|報名|完成|送件|檢具|報請|核准|受理|申設|檢附|換發|換領|報備|報核|報送|交付|備查|清償|取得|領取')
REP=re.compile(r'([之的應得於及或並與其])\1')
SUFFIX=('憲法','處理原則','施行法','施行細則','條例','辦法','規則','細則','準則','規程','標準','要點','通則','綱要','規定','法')
SHORT=re.compile(r'本(?:'+'|'.join(SUFFIX)+r')(?=第)')
ALIAS=re.compile(r'\((?:以下|下)簡稱([^()、,;；。]{1,20})\)')
LOCAL=re.compile(r'(?:依照|依據|依|準用|適用|違反|符合|不受|不適用|按)(?=第)')

def readcsv(p):
    with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r));b.write_csv(p,rows,fields)
def title(s):return re.sub(r'\([^()]*\d{2,4}\.\d{1,2}\.\d{1,2}[^()]*\)$','',b.norm(s))
def ordkey(k):
    if not re.fullmatch(r'\d+(?:-\d+)?',k):return None
    a=k.split('-');return (int(a[0]),int(a[1]) if len(a)>1 else 0)
def parse(text,start):
    """Explicit articles incl. shared suffix and continuations after paragraph/item qualifiers."""
    pos=start;out=[];relation='start'
    while (m:=TOKEN.match(text,pos)):
        parts=list(re.finditer(NUM,m[1]))
        for i,n in enumerate(parts):
            r=relation if i==0 else ('range' if m[1][parts[i-1].end():n.start()] in RANGE else 'list')
            out.append(dict(num=b.key(n[0]+('之'+m[2] if i==len(parts)-1 and m[2] else '')),end=m.end(),link=r,para=None,qualifier=''))
        pos=m.end();qs=[]
        while (q:=QUAL.match(text,pos)):
            qs.append(q[0]);pos=q.end()
            if q[2]=='項' and out[-1]['para'] is None:out[-1]['para']=b.integer(q[1])
        out[-1]['end']=pos;out[-1]['qualifier']=''.join(qs)
        sep=SEP.match(text,pos)
        if not sep:break
        relation='range' if sep[0] in RANGE else 'list';pos=sep.end()
    return out

def mkdate(groups,roc=True):
    try:
        y,m,d=map(b.integer,groups);return dt.date(y+1911 if roc else y,m,d)
    except (ValueError,OverflowError):return None

def history(l):
    s=l['history'];starts=list(EVENT.finditer(s));out=[]
    for i,m in enumerate(starts):
        raw=s[m.start():starts[i+1].start() if i+1<len(starts) else len(s)].strip();n=b.norm(raw);d=HDATE.match(n)
        if d and (day:=mkdate(d.groups())):out.append((day,n,raw))
    return out

def firstpub(ev):
    if ev:
        d,n,raw=ev[0];prefix=n[:n.find('全文') if '全文' in n else 100]
        if re.search(r'制定公布|訂定發布|訂定公布|公布全文|發布全文|國民政府公布|國民政府令公布',n[:220]) and not re.search(r'修正|修訂|廢止',prefix):return d,raw
    return None,''

def clause(text,s,e):
    left=max(text.rfind(c,0,s) for c in '。;；')+1; ends=[p for c in '。;；' if (p:=text.find(c,e))!=-1];right=min(ends) if ends else len(text)
    return text[left:right],left,right

def resolution(t,a,source):
    if t['status']=='廢':return 'repealed_law_article'
    pre='self_' if t['code']==source else ''
    return pre+'missing_article' if a is None else pre+'deleted_article' if a['deleted'] else 'resolved'

def run(paths,out,baseline):
    laws,date,snapshots,inputs=b.load(paths);out.mkdir(parents=True,exist_ok=True)
    names=b.names_index(laws);renames=C.defaultdict(list);histories={};titles={c:title(l['name']) for c,l in laws.items()}
    for c,l in laws.items():
        ev=history(l);histories[c]=ev
        for d,n,raw in ev:
            for m in REN.finditer(n):
                old,new=m.groups();names[old].add(c);names[new].add(c);renames[c,old].append((d,new,raw))
    matcher=b.Matcher(names);index={c:{a['key']:a for a in l['articles']} for c,l in laws.items()};ordered={c:sorted((ordkey(k),k) for k in d if ordkey(k) is not None) for c,d in index.items()}
    counts=C.Counter();findings={};refs=[];obs={};amb=[]
    def observe(kind,l,a,raw,ctx,note,**kw):
        key=(kind,l['code'],a['label'],raw,kw.get('target_code',''),kw.get('target_article',''))
        obs.setdefault(key,dict(kind=kind,source_code=l['code'],source_name=l['name'],source_nature=l['nature'],source_article=a['label'],source_url=l['url'],source_changed=l['changed'],matched_text=raw,context=ctx,note=note,**kw))
    def flag(kind,l,a,t,num,raw,ctx,mode,op,qual='',name=''):
        sig=(kind,l['code'],a['label'],t['code'],num);hist=bool(HIST.search(ctx));pending=b.uncertain(l,date) or b.uncertain(t,date)
        if sig in findings:
            f=findings[sig];f['occurrences']+=1
            if mode not in f['modes'].split('|'):f['modes']+='|'+mode
            if f['historical_marker'] and not hist:f.update(matched_text=raw,context=ctx,historical_marker='',operative_prefix='Y' if op else '',qualifier=qual,matched_title=name)
            return
        findings[sig]=dict(kind=kind,source_code=l['code'],source_name=l['name'],source_nature=l['nature'],source_article=a['label'],source_changed=l['changed'],source_effective=l['effective'],source_url=l['url'],target_code=t['code'],target_name=t['name'],target_article=num,target_status=t['status'] or '未標廢止',target_changed=t['changed'],target_effective=t['effective'],target_url=t['url'],matched_text=raw,context=ctx,modes=mode,matched_title=name,qualifier=qual,historical_marker='Y' if hist else '',operative_prefix='Y' if op else '',effective_date_uncertain='Y' if pending else '',occurrences=1,review_state='未經法律專業複核')
    def add(l,a,t,text,s,parsed,mode,name):
        for i,r in enumerate(parsed):
            n=r['num'];ta=index[t['code']].get(n);kind=resolution(t,ta,l['code']);raw=text[s:r['end']];ctx=clause(text,s,r['end'])[0];op=bool(b.OPER.search(text[max(0,s-12):s])) or mode=='local';hist=bool(HIST.search(ctx))
            refs.append(dict(source_code=l['code'],source_article=a['label'],target_code=t['code'],target_article=n,resolution=kind,mode=mode,link=r['link'],qualifier=r['qualifier'],matched_text=raw,offset=s))
            counts['explicit_refs']+=1;counts['refs_'+mode]+=1
            if kind!='resolved':flag(kind,l,a,t,n,raw,ctx,mode,op,r['qualifier'],name)
            if kind=='resolved' and r['para'] and r['para']>1 and ta['label'].startswith('第'):
                lines=sum(bool(x.strip()) for x in ta['text'].splitlines());counts['paragraph_checks']+=1
                if r['para']>lines:observe('paragraph_layout_mismatch',l,a,raw,ctx,'指定項次超過目標非空行數；排版非正式項次，需人工查核',target_code=t['code'],target_name=t['name'],target_article=n,target_url=t['url'],target_lines=lines,requested_paragraph=r['para'],target_text=ta['text'],historical_marker='Y' if hist else '')
            if i and r['link']=='range':
                lo,hi=ordkey(parsed[i-1]['num']),ordkey(n)
                if lo is not None and hi is not None and lo<hi:
                    for o,k in ordered[t['code']]:
                        if lo<o<hi:
                            counts['range_interior_refs']+=1;deleted=index[t['code']][k]['deleted'];refs.append(dict(source_code=l['code'],source_article=a['label'],target_code=t['code'],target_article=k,resolution='range_deleted' if deleted else 'range_present',mode='range_interior',link='existing_only',qualifier='',matched_text=raw,offset=s))
                            if deleted and not t['status']:observe('range_contains_deleted',l,a,raw+' → '+k,ctx,'區間包含已刪除的中間條號，可能是合法範圍引用',target_code=t['code'],target_name=t['name'],target_article=k,target_url=t['url'],historical_marker='Y' if hist else '')
    for l in laws.values():
        if l['status']:continue
        c=l['code'];own=titles[c];aliases=C.defaultdict(set);suffix=next((s for s in SUFFIX if own.endswith(s)),None)
        if suffix:aliases['本'+suffix].add(c)
        if own.endswith('施行法'):aliases['本法'].add(c)
        if own.endswith('施行細則'):
            parent=own[:-4]
            for pc in names.get(parent,set()):
                ps=next((s for s in SUFFIX if parent.endswith(s)),None)
                if ps:aliases['本'+ps].add(pc)
        for a in l['articles']:
            text=b.norm(a['text'])
            for m in ALIAS.finditer(text):
                prior=text[max(0,m.start()-150):m.start()]
                for ss,ee,tt in matcher.matches(prior):
                    if ee==len(prior):aliases[m[1]].update(names[tt])
        am=b.Matcher(aliases) if aliases else None;first,first_raw=firstpub(histories[c]);counts['laws_with_initial_publication']+=bool(first)
        labels=C.Counter(a['key'] for a in l['articles'])
        for a in l['articles']:
            counts['scanned_records']+=1
            if a['deleted']:continue
            counts['nondeleted_records']+=1;text=b.norm(a['text']);hits=matcher.matches(text);occupied=[]
            if labels[a['key']]>1:observe('duplicate_article_number',l,a,a['label'],text,'重複條文識別碼')
            for m in b.DATE.finditer(text):
                if b.check_date(m) and not re.search(r'農曆|陰曆',text[max(0,m.start()-12):m.end()+5]):observe('invalid_calendar_date',l,a,m[0],clause(text,*m.span())[0],'明示日期不符合日曆；須查語境')
            for m in REP.finditer(text):observe('repeated_function_word',l,a,m[0],clause(text,*m.span())[0],'相鄰功能字重複，可能是合法語法、引用或資料轉錄')
            for m in ADATE.finditer(text):
                dd=mkdate(m.groups()[1:],m[1] not in ('西元','公元'))
                if dd is None or dd>=date:continue
                ctx=clause(text,*m.span())[0]
                if not re.match(r'(?:以前|之前|前|為限|截止|屆滿|止)',text[m.end():]) or not DVERB.search(text[max(0,m.start()-30):m.end()+40]):continue
                kind='deadline_before_initial_publication' if first and dd<first else 'past_absolute_deadline'
                observe(kind,l,a,m[0],ctx,'絕對日期已過；可能合法保留歷史、補正或過渡規定',deadline=dd.isoformat(),initial_publication=first.isoformat() if first else '',publication_evidence=first_raw,historical_marker='Y' if HIST.search(ctx) else '')
            for s,e,name in hits:
                codes=names[name];parsed=parse(text,e);op=bool(b.OPER.search(text[max(0,s-12):s]));ctx=clause(text,s,e)[0];hist=bool(HIST.search(ctx))
                if len(codes)!=1:
                    if parsed:counts['ambiguous_named_refs']+=1;amb.append(dict(source_code=c,source_article=a['label'],matched_text=text[s:parsed[-1]['end']],possible_codes='|'.join(sorted(codes)),context=ctx));occupied.append((s,parsed[-1]['end']))
                    continue
                t=laws[next(iter(codes))];mode='historical_title' if name!=titles[t['code']] and (t['code'],name) in renames else 'named'
                if parsed:occupied.append((s,parsed[-1]['end']));add(l,a,t,text,s,parsed,mode,name)
                if not parsed and t['status']=='廢' and op and b.BARE_AFTER.match(text[e:]):flag('repealed_law_bare',l,a,t,'',text[s:e],ctx,mode,op,name=name)
                if mode=='historical_title' and (parsed or (op and b.BARE_AFTER.match(text[e:]))):
                    d,new,ev=max(renames[t['code'],name],key=lambda x:x[0]);observe('historical_title_reference',l,a,text[s:parsed[-1]['end']] if parsed else name,ctx,'沿革記載曾改名；舊名稱可能有意保留',target_code=t['code'],target_name=t['name'],target_article=parsed[0]['num'] if parsed else '',target_url=t['url'],rename_date=d.isoformat(),rename_evidence=ev,historical_marker='Y' if hist else '')
            if am:
                for s,e,name in am.matches(text):
                    if any(s<y and e>x for x,y in occupied):continue
                    parsed=parse(text,e)
                    if not parsed:continue
                    codes=aliases[name];occupied.append((s,parsed[-1]['end']))
                    if len(codes)!=1:counts['ambiguous_shorthand_refs']+=1;continue
                    add(l,a,laws[next(iter(codes))],text,s,parsed,'shorthand',name)
            for m in SHORT.finditer(text):
                if not any(x<=m.start()<y for x,y in occupied):counts['unresolved_shorthand']+=1
            if a['label'].startswith('第'):
                for m in LOCAL.finditer(text):
                    s=m.start();parsed=parse(text,m.end())
                    if not parsed or any(s<y and parsed[-1]['end']>x for x,y in occupied):continue
                    ctx,left,right=clause(text,s,parsed[-1]['end'])
                    if any(left<=x<right for x,_,_ in hits) or SHORT.search(ctx) or re.search(r'該法|該條例|該辦法|前開|上開|前述|前揭|所定法規|其他法律|其他法規',ctx):continue
                    prev=max(text.rfind(ch,0,max(0,left-1)) for ch in '。;；')+1
                    if left>0 and any(prev<=x<left for x,_,_ in hits):continue
                    occupied.append((s,parsed[-1]['end']));add(l,a,l,text,s,parsed,'local','')
    findings=list(findings.values());observations=list(obs.values());base=readcsv(baseline/'candidates.csv')
    def sig(r):return (r['kind'],r['source_code'],r['source_article'],r['target_code'],r['target_article'])
    bk={sig(r):r for r in base};nk={sig(r):r for r in findings}
    for i,r in enumerate(findings,1):
        r['id']=f'V02-{i:05d}';r['baseline_id']=bk.get(sig(r),{}).get('id','');r['delta']='retained' if r['baseline_id'] else 'new';r['priority']='C' if r['historical_marker'] or r['effective_date_uncertain'] else ('A' if r['operative_prefix'] and any(x in r['modes'].split('|') for x in ('named','shorthand','historical_title')) else 'B')
    for i,r in enumerate(observations,1):r['id']=f'OBS-{i:05d}'
    removed=[r|{'delta_reason':'未重現同一去重鍵；尚未人工確認是否誤報'} for k,r in bk.items() if k not in nk]
    write(out/'candidates.csv',findings);write(out/'references.csv',refs);write(out/'observations.csv',observations);write(out/'baseline_not_reproduced.csv',removed);write(out/'ambiguous_refs.csv',amb)
    write(out/'law_index.csv',[{k:l[k] for k in ('code','name','nature','category','status','changed','effective','effective_text','url','source_file')}|{'article_records':len(l['articles']),'deleted_records':sum(a['deleted'] for a in l['articles'])} for l in laws.values()])
    write(out/'historical_names.csv',[dict(code=c,old_name=old,new_name=new,entry_date=d.isoformat(),history_excerpt=ev,current_name=laws[c]['name'],url=laws[c]['url']) for (c,old),v in renames.items() for d,new,ev in v])
    write(out/'review_queue.csv',sorted(findings,key=lambda r:(r['priority'],r['delta']!='new',r['source_nature']=='命令',r['source_code'],r['source_article'],r['target_article'])))
    summary=dict(snapshot=date.isoformat(),input_sha256=inputs,law_count=len(laws),record_count=sum(len(l['articles']) for l in laws.values()),historical_name_pairs=len(renames),historical_name_events=sum(map(len,renames.values())),counts=dict(counts),candidate_total=len(findings),distinct_candidate_source_records=len({(r['source_code'],r['source_article']) for r in findings}),candidate_types=dict(C.Counter(r['kind'] for r in findings)),candidate_priority=dict(C.Counter(r['priority'] for r in findings)),candidate_nature=dict(C.Counter(r['source_nature'] for r in findings)),baseline_count=len(base),retained=sum(bool(r['baseline_id']) for r in findings),new=sum(not r['baseline_id'] for r in findings),baseline_not_reproduced=len(removed),observation_total=len(observations),observation_types=dict(C.Counter(r['kind'] for r in observations)),reference_rows=len(refs),ambiguous_rows=len(amb))
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('zipfiles',nargs=2);p.add_argument('--out',type=Path,default=Path('results'));p.add_argument('--baseline',type=Path,default=Path('baseline'));a=p.parse_args();run(a.zipfiles,a.out,a.baseline)
