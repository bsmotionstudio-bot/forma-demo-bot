from forma_core import profiles,pressure,risk,summarize,save_reports
from tempfile import TemporaryDirectory
from pathlib import Path
day='2026-12-19'
m=dict(date=day,a='A',b='B',score=[0,5])
p=profiles([m,dict(m,date='2026-12-17',a='B',b='A',score=[0,2])],m,lambda r:(r['a'],r['b']),lambda r:r['score'])
assert p['h2h']==[1,0,0] and p['teams'][0]['form'][0]['points']==3
assert not pressure({})
c=dict(score=[0,1],stats=dict(shots=[8,2],target=[4,0]))
assert pressure(c)['against'] and not pressure(dict(c,summaryState='score'))
b=dict(date=day,fixture=day,league='PL',home='A',away='B',stake=10000,od=2,side=0)
assert risk([b])['available']==65000
d=dict(updated=day,bets=[dict(b,closed=day,actual=2,ret=0)])
r=summarize(d)
assert r['drawdown']==.1 and r['account']['available']==67500 and not r['issues']
with TemporaryDirectory() as root:
    for _ in range(2):save_reports(r,Path(root))
    assert len(list(Path(root).glob('*.json')))==1
d['bets']*=2
assert summarize(d)['issues']

from forma_core import evidence
e=dict(ctx=dict(c,state='in'),pressure=pressure(c),profile=p,p=[.1,.2,.7])
assert evidence(e)['blocked']
assert not evidence(dict(e,p=[.7,.2,.1]))['blocked']
assert evidence(dict(e,pressure=None,ctx=dict(state='in',stats={'red':[0,1]})))['blocked']
assert not evidence(dict(e,pressure=None,ctx=dict(state='in')))['blocked']
assert r['groups']['Kurs ≥ 2,00']['net']==-10000
