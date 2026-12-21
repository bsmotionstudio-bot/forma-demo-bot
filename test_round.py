from tempfile import TemporaryDirectory
from datetime import datetime
from forma_round import reset,finish_round,Path
from forma_core import summarize
from forma_lab import process
from forma_compare import compare
from bot import settle
now=datetime.fromisoformat('2026-12-20T15:00:00+01:00')
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    (root/'memory').mkdir()
    previous=root/'memory/facts-2026-12-19.jsonl'
    previous.touch()
    d,l,s=reset({'bets':[{}]},{},{},now,root)
    assert not previous.exists() and not d['bets']
    assert d['ends']=='2026-12-22T15:00:00+01:00'
    assert reset(d,l,s,now,root)[0] is d
c=dict(home='A',away='B',state='pre',start='18:00',reference=dict(book='Test',odds=[1.4,4,8]))
e=dict(name='A – B',home='A',away='B',league='en.1',ctx=c,p=[.75,.15,.1],profile=dict(teams=[None,None]),action='skip',reason='Pauza')
d.update(updated=now.isoformat(),events=[e])
for _ in range(2):
    process(d,l,{},now,settle)
    finish_round(d,l,False)
    compare(d,l,s,{},now,settle)
    assert len(d['bets'])==1 and d['bets'][0]['stake']==10000
    assert summarize(d)['account']['available']==990000
    assert d['comparison']['bots']['A']['held']==10000
d.update(updated=d['ends'],events=[])
m=dict(date='2026-12-20',team1='A',team2='B',score=[1,0],confirmed=True)
process(d,l,{'en.1':[m]},datetime.fromisoformat(d['ends']),settle,True)
finish_round(d,l,True)
assert d['finished'] and summarize(d)['account']['cash']==1004000
print('48h OK')

def snapshot(prob=.75,age=0,pressure=2,paused=False,prices=None):
    ctx=dict(state='in',home='A',away='B',eventId='X',minute=52,start='14:00',
             observed=now.replace(minute=0).isoformat(),score=[0,1],stats={'shots':[4,11],'target':[2,3]})
    item=dict(e,ctx=ctx,p=[.1,.9-prob,prob],pressure={'direction':pressure,'index':-.21},prices=prices or {})
    trial=dict(updated=now.isoformat(),initial=1000000,round='test',bets=[],events=[item])
    state={}
    for _ in range(2):process(trial,state,{},now.replace(minute=age),settle,paused)
    return trial['lab']['tickets']
ticket,=snapshot()
assert ticket['od']==1.333 and ticket['stake']==10000 and 'modelowy' in ticket['book']
assert snapshot(.55)[0]["stake"]==5000 and not snapshot(.549) and not snapshot(age=3) and not snapshot(pressure=0)
assert not snapshot(paused=True) and not snapshot(prices={'Betclic':[4,3,1.2]})
print('LIVE fallback OK')

for prob,count in [(.40,1),(.399,0)]:
    example=dict(e,p=[prob,.31,.69-prob],ctx=c)
    sample=dict(updated=now.isoformat(),initial=1000000,round='test',bets=[],events=[example])
    state={}
    for _ in range(2):process(sample,state,{},now,settle)
    assert sample['lab']['trials']==count
    if count:
        assert state['rows'][0]['control'] and state['rows'][0]['stake']==1000
        assert sample['lab']['segments'][0]['n']==1

from forma_round import activate
from forma_lab import calibration,stake37
gate=dict(updated=now.isoformat(),bets=[])
for league,home,away in [('en.1','Chelsea','Aston Villa'),('es.1','Athletic Club','Real Betis'),('pt.1','Rio Ave','Benfica')]:
    assert not activate(gate)
    gate['bets'].append(dict(league=league,home=home,away=away,fixture='2026-12-21',actual=2,ret=0))
assert activate(gate)
gate['updated']='2026-12-23T12:00:00+01:00'
assert activate(gate) and gate['continuousFrom']==now.isoformat()
item=dict(e,ctx=c,p=[.75,.15,.1],metrics={'models':{'elo':[.76,.14,.10]}})
sample=dict(updated=now.isoformat(),round='test',initial=1000000,continuousFrom=now.isoformat(),events=[item],bets=[],ends='2026-12-19')
state={}
for _ in range(2):
    process(sample,state,{},now,settle)
    finish_round(sample,state,False)
assert not sample['finished'] and sample['todayCount']==1
r,=sample['bets']
assert r['stake']==20000 and stake37(dict(r,control=True))==10000
assert stake37(dict(r,p=[.60,.20,.20]))==15000
assert calibration([r])==[]
assert calibration([dict(r,actual=2,ret=0)])[0]['net']==-20000
print('Continuous demo OK')
