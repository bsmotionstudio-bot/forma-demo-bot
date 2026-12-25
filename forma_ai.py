"""Prospective calibration and audit of the single demo portfolio."""
import json
from datetime import datetime
from pathlib import Path
from statistics import mean, stdev
from collections import defaultdict
from zoneinfo import ZoneInfo

PL=ZoneInfo('Europe/Warsaw')
SPORTS=('football','nba','cs2','nhl','tennis','dota')
NAMES=('Główna','Kontrolna','Modelowa','Bez klasyfikacji')
ACTIVE={}
POWERS=(1.0,.8,1.2)

def dt(v):
    x=datetime.fromisoformat(v.replace('Z','+00:00'))
    return x.astimezone(PL) if x.tzinfo else x.replace(tzinfo=PL)

def configure(state):
    ACTIVE.clear()
    ACTIVE.update({k:v['power'] for k,v in state.get('models',{}).items() if v.get('power') in POWERS})

def scale(p,w):
    if w==1:return list(p)
    a=[x**w for x in p]
    return [x/sum(a) for x in a]

def apply(s,phase,e):
    if not e.get('p'):return
    w=ACTIVE.get(s+'/'+phase,1.)
    raw=e.setdefault('rawP',e['p'])
    e.update(power=w,p=scale(raw,w))

def brier(p,y):
    return sum((x-int(i==y))**2 for i,x in enumerate(p))

def evaluate(rows,w):
    scores=[];profits=[]
    for r in rows:
        p=scale(r['raw'],w);k=r['side']
        scores.append(brier(p,r['y']))
        if r.get('od') and p[k]>=r['threshold'] and p[k]*r['od']>1:
            profits.append((r['od'] if r['y']==k else 0)-1)
    return dict(brier=round(mean(scores),6),n=len(profits),units=round(sum(profits),4),
                roi=round(mean(profits)*100,2) if profits else None)

def learn(m,rows,now):
    rows=sorted(rows,key=lambda r:r['at'])
    w=m.setdefault('power',1.)
    m['n']=len(rows)
    if rows:m['current']=evaluate(rows,w)
    if 'candidate' not in m:
        train=[r for r in rows if r['at']>m.get('retryAfter',0)]
        if len(rows)<100 or ('retryAfter' in m and len(train)<50):return
        options={v:evaluate(rows,v) for v in POWERS}
        best=min((v for v in POWERS if v!=w),key=lambda v:options[v]['brier'])
        m.update(trained=len(rows),alternatives={str(v):x for v,x in options.items()},retryAfter=now)
        if options[best]['brier']+.005>=options[w]['brier']:return
        m.update(candidate=best,frozen=now,validation=0)
        return
    trial=[r for r in rows if r['at']>m['frozen']]
    m['validation']=len(trial)
    if len(trial)<50:return
    v=m['candidate']
    old=evaluate(trial,w);new=evaluate(trial,v)
    m.update(old=old,new=new)
    diffs=[brier(scale(r['raw'],w),r['y'])-brier(scale(r['raw'],v),r['y']) for r in trial]
    better=mean(diffs)>max(.005,1.96*stdev(diffs)/len(trial)**.5) and sum(diffs[-25:])>0
    if better and min(old['n'],new['n'])<20:return
    accept=better and new['roi']>=old['roi'] and new['units']>=old['units']
    reason='Poprawa błędu i wyników na nowych danych' if accept else 'Brak stabilnej poprawy błędu' if not better else 'Pogorszenie ROI lub wyniku'
    if accept:m.update(power=v,current=evaluate(rows,v))
    m.setdefault('log',[]).append(dict(at=now,before=w,test=v,accepted=accept,reason=reason,old=old,new=new,n=len(trial)))
    m.pop('candidate');m.update(retryAfter=now)

def group(b):
    if 'modelowy' in str(b.get('book')):return NAMES[2]
    if b.get('diagnostic'):return 'Diagnostyczna NBA'
    if b.get('control') or (b.get('edge') is not None and b['edge']<=0):return NAMES[1]
    return NAMES[0] if b.get('edge') is not None else NAMES[3]

