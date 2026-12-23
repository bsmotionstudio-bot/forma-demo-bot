from forma_cs2 import scan,prices,settle,PL
from datetime import datetime,timedelta
from copy import deepcopy
t=datetime(2026,12,23,9,tzinfo=PL)
m=dict(slug='a-vs-b',id='m',teamA=dict(name='A',id='11'),teamB=dict(name='B',id='12'),scheduledStartAt=(t+timedelta(hours=1)).isoformat(),displayState='upcoming',availableBrandCount=3)
def selection(i):
    return dict(outcomeKey=['team_a','team_b'][i],quotes=[dict(bookmakerBrandId=j,bookmakerMarketId=j,bookmakerName='Book'+str(j),isActive=True,decimalOdds=o[i],observedAt=t.isoformat()) for j,o in enumerate([(1.65,2.25),(1.6,2.3),(1.61,2.25)])])
market=dict(marketType='match_winner',period='regulation',lines=[dict(selections=[selection(0),selection(1)])])
detail=dict(generatedAt=t.isoformat(),match=m,sections=[dict(key='match',markets=[market])])
def mock(path=''):
    if not path:return dict(generatedAt=t.isoformat(),sections=[dict(matches=[m])])
    return detail
def tick(old={},cash=10000,paused=False):return scan(old,cash,paused,mock,lambda:t)
out=tick()
ticket,=out['bets']
assert ticket['side']==0 and ticket['od']==1.65 and ticket['stake']==10000
assert tick(out)['bets']==out['bets'] and not tick(cash=0)['bets'] and not tick(paused=True)['bets']
assert not prices(detail,t+timedelta(minutes=16))
market['mapNumber']=1
assert not tick()['bets']
market['mapNumber']=None
m['displayState']='live'
assert not tick()['bets']
m.update(displayState='completed',result=dict(confirmation='provisional',teamAScore=2,teamBScore=0,winnerSide='team_a'))
assert 'ret' not in tick(out)['bets'][0]
m['result']['confirmation']='confirmed'
assert tick(out)['bets'][0]['ret']==16500
assert tick(out)['bets'][0]['settledAt']==t.isoformat()
print('CS2 checks passed')
def timed(path=''):
    data=mock(path)
    return dict(data,generatedAt=(t+timedelta(milliseconds=500)).isoformat())
scan({},0,False,timed,lambda:t)
try:scan({},0,False,timed,lambda:t+timedelta(hours=1))
except ValueError:pass
else:raise AssertionError('stale feed')
m.update(displayState='upcoming',result=None)
market['lines'][0]['selections'][0]['quotes'][0]['decimalOdds']=1.63
again=tick(out)
assert again['bets']==out['bets'] and again['tracks']['m']['last']==1.63 and again['tracks']['m']['changes']==1
