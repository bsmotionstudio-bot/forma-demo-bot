"""Public data, simulation only."""
import json,urllib.request
from datetime import datetime,timedelta
from concurrent.futures import ThreadPoolExecutor
from forma_nba import PL,ET,stamp,prices
ESPN='https://site.api.espn.com/apis/site/v2/sports/'
DOTA='https://api.opendota.com/api/'
def read(url):
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'FORMA/1.0 (+https://github.com/bsmotionstudio-bot/forma-demo-bot)'})
        with urllib.request.urlopen(req,timeout=10) as r:return json.loads(r.read(24000000))
    except Exception as ex:
        print('MULTI',url.split('?')[0],type(ex).__name__,getattr(ex,'code',None))
        return None

def boards(now):
    today=now.astimezone(ET).date()
    return dict(nhl=ESPN+'hockey/nhl/scoreboard?dates='+today.strftime('%Y%m%d'),
                atp=ESPN+'tennis/atp/scoreboard',wta=ESPN+'tennis/wta/scoreboard',
                pro=DOTA+'proMatches',live=DOTA+'live')

from collections import defaultdict
from copy import deepcopy
from itertools import groupby
from forma_lab import threshold,strategy

def ratings(history):
    rating=defaultdict(lambda:1500.)
    games=defaultdict(list)
    for row in sorted(history.values()):
        update_rating((rating,games),row)
    return rating,games

def update_rating(model,row):
    rating,games=model
    start,h,a,x,y=row
    home=40 if h.startswith('nhl:') else 0
    delta=24*((x>y)-1/(1+10**((rating[a]-rating[h]-home)/400)))
    rating[h]+=delta;rating[a]-=delta
    games[h].append((start,x-y));games[a].append((start,y-x))

def backtest(hist):
    # Hold a full calendar day out of training, including simultaneous games.
    model=ratings({})
    scored={}
    for _,day in groupby(sorted(hist.values()),key=lambda row:row[0][:10]):
        rows=list(day)
        for start,a,b,x,y in rows:
            e=dict(ids=[a,b])
            if predict(e,model):
                e['actual']=int(y>x)
                scored[len(scored)]=e
        for row in rows:update_rating(model,row)
    return metrics(scored,set(),False)

def predict(e,model):
    rating,games=model
    a,b=e['ids']
    rows=[games[t][-10:] for t in (a,b)]
    e['n']=[len(r) for r in rows]
    e['wins']=[sum(v>0 for _,v in r) for r in rows]
    if min(e['n'])<8:return False
    advantage=40 if a.startswith('nhl:') else 0
    elo=1/(1+10**((rating[b]-rating[a]-advantage)/400))
    f,g=[(w+3)/(n+6) for w,n in zip(e['wins'],e['n'])]
    form=.5+(f-g)/2
    p=round(.7*elo+.3*form,5)
    e.update(p=[p,round(1-p,5)],side=int(p<.5),agreement=(elo-.5)*(form-.5)>=0)
    return True

