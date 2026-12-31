"""72 godziny od pierwszego skanu po aktywacji. Brak zleceń, wszystkie kwoty w groszach."""
import json
from collections import Counter
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from math import prod
from pathlib import Path
from statistics import mean
from forma40 import tickets
from forma41 import adjust,features,clamp
from forma42 import dt,INITIAL,UNIT
from forma43 import classify

FILE=Path('memory/trial50.json')
KEYS='ABCDEFGHIJ'

def begin(d,now,path=FILE):
    old=d.get('trial50')
    if old and old['closed']:return None
    if not old:
        if path.exists():raise ValueError('Brak podsumowania 5.0')
        return dict(start=now.isoformat(),end=dt_from(now,72).isoformat(),scans=0,maxGap=0,
                    gaps=0,bets=[],rows=[],slips=[],excluded={},missed=0)
    state=json.loads(path.read_text())
    if any(old[k]!=state[k] for k in ('start','end','scans','lastScan')):raise ValueError('Nieciągłość 5.0')
    return state

def dt_from(now,hours):
    return type(now).fromtimestamp(now.timestamp()+3600*hours,now.tzinfo)

def payout(stake,odds):
    gross=(Decimal(stake)*Decimal('0.88')*prod(Decimal(str(o)) for o in odds)).quantize(Decimal(1),rounding=ROUND_HALF_UP)
    if gross>228000:gross=(gross*Decimal('.90')).quantize(Decimal(1),rounding=ROUND_HALF_UP)
    return int(gross)

def ident(s,b):
    return s+':'+str(b.get('id') or (b.get('fixture'),b.get('league'),b.get('home'),b.get('away')))

def metrics(slips):
    done=sorted([x for x in slips if 'ret' in x and not x['void']],key=lambda x:dt(x['settled']))
    held=sum(x['stake'] for x in slips if 'ret' not in x)
    turnover=sum(x['stake'] for x in done)
    curve=[INITIAL];peak=INITIAL;draw=0;days=Counter();weeks=Counter()
    for x in done:
        net=x['ret']-x['stake']
        curve.append(curve[-1]+net)
        peak=max(peak,curve[-1]);draw=max(draw,(peak-curve[-1])/peak)
        day=dt(x['settled'])
        days[day.date().isoformat()]+=net
        weeks[day.strftime('%G-W%V')]+=net
    wins=sum(x['ret']>0 for x in done)
    balance=curve[-1];net=balance-INITIAL
    return dict(balance=balance,free=balance-held,held=held,net=net,count=len(slips),turnover=turnover,
                wins=wins,losses=len(done)-wins,open=sum('ret' not in x for x in slips),
                void=sum(bool(x.get('void')) for x in slips),roi=round(100*net/turnover,2) if turnover else None,
                drawdown=round(draw*100,2),curve=curve,days=dict(days),weeks=dict(weeks))

def audit(rows):
    sample=[r for r in rows if r.get('outcome') in ('W','L')]
    def err(k):
        return round(mean((r[k]-int(r['outcome']=='W'))**2 for r in sample),6) if sample else None
    return dict(n=len(sample),base=err('base'),candidate=err('candidate'),used=err('p'),
                bias=round(mean(r['p']-int(r['outcome']=='W') for r in sample),4) if sample else None)

def prediction(s,b,prior,leagues):
    p=b['p'][b['side']];phase=b.get('phase','pre')
    group='/'.join([s,phase,str(b.get('league') or b.get('event') or '-')])
    local=[r for r in prior if r['group']==group]
    sample=local if len(local)>=20 else [r for r in prior if r['sport']==s and r['phase']==phase]
    shift,notes=features(s,b,leagues.get(b.get('league'),[]))
    if s=='football':
        from bot import norm,ft
        pair=[norm(b['home']),norm(b['away'])]
        games=[]
        for m in leagues.get(b['league'],[]):
            if not m.get('date') or m['date']>=b['fixture'] or not ft(m):continue
            teams=[norm(m['team1']),norm(m['team2'])]
            if set(teams)==set(pair):
                a,c=ft(m)
                games.append((m['date'],(a-c)*(1 if teams==pair else -1)))
        if games:
            recent=sorted(games,reverse=True)[:5]
            notes.append('Bezpośrednie mecze · '+str(len(recent)))
            shift+=.02*clamp(mean(v for _,v in recent))*(1-b['side'])
        ctx=b.get('ctx',{})
        if ctx.get('lineups'):notes.append('Dostępne składy')
        if ctx.get('weather'):notes.append('Dostępna pogoda')
    if b.get('opening'):
        start=b['opening'][b['side']]
        if isinstance(start,(int,float)) and start>1:
            change=b['od']/start-1
            notes.append('Zmiana względem pierwszego kursu %+.1f%%'%(100*change))
            if abs(change)>.25:notes.append('Duża zmiana kursu')
    offset=clamp(2*sum(int(r['outcome']=='W')-r['base'] for r in sample)/(40+len(sample)),.15)
    q=adjust(p,clamp(shift+offset,.25))
    check=audit(sample)
    weight=.5
    if check['n']>=20:
        diff=check['candidate']-check['base']
        weight=0 if diff>.002 else 1 if diff<-.002 else .5
    if not weight:notes.append('Powrót do bazy · większy błąd korekty')
    return dict(base=p,candidate=q,p=p+weight*(q-p),weight=weight,offset=offset,notes=notes,
                phase=phase,group=group,sport=s,learned=len(sample))

