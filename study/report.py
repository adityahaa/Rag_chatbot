import json,sys,random,statistics
from pathlib import Path
root=Path(__file__).parent
run=root/sys.argv[1]
cases=json.loads((root/'test.json').read_text())['cases']
groups={}
for l in (run/'raw.jsonl').read_text().splitlines():
    r=json.loads(l)
    groups.setdefault(r['method'],{})[r['i']]=r
assert len(groups)==8 and all(len(g)==(8 if k=='no_context' else 153) for k,g in groups.items())
rng=random.Random(20261214)
stats={}
def ratio(a,b):return round(a/b,4) if b else None
for name,g in groups.items():
    rows=list(g.values())
    d={key:round(statistics.mean(r[key] for r in rows if key in r),4) for key in ['r3','mrr','ndcg','complete','fact','correct','ms','chars','probes']}
    d['peakMiB']=max(r['peak'] for r in rows)
    d['p95ms']=round(sorted(r['ms'] for r in rows)[int(.95*len(rows))],2)
    d['citeP']=ratio(sum(r['good'] for r in rows),sum(len(r['rows']) for r in rows))
    d['citeR']=ratio(sum(r['found'] for r in rows),sum(r['n'] for r in rows))
    for label,flag,truth in [('abstain',lambda r:not r['rows'],lambda r:not r['n']),('conflict',lambda r:r['conflict'],lambda r:cases[r['i']]['conflict'])]:
        tp=sum(flag(r) and truth(r) for r in rows)
        d[label+'P']=ratio(tp,sum(flag(r) for r in rows))
        d[label+'R']=ratio(tp,sum(truth(r) for r in rows))
    stats[name]=d
diffs={}
for a,b in [('adaptive','hybrid'),('adaptive','rerank'),('rerank','hybrid'),('adaptive6','adaptive'),('hybrid6','hybrid'),('adaptive','no_context')]:
    for metric in ['complete','correct','fact']:
        v=[groups[a][i][metric]-r[metric] for i,r in groups[b].items() if metric in r]
        samples=sorted(sum(rng.choices(v,k=len(v)))/len(v) for _ in range(2000))
        diffs[a+' vs '+b+' '+metric]=[len(v),round(sum(v)/len(v),4),round(samples[49],4),round(samples[1949],4)]
(run/'paired.json').write_text(json.dumps(diffs,indent=1))
(run/'summary.json').write_text(json.dumps(stats,indent=1))
header=['method',*d]
table=[header,['---']*len(header)]+[[k,*v.values()] for k,v in stats.items()]
(run/'table.md').write_text('\n'.join('|'+ '|'.join(map(str,row))+'|' for row in table))
for k,v in stats.items():print(k,*list(v.values())[:7])
print(stats['adaptive'],diffs['adaptive vs hybrid complete'],diffs['adaptive vs no_context correct'])