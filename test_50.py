from tempfile import TemporaryDirectory
from copy import deepcopy
from forma50 import *

t=dt('2026-12-31T18:00:00+01:00')
def pick(i,p=.92,od=1.6,**kw):
    return dict(dict(id=str(i),at=t.isoformat(),quoted=t.isoformat(),kick=dt_from(t,1).isoformat(),
        phase='pre',teams=['A'+str(i),'B'+str(i)],ids=[str(i),'opp'+str(i)],book='DraftKings',
        side=0,p=[p,1-p],od=od,stake=UNIT),**kw)

assert payout(UNIT,[2])==17600 and payout(UNIT,[2,2])==35200
assert payout(UNIT,[30])==237600
assert payout(UNIT,[1.6])==14080
with TemporaryDirectory() as tmp:
    path=Path(tmp)/'state'
    d={'trial40':{'active':True},'trial43':{'scans':42}}
    state=begin(d,t,path)
    state['nba']={'bets':[pick(1),pick(2),pick(3,phase='in'),pick(4,book='FORMA LIVE · kurs modelowy'),
        pick(5,quoted=dt_from(t,-1).isoformat()),pick(6,at=dt_from(t,-2).isoformat()),pick(7,p=.72,od=1.2)]}
    finish(state,d,{},t+timedelta(seconds=30),[],path)
    out=d['trial50'];a=out['accounts']
    assert len(out['rows'])==4 and set(a)==set(KEYS)
    assert a['A']['count']==4 and a['B']['count']==4 and a['C']['count']==3 and a['D']['count']==3
    assert a['F']['count']==a['E']['count']==a['J']['count']==3 and a['H']['held']==90000
    assert a['I']['count']==1 and a['G']['count']==1
    state=begin(d,t,path)
    bets=state['nba']['bets']
    for i,ret in enumerate((16000,UNIT,0)):
        bets[i].update(ret=ret,void=ret==UNIT,settledAt=dt_from(t,2).isoformat())
    for n in (2,3):
        finish(state,d,{},dt_from(t,n),[],path)
        out=d['trial50'];a=out['accounts']
        assert a['A']['net']==-5920 and a['I']['net']==4080 and a['A']['void']==1
        assert a['A']['free']==984080 and a['A']['drawdown']>0
        assert out['audit']['n']==2
    before=deepcopy(a)
    bets[-1].update(ret=12000,settledAt=dt_from(t,72).isoformat())
    finish(state,d,{},dt_from(t,72),[],path)
    assert d['trial50']['accounts']==before and d['trial50']['closed']
    assert dt(d['trial50']['end'])-dt(d['trial50']['start'])==timedelta(hours=72)
    assert begin(d,dt_from(t,73),path) is None
    assert d['trial40']=={'active':True} and d['trial43']['scans']==42
    path.unlink()
    state=begin({},t,path)
    state['nba']={'bets':[pick(i) for i in range(102)]}
    a=add(state,t,{},[])['accounts']
    assert a['A']['free']==0 and a['H']['count']==33 and state['missed']>0
    assert all(x['free']>=0 for x in a.values())
    state=begin({},t,path);state['nba']={'bets':[pick(1)]}
    new=add(state,t,{},[])
    old=pick(1,result=[1,3],settledAt=dt_from(t,2).isoformat())
    recover(state,{'nba':{'bets':[dict(old,ids=['x','y'])]}},dt_from(t,2))
    assert 'ret' not in state['nba']['bets'][0]
    recover(state,{'nba':{'bets':[old]}},dt_from(t,2))
    assert add(state,dt_from(t,2),{},[])['accounts']['A']['losses']==1
prior=[dict(sport='nba',group='nba/pre/-',phase='pre',base=.5,candidate=.8,p=.65,outcome='L') for _ in range(20)]
assert prediction('nba',pick(1),prior,{})['weight']==0
print('FORMA 5.0 · testy OK')
o=dict(provider={'name':'Book'},homeTeamOdds={'moneyLine':120},drawOdds={'moneyLine':200},awayTeamOdds={'moneyLine':260},lastUpdated=t.isoformat(),isLive=True)
assert live_price([o],t)['odds']==[2.2,3,3.6]
assert live_price([o],t+timedelta(seconds=61)) is None
assert live_price([dict(o,isLive=False)],t) is None
assert live_price([dict(o,isSuspended=True)],t) is None
from forma_lab import quote
assert quote(dict(ctx=dict(state='in'),quote50=live_price([o],t)),t)[0]=='ESPN · Book'
assert quote(dict(ctx=dict(state='in',live50=live_price([o],t))),t)[0] is None
