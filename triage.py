"""Separate review queues; deterministic, not a probability or legal determination."""
import argparse, collections as C, json, re
from pathlib import Path
import audit as b
import audit_v02 as a

# Only known grammatical word-boundary patterns, not broad deletion of repeated words.
NORMAL=[r'參與與',r'贈與與',r'應應募',r'供應應',r'反應應',r'取得得標',r'觸及及',r'及及格',r'為之之']
DELETE=re.compile(r'刪除(?:公布|發布)?第?([0-9、,~～至之\-]+)條(?:條文)?')

def deletion_event(events,num):
    hits=[]
    for date,n,raw in events:
        # Restrict to the first numbered event's main paragraph, not a later subordinate notice.
        n=re.split(r'中華民國',n,maxsplit=2); main=n[1] if len(n)>1 else n[0]
        for m in DELETE.finditer(main):
            chunks=re.split('[、,]',m[1]);keys={b.key(x) for x in chunks if not re.search('[~～至]',x)}
            # Deliberately skip range expansion here; preserve exact evidence only.
            if num in keys:hits.append((date,raw))
    return max(hits,key=lambda x:x[0]) if hits else (None,'')

def run(paths,out):
    laws,day,*_=b.load(paths);refs=a.readcsv(out/'candidates.csv');obs=a.readcsv(out/'observations.csv');hist={c:a.history(l) for c,l in laws.items()};counts=C.Counter()
    for r in refs:
        ctx=r['context'];mode=r['modes'];target=r['target_code'];num=r['target_article'];r['review_class']='historical_or_pending' if r['historical_marker'] or r['effective_date_uncertain'] else 'scope_unresolved' if mode=='local' else 'exception_context' if re.search(r'不適用|不受.{0,100}限制',ctx) else 'explicit_review'
        if r['kind'].endswith('deleted_article'):
            d,ev=deletion_event(hist[target],num);r['target_deletion_publication']=d.isoformat() if d else '';r['deletion_evidence']=ev
        else:r['target_deletion_publication']='';r['deletion_evidence']=''
        counts['reference_'+r['review_class']]+=1;counts['deletion_event_found']+=bool(r['target_deletion_publication'])
    for r in obs:
        k=r['kind'];ctx=r['context'];r['review_class']='secondary_observation'
        if k=='repeated_function_word':
            # The repeated characters are not themselves enough to infer a typo.
            r['review_class']='normal_word_boundary' if any(re.search(p,ctx) for p in NORMAL) else 'possible_typo'
        elif k in ('past_absolute_deadline','deadline_before_initial_publication'):
            raw=r['matched_text'];r['review_class']='past_date_cutoff_or_deadline'
            # Specific duty/request phrasing with date immediately following the modal + preposition, then an action.
            if re.search(r'(?:應|須|限期|最遲|得|需)(?:於|在)?'+re.escape(raw)+r'(?:以前|之前|前|為限|截止|屆滿|止)[,，]?(?:得|應|須)?(?:向.{0,22})?(?:'+a.DVERB.pattern+r')',ctx):r['review_class']='explicit_past_action_deadline'
        counts['observation_'+r['review_class']]+=1
    a.write(out/'triaged_references.csv',sorted(refs,key=lambda r:(r['review_class']!='explicit_review',r['delta']!='new',r['priority'],r['id'])))
    a.write(out/'triaged_observations.csv',obs)
    (out/'triage_summary.json').write_text(json.dumps(dict(counts),ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(dict(counts),ensure_ascii=False,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('zipfiles',nargs=2);p.add_argument('--out',type=Path,default=Path('results'));args=p.parse_args();run(args.zipfiles,args.out)
