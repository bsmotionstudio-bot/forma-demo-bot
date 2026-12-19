"""Read-only decision audit. Never infer causes from a final score."""
from collections import defaultdict
from datetime import date,timedelta
from pathlib import Path
import json
from forma_learning import valid,brier

def identity(r):
    return tuple(r[k] for k in ('fixture','league','home','away'))

def explain(e):
    good=[]; risks=[]
    p=e.get('p')
    c=e.get('ctx',{})
    if valid(p):
        k=p.index(max(p))
        if 'threshold' in e:
            gap=round(100*(p[k]-e['threshold']),1)
            (good if gap>=0 else risks).append(f'Różnica względem progu {gap:+.1f} p.p.')
        if sorted(p)[-1]-sorted(p)[-2]<.10:risks.append('Dwa zbliżone typy')
        if c.get('state')=='in' and c.get('score'):
            a,b=c['score']
            if a!=b and k==(0 if a>b else 2):good.append('Typowana drużyna prowadzi')
            if not c.get('stats'):risks.append('Brak statystyk gry')
        v=e.get('metrics',{}).get('venuePoints')
        if v and k!=1:
            diff=v[k//2]-v[1-k//2]
            if abs(diff)>=.5:
                (good if diff>0 else risks).append('Forma domowa / wyjazdowa: '+('przewaga' if diff>0 else 'przewaga rywala'))
    if not c.get('lineups'):risks.append('Brak potwierdzonych składów')
    if not c.get('weather'):risks.append('Brak pogody')
    elif c['weather'].get('wind',0)>=40 or c['weather'].get('rain',0)>=2:risks.append('Wiatr lub opady powyżej progu')
    return dict(support=good,risks=risks)

def audit(d,root=Path('memory')):
    end=date.fromisoformat(d['updated'][:10])
    start=(end-timedelta(days=29)).isoformat()
    first={};live={};tickets={};results=defaultdict(set);reason={};notes={}
    def accept(k,r):
        if r.get('actual') in (0,1,2):results[k].add(r['actual'])
    for r in d.get('forecasts',[]):
        k=identity(r)
        if k[0]<start:continue
        accept(k,r)
        if valid(r.get('p')):first.setdefault(k,r)
    for ticket in d['bets']:
        for r in ticket.get('legs') or [ticket]:
            k=identity(r)
            if k[0]<start:continue
            accept(k,r)
            tickets[k]=r
    for path in sorted(root.glob('????-??-??.jsonl')):
        if not start<=path.stem<=end.isoformat():continue
        with path.open(encoding='utf8') as f:
            for line in f:
                rec=json.loads(line)
                k=tuple(rec['match']);e=rec['data'];ctx=e['ctx']
                if e['action']=='demo' or k not in tickets:
                    reason[k]=e.get('reason')
                    context=e.get('explanation',{})
                    notes[k]=context.get('support',[])+context.get('risks',[])
                if ctx.get('state')!='in' or not valid(e.get('p')):continue
                if ctx.get('summaryState') in ('teams','score','state','minute'):continue
                live.setdefault(k,e)
    for k,r in tickets.items():
        if r.get('ctx',{}).get('state')=='in' and valid(r.get('p')):
            if k not in live or r['ctx']['minute']<live[k]['ctx']['minute']:live[k]=r
    groups=defaultdict(lambda:dict(n=0,miss=0,confidence=0))
    pairs=better=worse=conflicts=0
    details=[]
    for k,actual in sorted(results.items(),reverse=True):
        if len(actual)!=1:
            conflicts+=1
            continue
        y=next(iter(actual))
        def record(label,r):
            if not r or not valid(r.get('p')):return None
            p=r['p'];side=r.get('side',p.index(max(p)))
            g=groups[label]
            g['n']+=1;g['miss']+=int(side!=y);g['confidence']+=p[side]
            return dict(side=side,prob=p[side],error=round(brier(p,y),6))
        pre=record('pre',first.get(k))
        game=record('live',live.get(k))
        pick=record('ticket',tickets.get(k))
        if k not in tickets and pre:record('skipped',first[k])
        if pick and pick['prob']>=.7:record('high',tickets[k])
        if pre and pre['side']==1:record('draw',first[k])
        if game:
            score=live[k]['ctx'].get('score')
            if score and score[0]!=score[1] and game['side']==(0 if score[0]>score[1] else 2):
                record('leading',live[k])
            game['minute']=live[k]['ctx']['minute']
            record('early' if game['minute']<45 else 'late',live[k])
        if pre and game:
            pairs+=1
            better+=int(game['error']<pre['error'])
            worse+=int(game['error']>pre['error'])
        if pre or game or pick:
            details.append(dict(date=k[0],home=k[2],away=k[3],actual=y,pre=pre,live=game,pick=pick,notes=notes.get(k,[]),reason=reason.get(k)))
    for g in groups.values():g['confidence']/=g['n']
    return dict(groups=dict(groups),pairs=pairs,better=better,worse=worse,conflicts=conflicts,details=details[:40])
