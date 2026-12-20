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
