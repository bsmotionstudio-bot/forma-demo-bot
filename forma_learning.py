"""Residual calibration for shadow forecasts only. No wallet writes."""
import gzip,json,math
from pathlib import Path


def valid(p):
    return isinstance(p,list) and len(p)==3 and all(type(x) in (float,int) and math.isfinite(x) and 0<=x<=1 for x in p) and abs(sum(p)-1)<1e-6

def fit(rows):
    # Regularized one-vs-rest residuals in 10 fixed probability intervals.
    bins=[[[0,0.] for _ in range(10)] for _ in range(3)]
    for p,y in rows:
        for i,v in enumerate(p):
            cell=bins[i][min(9,int(v*10))]
            cell[0]+=1
            cell[1]+=int(y==i)-v
    return [[round(error/(n+100),7) for n,error in side] for side in bins]

def apply(p,model):
    values=[max(.0001,v+model[i][min(9,int(10*v))]) for i,v in enumerate(p)]
    return [v/sum(values) for v in values]

def brier(p,y):
    return sum((v-int(i==y))**2 for i,v in enumerate(p))

def assess(rows,model):
    if not rows:return None
    return dict(n=len(rows),base=round(sum(brier(p,y) for p,y in rows)/len(rows),6),
                candidate=round(sum(brier(apply(p,model),y) for p,y in rows)/len(rows),6))

def historical(records):
    train=[];test=[];seen=set()
    for r in records:
        key=tuple(r[k] for k in ('date','league','team1','team2'))
        if key in seen or not valid(r['p']) or r['actual'] not in (0,1,2):raise ValueError('Historical data')
        seen.add(key)
        (train if r['date']<'2025-07-01' else test).append((r['p'],r['actual']))
    if not train or not test:raise ValueError('Missing season')
    return train+test,assess(test,fit(train))

def diagnostics(rows):
    hits=sum(p.index(max(p))==y for p,y in rows)
    return dict(n=len(rows),misses=len(rows)-hits,
        confidentMisses=sum(max(p)>=.7 and p.index(max(p))!=y for p,y in rows),
        brier=round(sum(brier(p,y) for p,y in rows)/len(rows),5) if rows else None)

def learn(d,root=Path('memory'),source=Path('backtests/0.9.2.jsonl.gz')):
    with gzip.open(source,'rt',encoding='utf8') as f:
        past,holdout=historical(json.loads(line) for line in f)
    outcomes={}
    prematch={}
    for r in d.get('forecasts',[]):
        k=tuple(r[x] for x in ('fixture','league','home','away'))
        if r.get('actual') not in (0,1,2) or k[0]<'2026-07-01':continue
        outcomes[k]=r['actual']
        raw=r.get('metrics',{}).get('poisson',r.get('p'))
        if valid(raw):prematch.setdefault(k,(raw,r['actual']))
    for ticket in d['bets']:
        for leg in ticket.get('legs') or [ticket]:
            if leg.get('actual') in (0,1,2):
                k=tuple(leg[x] for x in ('fixture','league','home','away'))
                outcomes.setdefault(k,leg['actual'])
    live={};scored={'pre':{},'in':{}}
    for date in sorted({k[0] for k in outcomes}):
        path=root/(date+'.jsonl')
        if not path.exists():continue
        with path.open(encoding='utf8') as f:
            for line in f:
                rec=json.loads(line)
                k=tuple(rec['match'])
                e=rec['data'];ctx=e['ctx'];phase=ctx.get('state')
                if k not in outcomes or phase not in scored or not valid(e.get('p')):continue
                if phase=='in':
                    if ctx.get('summaryState') in ('teams','score','state','minute'):continue
                    live.setdefault(k,(e['p'],outcomes[k]))
                if valid(e.get('shadow094')):
                    scored[phase].setdefault(k,(e.get('metrics',{}).get('poisson',e['p']),e['shadow094'],outcomes[k]))
    pre=list(prematch.values());inplay=list(live.values())
    models={'pre':fit(past+pre)}
    if len(inplay)>=100:models['in']=fit(inplay)
    report=dict(version='0.9.4',history=len(past),holdout=holdout,pre=diagnostics(pre),
                live=diagnostics(inplay),minLive=100,forward={})
    for phase,entries in scored.items():
        if entries:
            report['forward'][phase]=dict(n=len(entries),
                base=round(sum(brier(p,y) for p,q,y in entries.values())/len(entries),6),
                candidate=round(sum(brier(q,y) for p,q,y in entries.values())/len(entries),6))
    for e in d['events']:
        phase=e['ctx'].get('state')
        k=(d['updated'][:10],e['league'],e['home'],e['away'])
        if k not in outcomes and phase in models and valid(e.get('p')):
            e['shadow094']=apply(e.get('metrics',{}).get('poisson',e['p']),models[phase])
    return report