def close_slips(slips,lookup):
    for x in slips:
        if 'ret' in x:continue
        legs=[lookup[i] for i in x['legs']]
        if any('outcome' not in r for r in legs):continue
        active=[r for r in legs if r['outcome']!='V']
        amount=x['stake'] if not active else 0 if any(r['outcome']=='L' for r in active) else payout(x['stake'],[r['od'] for r in active])
        x.update(ret=amount,void=not active,settled=max((r['settled'] for r in legs),key=dt))

def add(state,now,leagues,issues):
    rows=state['rows'];slips=state['slips'];lookup={r['id']:r for r in rows}
    previous=dt(state.get('lastScan',state['start']))
    end=dt(state['end'])
    if now<previous:raise ValueError('Cofnięcie czasu')
    gap=round((min(now,end)-previous).total_seconds()/60,2)
    state['maxGap']=max(gap,state['maxGap'])
    state['gaps']+=int(gap>15)
    if now<end:
        state['scans']+=1
        state['lastScan']=now.isoformat()
        state.setdefault('first',now.isoformat())
        new=[];excluded=Counter()
        for s,b in sorted(tickets(state),key=lambda z:dt(z[1]['at'])):
            at=dt(b['at']);key=ident(s,b)
            if not dt(state['start'])<=at<=now:continue
            r=lookup.get(key)
            if r:
                if r['at']!=b['at'] or 'outcome' in r or b.get('ret') is None:continue
                if not b.get('settledAt') or not dt(r['accepted'])<=dt(b['settledAt'])<=now:continue
                if type(b['ret'])!=int or b['ret']<0:continue
                # Czas pierwszego potwierdzenia w tej serii, bez wstecznego kredytowania.
                r.update(settled=now.isoformat(),outcome='V' if b.get('void') else 'W' if b['ret'] else 'L',
                         result=b.get('result'))
                continue
            if 'base' not in classify(s,b) or (now-dt(b['quoted'])).total_seconds()>(60 if b.get('phase')=='in' else 900):
                excluded['Modelowe lub bez świeżej wyceny']+=1;continue
            if b.get('ret') is not None or at<previous:
                excluded['Spóźnione']+=1;continue
            if b.get('phase')=='pre' and b.get('kick') and dt(b['kick'])<=now:
                excluded['Po starcie']+=1;continue
            teams=b.get('teams') or [b.get('home'),'Remis',b.get('away')]
            prior=[x for x in rows if x.get('outcome') in ('W','L') and dt(x['settled'])<at]
            pred=prediction(s,b,prior,leagues)
            r=dict(id=key,at=b['at'],accepted=now.isoformat(),quoted=b['quoted'],kick=b.get('kick'),name=b.get('name') or ' – '.join(teams),
                   pick=teams[b['side']],teams=teams,book=b['book'],od=b['od'],**pred)
            r['edge']=round(r['p']*payout(UNIT,[r['od']])/UNIT-1,6)
            new.append(r);rows.append(r);lookup[key]=r
        state['excluded']=dict(excluded)
        # Zlecenia skanu korzystają wyłącznie ze środków dostępnych przed jego rozliczeniami.
        accounts={k:metrics([x for x in slips if x['k']==k]) for k in KEYS}
        contenders=[k for k in 'BCDEFG' if accounts[k]['wins']+accounts[k]['losses']>=20 and accounts[k]['net']>0]
        auto=max(contenders,key=lambda k:accounts[k]['roi']) if contenders else 'E'
        state['auto']=auto
        def enter(k,legs,stake=UNIT):
            if accounts[k]['free']<stake:
                state['missed']+=1;return
            accounts[k]['free']-=stake
            slips.append(dict(k=k,legs=[r['id'] for r in legs],stake=stake,at=now.isoformat(),rule=auto if k=='J' else k))
        pairs={}
        for r in new:
            p=r['p'];edge=r['edge']
            rules=dict(A=True,B=p>=.70,C=p>=.80,D=p>=.90,E=edge>=.05,F=edge>=.10,G=r['phase']=='in')
            rules['J']=rules[auto]
            for k,yes in rules.items():
                if yes:enter(k,[r])
            if edge>=.05:
                stake=UNIT*(3 if p>=.8 and edge>=.1 else 2 if p>=.7 else 1)
                if p*payout(stake,[r['od']])/stake>=1.05:enter('H',[r],stake)
            if r['phase']=='pre' and r['kick'] and dt(r['kick'])>now and p*r['od']>1:
                pairs.setdefault((r['book'],r['sport']),[]).append(r)
        for group in pairs.values():
            pool=sorted(group,key=lambda r:-r['edge'])
            while pool:
                a=pool.pop(0)
                for i,b in enumerate(pool):
                    if set(a['teams'])&set(b['teams']):continue
                    if a['p']*b['p']*payout(UNIT,[a['od'],b['od']])>=UNIT*1.05:
                        enter('I',[a,pool.pop(i)]);break
        close_slips(slips,lookup)
    accounts={k:metrics([x for x in slips if x['k']==k]) for k in KEYS}
    if len(lookup)!=len(rows):raise ValueError('Powtórzony mecz')
    for k,a in accounts.items():
        ids=[i for x in slips if x['k']==k for i in x['legs']]
        if len(set(ids))!=len(ids) or a['free']<0 or a['free']+a['held']!=a['balance'] or a['count']!=sum(a[z] for z in ('open','wins','losses','void')):
            raise ValueError('Niespójność portfela '+k)
    out={k:state.get(k) for k in ('start','end','first','lastScan','scans','maxGap','gaps','rows','slips','excluded','auto','missed')}
    out['lossNotes']=dict(Counter(note for r in rows if r.get('outcome')=='L' for note in r['notes']).most_common(8))
    out['late']=sum('outcome' not in r and r.get('kick') is not None and (min(end,now)-dt(r['kick'])).total_seconds()>21600 for r in rows)
    out.update(closed=now>=end,accounts=accounts,issues=issues,audit=audit(rows),books=dict(Counter(r['book'] for r in rows)),
               groups={g:audit([r for r in rows if r['group']==g]) for g in sorted({r['group'] for r in rows})})
    return out

