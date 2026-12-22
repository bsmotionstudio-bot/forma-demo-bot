from datetime import timedelta,datetime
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

START=datetime.fromisoformat('2026-12-21T23:45:00+01:00')
END=START+timedelta(days=3)

def window(d):
    now=datetime.fromisoformat(d['updated'])
    d['experimentStart']=START.isoformat()
    d['ends']=END.isoformat()
    d['target']=[20,50]
    if now<START:return False
    return activate(d) and now<END

def progress(d):
    days=[dict(n=0,net=0,closed=0,stake=0) for _ in range(3)]
    for b in d['bets']:
        at=datetime.fromisoformat(b['at'])
        if not START<=at<END or b.get('version')!='3.8':continue
        row=days[(at-START).days]
        row['n']+=1
        if b.get('ret') is not None:
            row['closed']+=1
            row['net']+=b['ret']-b['stake']
            row['stake']+=b['stake']
    d['periods']=days
    d['period']=min(3,max(0,(datetime.fromisoformat(d['updated'])-START).days+1))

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
    if d.get('experimentStart'):
        progress(d)
        d.update(minimum=10000,cap=50000,finished=datetime.fromisoformat(d['updated'])>=END)
    def match_key(row):
        return row['league'],row['home'],row['away']
    tickets={match_key(b):b for b in d['bets'] if b['fixture']==d['updated'][:10]}
    for e in d['events']:
        e['threshold']=threshold(e['ctx'].get('state'))
        if 'lab' in e:
            e['reason']=e['lab']['reason']
            e['p']=e['lab']['p']
        ticket=tickets.get(match_key(e))
        if ticket:
            e.update(action='demo' if ticket['at']==d['updated'] else 'held',ticketAt=ticket['at'],stake=ticket['stake'])
            if e['reason'] in ('Kupon demo','Mecz już na kuponie'):
                e['reason']='Kupon demo'
                if 'lab' in e:e['lab']['reason']=e['reason']
    d['reasons']=dict(Counter(e['reason'] for e in d['events'] if e['action']=='skip'))
