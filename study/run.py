from pathlib import Path
import ctypes,json,hashlib,time,math,sys
from decisionlens.qa import answer
from decisionlens.documents import parse_document,chunk_documents
from decisionlens.retrieval import Index
root=Path(__file__).parent
def peak():
    buf=(ctypes.c_size_t*12)()
    assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(buf),ctypes.sizeof(buf))
    return round(buf[1]/1048576,1)
def corpus(split):
    data=json.loads((root/(split+'.json')).read_text())
    docs=[parse_document(k+'.txt',v.encode(),g) for k,(g,v) in data['docs'].items()]
    return data['cases'],chunk_documents(docs)
def measure(index,c,m,k,context):
    t=time.perf_counter()
    prior=answer(index,c['prior'],m,budget=k) if context and c['prior'] else None
    a=answer(index,c['q'],m,previous=prior,budget=k)
    assert not a['warning']
    elapsed=(time.perf_counter()-t)*1000
    hits=[x['name'][:-4] for x in a['citations']]
    gold=c['gold']; n=len(gold)
    labels=[(d,v.lower()) for d,v in gold.items()]
    rows=[(r['doc'][:-4],r['quote'].lower()) for r in a['rows']]
    for r in a['rows']:
        chunk=a['citations'][r['source']-1]
        assert r['chunk']==chunk['id'] and r['quote'] in chunk['text']
    found=sum(any(d==x and v in y for x,y in rows) for d,v in labels)
    good=sum(any(d==x and v in y for d,v in labels) for x,y in rows)
    out=dict(ms=round(elapsed,3),peak=peak(),hits=hits,rows=rows,probes=a['probes'],good=good,found=found,n=n,conflict=any(r['difference'] for r in a['rows']),correct=int(found==n and good==len(rows)),chars=sum(len(x['text']) for x in a['citations']))
    if n:
        dcg=lambda i:1/math.log2(i+2)
        out.update(r3=len(set(hits[:3])&gold.keys())/n,mrr=next((1/(i+1) for i,h in enumerate(hits) if h in gold),0),ndcg=sum(dcg(i) for i,h in enumerate(hits[:3]) if h in gold)/sum(map(dcg,range(min(3,n)))),complete=int(set(gold)<=set(hits)),fact=found/n)
    return out
if __name__=='__main__':
    dest=root/sys.argv[1];dest.mkdir()
    cases,chunks=corpus('dev')
    index=Index(chunks)
    (dest/'dev.json').write_text(json.dumps([measure(index,c,'adaptive',3,True) for c in cases]))
    cases,chunks=corpus('test')
    paths=[root/'test.json',root/'dev.json',root/'run.py',*Path('decisionlens').glob('*.py')]
    (dest/'freeze.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},indent=2))
    profiles=[]
    for size in (10,50,len(chunks)):
        t=time.perf_counter();idx=Index(chunks[:size]);ms=(time.perf_counter()-t)*1000
        times=[measure(idx,c,'hybrid',3,False)['ms'] for c in cases[:5]]
        profiles.append([size,round(ms,2),sum(times)/5,peak()])
    (dest/'scale.json').write_text(json.dumps(profiles))
    with (dest/'raw.jsonl').open('x') as f:
        for name in ['keyword','semantic','hybrid','rerank','adaptive','hybrid6','adaptive6','no_context']:
            idx.queries.clear()
            for i,c in enumerate(cases):
                if name=='no_context' and not c['prior']:continue
                row=measure(idx,c,'adaptive' if name=='no_context' else name.rstrip('6'),6 if name.endswith('6') else 3,name!='no_context')
                f.write(json.dumps(dict(i=i,method=name,**row))+'\n');f.flush()
            print(name,flush=True)