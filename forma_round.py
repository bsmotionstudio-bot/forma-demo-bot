from datetime import timedelta
from pathlib import Path
from collections import Counter
from forma_lab import threshold

ID='football-48h-20261220'

def reset(d,lab,comparison,now,root=Path('.')):
    if d.get('round')==ID:
        if lab.get('round')!=ID or comparison.get('round')!=ID:raise ValueError('Round mismatch')
        return d,lab,comparison
    for folder,pattern in [('memory','????-??-??.jsonl'),('memory','facts-????-??-??.jsonl'),('reports','????-??-??.json')]:
        for path in (root/folder).glob(pattern):path.unlink()
    return (dict(round=ID,initial=1000000,bets=[],started=now.isoformat(timespec='seconds'),
                 ends=(now+timedelta(hours=48)).isoformat(timespec='seconds')),dict(round=ID),dict(round=ID))

def activate(d):
    required={('en.1','Chelsea','Aston Villa'),('es.1','Athletic Club','Real Betis'),('pt.1','Rio Ave','Benfica')}
    settled={(r['league'],r['home'],r['away']) for r in d['bets']
             if r['fixture']=='2026-12-21' and r.get('ret') is not None and r.get('actual') in (0,1,2)}
    if required<=settled:d.setdefault('continuousFrom',d['updated'])
    d['awaitingResults']=0 if d.get('continuousFrom') else len(required-settled)
    return bool(d.get('continuousFrom'))

def finish_round(d,lab,paused):
    d.update(paused=paused,finished=d['updated']>=d['ends'],minimum=1000,cap=10000)
    if d.get('continuousFrom'):d.update(finished=False,minimum=10000,cap=20000)
    d['bets']=[dict(r) for r in lab['rows'] if r.get('stake')]
    d['todayCount']=sum(r['fixture']==d['updated'][:10] for r in d['bets'])
    for e in d['events']:
        e['threshold']=threshold(e['ctx'].get('state'))
        if 'lab' in e:
            e['reason']=e['lab']['reason']
            e['p']=e['lab']['p']
        if e['reason']=='Kupon demo':e['action']='demo'
    d['reasons']=dict(Counter(e['reason'] for e in d['events'] if e['action']=='skip'))