def espn(league,event,c):
    hockey=league=='nhl'
    pair={t['homeAway']:t for t in c['competitors']}
    teams=[pair[k] for k in ('home','away')]
    who='team' if hockey else 'athlete'
    names=[t[who]['displayName'] for t in teams]
    ids=[league+':'+str(t[who].get('id') or t['id']) for t in teams]
    if len(set(ids))!=2 or not all(names) or any(t.split(':')[-1] in ('None','0','') for t in ids):raise ValueError()
    st=c['status']['type']
    start=stamp(c.get('startDate') or c.get('date') or event['date'])
    e=dict(id=league+':'+str(c['id']),teams=names,ids=ids,kick=start.isoformat(),state=st['state'],
           league=league.upper(),event=event['name'],status=st['name'],timed=c.get('timeValid',True))
    if hockey:
        e['goalies']=[next((p.get('athlete',{}).get('displayName') for p in t.get('probables',[]) if p.get('name')=='probableStartingGoalie'),None) for t in teams]
        score=[int(t.get('score') or 0) for t in teams]
    else:
        score=[sum(bool(s.get('winner')) for s in t.get('linescores',[])) for t in teams]
        e['rank']=[(t.get('curatedRank') or {}).get('current') for t in teams]
    if e['state']!='pre':e['score']=score
    if st.get('completed'):
        if st['name'] in ('STATUS_CANCELED','STATUS_CANCELLED','STATUS_WALKOVER','STATUS_RETIRED','STATUS_ABANDONED'):
            e['void']=True
        elif st['name']=='STATUS_FINAL' and score[0]!=score[1] and teams[int(score[1]>score[0])].get('winner') is True:
            e['actual']=int(score[1]>score[0])
    if e['state']=='pre' and e['status']=='STATUS_SCHEDULED':
        e['book'],e['odds']=prices([o for o in c.get('odds') or [] if not (o.get('moneyline') or {}).get('draw') and not o.get('isLive')])
    return e

def dota(r,live):
    ids=[r.get('team_id_'+k if live else k+'_team_id') for k in ('radiant','dire')]
    names=[r.get('team_name_'+k if live else k+'_name') for k in ('radiant','dire')]
    if not all(ids) or ids[0]==ids[1] or not all(names) or not r.get('match_id'):return
    if live and not r.get('league_id'):return
    at=datetime.fromtimestamp(r['activate_time' if live else 'start_time'],PL)
    e=dict(id='dota:'+str(r['match_id']),teams=names,ids=['dota:'+str(i) for i in ids],kick=at.isoformat(),
           state='in' if live else 'post',league='Dota 2',event=r.get('league_name') or 'Mapa turniejowa',
           score=[r.get('radiant_score'),r.get('dire_score')])
    if live:
        e.update(seconds=r.get('game_time'),lead=r.get('radiant_lead'),observed=r.get('last_update_time'),
                 heroes=[p.get('hero_id') for p in r.get('players') or [] if p.get('hero_id')])
    elif type(r.get('radiant_win'))==bool and r.get('duration',0)>0:
        e['actual']=int(not r['radiant_win'])
        e['score']=[int(not e['actual']),e['actual']]
    return e