def summary(rows):
    closed=sorted((r for r in rows if r.get('ret') is not None),key=lambda r:r['end'])
    cash=peak=dd=cost=0
    for b in closed:
        cost+=b['stake'];cash+=b['ret']-b['stake']
        peak=max(peak,cash);dd=max(dd,peak-cash)
    recent=sum(b['ret']-b['stake'] for b in closed[-20:]) if len(closed)>=20 else None
    return dict(n=len(closed),open=len(rows)-len(closed),net=cash,drawdown=dd,last20=recent,
                wins=sum(b['ret']>b['stake'] for b in closed),roi=round(100*cash/cost,2) if cost else None)

def split(rows,field):
    groups=defaultdict(list)
    for r in rows:groups[r[field]].append(r)
    return {k:summary(v) for k,v in sorted(groups.items())}

def outcome(r):
    if r.get('void'):return
    if r.get('actual') is not None:return r['actual']
    a=r.get('result')
    if isinstance(a,list) and len(a)==2 and a[0]!=a[1]:return int(a[1]>a[0])

def sample(r):
    k=r['side'];a=r.get('odds')
    od=None if 'modelowy' in str(r.get('book')) else r.get('od') or (a[k] if a else None)
    return dict(at=dt(r['at']).timestamp(),raw=r.get('rawP',r['p']),side=k,y=outcome(r),od=od,
                threshold=.55 if r.get('phase')=='in' else .4)

def collect(d,lab,states,state,now):
    sets=defaultdict(list)
    def add(s,r):
        if r.get('p') and outcome(r) is not None and not r.get('retry'):
            sets[s+'/'+r.get('phase','pre')].append(sample(r))
    for r in lab.get('rows',[]):add('football',r)
    for s,a in states.items():
        for r in a.get('predictions',{}).values():add(s,r)
    for s in ('nba','cs2'):
        a=d.get(s,{})
        records=state.setdefault(s,{})
        results={}
        if s=='nba':
            for batch in a.get('history',{}).values():
                for mid,kick,ids,score in batch:results[mid]=(ids,score)
        else:
            for mid,v in a.get('history',{}).items():results[mid]=(v[1:3],v[3:])
        for r in a.get('bets',[])+a.get('events',[]):
            if not r.get('p'):continue
            phase='in' if r.get('phase',r.get('state'))=='in' else 'pre'
            if 'at' not in r and phase=='pre' and dt(r['kick'])<=now:continue
            key=str(r['id'])+'/'+phase
            rec=records.setdefault(key,dict({k:r.get(k) for k in ('id','ids','p','side','odds','book')},
                                  phase=phase,at=r.get('at',now.isoformat()),rawP=r.get('rawP',r['p'])))
            if rec['ids']==r['ids'] and outcome(r) is not None:rec['actual']=outcome(r)
        for rec in records.values():
            ids,score=results.get(rec['id'],(None,None))
            if ids==rec['ids']:rec['result']=score
            add(s,rec)
    models=state.setdefault('models',{})
    for s in SPORTS:
        for phase in ('pre','in'):
            k=s+'/'+phase
            if s in ('nhl','tennis','dota') and s not in states:continue
            learn(models.setdefault(k,{}),sets[k],now.timestamp())
    return models

def health(s,a,now,tracks):
    events=a.get('events',[])
    stats=dict(updated=a.get('updated'),errors=a.get('errors',[]),total=len(events),missing=0,
               noOdds=0,stale=0,late=0,partial=0)
    for e in events:
        c=e.get('ctx',{});lab=e.get('lab',e)
        if 'histori' in str(e.get('reason','')).lower() or '8 wynik' in str(e.get('reason','')):stats['missing']+=1
        if not lab.get('p'):stats['partial']+=1
        if not lab.get('odds') or 'modelowy' in str(lab.get('book')):
            stats['noOdds']+=1;continue
        live=c.get('state',e.get('state'))=='in'
        stamp=lab.get('quoted') or e.get('quoted') or a.get('updated')
        if not stamp or not 0<=(now-dt(stamp)).total_seconds()<=(60 if live else 900):
            stats['stale']+=1;continue
        if live:continue
        for b in a.get('bets',[]):
            if b.get('ret') is not None or b.get('phase')!='pre' or dt(b['kick'])<=now:continue
            if s=='football':
                if b['name']!=e['name'] or b['fixture']!=now.date().isoformat() or b['league']!=e['league']:continue
            elif e.get('id')!=b.get('id') or e.get('ids')!=b.get('ids'):continue
            if lab.get('book')==b['book']:value=lab['odds'][b['side']]
            elif s=='cs2' and e.get('tracking',{}).get('book')==b['book']:
                value=e['tracking']['last'];stamp=e['tracking']['at']
            else:continue
            key=str((s,b.get('id',b.get('name')),b['at'],b['book']))
            t=tracks.setdefault(key,dict(s=s,name=b.get('name') or ' – '.join(b['teams']),first=b['od'],
                        book=b['book'],last=b['od'],min=b['od'],max=b['od'],changes=0))
            t.update(at=stamp,min=min(t['min'],value),max=max(t['max'],value),
                     changes=t['changes']+int(t['last']!=value),last=value)
    stats['late']=sum(b.get('ret') is None and bool(b.get('kick')) and (now-dt(b['kick'])).total_seconds()>21600 for b in a.get('bets',[]))
    return stats

