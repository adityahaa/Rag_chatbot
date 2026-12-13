"""Generate once. Source text from the installed CPython standard library."""
import json,sys,inspect,importlib,re,hashlib
from pathlib import Path
root=Path(__file__).parent
for split,modules in [('dev',{'random':6}),('test',{'math':27,'os':26,'itertools':13,'time':12,'re':12,'shutil':15,'calendar':10})]:
    
    docs={};cases=[];seen=set()
    def add(q,gold,kind,prior='',conflict=False):
        if any(x['q'].lower()==q.lower() for x in cases):return
        cases.append(dict(q=q,gold=gold,kind=kind,prior=prior,conflict=conflict))
    for mod,n in modules.items():
        m=importlib.import_module(mod)
        count=0
        for k in sorted(vars(m)):
            f=getattr(m,k)
            if k.startswith('_') or not callable(f) or getattr(f,'__module__','') not in (mod,'nt','posix','re','_sre') or not f.__doc__:continue
            text=' '.join(inspect.getdoc(f).split())
            first=text.split('. ')[0].strip('.')
            if len(first)<18 or len(first)>220 or first.lower() in seen: continue
            seen.add(first.lower())
            key=mod+'.'+k
            docs[key]=[mod,k+' - '+text[:800]]
            # Named lookup with exact first-clause reference, or inverse lookup with a withheld identifier.
            if count%2 and not re.search(r'\b'+re.escape(k)+r'\b',first,re.I):
                add('Which library callable documents this behavior? '+first+'?',{key:k+' -'},'inverse')
            else:add('What does '+key+' do?',{key:first},'factual')
            count+=1
            if count==n:break
        print(mod,count)
    if split=='test':
        for group,attributes in {
        'Relay':['Retries','Timeout','Encryption','Queue','Protocol','Region','Retention','Throughput','Owner','Window'],
        'Depot':['Capacity','Inspection','Lead time','Temperature','Insurance','Packaging','Carrier','Cutoff','Warranty','Returns'],
        'Campus':['Attendance','Credits','Grading','Deadline','Scholarship','Tuition','Eligibility','Duration','Placement','Accommodation'],
        'Transit':['Fare','Frequency','Transfer','Baggage','Accessibility','Departure','Refund','Reservation','Route','Distance']}.items():
            values={'Relay':['5','20 seconds','AES','FIFO','HTTPS','Dublin','7 days','30 Mbps','Ops','Sunday'],
            'Depot':['80 pallets','weekly','4 days','12 C','included','cartons','Swift','noon','90 days','14 days'],
            'Campus':['75 percent','30','pass fail','May 5','merit','500 EUR','graduates','12 months','optional','shared'],
            'Transit':['4 EUR','15 minutes','included','2 bags','ramp','08:00','half','required','R4','25 km']}[group]
            for i,(attr,val) in enumerate(zip(attributes,values)):
                key=group+str(i)
                docs[key]=[group,attr+': '+val]
                if i==0:
                    alt=key+'b'; other={'Relay':'3','Depot':'60 pallets','Campus':'80 percent','Transit':'6 EUR'}[group]
                    docs[alt]=[group,attr+': '+other]
                    add('Compare '+group+' '+attr+' across versions',{key:val,alt:other},'conflict',conflict=True)
                elif i in (1,2):add('What about '+attr+'?',{key:val},'follow','What is '+group+' '+attributes[0]+'?')
                elif i==3:add('Compare '+group+' '+attr+' and '+attributes[4],{key:val,group+'4':values[4]},'multi')
                elif i==4:add('What is the '+group+' '+attr+' appeal procedure?',{},'unanswerable')
                elif i==5:add('Which '+group+' '+attr+' applies to my particular situation?',{},'ambiguous')
                elif i==6:add('What is the '+group+' carbon footprint?',{},'unanswerable')
                elif i==7:add('Compare '+group+' '+', '.join(attributes[1:6]),{group+str(j):values[j] for j in range(1,6)},'comparison')
                else:add('What is the '+group+' '+attr+'?',{key:val},'numeric' if re.search(r'\d',val) else 'factual')
    from collections import Counter
    print([k for k,v in Counter(c['q'] for c in cases).items() if v>1])
    assert len(set(c['q'].lower() for c in cases))==len(cases)
    print(split,len(cases))
    with (root/(split+'.json')).open('x',encoding='utf8') as out:json.dump(dict(version=sys.version,docs=docs,cases=cases),out,indent=1)