def load(sport,state,now,get):
    day=now.astimezone(ET).date()
    urls=boards(now); jobs={};errors=[];found={};seen=set(state.get('days',[]))
    if sport=='dota':
        jobs={k:urls[k] for k in ('pro','live')}
        if len(state.get('history',{}))<1500 and state.get('before'):
            jobs['past']=DOTA+'proMatches?less_than_match_id='+str(state['before'])
    else:
        for league in (['nhl'] if sport=='nhl' else ['atp','wta']):
            base=urls[league].split('?')[0]+'?dates='
            shifts=list(range(-1,5)) if sport=='nhl' else list(range(-1,5))
            if league=='nhl':
                fresh=[i for i in range(-2,-36,-1) if league+(day+timedelta(days=i)).strftime('%Y%m%d') not in seen]
            else:
                fresh=[i for i in range(-3,-367,-1) if (day+timedelta(days=i)).weekday()==3 and league+(day+timedelta(days=i)).strftime('%Y%m%d') not in seen]
                jobs[league]=urls[league]
            for i in shifts+fresh[:(30 if league=='nhl' else 6)]:
                date=(day+timedelta(days=i)).strftime('%Y%m%d')
                jobs[league+date]=base+date
        for f in state.get('predictions',{}).values():
            if 'actual' not in f and not f.get('void'):
                league=f['league'].lower()
                date=stamp(f['kick']).astimezone(ET).strftime('%Y%m%d')
                jobs[league+date]=urls[league].split('?')[0]+'?dates='+date
    valid=0
    with ThreadPoolExecutor(5) as pool:
        for key,data in zip(jobs,pool.map(get,jobs.values())):
            if sport=='dota':
                if not isinstance(data,list):
                    errors.append('Brak odczytu OpenDota · '+('LIVE' if key=='live' else 'wyniki'));continue
                valid+=1
                if data and (key=='past' or (key=='pro' and not state.get('before'))):
                    state['before']=min(int(x['match_id']) for x in data)
                for r in data:
                    try:
                        e=dota(r,key=='live')
                        if e and (key!='live' or e['id'] not in found):found[e['id']]=e
                    except (TypeError,ValueError,KeyError):continue
            else:
                if not isinstance(data,dict) or 'events' not in data:
                    errors.append('Niepełny odczyt · '+key[:3].upper());continue
                valid+=1;league=key[:3]
                if len(key)>3 and key[3:]<(day-timedelta(days=1)).strftime('%Y%m%d'):seen.add(key)
                for ev in data['events']:
                    groups=[ev] if league=='nhl' else [g for g in ev.get('groupings',[]) if (g.get('grouping') or {}).get('slug') in ('mens-singles','womens-singles')]
                    for group in groups:
                        for c in group.get('competitions',[]):
                            try:e=espn(league,ev,c)
                            except (KeyError,ValueError,TypeError,IndexError):continue
                            if e['id'] not in found or 'actual' in e:found[e['id']]=e
    if sport=='dota' and valid:
        for _ in range(2):
            before=state.get('before')
            if not before or len(state.get('history',{}))+len(found)>=1500:break
            extra=get(DOTA+'proMatches?less_than_match_id='+str(before))
            if not extra:break
            state['before']=min(int(x['match_id']) for x in extra)
            if state['before']>=before:break
            for r in extra:
                try:
                    e=dota(r,False)
                    if e:found[e['id']]=e
                except (TypeError,ValueError,KeyError):continue
    if not valid:raise ValueError('Brak danych')
    state['days']=sorted(seen)[-200:]
    return found,sorted(set(errors))

def metrics(pred,ids,bet):
    rows=[r for k,r in pred.items() if 'actual' in r and (k in ids)==bet]
    n=len(rows)
    return dict(count=n,hits=sum(r['actual']==r['side'] for r in rows),
                brier=round(sum((1-r['p'][r['actual']])**2 for r in rows)/n,5) if n else None)

