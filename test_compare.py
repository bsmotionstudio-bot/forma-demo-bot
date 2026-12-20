from forma_compare import *
from bot import settle
from datetime import datetime
now=datetime.fromisoformat('2026-12-20T14:00:00+01:00')
p=[.65,.2,.15]
c=dict(state='pre',start='18:00',reference=dict(book='Test',odds=[2,3,3]))
e=dict(home='A',away='B',league='en.1',name='A – B',ctx=c,p=p,
       lab=dict(players=[],p=p,models=dict(Poisson=p,elo=p,dc=p)))
d=dict(events=[e],updated=now.isoformat())
lab={'rows':[]}
s={}
compare(d,lab,s,{},now,settle,True)
assert not any(s['wallets'].values())
for _ in range(2):compare(d,lab,s,{},now,settle)
assert lab=={'rows':[]} and [len(s['wallets'][k]) for k in 'BCDEF']==[1,0,1,1,1]
assert d['comparison']['bots']['B']['held']==1000
d['events']=[]
m=dict(date='2026-12-20',team1='A',team2='B',score=[0,1],confirmed=True)
for _ in range(2):compare(d,lab,s,{'en.1':[m]},now,settle)
assert len(s['errors']['D'])==1 and d['comparison']['bots']['F']['value']==99000
assert d['comparison']['bots']['A']['value']==100000
assert len(historic([dict(p=p,elo=p,dc=p,calibrated=p,actual=0)]))==3
assert 'C' in models(dict(e['lab'],models={'Poisson':p,'Presja':p}),'in')
print('Comparison OK')
