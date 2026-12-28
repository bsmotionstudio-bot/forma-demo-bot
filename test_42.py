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

def separate():
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from bot import settle
    from trial_source import independent,football,finish,shared
    from forma_lab import strategy
    from datetime import timedelta
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'trial.json'
        now=START+timedelta(hours=1)
        old=pick(2,at=START-timedelta(hours=1))
        saved=pick(1,.74)
        d=dict(round='football-continuous',updated=now.isoformat(),bets=[],nba={'bets':[old,saved]})
        evaluate42(d,{},now)
        trial=independent(d,now,path)
        assert trial['nba']['bets']==[saved]
        ctx=dict(home='X',away='Y',state='pre',start='20:00',reference=dict(book='Test',odds=[2,3,3]))
        d['events']=[dict(name='X – Y',home='X',away='Y',league='en.1',ctx=ctx,p=[.45,.31,.24],profile=dict(teams=[None,None]))]
        lab=dict(rows=[dict(phase='pre',fixture='2026-12-27',league='en.1',home='C',away='D',actual=2,
                            models={'Poisson':[.45,.31,.24]},ret=0,stake=UNIT,book='ESPN · Test',edge=-.1)
                       for _ in range(20)])
        assert strategy(lab['rows'],'pre','ESPN · Test',True)
        before=deepcopy(lab)
        for _ in range(2):football(trial,d,lab,{},now,settle,False)
        assert lab==before and len(trial['bets'])==1 and not d['bets']
        finish(trial,d,{},now,[],path)
        assert [x['levels'] for x in d['trial42']['rows']]==[[0,70],[0]]
        reopened=independent(d,now,path)
        result=dict(date='2026-12-28',team1='X',team2='Y',score=[2,1],confirmed=True)
        football(reopened,d,lab,{'en.1':[result]},now,settle,False)
        finish(reopened,d,{},now,[],path)
        assert d['trial42']['accounts']['0']['net']==UNIT
        assert d['trial42']['accounts']['70']['net']==0
        calls=[]
        fetch=shared(lambda k:calls.append(k) or {'a':[]})
        fetch('a')['a'].append(1)
        assert not fetch('a')['a'] and calls==['a']
separate()

def restart():
    from tempfile import TemporaryDirectory
    from trial_source import rotate, independent, finish
    from pathlib import Path
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        path=folder/'now.json'
        old={'start':'2026-12-28T12:00:00+01:00','closed':True,'rows':[{'name':'Stary'}]}
        d={'trial42':old,'trial40':{'active':True},'bets':[]}
        rotate(d,START,folder)
        assert not d.get('trial42') and json.loads(next(folder.iterdir()).read_text())==old
        t=independent(d,START,path)
        finish(t,d,{},START,[],path)
        rotate(d,START,folder)
        assert d['trial42']['scans']==1 and d['trial40']['active']
        assert all(a['balance']==INITIAL and not a['count'] for a in d['trial42']['accounts'].values())
        finish(None,d,{},END,[],path)
        assert d['trial42']['closed'] and d['trial42']['lastScan']==START.isoformat()
        assert scan([pick(1),dict(pick(2),side=-1),dict(pick(3),p=[.9,.9])])['excluded']==2
restart()