def scan(sport,state,old,free,paused=False,get=read,clock=lambda:datetime.now(PL).replace(microsecond=0)):
    now=clock()
    found,errors=load(sport,state,now,get)
    hist=state.setdefault('history',{});pred=state.setdefault('predictions',{})
    bets=deepcopy(old.get('bets',[]));tickets={b['id']:b for b in bets}
    for key,b in tickets.items():
        if 'ret' not in b and key not in pred:
            pred[key]=deepcopy(b)
    # Rozlicz kupon testu także wtedy, gdy główny dziennik już zna wynik.
    for key,b in tickets.items():
        f=pred.get(key)
        if 'ret' in b or not f or not f.get('settledAt') or not (f.get('void') or 'actual' in f):continue
        if set(b['ids'])!=set(f['ids']) or stamp(f['settledAt'])<stamp(b['at']) or stamp(f['settledAt'])>now:continue
        if f.get('void'):
            b.update(void=True,ret=b['stake'],settledAt=f['settledAt'])
        elif f.get('result') and f['actual'] in (0,1):
            actual=b['ids'].index(f['ids'][f['actual']])
            b.update(actual=actual,result=[f['result'][f['ids'].index(i)] for i in b['ids']],
                     settledAt=f['settledAt'],ret=round(b['stake']*b['od']) if b['side']==actual else 0)
        if not callable(free):free+=b.get('ret',0)
    for key,e in found.items():
        if 'actual' not in e and not e.get('void'):continue
        if stamp(e['kick'])>=now:continue
        if 'actual' in e:hist[key]=[e['kick'],*e['ids'],*e['score']]
        f=pred.get(key)
        if not f or 'actual' in f or f.get('void') or set(f['ids'])!=set(e['ids']):continue
        f['settledAt']=now.isoformat()
        if e.get('void'):f['void']=True
        else:
            f['actual']=f['ids'].index(e['ids'][e['actual']])
            f['result']=[e['score'][e['ids'].index(i)] for i in f['ids']]
        b=tickets.get(key)
        if b and 'ret' not in b and set(b['ids'])==set(e['ids']):
            b.update(settledAt=f['settledAt'],void=f.get('void',False))
            if not b['void']:
                b['actual']=b['ids'].index(e['ids'][e['actual']])
                b['result']=[e['score'][e['ids'].index(i)] for i in b['ids']]
            b['ret']=b['stake'] if b['void'] else round(b['stake']*b['od']) if b['side']==b['actual'] else 0
            if not callable(free):free+=b['ret']
    model=ratings(hist)
    events=[]
    for key,e in sorted(found.items(),key=lambda x:x[1]['kick']):
        if e['state'] not in ('in','pre') or key in hist:continue
        kick=stamp(e['kick']);at=clock();live=e['state']=='in'
        if not -timedelta(hours=10)<kick-now<=timedelta(days=5):continue
        events.append(e)
        if not predict(e,model):e['reason']='Za mało historii · minimum 8';continue
        if not live and (kick<=at or not e['timed'] or e['status']!='STATUS_SCHEDULED'):
            e['reason']='Niepotwierdzony start';continue
        if live and sport=='dota' and (not e.get('observed') or not 0<=at.timestamp()-e['observed']<=180):
            e['reason']='Opóźniony odczyt LIVE';continue
        from forma_ai import apply
        apply(sport,e['state'],e)
        if e.get('odds'):e['quoted']=now.isoformat()
        if key not in pred:
            pred[key]=dict(deepcopy(e),at=at.isoformat(),phase='in' if live else 'pre')
        if pred[key]['ids']!=e['ids']:
            e['reason']='Zmiana uczestników lub kolejności drużyn'
            continue
        e['first']=pred[key]['p']
        k=e['side'];p=e['p'][k]
        if 'actual' in pred[key] or pred[key].get('void'):reason='Spotkanie już rozliczone'
        elif key in tickets:reason='Kupon zapisany'
        elif paused:reason='Pauza'
        elif p<threshold(e['state']):reason='Poniżej progu'
        elif live:reason='Prognoza · brak kursu LIVE'
        elif kick-at>timedelta(days=1):reason='Prognoza · ponad 24 h do startu'
        elif kick-at<timedelta(minutes=5):reason='Za blisko startu'
        elif not e.get('odds'):reason='Prognoza · brak kursu'
        elif not e['agreement'] or p<=.5:reason='Rozbieżność modeli'
        elif (at-now).total_seconds()>900:reason='Nieaktualny odczyt'
        elif strategy(bets,'pre',e['book'],p*e['odds'][k]<=1):reason='Pauza po 20 próbach'
        elif (free(bets,dict(e,edge=round(p*e['odds'][k]-1,5),control=p*e['odds'][k]<=1)) if callable(free) else free)<10000:reason='Brak wolnych środków'
        else:
            od=e['odds'][k]
            b=dict(deepcopy(e),phase='pre',od=od,at=at.isoformat(),quoted=now.isoformat(),stake=10000,
                   edge=round(p*od-1,5),control=p*od<=1)
            bets.append(b);tickets[key]=b
            if not callable(free):free-=b['stake']
            reason='Kupon demo'
        e['reason']=reason
    stats=dict(noBet=metrics(pred,tickets,False),bet=metrics(tickets,tickets,True))
    print('MULTI',sport,len(hist),'history',len(events),'events',len(pred),'predictions',len(bets),'tickets',errors)
    return dict(updated=clock().isoformat(),errors=errors,bets=bets,events=events,count=len(hist),predicted=len(pred),
                stats=stats,test=backtest(hist),latest=sorted((r for r in pred.values() if 'actual' in r),key=lambda r:r['settledAt'],reverse=True)[:12])
