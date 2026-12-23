from forma_nba import *
now=datetime(2026,12,23,8,tzinfo=PL)
def event(i,done=True):
    date=now-timedelta(days=i) if done else now+timedelta(hours=17)
    return dict(id=str(i),date=date.isoformat(),competitions=[dict(
        competitors=[dict(homeAway=k,team=dict(id=str(j),displayName=k),score=score)
                     for j,k,score in [(1,'away',100),(2,'home',110)]],
        status=dict(type=dict(state='post' if done else 'pre',completed=done,name='STATUS_FINAL' if done else 'STATUS_SCHEDULED')),
        odds=[dict(provider=dict(name='Test'),moneyline=dict(home=dict(close=dict(odds='-150')),away=dict(close=dict(odds='+130'))))])])
def mock(path):
    if path=='injuries':return dict(injuries=[dict(id='2',injuries=[])])
    if path.startswith('summary'):return {}
    return dict(events=[event(i) for i in range(1,11)]+([event(0,False)] if path.endswith('20261223') else []))
tick=lambda:now
d=scan({},False,mock,tick)
b,=d['bets']
assert b['teams']==['home','away'] and b['side']==0 and b['stake']==10000 and b['od']==1.66667
assert stamp(b['kick']).day==24 and d['account']['held']==10000
assert scan(d,False,mock,tick)['bets']==[b]
assert not scan({},True,mock,tick)['bets']
m=d['events'][0]
assert decide(dict(m,odds=None),[],now,False).startswith('Brak kursu')
assert decide(dict(m,p=[.54,.46],state='in',status='STATUS_IN_PROGRESS'),[],now,False)=='Poniżej progu'
assert not scan({},False,lambda path:{},tick)['bets']
assert prices([dict(provider=dict(name='a'),homeTeamOdds=dict(moneyLine=-110),awayTeamOdds=dict(moneyLine=-110))])[0]=='a'
settle(b,dict(m,status='STATUS_FINAL',complete=True,score=[100,100]))
assert 'ret' not in b
settle(b,dict(m,status='STATUS_FINAL',complete=True,score=[111,109]))
assert b['ret']==16667
settle(b,dict(m,status='STATUS_FINAL',complete=True,score=[100,111]))
assert b['ret']==16667
print('NBA OK')

calls=[]
scan(d,False,lambda path:calls.append(path) or mock(path),tick)
assert len(calls)==4 and len(d['history'])==28
