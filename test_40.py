from forma40 import accounts,budget,evaluate,dt,timedelta
from forma_cs2 import scan
start=dt('2026-12-28T12:00:00+01:00')
def row(i,**kw):
    return dict(id=str(i),at=(start+timedelta(days=i)).isoformat(),p=[.60,.40],side=0,
                stake=10000,od=2,edge=.2,book='Betclic',**kw)
d=dict(initial=1000000,trial40=dict(start=start.isoformat()),bets=[row(-1,ret=0),row(0,ret=20000),
       row(1,control=True),row(2,diagnostic=True,ret=10000,void=True),row(14,ret=0)])
d['bets'].append(dict(row(3,ret=20000),book='FORMA LIVE · kurs modelowy'))
t=evaluate(d,start+timedelta(days=15))
assert len(t['days'])==14 and sum(t['days'])==4 and t['market']['n']==1 and t['market']['net']==10000
assert t['high']['count']==3 and t['low']['count']==0 and t['pools']['Modelowa']['n']==1
assert sum(x['free'] for x in accounts(d).values())==990000
assert budget(d,'nba')([],row(0,control=True))==390000
assert budget(d,'nba')([],row(0))==340000
b=dict(row(0),slug='test',ids=['a','b'],teams=['A','B'],kick=start.isoformat())
m=dict(id='0',teamA=dict(id='a'),teamB=dict(id='b'),scheduledStartAt=b['kick'])
now=start+timedelta(hours=7)
def mock(path=''):
    if not path:return dict(generatedAt=now.isoformat(),sections=[dict(matches=[m])])
    return dict(match=dict(m,result=dict(confirmation='confirmed',teamAScore=2,teamBScore=0,winnerSide='team_a')))
def result():
    return scan(dict(bets=[b]),budget(d,'cs2'),True,mock,lambda:now)['bets'][0]
assert result()['ret']==20000
m['teamB']['id']='other'
assert 'ret' not in result()
print('FORMA 4.0 OK')
