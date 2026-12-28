"""NBA demo only. All dates in the UI are Warsaw dates, money in grosze."""
import json, math, urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from forma_lab import threshold, stake38, strategy, wallet

BASE='https://site.api.espn.com/apis/site/v2/sports/basketball/nba/'
PL=ZoneInfo('Europe/Warsaw')
ET=ZoneInfo('America/New_York')
def read(path):
    try:
        with urllib.request.urlopen(BASE+path,timeout=9) as f:
            return json.loads(f.read(16000000))
    except Exception as exc:
        print('NBA',path,type(exc).__name__,getattr(exc,'code',None))
        return {}

def stamp(value):
    return datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(PL)

def prices(items):
    for o in items or []:
        try:
            book=o['provider']['name']
            if not book:continue
            for raw in [[o.get('moneyline',{}).get(k,{}).get('close',{}).get('odds') for k in ('home','away')],
                        [(o.get(k+'TeamOdds') or {}).get('moneyLine') for k in ('home','away')]]:
                if None in raw:continue
                a,b=[int(str(x).replace('−','-')) for x in raw]
                if min(abs(a),abs(b))<100:continue
                odds=[round(1+(x/100 if x>0 else -100/x),5) for x in (a,b)]
                if 1<=sum(1/x for x in odds)<=1.18:return book,odds
        except (ValueError,TypeError,KeyError,AttributeError):continue
    return None,None

def parse(e):
    c=e['competitions'][0]
    pair={t['homeAway']:t for t in c['competitors']}
    teams=[pair[k] for k in ('home','away')]
    st=c['status']; typ=st['type']
    ids=[str(t['team']['id']) for t in teams]
    if len(set(ids))!=2:raise ValueError()
    return dict(id=str(e['id']),kick=stamp(e['date']).isoformat(),ids=ids,
                teams=[t['team']['displayName'] for t in teams],state=typ['state'],
                status=typ['name'],complete=typ.get('completed',False),
                score=[int(t.get('score') or 0) for t in teams],
                period=int(st.get('period') or 0),clock=st.get('displayClock',''),
                seconds=float(st.get('clock') or 0),market=c.get('odds') or [])

def final(m):
    return m['complete'] and m['status']=='STATUS_FINAL' and min(m['score'])>0 and m['score'][0]!=m['score'][1]

def settle(b,m):
    if 'ret' in b or b['id']!=m['id'] or b['ids']!=m['ids']:return
    if m['status'] in ('STATUS_CANCELED','STATUS_CANCELLED'):
        b.update(ret=b['stake'],void=True)
    elif final(m):
        win=m['score'][b['side']]>m['score'][1-b['side']]
        b.update(ret=round(b['stake']*b['od']) if win else 0,result=m['score'])

def history(games,now):
    rows=defaultdict(list); elo=defaultdict(lambda:1500.)
    for m in sorted(games,key=lambda x:x['kick']):
        if not final(m) or stamp(m['kick'])>=now:continue
        h,a=m['ids']; margin=m['score'][0]-m['score'][1]
        delta=22*((margin>0)-1/(1+10**((elo[a]-elo[h]-55)/400)))
        elo[h]+=delta;elo[a]-=delta
        for team,diff in ((h,margin),(a,-margin)):
            rows[team].append((stamp(m['kick']),diff))
    return rows,elo

def forecast(m,rows,elo):
    h,a=m['ids']; start=stamp(m['kick'])
    series=[rows[t][-10:] for t in (h,a)]
    m['n']=[len(s) for s in series]
    if min(m['n'])<8:return False
    m['wins']=[sum(v>0 for _,v in s) for s in series]
    m['margin']=[round(sum(max(-25,min(25,v)) for _,v in s)/len(s),2) for s in series]
    m['rest']=[round((start-s[-1][0]).total_seconds()/3600) for s in series]
    if min(m['rest'])<12:return False
    diff=2.2+.55*(m['margin'][0]-m['margin'][1])+1.5*((m['rest'][1]<32)-(m['rest'][0]<32))
    form=1/(1+math.exp(-diff/8))
    rating=1/(1+10**((elo[a]-elo[h]-55)/400))
    pre=.5*(form+rating)
    prob=pre
    if m['state']=='in':
        left=max(0,4-m['period'])*720+m['seconds']
        lead=m['score'][0]-m['score'][1]
        prob=1/(1+math.exp(-max(-10,min(10,(lead+diff*left/2880)/(8*math.sqrt(max(60,left)/2880))))))
    m.update(p=[round(prob,5),round(1-prob,5)],side=int(prob<.5),
             models={'elo':[rating,1-rating],'Forma':[form,1-form]})
    return True

