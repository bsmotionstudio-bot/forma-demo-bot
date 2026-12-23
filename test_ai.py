from tempfile import TemporaryDirectory
from forma_ai import *
from bot import norm
from forma_lab import strategy
assert norm('Inverness C')==norm('Inverness Caledonian Thistle')
assert norm('Olympiakos')==norm('Olympiacos')
assert norm('Morton')==norm('Greenock Morton')
def examples(start,n,y=0,od=2):
    return [dict(at=i,raw=[.7,.3],side=0,y=y,od=od,threshold=.4) for i in range(start,start+n)]
for result,price in [(0,2),(1,2),(0,None)]:
    m={};r=examples(1,100)
    learn(m,r[:99],100)
    assert 'candidate' not in m
    learn(m,r,101)
    assert m['candidate']==1.2
    learn(m,r+examples(101,50,result,price),160)
    assert m['validation']==49 and m['power']==1
    learn(m,r+examples(102,50,result,price),161)
    assert (m['power']==1.2)==(result==0 and bool(price))
    if not price:assert 'candidate' in m
    if result:assert not m['log'][0]['accepted']
for s in SPORTS:
    configure(dict(models={s+'/pre':dict(power=.8)}))
    e=dict(p=[.8,.2]);apply(s,'pre',e)
    assert e['p'][0]<.8 and abs(sum(e['p'])-1)<1e-8
    apply(s,'in',e);assert e['p']==[.8,.2]
configure({})
b=dict(stake=10000,ret=0,phase='pre',book='Test',edge=-.1)
assert strategy([b]*20,'pre','Test',True) and not strategy([b]*20,'pre','Test',False)
with TemporaryDirectory() as folder:
    root=Path(folder);at='2026-12-22T23:10:00+00:00'
    d=dict(bets=[dict(b,at=at,settledAt=at,p=[.8,.2],side=0,actual=1),
                 dict(b,at=at,settledAt=at,book='kurs modelowy',ret=12000)])
    for i in range(2):
        a=report(d,{}, {},{},dt(at),root)
        assert a['total']['net']==-8000 and a['total']['drawdown']==10000
        assert a['days']['2026-12-23']['total']['n']==2
        assert a['category']['Kontrolna']['net']==-10000
        assert len(list((root/'reports'/'ai').glob('*.json')))==2
print('AI OK')
