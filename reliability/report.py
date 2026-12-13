import json,sys,statistics
from pathlib import Path
base=Path(__file__).parent/sys.argv[1]
rows=[json.loads(l) for l in (base/'raw.jsonl').read_text().splitlines()]
cases=json.loads((base/'freeze.json').read_text())['cases']
assert len(rows)==3*len(cases)
table=['|Method|Strict passes|Fact spans|Relevant rows|Correct abstentions / abstentions|Absent caught|False refusals|Median ms|','|---|---|---|---|---|---|---|---|']
for m in ['old6','new6','adaptive']:
    g=[r for r in rows if r['name']==m]
    total=lambda key:sum(r[key] for r in g)
    tp=sum(not r['n'] and not r['total'] for r in g)
    abst=sum(not r['n'] for r in g)
    absent=sum(not r['total'] for r in g)
    table.append('|'+ '|'.join([m,str(total('strict'))+'/'+str(len(g)),str(total('found'))+'/'+str(total('total')),str(total('good'))+'/'+str(total('n')),f'{tp}/{abst}',f'{tp}/{absent}',str(abst-tp),str(round(statistics.median(r['ms'] for r in g),2))])+'|')
    if m=='new6':
        print([(r['i'],cases[r['i']][0][:32]) for r in g if not r['strict']])
print(*table,sep='\n')
(base/'results.md').write_text('\n'.join(table))
