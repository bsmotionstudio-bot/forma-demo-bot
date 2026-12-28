"""Prospective evaluation. All cash amounts are in grosze."""
from forma_ai import SPORTS, dt, group
from forma_trial import metrics
from datetime import timedelta

ALLOC = {'Główna':35, 'Kontrolna':40, 'Diagnostyczna NBA':15, 'Modelowa':10}

def tickets(d, replace=None, current=()):
    for sport in SPORTS:
        source=d if sport=='football' else d.get(sport,{})
        for b in (current if replace==sport else source.get('bets',[])):
            if b.get('stake'):
                yield sport,b

def accounts(d,replace=None,current=()):
    out={k:dict(initial=d['initial']*v//100,net=0,held=0) for k,v in ALLOC.items()}
    for _,b in tickets(d,replace,current):
        name=group(b)
        if name not in out: name='Kontrolna'
        a=out[name]
        if b.get('ret') is None:a['held']+=b['stake']
        else:a['net']+=b['ret']-b['stake']
    for a in out.values():
        a['free']=a['initial']+a['net']-a['held']
    return out

def budget(d,sport):
    def available(rows,candidate):
        return accounts(d,sport,rows).get(group(candidate),{}).get('free',0)
    return available

def evaluate(d,now):
    old=d.get('trial40',{})
    start=dt(old['start'])
    end=start+timedelta(days=14)
    days=[set() for _ in range(14)]
    pools={k:[] for k in ALLOC}
    late=[]
    sports={s:[] for s in SPORTS}
    for s,b in tickets(d):
        if b.get('ret') is None and b.get('kick') and dt(b['kick'])+timedelta(hours=6)<now:
            late.append(b.get('name') or ' – '.join(b.get('teams',[])))
        at=dt(b['at'])
        if not start<=at<end:continue
        days[(at-start).days].add((s,b.get('id') or (b.get('fixture'),b.get('league'),b.get('name'))))
        sports[s].append(b)
        pools.setdefault(group(b),[]).append(b)
    market=[b for k,rows in pools.items() if k!='Modelowa' for b in rows if b.get('book') and b.get('od')]
    high=[b for b in market if b['p'][b['side']]>=.6]
    low=[b for b in market if b['p'][b['side']]<.6]
    weights=d.get('lab',{}).get('stats',{})
    audit=list(old.get('audit',[]))
    view={p:{k:[v['weight'],v.get('why')] for k,v in models.items()} for p,models in weights.items()}
    if not audit or audit[-1]['models']!=view:
        audit.append(dict(at=now.isoformat(),models=view))
    gap=round((now-dt(old['updated'])).total_seconds()/60) if old.get('updated') else None
    return dict(start=start.isoformat(),end=end.isoformat(),updated=now.isoformat(),gap=gap,
                maxGap=max(gap or 0,old.get('maxGap',0)),late=late,accounts=accounts(d),
                days=[len(a) for a in days[:max(0,(now-start).days+1)]],market=metrics(market),
                high=metrics(high),low=metrics(low),betclic=metrics([b for b in market if b['book']=='Betclic']),
                pools={k:metrics(rows) for k,rows in pools.items()},
                sports={k:metrics(rows) for k,rows in sports.items()},audit=audit[-100:])
