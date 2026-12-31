"""Public CS2Odds match data. Virtual portfolio only."""
import json,re,urllib.request
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
BASE='https://cs2odds.com/api/matches'
UA='FORMA/1.0 (+https://github.com/bsmotionstudio-bot/forma-demo-bot)'
PL=ZoneInfo('Europe/Warsaw')

def fetch(suffix=''):
    req=urllib.request.Request(BASE+suffix,headers={'User-Agent':UA,'Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=8) as response:
        return json.loads(response.read(12000000))

def listing(data):
    return [m for s in data['sections'] for m in s['matches']]

from statistics import median
from copy import deepcopy
from collections import defaultdict
from urllib.parse import urlencode
from forma_lab import threshold,strategy

def ts(x):
    return datetime.fromisoformat(x.replace('Z','+00:00')).astimezone(PL)

def valid_slug(s):
    return isinstance(s,str) and re.fullmatch('[a-zA-Z0-9_-]{1,250}',s)

def sides(m):
    return [m[k]['id'] for k in ('teamA','teamB')]

def final(m):
    r=m.get('result') or {}
    if not (r.get('confirmation') in ('confirmed','final') or r.get('resultStatus') in ('confirmed','final') or m.get('status') in ('completed_confirmed','completed_final')):return
    if 'provisional' in (r.get('confirmation'),r.get('resultStatus')):return
    score=[r.get(k+'Score') for k in ('teamA','teamB')]
    if not all(type(v)==int and 0<=v<=3 for v in score) or score[0]==score[1]:return
    winner=int(score[1]>score[0])
    if r.get('winnerSide')!=['team_a','team_b'][winner]:return
    return score

def remember(hist,m,now):
    score=final(m)
    if score and ts(m['scheduledStartAt'])<now:
        hist[m['id']]=[m['scheduledStartAt'],*sides(m),*score]

def prices(detail,now):
    pairs={}
    for s in detail['sections']:
        if s['key']!='match':continue
        for market in s['markets']:
            if market['marketType']!='match_winner' or market.get('mapNumber')!=None or market.get('period')!='regulation':continue
            for line in market['lines']:
                if line.get('line')!=None or len(line['selections'])!=2:continue
                books=defaultdict(dict)
                for sel in line['selections']:
                    if sel['outcomeKey'] not in ('team_a','team_b'):continue
                    k=int(sel['outcomeKey']=='team_b')
                    for q in sel['quotes']:
                        if q.get('isActive') is not True or q.get('isFrozen') or q.get('isClosed'):continue
                        try:
                            at=ts(q.get('lastActiveVerifiedAt') or q['observedAt'])
                            odd=float(q['decimalOdds'])
                            if not 0<=(now-at).total_seconds()<=900 or not 1<odd<=100:continue
                            books[(q['bookmakerBrandId'],q['bookmakerMarketId'])][k]=(odd,at,q['bookmakerName'],q.get('openingOdds'))
                        except (AttributeError,TypeError,KeyError,ValueError):continue
                for (bid,_),pair in books.items():
                    if len(pair)!=2:continue
                    a,b=pair[0],pair[1]
                    if not .999<=1/a[0]+1/b[0]<=1.18 or abs((a[1]-b[1]).total_seconds())>900:continue
                    pairs[bid]=dict(book=a[2],odds=[a[0],b[0]],quoted=min(a[1],b[1]).isoformat(),opening=[a[3],b[3]],prob=b[0]/(a[0]+b[0]))
    return list(pairs.values())

def predict(e,books,hist):
    e['books']=len(books)
    rows=[[],[]]
    for date,a,b,x,y in sorted(hist.values(),reverse=True):
        if ts(date)>=ts(e['kick']):continue
        for i,t in enumerate(e['ids']):
            if t in (a,b) and len(rows[i])<10:rows[i].append(int((x>y)==(t==a)))
    e['n']=[len(r) for r in rows];e['wins']=[sum(r) for r in rows]
    if len(books)<3:return 'Mniej niż 3 aktualne pary kursów'
    k=int(median(r['prob'] for r in books)<.5)
    best=max(books,key=lambda r:r['odds'][k])
    peers=[r['prob'] for r in books if r!=best]
    if len(peers)<2:return 'Brak porównania kursów'
    p=median(peers)
    if min(e['n'])>=8:
        rates=[(sum(r)+3)/(len(r)+6) for r in rows]
        p=.85*p+.15*(.5+(rates[0]-rates[1])/2)
        e['form']=True
    odds=best['odds'];od=odds[k]
    e.update(book=best['book'],quoted=best['quoted'],opening=best['opening'],odds=odds,od=od,p=[round(p,5),round(1-p,5)],side=k)
    from forma_ai import apply
    apply('cs2','pre',e)
    e['edge']=round(e['p'][k]*od-1,5)
    if e['p'][k]<threshold('pre'):return 'Poniżej progu'
    if e['p'][k]<=.5 or max(peers)-min(peers)>.15:return 'Rozbieżność wycen'
    return ''

def settle(b,m,now):
    if 'ret' in b or b['id']!=m['id']:return
    ids=sides(m)
    if len(set(ids))!=2 or set(ids)!=set(b['ids']):return
    if m.get('status') in ('canceled','cancelled'):
        b.update(void=True,ret=b['stake'])
    elif final(m):
        score=final(m)
        if ids!=b['ids']:score=score[::-1]
        b.update(result=score,ret=round(b['stake']*b['od']) if score[b['side']]>score[1-b['side']] else 0)
    else:return
    b['settledAt']=now.isoformat()

def scan(old,free,paused=False,get=fetch,clock=lambda:datetime.now(PL)):
    bets=deepcopy(old.get('bets',[]));hist=deepcopy(old.get('history',{}))
    errors=[];events=[]
    data=get()
    now=clock()
    if not -3<=(now-ts(data['generatedAt'])).total_seconds()<=900:raise ValueError('stale listing')
    matches={m['id']:m for m in listing(data)}
    for m in matches.values():remember(hist,m,now)
    cursor=old.get('cursor') or data.get('pagination',{}).get('past',{}).get('nextCursor')
    for _ in range(3 if len(hist)<500 else 0):
        if not cursor or old.get('noPage'):break
        try:
            page=get('?'+urlencode({'pastCursor':cursor}))
            batch=listing(page)
            nxt=page['pagination']['past'].get('nextCursor')
            if not batch or cursor==nxt:break
            for m in batch:remember(hist,m,now)
            cursor=nxt
            if not nxt:break
        except Exception:break
    # Historia treningowa ma własny kursor. Szukaj zaległych wyników od najnowszej strony.
    missing={b['id'] for b in bets if 'ret' not in b and ts(b['kick'])<now
             and b['id'] not in hist and not final(matches.get(b['id'],{}))}
    recent=data.get('pagination',{}).get('past',{}).get('nextCursor')
    recovery=old.get('recovery') or recent
    for _ in range(3):
        if not missing or not recovery:break
        try:
            page=get('?'+urlencode({'pastCursor':recovery}))
            for item in listing(page):
                if item['id'] in missing and (final(item) or item.get('status') in ('canceled','cancelled')):
                    matches[item['id']]=item
                    missing.discard(item['id'])
            nxt=page['pagination']['past'].get('nextCursor')
            recovery=nxt if nxt!=recovery else None
            if not recovery:break
        except Exception:
            recovery=None
            errors.append('Nie udało się odczytać archiwum wyników CS2')
            break
    hist=dict(sorted(hist.items(),key=lambda x:x[1][0])[-600:])
    known={b['id']:b for b in bets}
    tracks=deepcopy(old.get('tracks',{}))
    for b in bets:
        if 'ret' in b:continue
        try:
            m=matches.get(b['id'])
            if m:settle(b,m,now)
            saved=hist.get(b['id'])
            if ('ret' not in b and saved and set(saved[1:3])==set(b['ids']) and ts(saved[0])<now
                and (not m or (not m.get('result') and set(sides(m))==set(b['ids']) and m.get('displayState')=='completed'))):
                score=saved[3:] if saved[1:3]==b["ids"] else saved[3:][::-1]
                if len(score)==2 and all(type(x)==int and 0<=x<=3 for x in score) and score[0]!=score[1]:
                    win=score[b['side']]>score[1-b['side']]
                    b.update(result=score,ret=round(b['stake']*b['od']) if win else 0,settledAt=now.isoformat())
            if 'ret' not in b and (not m or ts(b['kick'])<=now) and valid_slug(b.get('slug')):
                res=get('/'+b['slug'])
                detail=res.get('match',res)
                if detail.get('id')==b['id']:
                    settle(b,detail,now)
                    if set(sides(detail))!=set(b['ids']):errors.append('Zmieniono uczestników · weryfikacja serii')
            if 'ret' not in b and ts(b['kick'])+timedelta(hours=6)<now:
                errors.append('Brak potwierdzenia po 6 h · '+' – '.join(b['teams']))
            if not callable(free):free+=b.get('ret',0)
        except Exception:errors.append('Oczekiwanie na potwierdzenie wyniku')
    for m in matches.values():
        if m.get('displayState') not in ('upcoming','live') or not valid_slug(m.get('slug')):continue
        try:
            kick=ts(m['scheduledStartAt'])
            if not -timedelta(hours=8)<kick-now<=timedelta(hours=24):continue
            teams=[m[k]['name'] for k in ('teamA','teamB')]
            if len(set(sides(m)))!=2 or not all(sides(m)):continue
            e=dict(id=m['id'],slug=m['slug'],kick=kick.isoformat(),teams=teams,ids=sides(m),event=m.get('tournamentName'),bo=m.get('bestOf'),state=m['displayState'],reason='Czekam na dane')
            events.append(e)
            previous=known.get(e['id'])
            if previous and (kick<=now or e['state']=='live'):
                e['reason']='Kupon zapisany · oczekiwanie na wynik'
                continue
            if m['displayState']=='live' or kick<=now:e['reason']='Brak potwierdzonego rynku LIVE';continue
            if not m.get('availableBrandCount'):e['reason']='Brak kursów';continue
            details=get('/'+m['slug']+'/odds')
            x=details['match'];at=clock()
            if (x['id']!=m['id'] or sides(x)!=e['ids'] or x.get('displayState')!='upcoming' or x.get('result') or
                x.get('actualStartAt') or x.get('firstLiveObservedAt') or ts(x['scheduledStartAt'])!=kick or
                not -3<=(at-ts(details['generatedAt'])).total_seconds()<=900):
                e['reason']='Zmiana statusu lub terminu';continue
            offers=prices(details,at)
            reason=predict(e,offers,hist)
            if previous:
                e['reason']='Kupon zapisany'
                quote=next((o for o in offers if o['book']==previous['book']),None)
                if quote and previous['ids']==e['ids']:
                    current=quote['odds'][previous['side']]
                    track=tracks.setdefault(e['id'],dict(first=previous['od'],low=previous['od'],high=previous['od'],last=previous['od'],changes=0))
                    track.update(low=min(track['low'],current),high=max(track['high'],current),
                                 changes=track['changes']+int(current!=track['last']),last=current,at=quote['quoted'])
                    e['tracking']=dict(track,book=previous['book'],team=e['teams'][previous['side']])
                continue
            if any(set(b['ids'])==set(e['ids']) and abs((ts(b['kick'])-kick).total_seconds())<3600 for b in bets):
                e['reason']='Możliwy duplikat serii';continue
            if paused:reason='Pauza'
            elif kick-at<timedelta(minutes=5):reason='Za blisko startu'
            elif not reason and strategy(bets,'pre',e['book'],e['edge']<=0):reason='Pauza po 20 próbach'
            elif not reason and (free(bets,e) if callable(free) else free)<10000:reason='Brak wolnych środków'
            if reason:e['reason']=reason;continue
            e['reason']='Kupon demo'
            bets.append(dict(e,stake=10000,phase='pre',control=e['edge']<=0,at=at.isoformat()))
            if not callable(free):free-=10000
            known[e['id']]=bets[-1]
        except Exception as exc:
            print('CS2 series',type(exc).__name__,str(exc)[:65])
            errors.append('Niepełny odczyt serii')
    print('CS2',len(hist),'history',len(events),'games',len(bets),'bets')
    return dict(updated=clock().isoformat(),events=sorted(events,key=lambda e:e['kick']),bets=bets,tracks=tracks,history=hist,cursor=cursor,recovery=recovery if missing else None,errors=sorted(set(errors)))
