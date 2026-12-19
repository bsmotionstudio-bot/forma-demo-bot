"""FORMA 2.0. All monetary values in grosze."""
from collections import defaultdict
from datetime import date
from pathlib import Path
import json

def profiles(past, fixture, key, ft):
    today=date.fromisoformat(fixture['date'])
    teams=key(fixture)
    table=defaultdict(list)
    h2h=[]
    for r in past:
        if r['date']>=fixture['date'] or not ft(r):continue
        a,b=key(r)
        x,y=ft(r)
        if {a,b}==set(teams):h2h.append((r['date'],x-y if a==teams[0] else y-x))
        table[a].append((r['date'],x,y,b,0))
        table[b].append((r['date'],y,x,a,1))
    def pts(g):return 3 if g[1]>g[2] else int(g[1]==g[2])
    def form(rows):
        if not rows:return None
        return dict(n=len(rows),points=sum(map(pts,rows)),gf=sum(g[1] for g in rows),ga=sum(g[2] for g in rows))
    def side(team,i):
        games=sorted(table[team],reverse=True)[:30]
        if not games:return None
        strength=[sum(map(pts,table[g[3]]))/len(table[g[3]]) for g in games[:10]]
        days=[(today-date.fromisoformat(g[0])).days for g in games]
        return dict(form=[form(games[:n]) for n in (5,10,20,30)],venue=form([g for g in games if g[4]==i][:10]),
                    gap=days[0],load=sum(n<=14 for n in days),opposition=round(sum(strength)/len(strength),2),
                    clean=sum(g[2]==0 for g in games[:10]))
    return dict(teams=[side(team,i) for i,team in enumerate(teams)],
                h2h=[sum((v>0,v==0,v<0)[i] for _,v in sorted(h2h,reverse=True)[:5]) for i in range(3)])

def pressure(c):
    s=c.get('stats') or {}
    if c.get('summaryState') in ('teams','score','state','minute'):return None
    if not all(k in s for k in ('shots','target')):return None
    def advantage(values):return (values[0]-values[1])/(sum(values)+4)
    parts=[(advantage(s['shots']),1),(advantage(s['target']),2)]
    if 'corners' in s:parts.append((advantage(s['corners']),.5))
    if 'xg' in s:parts.append((advantage(s['xg']),2))
    delta=c.get('trend',{}).get('delta',{})
    for k in ('shots','target'):
        if k in delta:parts.append((advantage(delta[k]),1))
    index=sum(x*w for x,w in parts)/sum(w for _,w in parts)
    h,a=c['score']
    return dict(index=round(index,3),against=(h-a)*index<0 and abs(index)>=.15,
                direction=0 if index>=.15 else 2 if index<=-.15 else 1,
                red=s.get('red'),recent=bool(delta))

def risk(bets):
    equity=100000+sum(b['ret']-b['stake'] for b in bets if b.get('ret') is not None)
    held=sum(b['stake'] for b in bets if b.get('ret') is None)
    reserve=max(0,(equity+3)//4)
    return dict(equity=equity,held=held,cash=equity-held,reserve=reserve,
                available=max(0,equity-held-reserve))

def summarize(d):
    days=defaultdict(lambda:dict(placed=0,staked=0,won=0,lost=0,refund=0,net=0,turnover=0,returned=0,forecasts=0,hits=0))
    groups=defaultdict(lambda:dict(n=0,won=0,net=0,staked=0))
    today=d['updated'][:10]
    days[today]
    problems=[];seen=set()
    for b in d['bets']:
        stake=b['stake']
        opened=days[b['date']]
        opened['placed']+=1;opened['staked']+=stake
        legs=b.get('legs') or [b]
        for l in legs:
            key=tuple(l[k] for k in ('fixture','league','home','away'))
            if key in seen:problems.append('Powtórzony mecz')
            seen.add(key)
        odds=1
        for l in legs:odds*=l['od']
        if abs(odds-b['od'])>.000001:problems.append('Niespójny kurs')
        if b.get('ret') is None:continue
        ret=b['ret']
        if all('actual' in l for l in legs) and ret!=stake:
            expected=round(stake*b['od']) if all(l['actual']==l['side'] for l in legs) else 0
            if ret!=expected:problems.append('Niespójny zwrot')
        row=days[b['closed']]
        row['won' if ret>stake else 'lost' if ret<stake else 'refund']+=1
        row['net']+=ret-stake;row['turnover']+=stake;row['returned']+=ret
        keys=['AKO' if len(legs)>1 else 'Single','LIVE' if any(l.get('ctx',{}).get('state')=='in' for l in legs) else 'Przed meczem',
              'Kurs modelowy' if 'modelowy' in b.get('book','') else 'Pozostałe kursy']
        for k in keys:
            g=groups[k];g['n']+=1;g['won']+=int(ret>stake);g['net']+=ret-stake;g['staked']+=stake
    for f in d.get('forecasts',[]):
        if f.get('actual') is None:continue
        row=days[f['fixture']]
        row['forecasts']+=1;row['hits']+=int(f['side']==f['actual'])
    equity=peak=100000;worst=0
    for day in sorted(days):
        equity+=days[day]['net'];peak=max(peak,equity)
        worst=max(worst,(peak-equity)/peak)
        days[day]['equity']=equity
    account=risk(d['bets'])
    if account['cash']<0 or equity!=account['equity']:problems.append('Niespójne saldo')
    return dict(account=account,drawdown=worst,groups=dict(groups),days=dict(sorted(days.items(),reverse=True)),issues=sorted(set(problems)))

def save_reports(report,root=Path('reports')):
    root.mkdir(exist_ok=True)
    for day,row in report['days'].items():
        name=date.fromisoformat(day).isoformat()
        path=root/(name+'.json')
        text=json.dumps(dict(day=name,**row),indent=2)+'\n'
        if not path.exists() or path.read_text()!=text:path.write_text(text)
