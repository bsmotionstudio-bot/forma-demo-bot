"""Isolated demo portfolios, fixed rules for prospective comparison."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json
from forma_lab import top, score, wallet, quote

NAMES={'A':'FORMA · portfel piłkarski','B':'Statystyka','C':'LIVE','D':'Przed meczem','E':'Różnica kursowa','F':'Połączone modele'}

def average(vectors):
    return [sum(col)/len(vectors) for col in zip(*vectors)]

def models(x,phase):
    m=x['models']
    out={'E':x['p']}
    if 'elo' in m and 'dc' in m:
        out['B']=average([m['elo'],m['dc']])
    if phase=='in' and 'Presja' in m:out['C']=m['Presja']
    if phase=='pre':out['D']=m.get('Ensemble',m['Poisson'])
    pool=[p for k,p in m.items() if k not in ('Rynek','Ensemble')]
    if len(pool)>1:out['F']=average(pool)
    return out

def historic(rows):
    groups=defaultdict(list)
    for r in rows:
        if not all(k in r for k in ('elo','dc','p','calibrated')):continue
        for name,p in [('Poisson',r['p']),('Elo + DC',average([r['elo'],r['dc']])),('Kalibracja',r['calibrated'])]:
            k=top(p)
            band='poniżej 50%' if p[k]<.5 else '50–69%' if p[k]<.7 else '70%+'
            groups[name,band].append((p[k],int(k==r['actual']),score(p,r['actual'])))
    return [dict(model=k,band=b,n=len(v),confidence=round(c,4),hit=round(h,4),brier=round(s,4))
            for (k,b),v in sorted(groups.items()) for c,h,s in [average(v)]]

def summary(rows,initial=100000):
    paid=[r for r in rows if 'ret' in r]
    peak=value=initial
    drop=0
    for r in sorted(paid,key=lambda r:r.get('settled',r['closed'])):
        value+=r['ret']-r['stake']
        peak=max(value,peak)
        drop=max(drop,1-value/peak)
    return dict(**wallet(rows,initial),n=len(paid),open=len(rows)-len(paid),won=sum(r['ret']>0 for r in paid),
                staked=sum(r['stake'] for r in paid),drawdown=drop,
                brier=sum(score(r['p'],r['actual']) for r in paid)/len(paid) if paid else None)

def review(rows):
    errors=[]
    for r in rows:
        if r.get('ret')!=0:continue
        errors.append(dict(name=r['name'],at=r['at'],closed=r['closed'],phase=r['phase'],result=r['result'],
            side=r['side'],book=r['book'],cost=r['stake'],confidence=r['p'][r['side']],
            brier=round(score(r['p'],r['actual']),4),missing=r.get('missing',[]),
            alternatives=[k for k,p in r.get('models',{}).items() if top(p)==r['actual']]))
    return sorted(errors,key=lambda r:(r['closed'],r['at']),reverse=True)

def compare(d,lab,state,leagues,now,settle,paused=False):
    initial=d.get('initial',100000)
    at=d['updated'];day=at[:10]
    state.setdefault('started',at)
    wallets=state.setdefault('wallets',{k:[] for k in 'BCDEF'})
    for rows in wallets.values():
        for r in rows:
            if 'ret' not in r:
                settle(r,leagues,day)
                if 'ret' in r:r['settled']=at
    used={k:{(r['fixture'],r['league'],r['home'],r['away']) for r in rows} for k,rows in wallets.items()}
    checks=Counter();queue=[]
    for e in d['events']:
        c=e['ctx'];phase=c.get('state')
        if phase not in ('pre','in'):continue
        x=e.get('lab')
        book,odds=quote(e,now)
        fields={'prognoza':bool(x),'kurs':bool(odds),'składy':bool(c.get('lineups')),'pogoda':bool(c.get('weather'))}
        if phase=='in':fields.update({'presja':bool(e.get('pressure')),'dynamika':bool(x and x['windows'])})
        missing=[k for k,v in fields.items() if not v]
        checks['total']+=1
        checks.update(missing)
        e['coverage']=dict(missing=missing,n=len(fields))
        if paused or not x or not odds or e.get('evidence',{}).get('blocked') or e.get('evidence',{}).get('risks'):continue
        if phase=='in' and not (fields['presja'] and fields['dynamika']):continue
        if phase=='pre' and int(c['start'][:2])*60+int(c['start'][3:5])-now.hour*60-now.minute-(now.second/60)<5:continue
        weather=c.get('weather') or {}
        if weather.get('wind',0)>=40 or weather.get('rain',0)>=2 or any(len(t['missing'])>=3 for t in x['players']):continue
        for k,p in models(x,phase).items():
            side=top(p)
            if k=='E':side=max(range(3),key=lambda j:p[j]*odds[j])
            edge=p[side]*odds[side]-1
            if edge<(.10 if k=='E' else .05) or p[side]<(.35 if k=='E' else .50):continue
            if d.get('round') and d.get('engine') not in ('3.9','4.0') and (p[side]<.70 or x['p'][side]<.70):continue
            if d.get('engine') not in ('3.9','4.0') and side!=top(e['p']):continue
            key=(day,e['league'],e['home'],e['away'])
            queue.append((edge,key,k,dict(fixture=day,league=e['league'],home=e['home'],away=e['away'],
                name=e['name'],at=at,phase=phase,side=side,p=p,od=odds[side],book=book,missing=missing,
                models=x['models'],minute=c.get('minute'),score=c.get('score'))))
    for edge,key,k,r in sorted(queue,key=lambda t:(-t[0],t[1],t[2])):
        a=wallet(wallets[k],initial);stake=10000 if d.get('round') else a['value']//100
        if key in used[k] or not 0<stake<=a['free']:continue
        r.update(stake=stake,edge=round(edge,5))
        wallets[k].append(r);used[k].add(key)
    allrows={'A':[r for r in lab['rows'] if r.get('stake')],**wallets}
    coverage=state.setdefault('coverage',{})
    for e in d['events']:
        if 'coverage' in e:
            coverage[json.dumps([day,e['league'],e['home'],e['away'],at])]=e['coverage']['missing']
    for r in allrows['A']:
        key=json.dumps([r['fixture'],r['league'],r['home'],r['away'],r['at']])
        if key in coverage:coverage['A'+key]=coverage[key]
    state['coverage']={k:v for k,v in coverage.items() if k.startswith('A')}
    allrows['A']=[dict(r,missing=coverage.get('A'+json.dumps([r['fixture'],r['league'],r['home'],r['away'],r['at']]),['brak pomiaru'])) for r in allrows['A']]
    errors=state['errors']={k:review(v) for k,v in allrows.items()}
    state.setdefault('quality',{}).setdefault(day,{})[at]=dict(checks)
    out={}
    for k,v in allrows.items():
        out[k]=dict(name=NAMES[k],**summary(v,initial),errors=errors[k][:5],
                    openBets=[dict(name=r['name'],side=r['side'],stake=r['stake'],od=r['od'],book=r['book']) for r in v if 'ret' not in r])
    d['comparison']=dict(started=state['started'],bots=out,quality=dict(checks),history=state.get('history',[]))

def publish(d,lab,state,leagues,now,settle,paused):
    path=Path('backtests/0.9.2.jsonl.gz')
    if path.exists():
        from hashlib import sha256
        digest=sha256(path.read_bytes()).hexdigest()
        if state.get('digest')!=digest:
            with gzip.open(path,'rt',encoding='utf8') as f:
                state['history']=historic(json.loads(line) for line in f)
            state['digest']=digest
    compare(d,lab,state,leagues,now,settle,paused)
    Path('comparison.json').write_text(json.dumps(state,ensure_ascii=False,allow_nan=False))
