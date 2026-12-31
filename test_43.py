from datetime import timedelta
from tempfile import TemporaryDirectory
from forma43 import *
from bot import reference_odds
from forma_cs2 import scan, settle
t=dt('2026-12-31T18:00:00+01:00')
b=dict(id='a',at=t.isoformat(),quoted=t.isoformat(),p=[.8,.2],side=0,teams=['A','B'],
       phase='pre',od=1.30,book='Betclic',stake=UNIT)
assert classify('football',b)==['base','value','70','80','betclic']
assert classify('nba',dict(b,od=1.21))==['base']
assert classify('football',dict(b,book='FORMA LIVE · kurs modelowy'))==['model']
assert not classify('nba',dict(b,quoted=(t-timedelta(minutes=16)).isoformat()))
assert not classify('nba',dict(b,quoted=(t+timedelta(seconds=1)).isoformat()))
assert not classify('nba',dict(b,od=float('nan')))
with TemporaryDirectory() as tmp:
    path=Path(tmp)/'trial.json'
    d={'trial40':{'test':1},'trial42':{'closed':True}}
    state=begin(d,t,path)
    state['bets']=[b,dict(b,id='model',book='FORMA LIVE · kurs modelowy'),dict(b,id='old',at=(t-timedelta(seconds=1)).isoformat())]
    finish(state,d,t,[],path)
    assert d['trial43']['accounts']['base']['held']==UNIT
    state=begin(d,t,path)
    state['bets'][0].update(ret=13000,settledAt=(t+timedelta(minutes=2)).isoformat())
    state['bets'][1].update(ret=UNIT,settledAt=t.isoformat(),void=True)
    assert update(state,t+timedelta(minutes=1),[])['accounts']['80']['open']==1
    for n in (2,3):
        a=update(state,t+timedelta(minutes=n),[])['accounts']
        assert a['80']['net']==3000 and a['80']['free']==1003000 and a['90']['count']==0
        assert a['model']['void']==1 and a['base']['count']==1
    assert d['trial40']=={'test':1} and d['trial42']=={'closed':True}
state=dict(start=t.isoformat(),rows=[],bets=[dict(b,id=str(i)) for i in range(101)],scans=0,maxGap=0)
assert update(state,t,[])['accounts']['80']['free']==0
assert state['rows'][-1]['levels']==[]
o=dict(provider={'name':'Book'},homeTeamOdds={'moneyLine':120},drawOdds={'moneyLine':200},awayTeamOdds={'moneyLine':260})
assert reference_odds({'odds':[o]})['odds']==[2.2,3,3.6]
assert not reference_odds({'odds':[dict(o,isLive=True)]})
m=dict(id='a',teamA={'id':2},teamB={'id':1},result=dict(confirmation='confirmed',teamAScore=0,teamBScore=2,winnerSide='team_b'))
ticket=dict(b,ids=[1,2],kick=t.isoformat())
settle(ticket,dict(m,teamB={'id':3}),t)
assert 'ret' not in ticket
def read(path=''):
    return dict(generatedAt=(t+timedelta(hours=1)).isoformat(),sections=[dict(matches=[m] if path else [])],
                pagination={'past':{'nextCursor':None if path else 'next'}})
result=scan(dict(bets=[ticket],noPage=True),0,True,read,lambda:t+timedelta(hours=1))
assert result['bets'][0]['ret']==13000 and result['bets'][0]['result']==[2,0]
print('FORMA 4.3 OK')
from betclic_public import parse,match
row=['/pilka-nozna-sfootball/liga-c123/a-b-m123','A - B','21:00',['A1,78','Remis 3,27','B3,68']]
feed=parse([row,row],t)
assert len(feed)==1 and feed[0]['odds']==[1.78,3.27,3.68]
assert not parse([[*row[:3],['B1,78','Remis 3,27','A3,68']]],t)
ctx={('A','B'):dict(start='21:00',state='pre',home='A',away='B')}
assert len(list(match(feed,{'en':ctx},str)))==1
assert not list(match(feed,{'en':ctx,'es':ctx},str))
assert not parse([row],t+timedelta(hours=3))
