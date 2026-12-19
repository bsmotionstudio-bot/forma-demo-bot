from forma_learning import *
from tempfile import TemporaryDirectory
from copy import deepcopy
p=[.7,.2,.1]
assert not valid([.5,.4,.4])
assert apply(p,fit([(p,2)]*30))[0]<p[0]
assert valid(apply(p,fit([(p,1)]*500)))
records=[dict(date=date,league='L',team1='A',team2='B',p=p,actual=y) for date,y in [('2024-12-01',2),('2025-12-01',0)]]
assert historical(records)[1]==assess([(p,0)],fit([(p,2)]))
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    source=root/'test.gz'
    with gzip.open(source,'wt') as f:
        for row in records:print(json.dumps(row),file=f)
    key=['2026-12-18','L','A','B']
    event=dict(league='L',home='A',away='B',p=p,ctx=dict(state='in'),shadow094=[.6,.2,.2])
    entry=dict(match=key,data=event)
    (root/'2026-12-18.jsonl').write_text((json.dumps(entry)+'\n')*4)
    d=dict(updated='2026-12-19',forecasts=[dict(fixture=key[0],league='L',home='A',away='B',actual=2,p=p)]*2,bets=[dict(stake=10000)],events=[dict(event,ctx=dict(state='pre'))])
    old=deepcopy(d)
    result=learn(d,root,source)
    assert result==learn(d,root,source)
    assert result['live']['n']==result['pre']['n']==result['forward']['in']['n']==1
    assert result['live']['confidentMisses']==1 and result['forward']['in']['candidate']<result['forward']['in']['base']
    assert d['bets']==old['bets'] and d['forecasts']==old['forecasts'] and valid(d['events'][0]['shadow094'])
print('Learning OK')
