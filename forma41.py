"""Korekta prognozy w chwili wyboru. Nie pobiera wyników bieżącego dnia."""
from collections import defaultdict
from datetime import date
from math import exp, log
from statistics import mean
from forma_ai import dt

def clamp(x,n=1):
    return min(n,max(-n,x))

def context(b,rows):
    from bot import norm
    day=dt(b['at']).date()
    venues=defaultdict(list)
    games=defaultdict(list)
    table=defaultdict(int)
    for m in rows:
        if not m.get('date') or m['date']>=day.isoformat():continue
        score=m.get('score')
        if isinstance(score,dict):score=score.get('ft')
        if not isinstance(score,list) or len(score)!=2 or not all(type(v)==int for v in score):continue
        a,c=norm(m['team1']),norm(m['team2'])
        venues[a].append((m['date'],False))
        venues[c].append((m['date'],True))
        for team,opp,g in ((a,c,score[0]-score[1]),(c,a,score[1]-score[0])):
            games[team].append((m['date'],opp,clamp(g,3)))
            table[team]+=3 if g>0 else int(g==0)
    def strength(t):
        return sum(x[2] for x in games[t])/(6+len(games[t]))
    def side(t):
        recent=sorted(games[t],reverse=True)[:6]
        if len(recent)<3:return 0,0
        form=mean(g+.55*strength(o) for _,o,g in recent)
        rest=(day-date.fromisoformat(recent[0][0])).days
        return form, max(0,4-rest)
    a,c=norm(b['home']),norm(b['away'])
    if min(len(games[a]),len(games[c]))<3:return 0,[]
    x,r=side(a);y,s=side(c)
    notes=['Forma rywali i odpoczynek']
    # Informacja o bliskości miejsc jest opisowa, bez zgadywania motywacji.
    if min(len(games[a]),len(games[c]))>=10 and abs(table[a]-table[c])<=3:
        notes.append('Do 3 pkt różnicy w dostępnej historii')
    def load(t):
        return sum(1+int(away)*.5 for stamp,away in venues[t]
                   if (day-date.fromisoformat(stamp)).days<=10)
    fatigue=clamp(load(a)-load(c),2)
    if fatigue:notes.append('Mecze i wyjazdy w ostatnich 10 dniach')
    if min(len(games[a]),len(games[c]))>=10 and len(table)>=8:
        rank=lambda team:1+sum(v>table[team] for v in table.values())
        notes.append(f'Miejsca według zebranych punktów: {rank(a)} i {rank(c)}')
    return .055*clamp(x-y,2)-.035*(r-s)-.02*fatigue,notes

def features(s,b,rows=()):
    k=b['side']
    p=b['p'][k]
    notes=[]
    shift=0
    if s=='football':
        x,notes=context(b,rows)
        players=b.get('players') or []
        if len(players)==2 and all(isinstance(a,dict) for a in players):
            x+=.025*clamp(len(players[1].get('missing') or [])-len(players[0].get('missing') or []),3)
            if any(a.get('missing') for a in players):notes.append('Brak regularnych zawodników w składzie')
        if b.get('phase')=='in':
            x*=.35
            for key in ('5','10','15'):
                target=(b.get('windows') or {}).get(key,{}).get('delta',{}).get('target')
                if target and len(target)==2:
                    x+=.045*clamp(target[0]-target[1],3)
                    notes.append('Strzały celne LIVE')
                    break
        shift=x*(1-k)
    if s=='nba':
        rest=b.get('restAtPick') or []
        absent=b.get('absentAtPick') or []
        if len(rest)==2 and all(isinstance(v,(float,int)) for v in rest):
            shift+=.035*clamp((rest[k]-rest[1-k])/24)
            notes.append('Czas od ostatniego meczu')
        if len(absent)==2 and all(isinstance(a,list) for a in absent):
            shift+=.02*clamp(len(absent[1-k])-len(absent[k]),3)
            notes.append('Zgłoszone absencje')
    votes=[v[k] for v in (b.get('models') or {}).values() if isinstance(v,list) and len(v)>k]
    if votes and max(votes)-min(votes)>.15:
        shift-=.12
        notes.append('Rozbieżność modeli')
    return clamp(shift,.2),notes

def adjust(p,shift):
    p=max(.001,min(.999,p))
    return 1/(1+exp(-log(p/(1-p))-shift))