def absences(data):
    out={}
    for team in data.get('injuries') or []:
        key=str((team.get('team') or {}).get('id') or team.get('id',''))
        out[key]=[[x.get('athlete',{}).get('displayName','?'),x.get('status','?')] for x in team.get('injuries',[])]
    return out

def players(summary):
    out={}
    for t in (summary.get('boxscore') or {}).get('players',[]):
        entries=[a for s in t.get('statistics',[]) for a in s.get('athletes',[]) if a.get('starter')]
        names=[a['athlete']['displayName'] for a in entries]
        if len(set(names))==5:out[str(t['team']['id'])]=names
    return out

def decide(m,bets,now,paused,reserved=0):
    if any(b['id']==m['id'] for b in bets):return 'Kupon zapisany'
    if paused:return 'Pauza'
    live=m['state']=='in'
    if m['status'] not in ('STATUS_SCHEDULED','STATUS_IN_PROGRESS','STATUS_HALFTIME','STATUS_END_PERIOD'):return 'Brak potwierdzenia gry'
    if not live and (stamp(m['kick'])-now).total_seconds()<300:return 'Za blisko startu'
    if not m.get('p'):return 'Brak 8 wyników lub niespójny terminarz'
    k=m['side']; p=m['p'][k]
    if p<threshold(m['state']):return 'Poniżej progu'
    if k!=int(m['models']['elo'][1]>.5) or k!=int(m['models']['Forma'][1]>.5):return 'Rozbieżność modeli'
    if not m.get('odds'):return 'Brak potwierdzonego kursu LIVE' if live else 'Brak kursu na zwycięstwo'
    if strategy(bets,m['state'],m['book'],p*m['odds'][k]<=1):return 'Pauza po 20 próbach'
    if not 0<=(now-stamp(m['quoted'])).total_seconds()<=(60 if live else 900):return 'Nieaktualny odczyt'
    od=m['odds'][k];edge=p*od-1
    risks=[] if all(m.get('starters',[])) and len(m.get('starters',[]))==2 and m.get('absent')==[[],[]] else ['Niepełne składy lub absencje']
    b={key:m[key] for key in ('id','kick','teams','ids','p','side','book','odds','models','quoted')}
    b.update(rawP=m.get('rawP',m['p']),power=m.get('power',1))
    b.update(phase=m['state'],at=now.isoformat(),od=od,edge=round(edge,5),control=edge<=0,evidence=dict(risks=risks),ctx={},players=[])
    b['restAtPick']=m.get('rest')
    b['startersAtPick']=m.get('starters')
    b['diagnostics']=['Składy potwierdzone' if len(m.get('starters',[]))==2 and all(m['starters']) else 'Brak pełnych składów',
        'Zgłoszone absencje' if any(m.get('absent') or []) else 'Bez absencji' if m.get('absent')==[[],[]] else 'Brak informacji o absencjach',
        'Odpoczynek poniżej 32 h' if min(m.get('rest') or [99])<32 else 'Odpoczynek od 32 h' if m.get('rest') else 'Brak danych o odpoczynku']
    b['diagnostic']=bool(risks)
    b['stake']=10000
    if (reserved(bets,b) if callable(reserved) else wallet(bets,1000000)['free']-reserved)<b['stake']:return 'Brak wolnych środków'
    b['absentAtPick']=m.get('absent')
    bets.append(b)
    return 'Kupon demo'

