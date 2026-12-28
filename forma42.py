"""Porównanie równoległe. Kwoty w groszach. Źródłowe kupony pozostają bez zmian."""
from collections import Counter
from statistics import mean
from forma40 import tickets
from forma41 import adjust,features,clamp
from forma_ai import dt

from datetime import timedelta
from math import isfinite
START=dt('2026-12-28T17:27:42+01:00')
END=START+timedelta(hours=72)
INITIAL=1000000
UNIT=10000
LEVELS=(0,70,80,90)

def profile(s,b):
    return s+'/'+str(b.get('phase','pre'))

def fit(history):
    def residual(rows):
        return sum(y-p for _,_,_,p,y in rows)/(len(rows)+40)
    return {key:clamp(2*residual([a for a in history if key in a[1:3]]),.18)
            for key in {k for a in history for k in a[1:3]}}

def keys(s,b):
    k=profile(s,b)
    return k,k+'/'+str(b.get('league') or '-')

def correction(weights,s,b):
    a,c=keys(s,b)
    return .6*weights.get(a,0)+.4*weights.get(c,0)

def valid(b):
    def number(x):return type(x) in (float,int) and isfinite(x)
    ps=b.get('p')
    return (isinstance(ps,list) and len(ps) in (2,3) and type(b.get('side'))==int
            and 0<=b['side']<len(ps) and all(number(p) and 0<=p<=1 for p in ps)
            and abs(sum(ps)-1)<.001 and number(b.get('od')) and b['od']>1 and bool(b.get('book')))

def validate(source):
    rows=[]
    for s,b in source:
        if not b.get('settledAt') or b.get('void') or b.get('ret') is None or not valid(b):continue
        end=dt(b['settledAt'])
        if dt(b['at'])<=end<START:
            rows.append((end,*keys(s,b),b['p'][b['side']],int(b['ret']>0),dt(b['at']),s,b))
    rows.sort(key=lambda r:r[5])
    cut=len(rows)*3//5
    split=rows[cut][5] if rows else START
    train=[r[:5] for r in rows[:cut] if r[0]<split]
    w=fit(train)
    old=[];new=[]
    for _,_,_,p,y,_,s,b in rows[cut:]:
        q=adjust(p,features(s,b)[0]+correction(w,s,b))
        old.append((p-y)**2);new.append((q-y)**2)
    return dict(train=len(train),n=len(old),base=mean(old) if old else None,
                candidate=mean(new) if new else None,weights=fit([r[:5] for r in rows]))

def account(rows,level):
    items=[x for x in rows if level in x['levels']]
    done=[x for x in items if x.get('ret') is not None and not x.get('void')]
    held=UNIT*sum(x.get('ret') is None for x in items)
    net=sum(x['ret']-UNIT for x in done)
    n=len(done)
    wins=sum(x['ret']>0 for x in done)
    return dict(balance=INITIAL+net,free=INITIAL+net-held,held=held,net=net,
                count=len(items),open=held//UNIT,void=len(items)-n-held//UNIT,
                wins=wins,losses=n-wins,roi=round(100*net/(UNIT*n),2) if n else None,
                books=dict(Counter(x['book'] for x in items)))

def audit(rows):
    paid=[x for x in rows if x.get('ret') is not None and not x.get('void')]
    return dict(n=len(paid),**{k:mean((x[k]-int(x['ret']>0))**2 for x in paid) if paid else None
                               for k in ('base','candidate','prob')})

