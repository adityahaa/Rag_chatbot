"""AI-authored, distinct groups. References are source names and required answer spans."""
DEV=({'Lime':'Depth: 12 m\nClosure: Friday','Ash':'Depth: 8 m\nClosure: Monday','Atlas':'Compass - Indicates magnetic north.'},[
('Which has higher depth, Lime or Ash?', 'Lime=12 m;Ash=8 m'),('Compare Lime and Ash depth','Lime=12 m;Ash=8 m'),('What is the Lime closure?','Lime=Friday'),('Lime depth waiver?', ''),('What does Atlas compass do?', 'Atlas=magnetic north'),('What is the Ash colour?', ''),('Which function indicates magnetic north?', 'Atlas=Compass'),('Which closure suits my schedule?', ''),('What about closure?', 'Ash=Monday','Ash depth')])
TEST=({'Falcon':'Range: 90 km\nBattery: 24 Wh\nWarranty: 18 months','Piper':'Range: 70 km\nBattery: 30 Wh\nWarranty: Not specified',
'Manual':'The filter requires cleaning every April. Replace the seal after 300 cycles.',
'Bulletin':'The filter requires cleaning every October. Inspect the casing weekly.',
'Harbor@1':'Departure: 07:40 UTC\nPlatform: 2','Harbor@2':'Departure: 08:05 UTC\nPlatform: 2',
'Ivory':'Cancellation: 48 hours before arrival\nBreakfast: included\nParking: EUR 15 daily',
'Onyx':'Cancellation: nonrefundable\nBreakfast: EUR 8\nParking: free',
'Grove':'The reading room closes at midnight. Visitors must carry photo identification.',
'Elm':'The reading room closes at sunset. Visitors may borrow three books.'},[
('What is Falcon battery?','Falcon=24 Wh'),('Compare Falcon and Piper range','Falcon=90 km;Piper=70 km'),
('Which has greater range, Falcon or Piper?','Falcon=90 km;Piper=70 km'),
('Compare Falcon and Piper warranty','Falcon=18 months'),('Piper warranty?', ''),
('Falcon battery replacement fee?', ''),('Compare battery and range across Falcon and Piper','Falcon=24 Wh;Falcon=90 km;Piper=30 Wh;Piper=70 km'),
('What about battery?', 'Piper=30 Wh','Piper range'),
('When does the Manual require seal replacement?','Manual=300 cycles'),('Compare filter cleaning across Manual and Bulletin','Manual=April;Bulletin=October'),
('How often is the casing inspected in Bulletin?', 'Bulletin=weekly'),('Bulletin cleaning solvent brand?', ''),
('Compare Harbor departure across versions','Harbor@1=07:40 UTC;Harbor@2=08:05 UTC'),
('Harbor platform?', 'Harbor@1=2;Harbor@2=2'),('Harbor departure delay compensation?', ''),
('Which departure works for my itinerary?', ''),('How much is Ivory parking?', 'Ivory=EUR 15 daily'),
('Compare cancellation across Ivory and Onyx','Ivory=48 hours;Onyx=nonrefundable'),
('What about breakfast?', 'Onyx=EUR 8','Onyx parking'),('Ivory cancellation exception policy?', ''),
('Compare parking and breakfast across Ivory and Onyx','Ivory=EUR 15 daily;Ivory=included;Onyx=free;Onyx=EUR 8'),
('Is Onyx my best choice?', ''),('When does the Grove reading room close?', 'Grove=midnight'),
('What must Grove visitors carry?', 'Grove=photo identification'),('How many books may Elm visitors borrow?', 'Elm=three books'),
('Compare reading room closing times for Grove and Elm','Grove=midnight;Elm=sunset'),('Elm overdue book fee?', ''),
('What is the Grove building address?', '')])
def dataset(split):
    import inspect,importlib
    source,questions=DEV if split=='dev' else TEST
    source=source.copy();questions=questions.copy()
    for group,keys in ([('textwrap',['dedent','fill','shorten'])] if split=='dev' else [('base64',['b64encode','b64decode','b32encode','b85decode']),('bisect',['bisect_left','bisect_right','insort_left','insort_right']),('glob',['glob','iglob','escape']),('fnmatch',['fnmatch','fnmatchcase','filter'])]):
        for i,key in enumerate(keys):
            first=' '.join(inspect.getdoc(getattr(importlib.import_module(group),key)).split()).split('. ')[0].strip('.')
            name=group+'@'+key
            source[name]=key+' - '+first+'.'
            if i%2 and group!='bisect':questions.append(('Which function '+first+'?',name+'='+key))
            else:questions.append(('What does '+group+'.'+key+' do?',name+'='+first))
    return source,questions