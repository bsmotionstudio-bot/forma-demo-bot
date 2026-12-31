"""Forward-only football laboratory. Amounts in grosze, no external transactions."""
from collections import Counter, defaultdict
from datetime import datetime
from math import exp


def roster(data, info):
    for r in data.get('rosters') or []:
        side=r.get('homeAway')
        if side not in ('home','away'):continue
        formation=r.get('formation')
        if isinstance(formation,str):info.setdefault('shape',{})[side]=formation[:20]
    for team in data.get('injuries') or []:
        name=(team.get('team') or {}).get('displayName')
        if name not in (info['home'],info['away']):continue
        rows=[str(x['athlete']['displayName'])+' · '+str(x.get('status') or '?')
              for x in team.get('injuries',[]) if (x.get('athlete') or {}).get('displayName')]
        if rows:info.setdefault('injuries',{})[name]=rows[:15]

def player_report(c,history,day):
    out=[]
    for side in ('home','away'):
        names=c.get('lineups',{}).get(side,[])
        name=c[side]
        games=history.setdefault(name,{})
        prev=[games[x] for x in sorted(games,reverse=True) if x<day][:5]
        if len(set(names))==11:games[day]=names
        regular=Counter(n for g in prev for n in g)
        out.append(dict(team=name,shape=c.get('shape',{}).get(side),reports=c.get('injuries',{}).get(name,[]),
            changed=len(set(prev[0])-set(names)) if prev and names else None,
            missing=sorted(n for n,v in regular.items() if v>=3 and n not in names) if names else [],
            sample=len(prev)))
    return out

def windows(c,history):
    if not c.get('eventId') or not c.get('observed'):return {}
    m=c['minute'];s=c.get('stats',{})
    time=datetime.fromisoformat(c['observed']).timestamp()
    points=history.setdefault(c['eventId'],[])
    points[:]=[p for p in points if 0<m-p[0]<=17 and 0<time-p[1]<=1200]
    out={}
    for n in (5,10,15):
        if not points:continue
        old,t,stats=min(points,key=lambda x:abs(m-x[0]-n))
        if abs(m-old-n)>2:continue
        delta={}
        for k in ('shots','target','corners','xg'):
            if k in stats and k in s:
                pair=[round(a-b,2) for a,b in zip(s[k],stats[k])]
                if min(pair)>=0:delta[k]=pair
        if delta:out[str(n)]=dict(span=m-old,delta=delta)
    points.append([m,time,s])
    return out

def adjust(p,x):
    v=[p[0]*exp(x),p[1],p[2]*exp(-x)]
    return [round(a/sum(v),7) for a in v]

def quote(e,now):
    c=e['ctx'];live=c['state']=='in'
    if e.get('prices',{}).get('Betclic') and e.get('quoted'):
        age=(now-datetime.fromisoformat(e['quoted'])).total_seconds()
        if 0<=age<=(60 if live else 900):return 'Betclic',e['prices']['Betclic']
    if live and e.get('quote50'):
        q=e['quote50']
        if 0<=(now-datetime.fromisoformat(q['at'])).total_seconds()<=60:return q['book'],q['odds']
    r=c.get('reference')
    if not live and r:return 'ESPN · '+r['book'],r['odds']
    return None,None

def variants(e,players,w,odds):
    p=e['p'];metrics=e.get('metrics',{})
    models={'Poisson':metrics.get('poisson',p)}
    for k in ('elo','dc','calibrated'):
        if k in metrics.get('models',{}):models[k]=metrics['models'][k]
    if metrics.get('ensemble'):models['Ensemble']=metrics['ensemble']
    if odds:models['Rynek']=adjust([1/x for x in odds],0)
    a,b=e['profile']['teams']
    if a and b:
        def form(t):
            f=t['form'][0]
            return (f['points']+.25*(f['gf']-f['ga']))/f['n']+.25*t['opposition']-.1*t['load']
        models['Forma']=adjust(p,max(-.35,min(.35,.12*(form(a)-form(b)))))
    if all(r['changed'] is not None for r in players):
        def disruption(r):return r['changed']+len(r['missing'])
        models['Rotacja']=adjust(p,.025*(disruption(players[1])-disruption(players[0])))
    def forwards(t):
        parts=(t.get('shape') or '').split('-')
        if all(v.isdigit() and len(v)==1 for v in parts) and sum(map(int,parts))==10:return int(parts[-1])
    h,v=map(forwards,players)
    if h and v:models['Ustawienie']=adjust(p,.04*(h-v))
    if e.get('pressure'):
        recent=[]
        for entry in w.values():
            h,v=entry['delta'].get('target',[0,0])
            recent.append((h-v)/(h+v+2))
        red=e['ctx']['stats'].get('red',[0,0])
        x=.32*e['pressure']['index']+.18*sum(recent)/max(1,len(recent))+.2*(red[1]-red[0])
        models['Presja']=adjust(p,x)
    return models

