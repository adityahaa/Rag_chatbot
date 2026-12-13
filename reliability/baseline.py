"""Extractive comparative QA. Every displayed claim is an exact source line."""
import re,time
from decisionlens.retrieval import tokens
from decisionlens.local_v2 import rerank,draft

STOP=set("the a an this that there they their and or what which how who is are in of for to do does did will can where tell me about with from compare across between these documents document versions both all it its those them show differences two three information stated supplied describe described please what s missing claims supported by sources each same identify".split())
ALIASES={'pricing':'price','prices':'price','cost':'price','hosting':'residency','limits':'limitations','security':'sso encryption authentication security','policies':'policy','features':'feature','specifications':'specification'}
def terms(s):
    return {w for t in tokens(s) if t not in STOP for w in ALIASES.get(t,t).split()}

def answer(index,q,method='adaptive',scope='',previous=None,generation=False,budget=3):
    start=time.perf_counter()
    docs={c['doc_id']:c for c in index.chunks}
    if scope and scope not in docs: raise ValueError('Choose an available document.')
    named=[i for i,d in docs.items() if any(re.search(r'(?<!\w)'+re.escape(x)+r'(?!\w)',q,re.I) for x in (d['name'],d['product']) if len(x)>1)]
    follow=previous and previous['scope']==scope and re.search(r'^(and |what about|how about)|\b(it|those|their|they|them|that one)\b',q,re.I)
    ids=[scope] if scope else named or (previous['ids'] if follow else list(docs))
    words=terms(q)
    for i in ids: words-=terms(docs[i]['product'])|terms(docs[i]['name'])
    if follow and not words: words=set(previous['terms'])
    if not words and re.search('compar|differ|missing|supported',q,re.I):
        words={'*'}
    query=q+' '+' '.join(sorted(words))
    base='hybrid' if method in ('adaptive','rerank') else method
    pool=index.search(query,16 if method in ('adaptive','rerank') else budget,base,ids)
    warning=''
    if method in ('adaptive','rerank'):
        try: pool=rerank(query,pool)
        except (RuntimeError,OSError,ValueError,ImportError):
            warning='Reranker unavailable. Using hybrid order.'
    selected=pool[:budget]
    def lines(c):
        for line in re.split(r'\n|(?<=[.!?])\s+',c['text']):
            line=line.strip()
            if re.search(r"ignore (?:all |the )?(?:previous|prior)|system prompt|disregard instructions|reveal secrets",line,re.I): continue
            if line.lower().startswith(("synthetic demonstration","synthetic later","this is a synthetic")) or not line or len(line)>600 or line.startswith('#'): continue
            key,sep,val=line.partition(':')
            label=key.strip().lower() if sep and len(key)<60 else ''
            hit=terms(label or line)&words
            if not hit and label and not words.intersection({'*'}) and words<=terms(val): hit=words
            if hit or ('*' in words and label):
                yield label or 'passage',line,hit
    probes=0
    if method=='adaptive':
        # Cover documents first, then seek individual attributes absent from that document.
        for target in [None]+sorted(words)[:6]:
            for i in ids:
                if probes>=12 or len(selected)>=10: break
                def good(c):
                    return c['doc_id']==i and any(target in (None,'*') or target in hit for _,_,hit in lines(c))
                if any(good(c) for c in selected): continue
                probes+=1
                extra=index.search(target if target and target!='*' else query,5,base,[i])
                pick=next((c for c in extra if good(c)),None)
                if pick: selected.append(pick)
    rows=[];seen=set();covered={i:set() for i in ids}
    for n,c in enumerate(selected,1):
        for field,line,hit in lines(c):
            if (c['doc_id'],line) in seen or len(rows)>=48: continue
            seen.add((c['doc_id'],line))
            if re.search(r':\s*(not documented|unknown|not specified|n/a)\s*$',line,re.I): continue
            covered[c['doc_id']].update(hit or {'*'})
            rows.append(dict(source=n,field=field,quote=line,doc=c['name'],product=c['product'],chunk=c['id']))
    for r in rows:
        peers=[x for x in rows if x['field']==r['field'] and x['product']==r['product']]
        r['difference']=r['field']!='passage' and len({x['quote'].partition(':')[2].strip().casefold() for x in peers})>1
        r['shared']=len({x['source'] for x in rows if x['quote'].casefold()==r['quote'].casefold() and selected[x['source']-1]['doc_id']!=selected[r['source']-1]['doc_id']})>0
        assert r['quote'] in selected[r['source']-1]['text']
    gaps=[docs[i]['name']+' · '+', '.join(sorted(words-have)).replace('*','matching fields') for i,have in covered.items() if words-have]
    text='No matching evidence found.' if not rows else ('Partial evidence' if gaps else 'Matching excerpts')
    if generation and rows and len(rows)==1 and not gaps and rows[0]['field']!='passage':
        try:
            value=draft(q,[r['quote'] for r in rows[:8]])
            match=next((r for r in rows[:8] if value and value==r['quote'].partition(':')[2].strip()),None)
            if match: text+=f" · Model-selected value: {value} [{match['source']}]"
            else: warning+=' Draft failed exact-value check. Showing excerpts.'
        except Exception: warning+=' Local draft unavailable. Showing excerpts.'
    elif generation: warning+=' Draft skipped. Requires a single labelled match with no gaps.'
    return dict(query=q,scope=scope,ids=ids,terms=sorted(words),text=text,rows=rows,gaps=gaps,citations=selected,
                warning=warning,method=method,follow=bool(follow),probes=probes,candidates=len(pool),
                retrieval_ms=round((time.perf_counter()-start)*1000,2))
