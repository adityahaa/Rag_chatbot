from pathlib import Path
from .cases import dataset
from .baseline import answer as old
from decisionlens.qa import answer
from decisionlens.documents import parse_document,chunk_documents
from decisionlens.retrieval import Index
import sys,json,time,random,csv,hashlib
root=Path(__file__).parent
split=sys.argv[1]
out=root/sys.argv[2];out.mkdir()
docs,cases=dataset(split)
assert len(set(c[0] for c in cases))==len(cases)
for q,ref,*_ in cases:
    for pair in ref.split(';') if ref else []:
        name,span=pair.split('=')
        assert span in docs[name]
(out/'freeze.json').write_text(json.dumps(dict(docs=docs,cases=cases,hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),root/'baseline.py',Path('decisionlens/qa.py'),Path('decisionlens/retrieval.py')]}),indent=1))
index=Index(chunk_documents([parse_document(k+'.txt',v.encode(),k.split('@')[0]) for k,v in docs.items()]))
configs={'old6':(old,'hybrid',6),'new6':(answer,'hybrid',6),'adaptive':(answer,'adaptive',3)}
answer(index,'warm up','adaptive')
rng=random.Random(23)
with (out/'raw.jsonl').open('x') as f,(out/'review.csv').open('x',newline='',encoding='utf-8-sig') as rev:
    w=csv.writer(rev);w.writerow(['id','prior','question','response','cited rows','correct?','all claims supported?','missing facts','notes'])
    scores={k:[] for k in configs}
    for i,(q,ref,*prior) in enumerate(cases):
        gold=[pair.split('=') for pair in ref.split(';')] if ref else []
        for j,name in enumerate(rng.sample(list(configs),len(configs))):
            fn,m,k=configs[name];index.queries.clear()
            t=time.perf_counter()
            prev=fn(index,prior[0],m,budget=k) if prior else None
            a=fn(index,q,m,previous=prev,budget=k)
            ms=1000*(time.perf_counter()-t)
            assert not a['warning']
            if split=='dev' and i==0 and name=='new6': assert 'Higher value: Lime.txt' in a['text']
            rows=[(r['doc'][:-4],r['quote']) for r in a['rows']]
            for r in a['rows']:
                c=a['citations'][r['source']-1]
                assert c['id']==r['chunk'] and r['quote'] in c['text']
            found=sum(any(x==d and v in y for x,y in rows) for d,v in gold)
            good=sum(any(x==d and v in y for d,v in gold) for x,y in rows)
            strict=int(found==len(gold) and good==len(rows))
            record=dict(i=i,id=f'{i}-{j}',name=name,ms=ms,strict=strict,found=found,total=len(gold),good=good,n=len(rows),answer=a)
            f.write(json.dumps(record)+'\n')
            w.writerow([record['id'],*([prior[0]] if prior else ['']),q,a['text'],json.dumps(rows),'','','',''])
            scores[name].append(record)
for name,g in scores.items():
    total=lambda k:sum(r[k] for r in g)
    abst=sum(not r['n'] for r in g)
    tp=sum(not r['n'] and not r['total'] for r in g)
    print(name,total('strict'),len(g),total('found'),total('total'),total('good'),total('n'),tp,abst,sum(not r['total'] for r in g),round(total('ms')/len(g),2))
    if split=='dev':print([r['i'] for r in g if not r['strict']])
