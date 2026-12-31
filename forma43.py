"""Osobna próba prospektywna. Salda w groszach, stawka stała."""
import json
from pathlib import Path
from forma40 import tickets
from forma42 import account, valid, UNIT, dt

FILE=Path('memory/trial43.json')
LEVELS=('base','value','70','80','90','betclic','model')
MIN_EDGE=.03

def begin(d,now,path=FILE):
    old=d.get('trial43')
    if not old:
        if path.exists():raise ValueError('Brak podsumowania serii')
        return dict(start=now.isoformat(),bets=[],rows=[],scans=0,maxGap=0)
    state=json.loads(path.read_text())
    if (state['start'],state['scans'])!=(old['start'],old['scans']):
        raise ValueError('Nieciągłość serii')
    return state

def classify(s,b):
    if not valid(b) or not isinstance(b['book'],str):return []
    book=b['book'].strip().casefold()
    if 'modelow' in book or 'forma' in book:return ['model']
    if not book or book in ('demo','test','unknown','brak','-'):return []
    if not b.get('quoted'):return []
    age=(dt(b['at'])-dt(b['quoted'])).total_seconds()
    if not 0<=age<=(60 if b.get('phase')=='in' else 900):return []
    p=b['p'][b['side']]
    levels=['base']
    if p*b['od']-1+1e-12>=MIN_EDGE:
        levels+=['value']+[str(k) for k in (70,80,90) if p>=k/100]
        if s=='football' and b['book']=='Betclic':levels.append('betclic')
    return levels

def update(state,now,issues):
    rows=state['rows']
    byid={r['id']:r for r in rows}
    previous=dt(state.get('lastScan',state['start']))
    if now<previous:raise ValueError('Cofnięcie czasu')
    for s,b in sorted(tickets(state),key=lambda pair:dt(pair[1]['at'])):
        at=dt(b['at'])
        if not dt(state['start'])<=at<=now:continue
        key=s+':'+str(b.get('id') or (b.get('fixture'),b.get('league'),b.get('home'),b.get('away')))
        x=byid.get(key)
        if x is None:
            if b.get('ret') is not None or at<previous:continue
            levels=classify(s,b)
            if not levels:continue
            p=b['p'][b['side']]
            teams=b.get('teams') or [b.get('home'),'Remis',b.get('away')]
            x=dict(id=key,at=b['at'],sport=s,name=b.get('name') or ' – '.join(teams),
                   pick=teams[b['side']],prob=p,od=b['od'],book=b['book'],quoted=b.get('quoted'),
                   edge=round(p*b['od']-1,6),levels=[k for k in levels if account(rows,k)['free']>=UNIT])
            byid[key]=x
            rows.append(x)
        if x['at']!=b['at'] or 'ret' in x or b.get('ret') is None:continue
        if not b.get('settledAt') or not at<=dt(b['settledAt'])<=now:continue
        if type(b['ret'])!=int or b['ret']<0:continue
        void=bool(b.get('void') or b['ret']==b['stake'])
        x.update(settled=b['settledAt'],void=void,ret=UNIT if void else round(UNIT*x['od']) if b['ret'] else 0)
    gap=(now-previous).total_seconds()/60
    state.update(scans=state['scans']+1,lastScan=now.isoformat(),maxGap=max(state['maxGap'],round(gap,1)))
    accounts={k:account(rows,k) for k in LEVELS}
    for k,a in accounts.items():
        sample=[r for r in rows if k in r['levels'] and 'ret' in r and not r['void']]
        a['brier']=round(sum((r['prob']-int(r['ret']>0))**2 for r in sample)/len(sample),5) if sample else None
        if a['free']<0 or a['free']+a['held']!=a['balance'] or a['count']!=len(sample)+a['open']+a['void']:
            raise ValueError('Niespójne saldo')
    return dict(start=state['start'],lastScan=state['lastScan'],scans=state['scans'],maxGap=state['maxGap'],
                accounts=accounts,rows=rows,issues=issues,minEdge=MIN_EDGE)

def finish(state,d,now,issues,path=FILE):
    summary=update(state,now,issues)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(state,allow_nan=False,ensure_ascii=False,separators=(',',':')))
    tmp.replace(path)
    d['trial43']=summary
