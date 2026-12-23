from datetime import datetime
from forma_round import resume,finish_round
from forma_core import summarize
from forma_lab import process
from forma_compare import compare
from bot import settle
now=datetime.fromisoformat('2026-12-20T15:00:00+01:00')
d,l,s=resume({'bets':[]},{},{},now)
assert 'ends' not in d and resume(d,l,s,now)[0] is d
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
d.update(updated='2026-12-22T15:00:00+01:00',events=[])
m=dict(date='2026-12-20',team1='A',team2='B',score=[1,0],confirmed=True)
process(d,l,{'en.1':[m]},datetime.fromisoformat(d['updated']),settle,True)
finish_round(d,l,True)
assert d['paused'] and not d['finished'] and summarize(d)['account']['cash']==1004000
print('Settlement during pause OK')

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
assert snapshot(.55)[0]["stake"]==10000 and not snapshot(.549) and not snapshot(age=3) and not snapshot(pressure=0)
assert not snapshot(paused=True) and not snapshot(prices={'Betclic':[4,3,1.2]})
print('LIVE fallback OK')

for prob,count in [(.40,1),(.399,0)]:
    example=dict(e,p=[prob,.31,.69-prob],ctx=c)
    sample=dict(updated=now.isoformat(),initial=1000000,round='test',bets=[],events=[example])
    state={}
    for _ in range(2):process(sample,state,{},now,settle)
    assert sample['lab']['trials']==count
    if count:
        assert state['rows'][0]['control'] and state['rows'][0]['stake']==10000
        assert sample['lab']['segments'][0]['n']==1

from forma_lab import calibration,stake37,stake38
item=dict(e,ctx=c,p=[.75,.15,.1],metrics={'models':{'elo':[.76,.14,.10]}})
sample=dict(updated=now.isoformat(),round='test',initial=1000000,events=[item],bets=[])
state={}
for _ in range(2):
    process(sample,state,{},now,settle)
    finish_round(sample,state,False)
assert not sample['finished'] and sample['todayCount']==1
r,=sample['bets']
assert r['stake']==20000 and stake37(dict(r,control=True))==10000
assert stake37(dict(r,p=[.60,.20,.20]))==15000
assert calibration([r],'3.8')==[]
assert calibration([dict(r,actual=2,ret=0)],'3.8')[0]['net']==-20000
print('Continuous demo OK')

from bot import world_history
strong=[.86,.08,.06]
best=dict(r,p=strong,edge=.075,odds=[1.25,8,12],phase='pre',players=[{},{}],
          models={k:strong for k in ('Poisson','elo','dc')},ctx=dict(weather={'wind':5},lineups={k:list(range(11)) for k in ('home','away')}))
assert stake38(best)==50000
for attr in [dict(phase='in'),dict(control=True),dict(ctx={}),dict(players=[{'reports':['injury']}]),dict(edge=.01),dict(book='FORMA LIVE · kurs modelowy')]:
    assert stake38(dict(best,**attr))<50000
assert len(world_history(b'Date,Home,Away,HG,AG\n20/12/2026,A,B,1,0\n21/12/2026,B,C,0,1','2026-12-21'))==1
print('Stake rules OK')
assert item['action']=='demo' and not sample['reasons'] and item['ticketAt']==r['at']
sample['updated']='2026-12-20T15:05:00+01:00'
finish_round(sample,state,False)
assert item['action']=='held' and not sample['reasons'] and len(sample['bets'])==1

# Repeat a scan at the old boundary, after midnight and in the following year.
from copy import deepcopy
old='football-48h-20261220'
prior=deepcopy(l['rows'])
ledger=dict(round=old,initial=1000000,started=now.isoformat(),bets=deepcopy(d['bets']),
            experimentStart='2026-12-21T23:45:00+01:00',ends='2026-12-24T23:45:00+01:00',
            finished=True,periods=[1],target=[20,50],period=3,nba={'bets':[{'stake':10000}]})
memory=dict(round=old,rows=deepcopy(prior))
other=dict(round=old,wallets={'B':[{'stake':10000}]})
for at in ['2026-12-24T23:45:00+01:00','2026-12-25T10:00:00+01:00','2027-01-03T10:00:00+01:00']:
    when=datetime.fromisoformat(at)
    before=len(memory['rows'])
    for _ in range(2):
        resume(ledger,memory,other,when)
        ledger.update(updated=at,events=[dict(e,ctx=dict(c,start='23:59'))])
        process(ledger,memory,{},when,settle,False)
        finish_round(ledger,memory,False)
        assert not ledger['finished'] and not ledger['paused']
        assert not {'ends','periods','period','target','experimentStart'} & ledger.keys()
        assert ledger['bets'][-1]['at']==at and ledger['bets'][-1]['version']=='3.8'
        assert ledger['todayCount']==1
    assert len(memory['rows'])==before+1
assert memory['rows'][:len(prior)]==prior and ledger['initial']==1000000
assert ledger['nba']['bets']==other['wallets']['B']==[{'stake':10000}]
print('Continuous simulation and migration OK')