def finish(state,d,leagues,now,issues,path=FILE):
    if now<dt(state['end']):recover(state,d,now)
    summary=add(state,now,leagues,issues)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(state,ensure_ascii=False,allow_nan=False,separators=(',',':')))
    tmp.replace(path)
    d['trial50']=summary

def recover(state,d,now):
    # Drugi dziennik może potwierdzić wynik, nigdy kwotę wypłaty ani typ.
    sources={ident(s,b):b for s,b in tickets(d) if b.get('settledAt') and b.get('result') is not None}
    for s,b in tickets(state):
        if 'ret' in b or s=='football':continue
        other=sources.get(ident(s,b))
        if not other or other.get('void') or other.get('kick')!=b.get('kick'):continue
        if not dt(b['at'])<=dt(other['settledAt'])<=now:continue
        ids=b.get('ids') or []
        if len(set(ids))!=2 or ids!=other.get('ids'):continue
        score=other['result']
        if not isinstance(score,list) or len(score)!=2 or not all(type(v)==int and v>=0 for v in score) or score[0]==score[1]:continue
        win=score[b['side']]>score[1-b['side']]
        b.update(ret=round(b['stake']*b['od']) if win else 0,result=score,settledAt=now.isoformat(),backup=True)

def football(state,d,lab,leagues,now,settle,paused):
    from trial_source import football as qualify
    # Zachowaj możliwość późniejszego wejścia po faktycznym pojawieniu się kursu.
    from copy import deepcopy
    d=dict(d,events=deepcopy(d['events']))
    tracks=state.setdefault('prices',{})
    for event in d['events']:
        ctx=event.get('ctx',{})
        if ctx.get('state') not in ('in','pre'):continue
        from forma_lab import quote
        if ctx.get('live50') and not event.get('prices') and not event.get('quoted'):
            event['quote50']=ctx['live50']
        book,odds=quote(event,now)
        if not book or not odds:continue
        key=str((now.date().isoformat(),event['league'],event['home'],event['away'],ctx['state'],book))
        tracks.setdefault(key,odds)
    qualify(state,d,lab,leagues,now,settle,paused)
    state['bets']=[b for b in state['bets'] if 'modelow' not in b['book'].lower()]
    for b in state['bets']:
        key=str((b['fixture'],b['league'],b['home'],b['away'],b['phase'],b['book']))
        if key in tracks:b.setdefault('opening',tracks[key])

def live_price(offers,now):
    # Wymagany jawny rynek bieżący, bez kursów zamknięcia sprzed meczu.
    for o in offers or []:
        try:
            if o.get('isLive') is not True or o.get('isSuspended'):continue
            at=dt(o['lastUpdated'])
            if not 0<=(now-at).total_seconds()<=60:continue
            book=o['provider']['name']
            if not isinstance(book,str) or not book.strip():continue
            raw=[int(o[k]['moneyLine']) for k in ('homeTeamOdds','drawOdds','awayTeamOdds')]
            if min(map(abs,raw))<100:continue
            odds=[round(1+(v/100 if v>0 else -100/v),5) for v in raw]
            if 1<=sum(1/v for v in odds)<=1.25:
                return dict(book='ESPN · '+book,odds=odds,at=at.isoformat())
        except (KeyError,AttributeError,TypeError,ValueError,OverflowError):continue
