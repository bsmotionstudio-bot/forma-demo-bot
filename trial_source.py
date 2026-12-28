"""Osobna kwalifikacja w teście 72 h na danych z tego samego skanu."""
import json
from collections import Counter
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from forma42 import START, END, INITIAL, dt
FILE=Path('memory')/('trial42-'+START.strftime('%Y%m%d-%H%M%S')+'.json')

def rotate(d,now,folder=Path('memory')):
    old=d.get('trial42')
    if not old or now<START or old['start']==START.isoformat():return
    if dt(old['start'])>=START:raise ValueError('Nowszy test już istnieje')
    archive=folder/('trial42-archive-'+dt(old['start']).strftime('%Y%m%d-%H%M%S')+'.json')
    folder.mkdir(parents=True,exist_ok=True)
    if not archive.exists():
        archive.write_text(json.dumps(old,ensure_ascii=False,allow_nan=False))
    elif json.loads(archive.read_text())!=old:raise ValueError('Konflikt archiwum')
    del d['trial42']

from forma40 import tickets

def shared(read):
    # Jedna odpowiedź na adres w obrębie skanu, również gdy używają jej oba testy.
    cached=lru_cache(None)(read)
    def fetch(*args):
        return deepcopy(cached(*args))
    return fetch

def independent(d,now,path=FILE):
    if not START<=now<END:return None
    if path.exists():
        state=json.loads(path.read_text())
        if state['start']!=START.isoformat():raise ValueError('Niezgodny okres testu')
        return state
    if d.get('trial42',{}).get('independentSince'):
        raise ValueError('Brak historii odrębnego testu')
    state=dict(start=START.isoformat(),since=now.isoformat(),bets=[],initial=INITIAL)
    # Migruj tylko decyzje już pokazane w teście. Dawne pozycje nie blokują nowych.
    accepted={(x['sport'],x['at'],x['name']) for x in d.get('trial42',{}).get('rows',[])}
    for sport,b in tickets(d):
        name=b.get('name') or ' – '.join(b.get('teams',[]))
        if (sport,b['at'],name) in accepted:
            target=state if sport=='football' else state.setdefault(sport,{'bets':[]})
            target['bets'].append(deepcopy(b))
    if len(list(tickets(state)))!=len(accepted):raise ValueError('Niepełna migracja kuponów')
    return state

def football(state,d,lab,leagues,now,settle,paused):
    from forma_lab import process
    # Zachowaj historię uczącą i składy. Nie przenoś ekspozycji i pauz innego portfela.
    research=deepcopy(lab)
    samples=research.setdefault('rows',[])
    for r in samples:
        r['stake']=0
        r.pop('ret',None)
    samples.extend(dict(deepcopy(b),retry=True) for b in state['bets'])
    shadow=dict(round=d['round'],engine='4.0',qualifyOnly42=True,initial=INITIAL,updated=d['updated'],
                events=deepcopy(d['events']),bets=[])
    process(shadow,research,leagues,now,settle,paused)
    state['bets']=[r for r in samples if r.get('stake')]
    for b in state['bets']:
        if b.get('ret') is not None and not b.get('settledAt'):
            b['settledAt']=now.isoformat()
    reasons(state,'football',shadow['events'])

def reasons(state,sport,events):
    state.setdefault('reasons',{})[sport]=dict(Counter(
        e.get('lab',{}).get('reason') or e.get('reason') or 'Brak decyzji' for e in events))

def extra(state,sport,previous,read,paused,archive=None):
    if sport=='nba':
        from forma_nba import scan
        result=scan(dict(previous,bets=state.get(sport,{}).get('bets',[])),paused,fetch=read,reserved=unlimited)
    elif sport=='cs2':
        from forma_cs2 import scan
        result=scan(dict(previous,bets=state.get(sport,{}).get('bets',[]),tracks={}),unlimited,paused,get=read)
    else:
        from forma_sports import scan
        result=scan(sport,archive,state.get(sport,{}),unlimited,paused,get=read)
    state[sport]={'bets':result['bets']}
    reasons(state,sport,result['events'])

def unlimited(rows,candidate):
    # Kwalifikacja do porównania. Saldo sprawdzamy osobno dla każdego progu w evaluate42.
    return INITIAL

def finish(state,d,leagues,now,issues,path=FILE):
    from forma42 import evaluate42
    if state is None:
        if now<END or not d.get('trial42'):return
        state=json.loads(path.read_text())
    if state['start']!=START.isoformat():raise ValueError('Inna seria')
    if d.get('trial42',{}).get('closed'):return
    evaluate42(d,leagues,now,state)
    d['trial42'].update(independentSince=state['since'],reasons=state.get('reasons',{}),issues=issues)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(state,ensure_ascii=False,allow_nan=False,separators=(',',':')))
    tmp.replace(path)
