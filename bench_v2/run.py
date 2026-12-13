"""Run from project root with python -m bench_v2.run dev or test."""
import sys,json,time,hashlib,statistics,re
from pathlib import Path
from importlib.metadata import distribution
from decisionlens.documents import parse_document,chunk_documents
from decisionlens.retrieval import Index
from decisionlens.qa import answer
root=Path(__file__).parent
split=sys.argv[1]
assert split in ('dev','test')
docs=[]
def add(name,group,body):
    docs.append(parse_document(name+'.txt',body.encode(),group))
if split=='dev':
    add('disk','Disk','Colour: Amber\nRadius: 42 km')
    add('ring','Ring','Colour: Blue')
    cases=[('Colour',{'disk':'Amber','ring':'Blue'}),('Altitude',{}),('Disk radius',{'disk':'42 km'})]
else:
    for name,ver in [('fastapi','0.115.6'),('pypdf','5.1.0')]:
        dist=distribution(name)
        assert dist.version==ver
        path=next(p for p in dist.files if p.name=='LICENSE' and '.dist-info' in str(p))
        body=path.locate().read_text(encoding='utf8')
        add(name,name,'\n\n'.join(' '.join(x.split()) for x in re.split(r'\n\n|\n(?=\* )',body)))
    for i,(group,delay,zone) in enumerate([('River','6 h','West'),('River','9 h','West'),('Cloud','4 h','East'),('Brook','3 h','North'),('Lake','7 h','South')]):
        add('note'+str(i),group,'Delay: '+delay+'\nZone: '+zone+('\nQuota: 40' if i==2 else ''))
    cases=[
    ('FastAPI copyright',{'fastapi':'2018'}),
    ('pypdf binary form',{'pypdf':'must reproduce'}),
    ('pypdf endorse products',{'pypdf':'prior written permission'}),
    ('FastAPI sell copies',{'fastapi':'sell copies'}),
    ('Compare warranty',{'fastapi':'WITHOUT WARRANTY','pypdf':'IMPLIED WARRANTIES'}),
    ('Which copyright notices must be retained?',{'fastapi':'above copyright','pypdf':'retain the above'}),
    ('River delay',{'note0':'6 h','note1':'9 h'}),
    ('Compare zone and delay',{'note'+str(i):x for i,x in enumerate(['6 h|West','9 h|West','4 h|East','3 h|North','7 h|South'])}),
    ('Cloud and Lake quota',{'note2':'40'}),
    ('Which zone has the shortest delay?',{'note3':'North|3 h'}),
    ('Compare Brook and Cloud zone',{'note2':'East','note3':'North'}),
    ('River quota',{}),('FastAPI expiration date',{}),('Satellite bandwidth',{})]
manifest=dict(cases=cases,docs={d['name']:d['sha256'] for d in docs},code={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),*Path('decisionlens').glob('*.py')]})
out=root/sys.argv[2]
out.mkdir()
(out/'freeze.json').write_text(json.dumps(manifest,indent=2))
idx=Index(chunk_documents(docs))
methods=['semantic','keyword','hybrid','rerank','adaptive']
results=[]
answer(idx,'warmup','rerank')
for method in methods:
    idx.queries.clear()
    for j,(q,refs) in enumerate(cases):
        a=answer(idx,q,method)
        assert not a['warning'],a['warning']
        hits=[Path(c['name']).stem for c in a['citations']]
        gold=set(refs)
        rows=a['rows']
        found={(Path(r['doc']).stem,r['quote'].lower()) for r in rows}
        facts=[(k,t.lower()) for k,v in refs.items() for t in v.split('|')]
        correct=[any(k==d and t in line for d,line in found) for k,t in facts]
        relevant=sum(any(k==d and t in line for k,t in facts) for d,line in found)
        metrics=dict(ms=a['retrieval_ms'],chars=sum(len(c['text']) for c in a['citations']),extra=a['probes'],abstain=not rows,conflict=any(r['difference'] for r in rows),gap=bool(a['gaps']),claims=len(found),supported=relevant)
        if gold:
            metrics.update(r3=len(gold.intersection(hits[:3]))/len(gold),rr=next((1/i for i,h in enumerate(hits,1) if h in gold),0),complete=gold.issubset(hits),facts=sum(correct)/len(correct))
        results.append(dict(method=method,j=j,metrics=metrics,answer=a))
    (out/'raw.json').write_text(json.dumps(results,indent=1))
    group=[r['metrics'] for r in results if r['method']==method]
    print(method,{k:round(statistics.mean(x[k] for x in group if k in x),3) for k in ['r3','rr','complete','facts','ms','chars','extra']},flush=True)
