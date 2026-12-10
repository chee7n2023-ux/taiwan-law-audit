#!/usr/bin/env python3
"""Snapshot-based Taiwan central law audit (standard library only). Candidates, not legal findings."""
import argparse, collections, csv, datetime as dt, hashlib, json, re, unicodedata, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

N = r'[0-9零〇一二兩三四五六七八九十百千]+'
SEP = r'(?:之|[-‐–－])'
NUM = rf'{N}(?:{SEP}{N})?'
ART = re.compile(rf'第({NUM}(?:[、,]{NUM})*)條(?:之({N}))?')
SELF = re.compile(r'本(?:憲法|法|條例|辦法|規則|細則|準則|規程|標準|要點|通則|綱要|規定|處理原則)(?=第)')
ALIAS = re.compile(r'\((?:以下|下)簡稱(本(?:憲法|法|條例|辦法|規則|細則|準則|規程|標準|要點|通則|綱要|規定|處理原則))\)')
DELETED = re.compile(r'^\(?刪除\)?[。.]?$')
DATE = re.compile(rf'(?:(?:(民國|中華民國|西元|公元))?({N})年)?({N})月({N})日')
HIST = re.compile(r'修正前|廢止前|施行前|生效前|公布前|發布前|原適用|原依|原有|原規定|原訂|當時|仍適用|繼續適用|從其|舊法|過渡|前之規定|修正施行前|失效前|廢止之日|更名|改制|停止適用|施行之日|施行後|修正後|現行|施行之日起|公布施行|前已|前所|前經')
OPER = re.compile(r'(?:依照|依據|依|按|照|準用|適用|違反|符合|依循|不適用|不受|除|援引|基於|比照|依從)$')
BARE_AFTER = re.compile(r'^(?:之?規定|所定|辦理|為準|所稱|之適用|之限制|之處罰|之程序)')

def norm(s): return re.sub(r'\s+', '', unicodedata.normalize('NFKC', s or ''))
def integer(s):
    if s.isdigit(): return int(s)
    dig=dict(zip('零〇一二兩三四五六七八九',[0,0,1,2,2,3,4,5,6,7,8,9])); unit={'十':10,'百':100,'千':1000}
    if all(c in dig for c in s): return int(''.join(str(dig[c]) for c in s))
    total=val=0
    for c in s:
        if c in dig: val=dig[c]
        elif c in unit: total+=(val or 1)*unit[c]; val=0
        else: raise ValueError(s)
    return total+val

def key(s):
    s=norm(s); s=re.sub(r'^第|條(?:$|(?=之))','',s)
    try: return '-'.join(str(integer(x)) for x in re.split(SEP,s))
    except ValueError: return s

def parse_art(text, start):
    """Explicit article and common shared-suffix lists; continuation via explicit 第…條 only."""
    p=start
    while True:
        m=ART.match(text,p)
        if not m: break
        nums=m.group(1).replace(',','、').split('、')
        for num in nums:
            yield key(num + ('之'+m.group(2) if m.group(2) and len(nums)==1 else '')),m.start(),m.end()
        p=m.end()
        # Only adjacent explicitly marked next article; no inferred paragraph/point/range interiors.
        if p<len(text) and text[p] in '、,及與或至': p+=1
        else: break

