import json
from datetime import datetime
from bot import settle
from forma_lab import *
now=datetime.fromisoformat('2026-12-20T14:00:00+01:00')
c=dict(home='A',away='B',state='pre',start='18:00',reference=dict(book='Test',odds=[2,3,3]))
e=dict(name='A – B',home='A',away='B',league='en.1',ctx=c,p=[.6,.2,.2],profile=dict(teams=[None,None]))
d=dict(updated=now.isoformat(),events=[e],bets=[])
s={}
for _ in range(3):process(d,s,{},now,settle)
assert len(s['rows'])==1 and d['lab']['account']['held']==1000 and not d['bets']
d['events']=[]
m=dict(date='2026-12-20',team1='A',team2='B',score=[0,1])
process(d,s,{'en.1':[m]},now,settle)
assert 'actual' not in s['rows'][0]
m['confirmed']=True
for _ in range(2):process(d,s,{'en.1':[m]},now,settle)
assert d['lab']['account']['value']==99000 and d['lab']['failed'][0]['legs'][0]['actual']==2
assert d['lab']['stats']['pre']['Poisson']['n']==1
assert strategy(s['rows']*20,'pre','ESPN · Test')
assert not strategy(s['rows']*19,'pre','ESPN · Test')
assert not wallet([dict(stake=5000)]*4)['free']
d['events']=[e]
for pause in [True,False]:
 if not pause:c.pop('reference')
 process(d,{}, {},now,settle,pause)
 assert d['lab']['trials']==0
hist={}
for n in (0,5,10,15):
 w=windows(dict(eventId='x',minute=10+n,observed=now.replace(minute=n).isoformat(),stats={'shots':[n,0]}),hist)
assert set(w)=={'5','10','15'} and w['10']['delta']['shots']==[10,0]
assert quote(dict(ctx=dict(c,state='in',reference={'book':'z','odds':[2,3,4]})),now)==(None,None)
row=dict(models=dict(Poisson=[.4,.4,.2],elo=[.8,.1,.1]),phase='pre',actual=0)
assert not training([row]*99)['pre']['elo']['weight']
assert training([row]*100)['pre']['elo']['weight']>0
print('Lab OK')

s={};c.update(state='in',eventId='x',minute=30,stats={'target':[2,0],'shots':[4,1]},observed=now.isoformat())
e.update(pressure={'index':.3},prices={'Betclic':[2,3,3]},quoted=now.isoformat())
process(d,s,{},now,settle)
assert d['lab']['trials']==0
later=now.replace(minute=5)
c.update(minute=35,observed=later.isoformat(),stats={'target':[3,0],'shots':[5,1]})
d['updated']=later.isoformat()
process(d,s,{},later,settle)
assert d['lab']['trials']==0
e['quoted']=later.isoformat()
for _ in range(2):process(d,s,{},later,settle)
assert d['lab']['trials']==1 and d['lab']['samples']==1
d['events']=[]
process(d,s,{'en.1':[m]},later,settle)
assert d['lab']['stats']['in']['Poisson']['n']==1 and d['lab']['account']['value']==99000
