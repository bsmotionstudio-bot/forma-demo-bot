"""Próby regresyjne bez połączeń z siecią."""
from datetime import timedelta
from copy import deepcopy
from forma42 import START,END,UNIT,INITIAL,LEVELS,evaluate42
from forma41 import features
import json

def pick(i,p=.9,at=START):
    return dict(id=str(i),teams=['A','B'],book='Próba',side=0,p=[p,1-p],at=at.isoformat(),od=1.5,stake=UNIT)

def scan(bets,now=START,trial=None):
    state={'nba':{'bets':bets}}
    if trial:state['trial42']=trial
    before=deepcopy(bets)
    evaluate42(state,{},now)
    assert before==bets
    return json.loads(json.dumps(state.get('trial42'),allow_nan=False))

def check():
    second=timedelta(seconds=1)
    assert END-START==timedelta(hours=72)
    assert not scan([],START-second)
    bets=[pick(i,p) for i,p in enumerate([.69,.7,.8,.9])]
    bets.append(pick(5,at=START-second))
    t=scan(bets)
    for k,n in zip(LEVELS,[4,3,2,1]):
        a=t['accounts'][str(k)]
        assert a['count']==n and a['free']==INITIAL-n*UNIT and a['balance']==INITIAL
    t=scan(bets,START+second,t)
    assert len(t['rows'])==4
    bets[0]['p']=[.99,.01]
    for b,r in zip(bets,[0,15000,10000,15000]):
        b.update(ret=r,settledAt=(START+second).isoformat())
    bets[3]['settledAt']=END.isoformat()
    bets.append(pick(9,at=END))
    t=scan(bets,END,t)
    assert t['closed'] and len(t['rows'])==4
    assert t['rows'][0]['levels']==[0]
    assert t['accounts']['0']['balance']==995000
    assert t['accounts']['70']['free']==995000
    assert t['accounts']['80']['void']==1
    assert t['accounts']['90']['open']==1
    assert t==scan(bets,END+second,t)
    full=scan([pick(i) for i in range(101)])
    assert all(a['free']==0 and a['count']==100 for a in full['accounts'].values())
    football=dict(pick(99),home='A',away='B',league='a',phase='in',windows={'5':{'delta':{'target':[2,0]}}})
    fake=[dict(date='2026-12-28',team1='A',team2='B',score=[0,5])]*4
    assert features('football',football,fake)==features('football',football,[])
    assert features('football',football)[0]>0
    cases=[dict(pick(i,.8),restAtPick=[72,24],ret=0,settledAt=(START+second).isoformat()) for i in range(20)]
    cases.append(pick(30,at=START+second*2))
    t=scan(cases,START+second*3)
    assert t['rows'][-1]['rollback'] and t['rows'][-1]['prob']==.9
    print('FORMA 4.2 OK')
check()