def audit(s,b):
    b['category']=group(b)
    od=b.get('od') or 0
    name=b.get('name') or ' – '.join(b.get('teams',[])) or 'Kupon'
    risks=list((b.get('evidence') or {}).get('risks',[]))
    y=outcome(b);p=b.get('p');k=b.get('side')
    if p and k is not None and y is not None:
        if p[k]>=.7 and k!=y:risks.append('Nietrafiony typ przy prognozie ≥70%')
        for model,v in (b.get('models') or {}).items():
            if isinstance(v,list) and max(range(len(v)),key=v.__getitem__)!=k:risks.append('Inny wybór · '+model)
    if b['category']==NAMES[2]:risks.append('Bez niezależnego kursu')
    if b['category']==NAMES[1]:risks.append('Brak dodatniej przewagi przy wyborze')
    end=b.get('settledAt')
    return dict(s=s,name=name,category=b['category'],stake=b['stake'],ret=b.get('ret'),end=dt(end).isoformat() if end else '',
                competition=str(b.get('league') or b.get('event') or s.upper()),phase=b.get('phase','pre'),
                band='Brak' if not od else '<1,50' if od<1.5 else '1,50–1,99' if od<2 else '2,00–2,99' if od<3 else '3,00+',
                risks=risks,at=b.get('at'),prob=p[k] if p and k is not None else None,
                score=round(brier(p,y),4) if p and y is not None else None)

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')))
    tmp.replace(path)

def report(d,lab,states,state,now,root=Path('.')):
    models=collect(d,lab,states,state,now)
    rows=[];checks={};tracks=state.setdefault('tracks',{})
    for s in SPORTS:
        a=d if s=='football' else d.get(s,{})
        checks[s]=health(s,a,now,tracks)
        rows.extend(audit(s,b) for b in a.get('bets',[]))
    for r in rows:
        r['segment']=' · '.join([r['category'],r['s'].upper(),('LIVE' if r['phase']=='in' else 'Przed meczem')])
        for k in ('competition','band'):
            r[k]=r['category']+' · '+r[k]
    done=sorted((r for r in rows if r['ret'] is not None),key=lambda r:r['end'],reverse=True)
    days=defaultdict(list);weeks=defaultdict(list)
    for r in done:
        if not r['end']:continue
        t=dt(r['end']);days[t.date().isoformat()].append(r);weeks[t.strftime('%G-W%V')].append(r)
    today=now.date().isoformat();week=now.strftime('%G-W%V')
    days[today];weeks[week]
    panel=dict(updated=now.isoformat(),models=models,checks=checks,recent=done[:40],
               tracks=sorted(tracks.values(),key=lambda t:t['at'],reverse=True)[:50],
               undated=sum(not r['end'] for r in done),days={},weeks={},total=summary(rows))
    for field in ('category','s','segment','competition','band'):panel[field]=split(rows,field)
    folder=root/'reports'/'ai'
    for field,periods in [('days',days),('weeks',weeks)]:
        for period,items in sorted(periods.items(),reverse=True):
            path=folder/(period+'.json')
            data=dict(total=summary(items),category=split(items,'category'),sports=split(items,'s'))
            if field=='weeks':
                data['strategies']=split(items,'segment')
                if period==week:data['models']=models
                elif path.exists():data['models']=json.loads(path.read_text()).get('models',{})
            if period==today:data['checks']=checks
            elif field=='days' and path.exists():data['checks']=json.loads(path.read_text()).get('checks',{})
            save(path,dict(data,period=period,items=items))
            if len(panel[field])<(14 if field=='days' else 8):
                panel[field][period]={k:v for k,v in data.items() if k not in ('models','checks')}
    save(root/'memory'/'ai.json',state)
    return panel