def score(p,y):return sum((a-int(i==y))**2 for i,a in enumerate(p))
def top(p):return p.index(max(p))

def training(rows):
    results={}
    for phase in ('pre','in'):
        stats=defaultdict(list)
        for r in sorted(rows,key=lambda x:x.get('at','')):
            if r.get('retry') or r['phase']!=phase or 'actual' not in r:continue
            base=score(r['models']['Poisson'],r['actual'])
            for k,p in r['models'].items():
                stats[k].append((score(p,r['actual']),base))
        results[phase]={}
        for k,v in stats.items():
            n=len(v);loss=sum(a for a,b in v)/n;diff=sum(b-a for a,b in v)/n
            recent=sum(b-a for a,b in v[-30:])/min(30,n)
            fit=sum(b-a for a,b in v[:-30])/max(1,n-30)
            weight=1 if k=='Poisson' else min(1,5*fit) if n>=100 and fit>.005 and recent>.005 and k!='Rynek' else 0
            results[phase][k]=dict(n=n,brier=round(loss,5),gain=round(diff,5),weight=round(weight,4),
                why=('Model bazowy' if k=='Poisson' else 'Punkt odniesienia' if k=='Rynek' else
                     'Mniej niż 100 wyników' if n<100 else 'Brak poprawy na starszych wynikach' if fit<=.005 else
                     'Brak poprawy na ostatnich 30 wynikach' if recent<=.005 else 'Poprawa w obu okresach'))
    return results

def strategy(rows,phase,book,control=None):
    done=[r for r in rows if r['phase']==phase and r.get('book')==book and 'ret' in r and not r.get('void') and (control is None or ((r.get('edge') or 0)<=0)==control)]
    done.sort(key=lambda r:r.get('settledAt') or r.get('closed') or r.get('at',''))
    return len(done)>=20 and sum(r['ret']-r['stake'] for r in done[-20:])<0