def evaluate42(d,leagues,now,independent=None):
    if now<START:return
    source=list(tickets(independent if independent is not None else d))
    t=d.get('trial42')
    if t and t['start']!=START.isoformat():
        raise ValueError('Niezgodny okres testu')
    if not t:
        t=dict(start=START.isoformat(),end=END.isoformat(),first=now.isoformat(),
               history=validate(list(tickets(d))),rows=[],maxGap=0,scans=0,excluded=0)
    if t.get('closed'):return
    rows=t['rows']
    byid={x['id']:x for x in rows}
    previous=dt(t.get('updated',START.isoformat()))
    if now<previous:return
    stop=min(now,END)
    t['maxGap']=max(t['maxGap'],round((stop-previous).total_seconds()/60,1))
    t['lastScan']=now.isoformat() if now<END else previous.isoformat()
    t.update(updated=stop.isoformat(),closed=now>=END,scans=t['scans']+int(now<END and (not t['scans'] or now>previous)))
    def identity(s,b):
        return s+':'+str(b.get('id') or (b.get('fixture'),b.get('league'),b.get('home'),b.get('away')))
    stream=[]
    malformed=0
    for s,b in source:
        try:at=dt(b['at'])
        except (AttributeError,TypeError,KeyError,ValueError):
            malformed+=1
            continue
        if START<=at<END and at<=now:stream.append((at,s,b))
    stream.sort(key=lambda r:r[0])
    # Zapisanie momentu pierwszego potwierdzenia rozliczenia.
    def close(x,b):
        if b.get('ret') is None or x.get('ret') is not None:return
        try:at=dt(b['settledAt']) if b.get('settledAt') else now
        except (AttributeError,TypeError,ValueError):return
        if type(b['ret'])!=int or b['ret']<0:return
        if dt(x['at'])<=at<END and at<=now:
            void=bool(b.get('void') or b['ret']==b['stake'])
            x.update(ret=UNIT if void else round(UNIT*x['od']) if b['ret']>0 else 0,
                     void=void,settled=at.isoformat())
    for _,s,b in stream:
        x=byid.get(identity(s,b))
        if x and x['at']==b['at']:close(x,b)
    for at,s,b in stream:
        ident=identity(s,b)
        if ident in byid:continue
        k=b.get('side')
        ps=b.get('p')
        if not valid(b):continue
        p=ps[k]
        prior=[x for x in rows if x.get('settled') and dt(x['settled'])<at and x['candidate']!=x['base']]
        check=audit(prior)
        rollback=check['n']>=20 and check['candidate']>check['base']+.002
        shift,notes=features(s,b,leagues.get(b.get('league'),[]))
        offset=correction(t['history']['weights'],s,b)
        q=adjust(p,shift+offset)
        prob=p if rollback else q
        teams=b.get('teams') or [b.get('home'),'Remis',b.get('away')]
        if len(teams)<=k or not teams[k]:continue
        x=dict(quoted=b.get('quoted'),kick=b.get('kick'),phase=b.get('phase'),id=ident,at=b['at'],sport=s,name=b.get('name') or ' – '.join(teams),
               pick=teams[k],book=b['book'],od=b['od'],base=p,candidate=q,prob=prob,
               notes=notes,offset=offset,rollback=rollback,levels=[])
        for level in LEVELS:
            if level and prob+1e-12<level/100:continue
            cash=INITIAL+sum((r['ret'] if r.get('settled') and dt(r['settled'])<=at else 0)-UNIT
                             for r in rows if level in r['levels'])
            if cash>=UNIT:x['levels'].append(level)
        close(x,b)
        rows.append(x);byid[ident]=x
    t['excluded']=malformed+max(0,len(stream)-len(rows))
    t['noFunds']=sum(not x['levels'] for x in rows)
    t['mistakes']=dict(Counter(reason for x in rows if x.get('ret')==0
                                for reason in x['notes'] or ['Bez dodatkowych sygnałów']))
    t['bySport']={s:audit([x for x in rows if x['sport']==s]) for s in sorted({x['sport'] for x in rows})}
    t['accounts']={str(k):account(rows,k) for k in LEVELS}
    t['audit']=audit([x for x in rows if x['levels']])
    for a in t['accounts'].values():
        if a['free']<0 or a['balance']!=a['free']+a['held'] or a['count']!=a['wins']+a['losses']+a['open']+a['void']:
            raise ValueError('Niespójne saldo testu')
    d['trial42']=t
