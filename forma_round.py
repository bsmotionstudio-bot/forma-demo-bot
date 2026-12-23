from collections import Counter
from forma_lab import threshold

def resume(d,lab,comparison,now):
    # Keep the ledger, training rows and comparison wallets together.
    ids={state.get('round') for state in (d,lab,comparison)}
    if len(ids)!=1 or (not d.get('round') and (d.get('bets') or lab or comparison)):
        raise ValueError('Niespójne rejestry symulacji')
    for state in (d,lab,comparison):
        state['round']='football-continuous'
    d.setdefault('initial',1000000)
    d.setdefault('bets',[])
    d.setdefault('started',now.isoformat(timespec='seconds'))
    for key in ('ends','experimentStart','target','periods','period','awaitingResults','continuousFrom'):
        d.pop(key,None)
    d.update(finished=False,minimum=10000,cap=50000)
    return d,lab,comparison

def finish_round(d,lab,paused):
    d.update(paused=paused,finished=False,minimum=10000,cap=50000)
    d['bets']=[dict(r) for r in lab['rows'] if r.get('stake')]
    d['todayCount']=sum(r['fixture']==d['updated'][:10] for r in d['bets'])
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
