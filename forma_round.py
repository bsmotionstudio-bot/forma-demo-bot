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

def finish_round(d,lab,paused):
    d.update(paused=paused,finished=d['updated']>=d['ends'],minimum=1000,cap=10000)
    d['bets']=[dict(r) for r in lab['rows'] if r.get('stake')]
    for e in d['events']:
        e['threshold']=threshold(e['ctx'].get('state'))
        if 'lab' in e:
            e['reason']=e['lab']['reason']
            e['p']=e['lab']['p']
        if e['reason']=='Kupon demo':e['action']='demo'
    d['reasons']=dict(Counter(e['reason'] for e in d['events'] if e['action']=='skip'))
