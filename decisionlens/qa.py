"""Extractive comparative QA. Every displayed claim is an exact source line."""
import re,time
from .retrieval import tokens
from .local_v2 import rerank,draft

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
    # Preserve subject words in filenames. Only strip explicit grouping metadata.
    for i in named:
        for x in (docs[i]['product'],docs[i]['name']):
            if x.casefold() in q.casefold():
                words-=terms(x)
    words-=set('greater higher larger longer lower smaller shorter lowest highest give explain listed list detail details according find respective values value much has have state report says describe function callable library behavior documents documented'.split())
    if not words and named and not re.search('compar|differ|missing',q,re.I):
        words=terms(q)-{'function','explain'}
    personal=bool(re.search(r'\b(my|me personally|should i|best for|recommend)\b',q,re.I))
    inverse=bool(re.search(r'\b(which|what) (?:\w+ )?(function|callable|method|command)\b',q,re.I))
    compare=bool(re.search(r'\b(compare|differences?|across|versus|vs|and|both)\b',q,re.I))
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
            if len(key.split())>6 or ' - ' in key or re.search(r'https?$',key):sep=''
            label=key.strip().lower() if sep and len(key)<60 else ''
            hit=terms(label or line)&words
            if not hit and label and not words.intersection({'*'}) and words<=terms(val): hit=words
            if personal: continue
            if not label:
                # A source name alone does not entail a requested property.
                overlap=terms(line)&words
                if words and len(overlap)/len(words)>=(.65 if inverse else .75): hit=overlap
                else: continue
            elif hit and not compare and len(hit)<len(words) and not re.search(r'\bsecurity\b',q,re.I):
                if not words<=terms(line): continue
                hit=words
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
    if inverse and rows:
        best=max(len(terms(r['quote'])&words) for r in rows)
        rows=[r for r in rows if len(terms(r['quote'])&words)==best]
    for r in rows:
        peers=[x for x in rows if x['field']==r['field'] and x['product']==r['product']]
        r['difference']=r['field']!='passage' and len({x['quote'].partition(':')[2].strip().casefold() for x in peers})>1
        r['shared']=len({x['source'] for x in rows if x['quote'].casefold()==r['quote'].casefold() and selected[x['source']-1]['doc_id']!=selected[r['source']-1]['doc_id']})>0
        assert r['quote'] in selected[r['source']-1]['text']
    gaps=[docs[i]['name']+' · '+', '.join(sorted(words-have)).replace('*','matching fields') for i,have in covered.items() if words-have]
    text='No matching evidence found.' if not rows else ('Partial evidence' if gaps else 'Matching excerpts')
    if not compare and not named and not scope and not follow and rows:
        gaps=[item for item in gaps if any(item.startswith(r['doc']+' ') for r in rows)]
        if not gaps:text='Matching excerpts'
    if personal:
        text='Insufficient evidence for a personal recommendation. Specify a documented criterion.'
    elif rows:
        # Compose only from validated excerpts. Preserve distinct values and qualifiers.
        summary=[]
        for r in rows[:6]:
            quote=r['quote']
            if len(quote)<=220:
                summary.append(f"{r['doc']} [{r['source']}] {quote}")
        if summary: text+=' | '+' | '.join(summary)
        if any(r['difference'] for r in rows): text+=' | Values differ. Check dates, units and scope.'
        if any(r['shared'] for r in rows): text+=' | Identical wording appears in multiple sources.'
    direction=re.search(r'\b(greater|higher|larger|longer|lower|smaller|shorter|lowest|highest)\b',q,re.I)
    if direction and len(rows)>=2:
        values=[re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*([a-zA-Z%]+)\s*',r['quote'].partition(':')[2]) for r in rows]
        if (all(values) and len({v[2] for v in values})==1
                and len({r['field'] for r in rows})==1
                and len({selected[r['source']-1]['doc_id'] for r in rows})==len(ids)==len(rows)
                and not any(r['difference'] for r in rows)):
            from decimal import Decimal
            nums=[Decimal(v[1]) for v in values]
            extreme=(min if direction[1].lower() in ('lower','smaller','shorter','lowest') else max)(nums)
            winners=[r for r,num in zip(rows,nums) if num==extreme]
            text+=' | '+direction[1].capitalize()+' value: '+', '.join(f"{r['doc']} [{r['source']}]" for r in winners)
        else: warning+=' No numeric conclusion. Verify scope, units and coverage.'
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