def load(paths):
    laws={}; snapshots={}; inputs={}
    for path in paths:
        path=Path(path); inputs[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
        with zipfile.ZipFile(path) as z:
            xml=[n for n in z.namelist() if n.lower().endswith('.xml')]; assert len(xml)==1
            root=ET.parse(z.open(xml[0])).getroot(); snapshots[path.name]=root.attrib.get('UpdateDate','')
            for e in root.findall('法規'):
                get=lambda k:(e.findtext(k) or '').strip()
                url=get('法規網址'); code=url.split('pcode=')[-1]; assert code not in laws
                law=dict(code=code,name=get('法規名稱'),nature=get('法規性質'),category=get('法規類別'),status=get('廢止註記'),changed=get('最新異動日期'),effective=get('生效日期'),effective_text=get('生效內容'),url=url,history=get('沿革內容'),source_file=path.name,articles=[])
                for a in e.findall('法規內容/條文'):
                    num=(a.findtext('條號') or '').strip(); txt=a.findtext('條文內容') or ''
                    law['articles'].append(dict(label=num,key=key(num),text=txt,deleted=bool(DELETED.fullmatch(norm(txt)))))
                laws[code]=law
    assert len(set(snapshots.values()))==1,snapshots
    date=dt.datetime.strptime(next(iter(snapshots.values())).split()[0],'%Y/%m/%d').date()
    return laws,date,snapshots,inputs

class Matcher:
    """Aho-Corasick title matcher. Choose longest overlapping title, preserve ambiguous aliases."""
    def __init__(self, names):
        self.nxt=[{}]; self.fail=[0]; self.out=[[]]
        for title in sorted(names):
            p=0
            for ch in title:
                if ch not in self.nxt[p]:
                    self.nxt[p][ch]=len(self.nxt); self.nxt.append({}); self.fail.append(0); self.out.append([])
                p=self.nxt[p][ch]
            self.out[p].append(title)
        q=collections.deque(self.nxt[0].values())
        while q:
            p=q.popleft()
            for ch,v in self.nxt[p].items():
                q.append(v); f=self.fail[p]
                while f and ch not in self.nxt[f]: f=self.fail[f]
                self.fail[v]=self.nxt[f].get(ch,0); self.out[v]+=self.out[self.fail[v]]
    def matches(self,text):
        p=0; candidates=[]
        for i,ch in enumerate(text):
            while p and ch not in self.nxt[p]: p=self.fail[p]
            p=self.nxt[p].get(ch,0)
            if self.out[p]:
                candidates.extend((i+1-len(w),i+1,w) for w in self.out[p])
        # Longest globally at each overlapping location, not a nested short title.
        selected=[]
        for a,b,w in sorted(candidates,key=lambda x:(-(x[1]-x[0]),x[0])):
            if not any(a<d and b>c for c,d,_ in selected): selected.append((a,b,w))
        return sorted(selected)

def names_index(laws):
    names=collections.defaultdict(set)
    for code,l in laws.items():
        title=norm(l['name']); names[title].add(code)
        # Catalog disambiguators are metadata, not necessarily part of the title.
        alias=re.sub(r'\([^()]*\d{2,4}\.\d{1,2}\.\d{1,2}[^()]*\)$','',title)
        if alias!=title: names[alias].add(code)
    # One explicit conventional shorthand; no speculative aliases.
    for l in laws.values():
        if l['name']=='中華民國刑法': names['刑法'].add(l['code'])
    return names

def uncertain(l,date):
    return bool(l['effective'] and l['effective']>date.strftime('%Y%m%d'))

def check_date(m):
    marker,y,mo,day=m.groups()
    try:
        mo,day=integer(mo),integer(day)
        if y:
            yy=integer(y); yy=yy if marker in ('西元','公元') or (not marker and yy>=1912) else yy+1911
        else: yy=2000 # leap year: do not flag Feb 29 without explicit year
        dt.date(yy,mo,day)
    except (ValueError,OverflowError): return True
    return False

def write_csv(path, rows, fields=None):
    if fields is None: fields=list(rows[0]) if rows else []
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)