def wallet(rows,initial=100000):
    value=initial+sum(r['ret']-r['stake'] for r in rows if 'ret' in r)
    held=sum(r.get('stake',0) for r in rows if 'ret' not in r)
    return dict(value=value,held=held,free=max(0,(value if initial==1000000 else value//5)-held))

def loss(b):
    lost=[]
    for l in b.get('legs') or [b]:
        if l.get('actual') is None or l['actual']==l['side']:continue
        c=l.get('ctx',{})
        lost.append(dict(match=l.get('name') or l['home']+' – '+l['away'],side=l['side'],actual=l['actual'],
            probability=l['p'][l['side']],risks=l.get('evidence',{}).get('risks',[]),
            alternatives=[k for k,p in l.get('models',{}).items() if top(p)==l['actual']],
            minute=c.get('minute',l.get('minute')),result=l.get('result','')))
    return dict(at=b['at'],cost=b['stake'],legs=lost)

MODEL_LIVE='FORMA LIVE · kurs modelowy'

def snapshot_ok(e,k):
    c=e['ctx']
    pressure=e.get('pressure') or {}
    target=(c.get('stats') or {}).get('target')
    score=c.get('score')
    if k==1 or not target or not score or pressure.get('direction')!=k:return False
    i=k//2
    return score[i]>score[1-i] and target[i]>target[1-i] and sum(target)>=3

def threshold(phase):
    return .55 if phase=='in' else .40

def stake37(r):
    # Control, model-only and disputed forecasts stay at the base stake.
    if r['control'] or r['book']==MODEL_LIVE or r['evidence']['risks']:return 10000
    votes=[top(v)==r['side'] for k,v in r['models'].items() if k in ('elo','dc','Poisson','Forma','Presja')]
    if len(votes)<2 or not all(votes):return 10000
    return 20000 if r['p'][r['side']]>=.70 and r['edge']>=.05 else 15000

def stake38(r):
    base=stake37(r)
    c=r['ctx']
    # Unpriced, control and disputed trials remain at base size.
    if base!=20000 or r['p'][r['side']]<.85 or r['phase']!='pre':return base
    if not c.get('weather') or not all(len(set(c.get('lineups',{}).get(side,[])))==11 for side in ('home','away')):return base
    if any(t.get('missing') or t.get('reports') for t in r['players']):return base
    if not all(r['models'].get(k,[0,0,0])[r['side']]>=.70 for k in ('Poisson','elo','dc')):return base
    if not r['odds'] or 1/r['odds'][r['side']]<.70:return base
    return 50000

def calibration(trials,version='3.7'):
    groups=defaultdict(list)
    for r in trials:
        if 'ret' not in r or r.get('version')!=version:continue
        p=r['p'][r['side']]
        band='< 55%' if p<.55 else '55–69%' if p<.70 else '70%+'
        groups[r['phase'],r['book'],band].append((p,int(r['actual']==r['side']),r['ret']-r['stake']))
    return [dict(phase=k[0],book=k[1],band=k[2],n=len(v),prob=sum(p for p,h,z in v)/len(v),
                 hit=sum(h for p,h,z in v)/len(v),net=sum(z for p,h,z in v)) for k,v in sorted(groups.items())]

def process(d,state,leagues,now,settle,paused=False):
    initial=d.get('initial',100000)
    demo=bool(d.get('round'))
    day=now.date().isoformat()
    rows=state.setdefault('rows',[])
    if state.get('day')!=day:state.update(day=day,ticks={})
    history=state.setdefault('history',{})
    for r in rows:
        if 'actual' in r:continue
        probe=dict(r,stake=0,od=1)
        settle(probe,leagues,day)
        if 'actual' in probe:
            r.update(actual=probe['actual'],result=probe['result'],closed=day)
            if r.get('stake'):r['ret']=round(r['stake']*r['od']) if r['side']==r['actual'] else 0
    stats=training(rows)
    def identity(r):return r['fixture'],r['league'],r['home'],r['away']
    seen={(identity(r),r['phase']) for r in rows}
    used={identity(r) for r in rows if r.get('stake')}
    candidates=[]
    for e in sorted(d['events'],key=lambda x:(x['league'],x['name'])):
        c=e['ctx'];phase=c.get('state')
        if phase not in ('pre','in'):continue
        players=player_report(c,history,day)
        if not e.get('p'):continue
        if phase=='in' and (not c.get('eventId') or not c.get('observed') or not 0<=(now-datetime.fromisoformat(c['observed'])).total_seconds()<=120):continue
        if phase=='pre' and c['start']<=now.strftime('%H:%M'):continue
        w=windows(c,state['ticks']) if phase=='in' else {}
        book,odds=quote(e,now)
        models=variants(e,players,w,odds)
        weights={k:stats[phase].get(k,{}).get('weight',int(k=='Poisson')) for k in models}
        p=adjust([sum(weights[k]*v[i] for k,v in models.items()) for i in range(3)],0)
        from forma_ai import apply
        calibrated=dict(p=p)
        apply('football',phase,calibrated)
        p=calibrated['p']
        k=top(p)
        risks=list(e.get('evidence',{}).get('risks',[]))
        weather=c.get('weather') or {}
        if weather.get('wind',0)>=40 or weather.get('rain',0)>=2:risks.append('Trudna pogoda')
        if any(len(x['missing'])>=3 for x in players):risks.append('Duża rotacja podstawowych graczy')
        single=snapshot_ok(e,k) if phase=='in' else False
        simulated=(demo and phase=='in' and not odds and not e.get('prices')
                   and not e.get('quoted') and e.get('reason')!='Sprzeczne kursy LIVE'
                   and threshold(phase)<=p[k]<.995 and (w or single) and bool(e.get('pressure')))
        if simulated:
            book=MODEL_LIVE
            odds=[round(1/max(.001,v),3) for v in p]
        edge=round(p[k]*odds[k]-1,5) if odds and not simulated else None
        r=dict(fixture=day,league=e['league'],home=e['home'],away=e['away'],name=e['name'],phase=phase,
               minute=c.get('minute'),at=d['updated'],**calibrated,side=k,models=models,book=book,odds=odds,
               evidence=dict(risks=risks),edge=edge,stake=0,score=c.get('score'),windows=w,players=players)
        key=identity(r)
        if demo:r.update(date=day,kick=day+'T'+c['start'],ctx=c,version=d.get('engine','3.8'),control=edge is not None and edge<=0,quoted=(e.get('quote50') or {}).get('at') or ((c.get('reference') or {}).get('at') if book and book.startswith('ESPN · ') else e.get('quoted')) or d['updated'])
        if demo and top(e['p'])!=k:risks.append('Rozbieżność kierunku prognoz')
        if paused:reason='Pauza'
        elif demo and p[k]<threshold(phase):reason=f'Prognoza poniżej {threshold(phase):.0%}'
        elif key in used:reason='Mecz już na kuponie'
        elif not odds:reason='Brak kursu i potwierdzenia LIVE' if phase=='in' else 'Bez niezależnego kursu'
        elif phase=='pre' and (datetime.fromisoformat(day+'T'+c['start']).replace(tzinfo=now.tzinfo)-now).total_seconds()<300:reason='Za blisko startu'
        elif phase=='in' and (not e.get('pressure') or not (w or (demo and single))):reason='Za mało danych LIVE'
        elif e.get('evidence',{}).get('blocked') or (risks and (not demo or len(risks)>1 or risks[0] in ('Trudna pogoda','Duża rotacja podstawowych graczy','Rozbieżność kierunku prognoz'))):reason='Ostrzeżenie modelu'
        elif strategy(rows,phase,book,None if simulated else edge<=0):reason='Strategia wstrzymana po 20 próbach'
        elif not demo and (edge<.05 or p[k]<.5):reason='Za mała przewaga modelu'
        else:reason='Kandydat'
        r['reason']=reason
        e['lab']=dict(odds=odds,quoted=r.get('quoted'),players=players,windows=w,book=book,edge=edge,reason=reason,side=k,p=p,models=models)
        if (key,phase) not in seen:
            rows.append(r);seen.add((key,phase))
            if reason=='Kandydat':candidates.append((r,e))
        elif reason=='Kandydat' and key not in used:
            r['retry']=True
            rows.append(r);candidates.append((r,e))
        elif reason=='Kandydat':e['lab']['reason']='Prognoza zapisana'
    for r,e in sorted(candidates,key=lambda x:(x[0]['edge'] is None,-(x[0]['edge'] or 0))):
        a=wallet(rows,initial);c=e['ctx']
        level=1
        if c.get('lineups') and c.get('weather'):
            level=2
            if stats[r['phase']].get('Poisson',{}).get('n',0)>=100 and (r['edge'] or 0)>=.1:
                level=5 if r['edge']>=.2 and any(v['weight'] for k,v in stats[r['phase']].items() if k!='Poisson') else 3
        stake=a['value']*level//100
        if demo:
            stake=stake38(r)
            if d.get('engine') in ('3.9','4.0'):
                r['proposedStake']=stake
                stake=10000 if d['engine']=='4.0' else min(20000,stake)
                r['weights']=dict((k,stats[r['phase']].get(k,{}).get('weight',int(k=='Poisson'))) for k in r['models'])
        reserve=sum(b['stake']-(b.get('ret') or 0) for sport in ('nba','cs2','nhl','tennis','dota') for b in d.get(sport,{}).get('bets',[])) if demo else 0
        available=a['free']-max(0,reserve)
        if demo and d.get('engine')=='4.0':
            from forma40 import budget
            available=10000 if d.get('qualifyOnly42') else budget(d,'football')(rows,r)
            r['stakeReason']='Stała stawka 100 zł'
        if 0<stake<=available and identity(r) not in used:
            r.update(stake=stake,od=r['odds'][r['side']],reason='Kupon demo' if demo else 'Próba badawcza')
            used.add(identity(r))
        else:
            r['reason']='Limit ekspozycji'
            if r.get('retry'):rows.remove(r)
        e['lab']['reason']=r['reason']
    state['losses']=[loss(b) for b in d['bets'] if b.get('ret')==0]
    trials=[r for r in rows if r.get('stake')]
    failed=[loss(r) for r in trials if r.get('ret')==0]
    report=dict(account=wallet(rows,initial),samples=sum(not r.get('retry') for r in rows),finished=sum('actual' in r and not r.get('retry') for r in rows),
                trials=len(trials),stats=stats,losses=state['losses'][-15:][::-1],failed=failed[-10:][::-1],
                tickets=[{k:r[k] for k in ('name','phase','at','side','book','od','stake','ret') if k in r} for r in trials[-20:][::-1]],
                reasons=dict(Counter(r['reason'] for r in rows if r['fixture']==day)))
    report['segments']=[]
    for label,group in [('Kontrolne',[t for t in trials if t.get('control')]),
                        ('Modelowe LIVE',[t for t in trials if t['book']==MODEL_LIVE]),
                        ('Pozostałe',[t for t in trials if not t.get('control') and t['book']!=MODEL_LIVE])]:
        done=[t for t in group if 'ret' in t]
        report['segments'].append(dict(label=label,n=len(group),closed=len(done),net=sum(t['ret']-t['stake'] for t in done)))
    report['calibration']=calibration(trials,d.get('engine','3.8'))
    d['lab']=report
    return state
