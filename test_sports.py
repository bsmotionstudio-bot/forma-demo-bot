from forma_sports import *
t=datetime(2026,12,23,9,tzinfo=PL)
def state():
    return dict(history={str(i):[(t-timedelta(days=i+1)).isoformat(),'nhl:1','nhl:2',4,0] for i in range(10)})
def team(i):
    return dict(homeAway='home' if i==1 else 'away',id=i,team=dict(displayName=str(i)),score='0')
a,b=team(1),team(2)
status=dict(name='STATUS_SCHEDULED',state='pre',completed=False)
o=dict(provider=dict(name='Demo'),homeTeamOdds=dict(moneyLine=-150),awayTeamOdds=dict(moneyLine=130))
c=dict(status=dict(type=status),competitors=[b,a],id=99,odds=[o],date=(t+timedelta(hours=2)).isoformat())
def mock(url):return dict(events=[dict(name='Test',competitions=[c])])
def test(s,old={},free=10000,now=t):
    return scan('nhl',s,old,free,False,mock,lambda:now)
s=state()
out=test(s)
assert len(out['bets'])==1 and out['bets'][0]['side']==0
assert test(s,out)['bets']==out['bets']
assert not test(state(),free=0)['bets']
c['odds']=[]
no=state()
assert test(no)['predicted']==1
a.update(score='3',winner=True)
status.update(name='STATUS_FINAL',state='post',completed=True)
result=test(s,out,now=t+timedelta(hours=6))
assert result['bets'][0]['ret']==16667 and result['stats']['bet']['hits']==1
assert test(no,now=t+timedelta(hours=6))['stats']['noBet']['hits']==1
assert test(s,result,now=t+timedelta(hours=7))['bets']==result['bets']
# Brak meczu w następnym skanie, wynik trafił do prognoz wcześniej niż do osobnej serii.
recovered=scan('nhl',deepcopy(s),out,0,False,lambda url:{'events':[]},lambda:t+timedelta(hours=7))
assert recovered['bets'][0]['ret']==16667
assert recovered['bets'][0]['settledAt']==result['bets'][0]['settledAt']
for x in [a,b]:
    x['athlete']=x['team']
    x['linescores']=[dict(winner=x==a)]*2
assert espn('wta',dict(name='Example'),c)['score']==[2,0]
status.update(name='STATUS_RETIRED')
assert espn('atp',dict(name='Example'),c)['void']
r=dict(match_id=1,radiant_team_id=12,dire_team_id=23,radiant_name='A',dire_name='B',radiant_win=False,start_time=t.timestamp(),duration=1810)
assert dota(r,False)['actual']==1
assert not dota(dict(r,match_id=0),False)
print('Multi sports tests OK')
assert backtest(state()['history'])['count']==2
assert backtest({k:[t.isoformat(),*v[1:]] for k,v in state()['history'].items()})['count']==0