def scan(old,paused=False,fetch=read,clock=lambda:datetime.now(PL).replace(microsecond=0),reserved=0):
    now=clock(); day=now.astimezone(ET).date()
    bets=deepcopy(old.get('bets',[]))
    dates={day+timedelta(days=i) for i in (-1,0,1)}
    dates.update(stamp(b['kick']).astimezone(ET).date() for b in bets if 'ret' not in b)
    dates=sorted(dates,reverse=True)[:12]
    def board(d):return 'scoreboard?limit=500&dates='+d
    days=[(day-timedelta(days=i)).strftime('%Y%m%d') for i in range(2,30)]
    cache={k:v for k,v in old.get('history',{}).items() if k in days}
    paths=[board(k) for k in days if k not in cache]
    paths.extend(board(d.strftime('%Y%m%d')) for d in dates)
    paths.append('injuries')
    games={};errors=[]
    for batch in cache.values():
        for key,kick,ids,score in batch:
            games[key]=dict(id=key,kick=kick,ids=ids,score=score,complete=True,status='STATUS_FINAL',state='post')
    with ThreadPoolExecutor(4) as pool:
        for path,data in zip(paths,pool.map(fetch,paths)):
            if path=='injuries':
                injury=absences(data)
                if not injury:errors.append('Brak raportu absencji')
                continue
            if 'events' not in data:errors.append('Brak terminarza '+path.split('=')[-1])
            batch=[]
            for event in data.get('events',[]):
                try:
                    m=parse(event);games[m['id']]=m
                    if final(m):batch.append([m['id'],m['kick'],m['ids'],m['score']])
                except (KeyError,TypeError,ValueError,IndexError):errors.append('Niepełny zapis meczu')
            key=path.split('=')[-1]
            if key in days and 'events' in data and len(batch)==len(data['events']):cache[key]=batch
        rows,elo=history(games.values(),now)
        for b in bets:
            if b['id'] in games and 'ret' not in b:
                settle(b,games[b['id']])
                if 'ret' in b:b['settledAt']=clock().isoformat()
        current=[m for m in games.values() if m['state'] in ('pre','in') and -8*3600<(stamp(m['kick'])-now).total_seconds()<=86400]
        current.sort(key=lambda m:m['kick'])
        def details(m):
            if m['state']=='in' or not prices(m['market'])[0] or (stamp(m['kick'])-now).total_seconds()<3600:
                return fetch('summary?event='+m['id'])
            return {}
        for m,s in zip(current,pool.map(details,current)):
            info=players(s)
            m['starters']=[info.get(t) for t in m['ids']]
            injuries={**injury,**absences(s)}
            m['absent']=[injuries.get(t) for t in m['ids']]
            previous=next((x for x in old.get('events',[]) if x['id']==m['id']),None)
            if previous:
                m['changed']=previous.get('changed')
                if previous.get('absent')!=m['absent'] or previous.get('starters')!=m['starters']:
                    m['changed']=now.isoformat()
            market=m.pop('market')
            forecast(m,rows,elo)
            from forma_ai import apply
            apply('nba',m['state'],m)
            if m['state']=='pre':
                m['book'],m['odds']=prices([o for o in market+(s.get('pickcenter') or []) if not o.get('isLive')])
                m['quoted']=now.isoformat()
            else:
                # A pre-game closing price is never a live price.
                live=[x for x in s.get('pickcenter') or [] if x.get('isLive') is True and x.get('lastUpdated')]
                if live and m['period'] and all(m['starters']):
                    m['book'],m['odds']=prices(live[:1])
                    m['quoted']=stamp(live[0]['lastUpdated']).isoformat()
            m['reason']=decide(m,bets,clock(),paused,reserved)
    print('NBA',len(games),'events',len(current),'active',len(bets),'tickets',errors)
    return dict(history=cache,updated=clock().isoformat(),bets=bets,events=current,errors=list(dict.fromkeys(errors)),account=wallet(bets,1000000),paused=paused)