def run(paths,out):
    laws,date,snapshots,inputs=load(paths); out.mkdir(parents=True,exist_ok=True)
    names=names_index(laws); matcher=Matcher(names)
    index={code:{a['key']:a for a in l['articles']} for code,l in laws.items()}
    findings=[]; stats=collections.Counter(); references=[]; seen=set()
    def flag(kind,l,a,excerpt,target=None,num='',raw='',historical=False,operative=False,extra=''):
        # one candidate per source record/type/target/article/raw; not occurrence count.
        sig=(kind,l['code'],a['label'],target['code'] if target else '',num,raw if not target else '')
        if sig in seen: return
        seen.add(sig)
        pending=uncertain(l,date) or (bool(target) and uncertain(target,date))
        findings.append(dict(id=f'TW-{len(findings)+1:05d}',kind=kind,source_code=l['code'],source_name=l['name'],source_nature=l['nature'],source_status=l['status'] or '未標廢止',source_article=a['label'],source_changed=l['changed'],source_effective=l['effective'],source_url=l['url'],target_code=target['code'] if target else '',target_name=target['name'] if target else '',target_article=num,target_status=(target['status'] or '未標廢止') if target else '',target_changed=target['changed'] if target else '',target_effective=target['effective'] if target else '',target_url=target['url'] if target else '',matched_text=raw,context=excerpt,historical_marker='Y' if historical else '',operative_prefix='Y' if operative else '',effective_date_uncertain='Y' if pending else '',review_state='未經法律專業複核',note=extra))
    for l in laws.values():
        status=l['status'] or '未標廢止'; stats[f'laws|{l["source_file"]}|{status}']+=1
        stats[f'records|{l["source_file"]}|{status}']+=len(l['articles'])
        if l['status']: continue
        labels=collections.Counter(a['key'] for a in l['articles'])
        # Establish document-level shorthand only from an explicit definition adjacent to a known title.
        aliases=collections.defaultdict(set)
        for a0 in l['articles']:
            txt0=norm(a0['text'])
            for am in ALIAS.finditer(txt0):
                prior=txt0[max(0,am.start()-150):am.start()]
                for ss,ee,tt in matcher.matches(prior):
                    if ee==len(prior): aliases[am.group(1)].update(names[tt])
        own_title=re.sub(r'\([^()]*\d{2,4}\.\d{1,2}\.\d{1,2}[^()]*\)$','',norm(l['name']))
        # Self shorthand must match the instrument type, not just start with 本.
        suffixes=('憲法','處理原則','條例','辦法','規則','細則','準則','規程','標準','要點','通則','綱要','規定','法')
        own_suffix=next((s for s in suffixes if own_title.endswith(s)),None)
        if own_suffix: aliases['本'+own_suffix].add(l['code'])
        # Explicitly named implementing rules can identify their parent, even without a shorthand definition.
        if own_title.endswith('施行細則'):
            parent=own_title[:-4]
            for pc in names.get(parent,set()):
                ps=next((s for s in suffixes if parent.endswith(s)),None)
                if ps: aliases['本'+ps].add(pc)

        for a in l['articles']:
            stats['scanned_source_records']+=1
            if a['deleted']: stats['deleted_source_placeholders']+=1; continue
            stats['non_deleted_source_records']+=1
            text=norm(a['text']); clause=lambda s,e:text[max(0,s-85):min(len(text),e+110)]
            if labels[a['key']]>1: flag('duplicate_article_number',l,a,text[:200],raw=a['label'])
            for m in DATE.finditer(text):
                if check_date(m): flag('invalid_calendar_date',l,a,clause(*m.span()),raw=m.group(),historical=bool(HIST.search(text)))
            hits=matcher.matches(text); explicit_spans=[]
            for s,e,title in hits:
                codes=names[title]
                if len(codes)!=1:
                    if ART.match(text,e): stats['ambiguous_title_refs_skipped']+=1
                    continue
                t=laws[next(iter(codes))]; before=text[max(0,s-12):s]; op=bool(OPER.search(before)); historical=bool(HIST.search(text)); refs=list(parse_art(text,e))
                if refs: explicit_spans.append((s,refs[-1][2]))
                if not refs and t['status']=='廢' and op and BARE_AFTER.match(text[e:]):
                    stats['bare_repealed_mentions']+=1
                    flag('repealed_law_bare',l,a,clause(s,e),t,raw=text[s:e],historical=historical,operative=op)
                for n,rs,re_ in refs:
                    stats['explicit_named_article_refs']+=1
                    ta=index[t['code']].get(n); kind='repealed_law_article' if t['status']=='廢' else 'missing_article' if ta is None else 'deleted_article' if ta['deleted'] else 'resolved'
                    references.append((l['code'],a['label'],t['code'],n,kind))
                    if kind!='resolved': flag(kind,l,a,clause(s,re_),t,n,text[s:re_],historical,op, '目標資料無此條號' if ta is None else '目標條文標記刪除' if ta['deleted'] else '')
            for m in SELF.finditer(text):
                if any(s<=m.start()<e for s,e in explicit_spans): continue
                codes=aliases.get(m.group(),set())
                if len(codes)!=1:
                    stats['unresolved_shorthand_skipped']+=1; continue
                t=laws[next(iter(codes))]
                for n,rs,re_ in parse_art(text,m.end()):
                    stats['resolved_shorthand_article_refs']+=1; ta=index[t['code']].get(n)
                    if t['code']==l['code']: kind='self_missing_article' if ta is None else 'self_deleted_article' if ta['deleted'] else 'resolved'
                    else: kind='repealed_law_article' if t['status']=='廢' else 'missing_article' if ta is None else 'deleted_article' if ta['deleted'] else 'resolved'
                    references.append((l['code'],a['label'],t['code'],n,kind))
                    if kind!='resolved': flag(kind,l,a,clause(m.start(),re_),t,n,text[m.start():re_],bool(HIST.search(text)),bool(OPER.search(text[max(0,m.start()-12):m.start()])), '簡稱解析：'+m.group())
    # snapshot index (metadata, not full corpus)
    write_csv(out/'law_index.csv',[{k:l[k] for k in ('code','name','nature','category','status','changed','effective','effective_text','url','source_file')}|{'article_records':len(l['articles']),'deleted_records':sum(a['deleted'] for a in l['articles'])} for l in laws.values()])
    write_csv(out/'candidates.csv',findings)
    with open(out/'references.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f); w.writerow(['source_code','source_article','target_code','target_article','resolution']); w.writerows(references)
    summary=dict(snapshot=date.isoformat(),snapshot_fields=snapshots,input_sha256=inputs,counts=dict(stats),candidate_types=dict(collections.Counter(r['kind'] for r in findings)),candidate_source_nature=dict(collections.Counter(r['source_nature'] for r in findings)),candidate_total=len(findings),distinct_candidate_source_records=len({(r['source_code'],r['source_article']) for r in findings}),candidate_no_historical_or_effective_flag=dict(collections.Counter(r['kind'] for r in findings if not r['historical_marker'] and not r['effective_date_uncertain'])),reference_resolution=dict(collections.Counter(r[-1] for r in references)))
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('zipfiles',nargs=2); p.add_argument('--out',type=Path,default=Path('results')); a=p.parse_args(); run(a.zipfiles,a.out)
