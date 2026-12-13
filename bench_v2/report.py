import json,statistics
from pathlib import Path
root=Path(__file__).parent/'heldout1'
raw=json.loads((root/'raw.json').read_text())
lines=['|Method|R@3|MRR across returned list|Complete docs|Fact recall|ms|Chars|Probes|Conflict TP/FP|Correct abstain / false abstain|Reference hits / rows|','|---|---|---|---|---|---|---|---|---|---|---|']
for m in dict.fromkeys(r['method'] for r in raw):
    group=[r['metrics'] for r in raw if r['method']==m]
    values=[round(statistics.mean(x[k] for x in group if k in x),3) for k in ['r3','rr','complete','facts','ms','chars','extra']]
    lines.append('|'+ '|'.join(map(str,[m,*values,str(sum(x['conflict'] for i,x in enumerate(group) if i in (6,7)))+'/'+str(sum(x['conflict'] for i,x in enumerate(group) if i not in (6,7))),str(sum(x['abstain'] for x in group[11:]))+'/'+str(sum(x['abstain'] for x in group[:11])),str(sum(x['supported'] for x in group))+'/'+str(sum(x['claims'] for x in group))]))+'|')
    if m=='adaptive':
        print('gaps',[i for i,x in enumerate(group) if x['gap']], 'failures',[i for i,x in enumerate(group) if x.get('facts',1)<1])
for r in raw:
    a=r['answer']
    for x in a['rows']:
        c=a['citations'][x['source']-1]
        assert x['chunk']==c['id'] and x['quote'] in c['text']
print(*lines,sep='\n')
(root/'table.md').write_text('\n'.join(lines))
