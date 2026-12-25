"""Prospective 72-hour demo cohort. All amounts in grosze."""
from collections import Counter, defaultdict
from datetime import datetime
from statistics import mean
from forma_ai import SPORTS, PL, dt, group

def metrics(rows):
    paid=[b for b in rows if b.get('ret') is not None and not b.get('void')]
    stake=sum(b['stake'] for b in paid)
    net=sum(b['ret'] for b in paid)-stake
    pairs=[(b['p'][b['side']],int(b['ret']>0)) for b in paid]
    return dict(count=len(rows),n=len(paid),open=sum(b.get('ret') is None for b in rows),
                void=sum(bool(b.get('void')) for b in rows),stake=stake,net=net,
                roi=round(100*net/stake,2) if stake else None,
                wins=sum(y for p,y in pairs),prob=round(mean(p for p,y in pairs),5) if pairs else None,
                brier=round(mean((p-y)**2 for p,y in pairs),5) if pairs else None)

def snapshot(d,comparison,start,now,previous):
    first=dt(previous.get('start') or start.isoformat()).timestamp()
    end=first+72*3600
    days=[set() for _ in range(3)]
    groups=defaultdict(lambda:defaultdict(list))
    rows=[]
    reasons=previous.get('reasons',{})
    def inside(b):
        return b.get('at') and first<=dt(b['at']).timestamp()<end
    for s in SPORTS:
        source=d if s=='football' else d.get(s,{})
        counts=Counter(reasons.get(s,{}))
        if now.timestamp()<end and source.get('updated') and dt(source['updated'])>=start:
            events=source.get('events',[])
            if not events:counts['Brak spotkań w skanie']+=1
            for e in events:
                reason=(e.get('lab') or {}).get('reason') or e.get('reason')
                if reason:counts[reason]+=1
                elif not e.get('p'):counts['Brak prognozy']+=1
                elif not e.get('odds') and not e.get('prices'):counts['Brak kursu']+=1
        reasons[s]=dict(counts.most_common(15))
        for b in source.get('bets',[]):
            if not inside(b):continue
            category=group(b)
            book=b.get('book') or 'Brak źródła'
            prob=b['p'][b['side']]
            lo=min(90,int(prob*10)*10)
            day=int((dt(b['at']).timestamp()-first)//86400)
            days[day].add((s,b.get('id') or (b.get('fixture'),b.get('league'),b.get('name'))))
            rows.append(b)
            if s=='football' and b.get('models'):
                for name,vector in b['models'].items():
                    if len(vector)!=len(b.get('odds') or []):continue
                    side=max(range(len(vector)),key=vector.__getitem__)
                    sim=dict(b,side=side,p=vector,stake=10000)
                    if b.get('actual') is not None:
                        sim['ret']=round(10000*b['odds'][side]) if side==b['actual'] else 0
                    if category!='Modelowa':groups['paired'][b.get('phase','pre').replace('pre','Przed meczem').replace('in','LIVE')+' · '+name].append(sim)
            for key,label in [('sports',s),('wallet',category),('source',book.replace('Draft Kings','DraftKings')),
                              ('stake',str(b['stake']//100)+' zł'),('confidence',f'{lo}–<{lo+10}%'),
                              ('phase','LIVE' if b.get('phase')=='in' else 'Przed meczem')]:
                groups[key][label].append(b)
            if s=='nba':
                for label in b.get('diagnostics',[]):groups['nba'][label].append(b)
            b.setdefault('stakeReason', 'Próba diagnostyczna' if b.get('diagnostic') else 'Próba kontrolna' if category=='Kontrolna' else 'Kurs modelowy' if category=='Modelowa' else 'Limit testu 200 zł' if b.get('proposedStake',0)>b['stake'] else 'Stała stawka dyscypliny' if s not in ('football','nba') else 'Ryzyko lub brak zgodności modeli' if b['stake']==10000 else 'Zgodność modeli i próg przewagi')
            groups['why'][b['stakeReason']].append(b)
            if category=='Główna':
                for name,model in [('100 zł',10000),('500 zł',50000)]:
                    sim=dict(b,stake=model)
                    if b.get('ret') is not None:
                        sim['ret']=model if b.get('void') else round(model*b['od']) if b['ret'] else 0
                    groups['shadow'][name].append(sim)
    for k,v in comparison.get('wallets',{}).items():
        groups['comparison'][k]=[b for b in v if inside(b)]
    weights={phase:{k:v['weight'] for k,v in models.items()} for phase,models in d.get('lab',{}).get('stats',{}).items()}
    log=previous.get('weights',[])
    if not log or log[-1]['value']!=weights:
        log.append(dict(at=now.isoformat(),value=weights,reason='Przeliczenie po rozliczeniach' if log else 'Stan początkowy'))
    return dict(start=datetime.fromtimestamp(first,PL).isoformat(),end=datetime.fromtimestamp(end,PL).isoformat(),
                days=list(map(len,days)),total=metrics(rows),weights=log,reasons=reasons,
                groups={k:{name:metrics(v) for name,v in part.items()} for k,part in groups.items()})
