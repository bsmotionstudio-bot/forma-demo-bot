import os,json,re,math,unicodedata,subprocess,urllib.request as http
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
zone=ZoneInfo('Europe/Warsaw')
def clock():return datetime.now(zone)
def get(url):
 with http.urlopen(url,timeout=22) as r:return r.read(16000000)
def basic(s):
 s=unicodedata.normalize('NFKD',s.lower().replace('ł','l')).encode('ascii','ignore').decode()
 s=' '.join(re.findall('[a-z]+',s))
 s=' '.join(w for w in s.split() if w not in 'fc sv cf afc ac sc vfb vfl fsv fk tsg bsc ssc as ud cd rc us cf rbv'.split())
 return {'bayern monachium':'bayern munchen','werder brema':'werder bremen','bayer leverkusen':'bayer leverkusen','inter mediolan':'inter','internazionale milano':'inter','internazionale':'inter','juventus turyn':'juventus','real madryt':'real madrid','atletico madryt':'atletico madrid','paris saint germain':'psg','olympique lyonnais':'lyon','west bromwich':'west bromwich albion','manchester utd':'manchester united','tottenham hotspur':'tottenham','hamburger':'hamburg','wolfsburg':'wolfsburg','borussia monchengladbach':'borussia monchengladbach'}.get(s,s)
def key(m):return norm(m['team1']),norm(m['team2'])
def offers(text,date):
 if not re.search(r'OFERTA\s+KURSOWA\s+\S+\s+'+date,text[:450],re.I):raise ValueError('date')
 result={};active=False
 for s in text.splitlines():
  if not re.match(r'^\s*\d+\s+',s):
   active=' '.join(s.split())=='Mecz 1 X 2 1X X2 12'
   continue
  if not active:continue
  r=re.fullmatch(r'\s*(\d+)\s+(.+?)\s+[-–]\s+(.+?)\s+((?:\d+[.,]\d{2}\s+){6})([012]\d:[0-5]\d)\s*',s)
  if not r:continue
  num,h,a,od,t=r.groups()
  if int(t[:2])>23:continue
  k=norm(h),norm(a)
  if not all(k) or k[0]==k[1] or '(' in a:continue
  result[k]=None if k in result else (num,list(map(float,od.replace(',','.').split()[:3])),t)
 return result
def demo_threshold(rows,m,ctx,p,metrics):
 k=p.index(max(p))
 if k==1 or ctx.get('state')!='pre':return .55
 rates=[]
 for i in (0,1):
  games=[ft(r) for r in rows if key(r)[i]==key(m)[i]][:8]
  if len(games)<4:return .55
  rates.append(sum(3 if g[i]>g[1-i] else int(g[i]==g[1-i]) for g in games)/len(games))
 metrics['venuePoints']=[round(x,2) for x in rates]
 weather=ctx.get('weather') or {}
 if rates[k//2]-rates[1-k//2]<.5 or not ctx.get('lineups'):return .55
 if weather.get('wind',99)>=40 or weather.get('rain',99)>=2:return .55
 return .50

def reference_odds(c):
 for item in c.get('odds') or []:
  try:
   if item.get('isLive') or item.get('isSuspended'):continue
   book=item['provider']['name']
   market=item.get('moneyline') or {}
   if market:
    raw=[int(market[k]['close']['odds']) for k in ('home','draw','away')]
   else:
    raw=[int(item[k]['moneyLine']) for k in ('homeTeamOdds','drawOdds','awayTeamOdds')]
   if not book or not all(abs(x)>=100 for x in raw):continue
   odds=[round(1+(x/100 if x>0 else -100/x),2) for x in raw]
   if 1<=sum(1/x for x in odds)<1.35:return dict(book=book,odds=odds)
  except (KeyError,ValueError,TypeError):continue

from forma_models import replay

def predict(rows,m,ctx,metrics=None):
 def form(team):
  z=[r for r in rows if norm(team) in key(r)][:10]
  if len(z)<8:raise ValueError('history')
  pairs=[ft(r)[::1 if norm(team)==key(r)[0] else -1] for r in z]
  if metrics is not None:
   metrics.setdefault('form',[]).append(dict(last=['W' if x>y else 'R' if x==y else 'P' for x,y in pairs[:5]],gf=sum(x for x,y in pairs),ga=sum(y for x,y in pairs),n=len(pairs)))
  return [(sum(v)+6)/(len(z)+5) for v in zip(*pairs)]
 a,b=form(m['team1']),form(m['team2'])
 x,y=min(6,.55*(a[0]+b[1])),min(6,.45*(a[1]+b[0]))
 def poi(v):return [math.exp(-v)*v**i/math.factorial(i) for i in range(32)]
 p=[0.,0.,0.]
 remaining=1-ctx.get('minute',0)/90
 h,a=ctx.get('score',[0,0])
 x*=remaining;y*=remaining
 over=both=best=0.;score=''
 for i,u in enumerate(poi(x)):
  for j,v in enumerate(poi(y)):
   if i+h+j+a>=3:over+=u*v
   if i+h and j+a:both+=u*v
   if u*v>best:best=u*v;score=f'{i+h}:{j+a}'
   p[0 if i+h>j+a else 1 if i+h==j+a else 2]+=u*v
 if metrics is not None:metrics.update(rates=[x,y],over=over,both=both,score=score,exact=best)
 return p
def ft(m):
 s=m.get('score')
 if isinstance(s,dict):s=s.get('ft')
 if isinstance(s,list) and len(s)==2 and all(type(x)==int and 0<=x<100 for x in s):return s

codes=dict(zip('de.1 en.1 en.2 es.1 fr.1 it.1 nl.1 pt.1'.split(),'ger.1 eng.1 eng.2 esp.1 fra.1 ita.1 ned.1 por.1'.split()))
import csv,io
divs=dict(zip(codes,'D1 E0 E1 SP1 F1 I1 N1 P1'.split()))
aliases={}
for group in """manchester city|man city
manchester united|man united
newcastle united|newcastle
leeds united|leeds
coventry city|coventry
hull city|hull
racing santander|santander
espanyol|espanol
real sociedad|sociedad
koln|cologne|koeln
rb leipzig|rb lipsk
bayer leverkusen|leverkusen
eintracht frankfurt|ein frankfurt
hamburg|hamburg sv
borussia dortmund|dortmund
bayern munchen|bayern munich
az alkmaar|az
excelsior|excelsior rotterdam|sbv excelsior
fortuna sittard|for sittard
birmingham city|birmingham
west ham united|west ham
cardiff city|cardiff
charlton athletic|charlton
preston north end|preston
swansea city|swansea
bolton wanderers|bolton
stoke city|stoke
derby county|derby
lincoln city|lincoln
norwich city|norwich
wolverhampton wanderers|wolves|wolverhampton
blackburn rovers|blackburn
queens park rangers|qpr
west bromwich albion|west brom
brighton hove albion|brighton
nottingham forest|nott m forest
ipswich town|ipswich
atletico madrid|ath madrid
athletic club|ath bilbao
real betis|betis
rayo vallecano|vallecano
psg|paris sg
sporting cp|sp lisbon
braga|sp braga
academico de viseu|academico viseu|academico v|ac viseu|viseu
mansfield town|mansfield
olympiacos|olympiakos|olympiakos piraeus|olympiacos piraeus|olympiakos pir|olympiacos pir
aek athens|aek|aek athens fc
inverness caledonian thistle|inverness|inverness ct|inverness c|inverness c t
ayr united|ayr
greenock morton|morton
psv|psv eindhoven
nacional|c d nacional|nacional madeira
vitoria de guimaraes|guimaraes|vitoria guimaraes
celta vigo|celta
deportivo|la coruna|deportivo la coruna|deportivo de la coruna
borussia monchengladbach|m glabach|m gladbach|moenchengladbach|monchengladbach
feyenoord|feyenoord rotterdam
ajax|ajax amsterdam
pec zwolle|zwolle""".splitlines():
 for name in group.split('|'):aliases[name]=group.split('|')[0]
def norm(s):
 n=basic(s)
 return aliases.get(n,n)

def world_history(raw,today):
 out=[]
 cutoff=datetime.fromisoformat(today).date()
 for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig',errors='replace'))):
  try:
   stamp=datetime.strptime(r['Date'],'%d/%m/%Y').date()
   if 0<(cutoff-stamp).days<=365 and r['Home'] and r['Away']:
    out.append(dict(date=stamp.isoformat(),team1=r['Home'],team2=r['Away'],score=[int(r['HG']),int(r['AG'])]))
  except (KeyError,ValueError,TypeError):continue
 if not out:raise ValueError('CSV')
 return out

def history(c,raw):
 out=[]
 for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig',errors='replace'))):
  try:
   if r['Div']!=divs[c]:continue
   out.append(dict(date=datetime.strptime(r['Date'],'%d/%m/%Y').date().isoformat(),team1=r['HomeTeam'],team2=r['AwayTeam'],score=[int(r['FTHG']),int(r['FTAG'])]))
  except (KeyError,ValueError,TypeError):continue
 if not out:raise ValueError('CSV')
 return out
def combine(rows,extra,ctx,date):
 historyMap={}
 for m in rows+extra:
  if m['date']<date and ft(m):historyMap[(m['date'],key(m))]=m
 fixtures=[dict(date=date,team1=v['home'],team2=v['away']) for v in ctx.values() if v['state'] in ('pre','in')]
 if not ctx:fixtures=[m for m in rows if m['date']==date and not ft(m)]
 return list(historyMap.values())+fixtures+[dict(date=date,team1=v['home'],team2=v['away'],score=v['final'],confirmed=True) for v in ctx.values() if 'final' in v]

def forecasts(d,leagues,events,at):
 records=d.setdefault('forecasts',[])
 seen={identity(x) for x in records}
 for r in records:
  if 'actual' in r:continue
  rows=[m for m in leagues.get(r['league'],[]) if m['date']==r['fixture'] and key(m)==(norm(r['home']),norm(r['away'])) and ft(m)]
  if len(rows)==1:
   a,b=ft(rows[0]);r.update(actual=0 if a>b else 1 if a==b else 2,result=f'{a}:{b}')
 for e in events:
  ctx=e['ctx']
  if 'p' not in e or ctx.get('state')!='pre' or ctx['start']<=at[11:16]:continue
  p=e['p'];k=p.index(max(p))
  r=dict(league=e['league'],fixture=at[:10],at=at,home=ctx['home'],away=ctx['away'],side=k,p=p,kick=ctx['start'])
  r['metrics']=e.get('metrics',{})
  if identity(r) not in seen:records.append(r);seen.add(identity(r))

def betclic(data,contexts):
 for e in data['events']:
  try:
   if e['sport'].lower() not in ('football','soccer') or e.get('event_scope','fixture')!='fixture':continue
   kick=datetime.fromisoformat(e['commence_time']).astimezone(zone)
   names=norm(e['home_team']),norm(e['away_team'])
   (league,info),=[(code,events[names]) for code,events in contexts.items() if names in events and events[names]['start']==kick.strftime('%H:%M') and events[names]['state']=='pre']
   book,=[b for b in e['bookmakers'] if b['key'].strip().lower() in ('betclic','betclic_pl')]
   market,=[m for m in book['markets'] if m['key']=='h2h']
   outcomes=market['outcomes']
   if len(outcomes)!=3:continue
   odds={norm(o['name']):float(o['price']) for o in outcomes}
   age=min(datetime.fromisoformat(o.get('last_update') or market['last_update']) for o in outcomes)
   yield dict(id=e['id'],book='Betclic',league=league,home=info['home'],away=info['away'],live=False,active=True,market='1X2-90',at=age.isoformat(),kick=kick.isoformat(),odds=[odds[names[0]],odds.get('draw',odds.get('remis')),odds[names[1]]])
  except (KeyError,ValueError,TypeError,AttributeError):continue

def is_final(status):
 t=status.get('type',{})
 if t.get('state')!='post' or t.get('completed') is False:return False
 return t.get('name') in ('STATUS_FINAL','STATUS_FULL_TIME') or (t.get('completed') is True and t.get('shortDetail')=='FT' and t.get('description')=='Full Time')

from forma_live import enrich,extract,trend

additional={}
def context(code,date):
 base='https://site.api.espn.com/apis/site/v2/sports/soccer/'+codes[code]+'/'
 result={}
 for e in json.loads(get(base+'scoreboard?dates='+date.replace('-','')))['events']:
  start=datetime.fromisoformat(e['date'].replace('Z','+00:00')).astimezone(zone)
  if start.date().isoformat()!=date:continue
  c=e['competitions'][0];state=c['status']['type']['state']
  if state not in ('in','pre','post'):continue
  teams={t['homeAway']:t for t in c['competitors']}
  pair=[teams[k] for k in ('home','away')]
  names=tuple(norm(t['team']['displayName']) for t in pair)
  info=dict(home=pair[0]['team']['displayName'],away=pair[1]['team']['displayName'],start=start.strftime('%H:%M'),state=state,teams=' – '.join(t['team']['displayName'] for t in pair))
  if state=='pre' and start>clock():info['reference']=reference_odds(c)
  if info.get('reference'):info['reference']['at']=clock().isoformat()
  if state=='post':
   if is_final(c['status']) and all(str(t.get('score','')).isdigit() for t in pair):
    info['final']=[int(t['score']) for t in pair]
   print(code,names,c['status']['type'].get('name'),info.get('final','pending'))
  if state=='in':
   ids=[str(t['team']['id']) for t in pair]
   info.update(eventId=str(e['id']),observed=clock().isoformat(timespec='seconds'),stats=extract(pair,ids),phase=c['status']['type'].get('name'))
   info.update(score=[int(t['score']) for t in pair],minute=int(c['status']['clock']//60))
  if state!='post' and abs((start-clock()).total_seconds())<10800:
   try:
    data=json.loads(get(base+'summary?event='+str(int(e['id']))))
    if state=='pre' and not info.get('reference') and start>clock():
     info['reference']=reference_odds({'odds':data.get('pickcenter')})
     if info['reference']:info['reference']['at']=clock().isoformat()
    if state=='in':
     info['summaryState']=enrich(info,data,ids)
     if info['summaryState']=='ok':
      from forma50 import live_price
      info['live50']=live_price(data.get('pickcenter'),clock())
     print('LIVE',code,info['summaryState'],list(info['stats']))
    from forma_lab import roster
    try:roster(data,info)
    except (AttributeError,KeyError,TypeError):pass
    lineups={r['homeAway']:[a['athlete']['displayName'] for a in r['roster'] if a.get('starter')] for r in data['rosters']}
    if all(len(lineups[k])==11 for k in ('home','away')):info['lineups']=lineups
   except Exception:pass
   try:
    from urllib.parse import quote
    city=c['venue']['address']['city']
    places=json.loads(get('https://geocoding-api.open-meteo.com/v1/search?count=10&name='+quote(city)))['results']
    country=additional[code][3] if code in additional else {'de':'DE','en':'GB','it':'IT','nl':'NL','pt':'PT','es':'ES','fr':'FR','sc':'GB','be':'BE','tr':'TR','gr':'GR'}[code[:2]]
    loc,=[p for p in places if p['country_code']==country and norm(p['name'])==norm(city)]
    weather=json.loads(get('https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&current=temperature_2m,wind_speed_10m,precipitation'%(loc['latitude'],loc['longitude'])))['current']
    info['weather']=dict(city=city,temp=weather['temperature_2m'],wind=weather['wind_speed_10m'],rain=weather['precipitation'])
   except Exception:pass
  result[names]=info
 return result

def legs(b):return b.get('legs') or [b]
def identity(b):return b['league'],b['fixture'],b['home'],b['away']
def settle(b,leagues,date):
 if b.get('ret') is not None:return
 for l in legs(b):
  done=[m for m in leagues.get(l['league'],[]) if m['date']==l['fixture'] and (m['date']<date or m.get('confirmed')) and key(m)==(norm(l['home']),norm(l['away'])) and ft(m)]
  if len({tuple(ft(row)) for row in done})==1:
   x,y=ft(done[0]);l.update(actual=0 if x>y else 1 if x==y else 2,result=f'{x}:{y}')
 if all('actual' in l for l in legs(b)):
  win=all(l['side']==l['actual'] for l in legs(b))
  if 'legs' in b:b['result']='Trafiony' if win else 'Nietrafiony'
  b.update(closed=date,ret=round(b['stake']*b['od']) if win else 0)

def quotes(feed,code,m,now,ctx):
 for r in feed:
  try:
   if r['league']!=code or r['home']!=m['team1'] or r['away']!=m['team2'] or r['book']!='Betclic':continue
   live=ctx.get('state')=='in'
   if r['live'] is not live or r['market']!='1X2-90' or r['active'] is not True:continue
   if not 0<=(now-datetime.fromisoformat(r['at'])).total_seconds()<=(60 if live else 900):continue
   kick=datetime.fromisoformat(r['kick'])
   if not kick.tzinfo or kick.astimezone(zone).date()!=now.date():continue
   t=kick.astimezone(zone).strftime('%H:%M')
   if not live and ctx.get('start') and t!=ctx['start']:continue
   if live and (type(r['minute']) is not int or r['score']!=ctx['score'] or abs(r['minute']-ctx['minute'])>1 or t!=ctx['start']):continue
   odds=r['odds']
   if isinstance(odds,list) and len(odds)==3 and all(type(x) in (float,int) and 1<x<1000 for x in odds):yield r['book'],str(r['id']),odds,t,r['at']
  except (ValueError,TypeError,KeyError):continue

def demo_group(first,remaining):
 live=first['ctx'].get('state')=='in'
 group=[first]
 def qualified(x):
  if 'evidence' not in x:return False
  proof=x['evidence']
  return bool(proof['support']) and not proof['risks'] and (not live or bool(x['ctx'].get('stats',{}).get('target')))
 if not qualified(first):return group
 for x in remaining:
  if not qualified(x):continue
  if x['book']!=first['book'] or (x['ctx'].get('state')=='in')!=live:continue
  if x['league'] in {y['league'] for y in group}:continue
  if any(identity(x)==identity(y) or x['sts']==y['sts'] for y in group):continue
  if math.prod(max(y['p']) for y in group+[x])<.50:continue
  group.append(x)
  if len(group)==(3 if live else 4):break
 return group

from forma_core import evidence,profiles,pressure,risk,summarize,save_reports

def run(d,leagues,market,now,paused=False,contexts=None,feed=(),demo=False,ensemble=None):
 date=now.date().isoformat();at=now.isoformat(timespec='seconds')
 d.setdefault('started',at)
 d['finished']=False
 paused=paused or d['finished']
 bets=d['bets'];reasons={};picks=[];events=[]
 for b in bets:settle(b,leagues,date)
 used={identity(l) for b in bets for l in legs(b)}
 by_match={}
 def skip(s):reasons[s]=reasons.get(s,0)+1
 for code,rows in leagues.items():
  past=sorted([m for m in rows if m['date']<date and ft(m)],key=lambda m:m['date'],reverse=True)
  shadow=None
  for m in rows:
   if m['date']!=date or ft(m):continue
   ctx=(contexts or {}).get(code,{}).get(key(m),{})
   live=ctx.get('state')=='in'
   ev=dict(name=m['team1']+' – '+m['team2'],league=code,ctx=ctx,prices={})
   ev.update(home=m['team1'],away=m['team2'],action='skip',reason='Brak kwalifikacji')
   by_match[(code,date,m['team1'],m['team2'])]=ev
   events.append(ev)
   ev['profile']=profiles(past,m,key,ft)
   def reject(reason):
    ev['reason']=reason
    skip(reason)
   if live and ctx.get('eventId'):
    old=next((x['ctx'] for x in d.get('events',[]) if x.get('ctx',{}).get('eventId')==ctx['eventId']),{})
    trend(ctx,old)
    if ctx.get('phase') in ('STATUS_SUSPENDED','STATUS_DELAYED','STATUS_INTERRUPTED','STATUS_ABANDONED'):
     reject('Gra przerwana');continue
    if not 0<=(now-datetime.fromisoformat(ctx['observed'])).total_seconds()<=120:
     reject('Opóźniony odczyt LIVE');continue
    if ctx.get('summaryState') in ('score','minute','state','teams'):
     reject('Niespójne dane LIVE');continue
   if live and not 1<=ctx['minute']<=85:reject('LIVE poza zakresem minut');continue
   if live:ev['pressure']=pressure(ctx)
   options=list(quotes(feed,code,m,now,ctx))
   if contexts is None and not live and market.get(key(m)):options.append(('Betclic',*market[key(m)],at))
   valid=[]
   if len(options)>1:
    latest=max(datetime.fromisoformat(x[4]) for x in options)
    options=[x for x in options if datetime.fromisoformat(x[4])==latest]
    if len({(tuple(x[2]),x[3]) for x in options})>1:
     options=[];reject('Sprzeczne kursy LIVE' if live else 'Sprzeczne kursy przedmeczowe')
    else:options=options[:1]
   for book,num,od,t,stamp in options:
    if any(not 1<x<1000 for x in od) or not .97<sum(1/x for x in od)<1.35:continue
    if ctx.get('start',t)!=t:continue
    ev['prices'][book]=od;ev['quoted']=stamp
    start=datetime.fromisoformat(date+'T'+t).replace(tzinfo=zone)
    if live or 5<=(start-now).total_seconds()/60:valid.append((book,num,od,t,stamp))
   ev['metrics']={}
   try:p=predict(past,m,ctx,ev['metrics'])
   except ValueError:reject('Mniej niż 8 meczów historii');continue
   ev['p']=p
   if ctx.get('state')=='pre':
    if shadow is None:
     _,shadow=replay(past,predict,key,ft)
    ev['metrics']['models']=shadow.forecast(*key(m),p,ev['metrics']['rates'])
    if ensemble:
     from forma_ensemble import blend
     report,cal=ensemble
     q=blend(p,ev['metrics']['models'],cal)
     ev['metrics'].update(poisson=p,ensemble=q,blendVersion='1.0',blendActive=report['active'])
     if report['active']:p=ev['p']=q
   if live and valid:
    odds=valid[0][2]
    total=sum(1/x for x in odds)
    ev['metrics']['liveEdge']=[round(prob-1/x/total,5) for prob,x in zip(p,odds)]
   threshold=demo_threshold(past,m,ctx,p,ev['metrics']) if demo and not feed else .55
   ev['evidence']=evidence(ev)
   if demo and ev['evidence']['blocked']:
    reject(ev['evidence']['risks'][-1]);continue
   ev['threshold']=threshold
   if demo and not feed and max(p)<threshold:reject('Poniżej progu modelu');continue
   if demo and not feed and not options and ctx.get('state') in ('pre','in') and ctx.get('start') and max(p)>=threshold:
    t=ctx['start']
    start=datetime.fromisoformat(date+'T'+t).replace(tzinfo=zone)
    if (live and start<=now) or (not live and (start-now).total_seconds()>=300):
     valid.append(('FORMA · kurs modelowy',str((code,date,key(m))),[round(1/max(.001,x),2) for x in p],t,at))
   if not valid:reject(ev['reason'] if ev['reason']=='Sprzeczne kursy LIVE' else 'Brak aktualnych kursów LIVE' if live else 'Brak pasującego kursu lub mniej niż 5 min do startu');continue
   k=p.index(max(p))
   if paused:reject('Pauza');continue
   if (code,date,m['team1'],m['team2']) in used:reject('Mecz już na kuponie');continue
   if p[k]<threshold:reject('Prognoza poniżej 55%');continue
   book,num,od,t,stamp=max(valid,key=lambda z:z[2][k])
   if od[k]<=1:reject('Kurs nie przekracza 1');continue
   ev.update(reason='Niejednoznaczny kurs',candidate=dict(side=k,book=book,od=od[k]))
   picks.append(dict(name=ev['name'],home=m['team1'],away=m['team2'],fixture=date,date=date,at=at,kick=date+'T'+t,league=code,sts=num,book=book,quoted=stamp,side=k,p=p,od=od[k],evidence=ev['evidence'],version=('FORMA 1.0' if ev['metrics'].get('blendActive') else 'Poisson 2')+(' LIVE' if live else ''),ctx=ctx))
 picks.sort(key=lambda b:-max(b['p']))
 forecasts(d,leagues,events,at)
 cap=15000
 d.update(updated=at,paused=paused,reasons=reasons,events=events,leagues=list(leagues),cap=cap,minimum=10000,engine='2.1')
 while picks:
  b=picks.pop(0)
  if any(x['book']==b['book'] and x['sts']==b['sts'] for x in picks):
   picks=[x for x in picks if (x['book'],x['sts'])!=(b['book'],b['sts'])];skip('Niejednoznaczny kurs');continue
  cash=risk(bets)['available']
  if cash<10000:
   for candidate in [b]+picks:by_match[identity(candidate)]['reason']='Rezerwa 25% · brak 100 zł na nowy kupon'
   skip('Rezerwa 25% · brak 100 zł na nowy kupon');break
  ctx=b['ctx']
  stake=10000
  if not b.get('evidence',{}).get('risks') and ctx.get('lineups') and ctx.get('weather') and ctx['weather']['wind']<40 and ctx['weather']['rain']<2:
   stake=min(cash,15000 if max(b['p'])>=.75 else 12500 if max(b['p'])>=.65 else 10000)
  group=[b]
  if os.getenv('AKO')!='0' and demo and b['book']=='FORMA · kurs modelowy':
   group=demo_group(b,picks)
  elif len(group)==1 and os.getenv('AKO')!='0' and not ctx.get('minute'):
   eligible=[x for x in picks if x['book']==b['book'] and not x['ctx'].get('minute')
             and identity(x)!=identity(b) and sum(y['book']==x['book'] and y['sts']==x['sts'] for y in picks)==1]
   target=2 if len(eligible)==3 else 3
   for x in eligible:
    if x['league'] not in {leg['league'] for leg in group}:group.append(x)
    if len(group)==target:break
   for x in eligible:
    if len(group)>=target:break
    if all(identity(y)!=identity(x) for y in group):group.append(x)
  if len(group)>1:
   for x in group[1:]:picks.remove(x)
   b=dict(name=f'AKO · {len(group)} mecze',legs=group,kick=min(x['kick'] for x in group),at=at,date=date,p=[],od=round(math.prod(x['od'] for x in group),6),book=b['book'])
   stake=10000
  b['stake']=stake;bets.append(b)
  for leg in group:
   by_match[identity(leg)].update(action='demo',reason='Próg i warunki symulacji spełnione',ticketAt=at,stake=stake,combinedOdds=b['od'],legs=len(group),availableBefore=cash)

def portfolio(d):
 # One reporting baseline, without funding the consolidated view twice.
 initial=d['initial']
 tickets=d['bets']+[b for k in ('nba','cs2','nhl','tennis','dota') for b in d.get(k,{}).get('bets',[])]
 open_bets=[b for b in tickets if b.get('ret') is None]
 held=sum(b['stake'] for b in open_bets)
 profit=sum(b['ret']-b['stake'] for b in tickets if b.get('ret') is not None)
 return dict(initial=initial,equity=initial+profit,profit=profit,open=len(open_bets),
             held=held,free=initial+profit-held,closed=len(tickets)-len(open_bets),
             updated=clock().isoformat(timespec='seconds'))

def settlement_times(bets,root=Path('memory')):
 # Use the first recorded return, not the scheduled kick-off or midnight.
 def key(b):
  return b['at'],tuple((l['fixture'],l['league'],l['home'],l['away']) for l in legs(b))
 pending={key(b):b for b in bets if b.get('ret') is not None and not b.get('settledAt')}
 for day in {k[0][:10] for k in pending}:
  path=root/('facts-'+day+'.jsonl')
  if not path.exists():continue
  with path.open(encoding='utf8') as f:
   for line in f:
    row=json.loads(line)
    if row['kind']!='ticket' or row['data'].get('ret') is None:continue
    match=pending.pop(key(row['data']),None)
    if match is not None:match['settledAt']=row['at']

if __name__=='__main__':
 from concurrent.futures import ThreadPoolExecutor
 extended={"de.2":["ger.2","D2","2. Bundesliga"],"es.2":["esp.2","SP2","Segunda División"],"fr.2":["fra.2","F2","Ligue 2"],"it.2":["ita.2","I2","Serie B"],"en.3":["eng.3","E2","League One"],"en.4":["eng.4","E3","League Two"],"sc.1":["sco.1","SC0","Scottish Premiership"],"be.1":["bel.1","B1","Pro League"],"tr.1":["tur.1","T1","Süper Lig"],"gr.1":["gre.1","G1","Super League Grecji"]}
 additional={"en.5":["eng.5","EC","National League","GB"],"sc.2":["sco.2","SC1","Scottish Championship","GB"],"sc.3":["sco.3","SC2","Scottish League One","GB"],"sc.4":["sco.4","SC3","Scottish League Two","GB"],"at.1":["aut.1","AUT","Bundesliga Austrii","AT"],"ch.1":["sui.1","SWZ","Super League Szwajcarii","CH"],"dk.1":["den.1","DNK","Superliga Danii","DK"],"us.1":["usa.1","USA","MLS","US"],"br.1":["bra.1","BRA","Brasileirão","BR"],"mx.1":["mex.1","MEX","Liga MX","MX"],"ar.1":["arg.1","ARG","Liga Argentyny","AR"]}
 extended.update(additional)
 codes.update({k:v[0] for k,v in extended.items()})
 divs.update({k:v[1] for k,v in extended.items()})
 file=Path('ledger.json')
 d=json.loads(file.read_text()) if file.exists() else {'bets':[]}
 from forma_ai import configure,report as ai_report
 model_path=Path('memory/ai.json')
 model_data=json.loads(model_path.read_text()) if model_path.exists() else {}
 configure(model_data)
 sports_memory={}
 labfile=Path('research.json')
 lab=json.loads(labfile.read_text()) if labfile.exists() else {}
 compare_file=Path('comparison.json')
 comparison=json.loads(compare_file.read_text()) if compare_file.exists() else {}
 from forma_round import resume,finish_round
 d,lab,comparison=resume(d,lab,comparison,clock())
 pending=[r for r in lab.get('rows',[]) if 'actual' not in r]
 import trial_source as ts
 from copy import deepcopy
 issues42=[]
 trial=None
 def attempt42(label,fn,*args):
  try:return fn(*args)
  except Exception as exc:
   import traceback
   traceback.print_exc()
   issues42.append(label)
   errors42.append('Test 72 h · '+label)
 errors42=[]
 attempt42('Archiwum',ts.rotate,d,clock())
 if not issues42:trial=attempt42('Historia',ts.independent,d,clock())
 if trial is not None:pending.extend(r for r in trial['bets'] if 'ret' not in r)
 import forma43
 issues43=[]
 def attempt43(label,fn,*args):
  try:return fn(*args)
  except Exception:
   import traceback
   traceback.print_exc()
   issues43.append(label)
 new43=attempt43('Historia',forma43.begin,d,clock())
 if new43 is not None:pending.extend(r for r in new43['bets'] if 'ret' not in r)
 issues50=[]
 def attempt50(label,fn,*args):
  try:return fn(*args)
  except Exception:
   import traceback
   traceback.print_exc()
   issues50.append(label)
 new50=None
 if Path('trial50.enabled').exists() or d.get('trial50'):
  import forma50
  new50=attempt50('Historia',forma50.begin,d,clock())
 if new50 is not None:
  pending.extend(r for r in new50['bets'] if 'ret' not in r)
  if clock()>=forma50.dt(new50['end']):
   attempt50('Zamknięcie',forma50.finish,new50,d,{},clock(),issues50)
   new50=None
 pending.extend(r for rows in comparison.get('wallets',{}).values() for r in rows if 'actual' not in r)
 leagues={};errors=[];market={};contexts={};date=clock().date().isoformat()
 def load(c):
  rows=[];extra=[];ctx={}
  if c in extended:
   try:ctx=context(c,date)
   except Exception:
    import time
    time.sleep(2)
    try:ctx=context(c,date)
    except Exception as exc:
     errors.append('ESPN '+c)
     print('Schedule unavailable',c,type(exc).__name__,getattr(exc,'code',None))
   if not ctx and not any(l['league']==c for b in pending+d['bets'] if b.get('ret') is None for l in legs(b)):
    contexts[c]={};leagues[c]=[];return
  try:
   if c in additional and c[:2] not in ('en','sc'):
    extra=world_history(get('https://www.football-data.co.uk/new/'+divs[c]+'.csv'),date)
   else:extra=history(c,get('https://www.football-data.co.uk/mmz4281/2627/'+divs[c]+'.csv'))
  except Exception:errors.append('Football-Data '+c)
  if c not in extended:
   try:ctx=context(c,date)
   except Exception:errors.append('ESPN '+c)
  if not extra or not ctx:
   try:rows=json.loads(get('https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/'+c+'.json'))['matches']
   except Exception:errors.append('OpenFootball '+c)
  for past_date in sorted({l['fixture'] for b in d['bets']+pending if b.get('ret') is None for l in legs(b) if l['league']==c and l['fixture']<date and 'actual' not in l}):
   try:
    for v in context(c,past_date).values():
     if 'final' in v:extra.append(dict(date=past_date,team1=v['home'],team2=v['away'],score=v['final']))
   except Exception:errors.append('ESPN wyniki '+c)
  contexts[c]=ctx
  cache=Path('memory')/('scores-'+c+'.json')
  cache.parent.mkdir(exist_ok=True)
  prior=[]
  if cache.exists():
   try:prior=json.loads(cache.read_text())
   except ValueError:errors.append('Historia '+c)
  leagues[c]=combine(rows,prior+extra,ctx,date)
  saved=[m for m in leagues[c] if m['date']<date and ft(m)]
  if saved:cache.write_text(json.dumps(saved,ensure_ascii=False))
  if c in ('sc.2','gr.1'):print('Historia',c,sorted({n for m in saved for n in key(m)}))
 with ThreadPoolExecutor(8) as pool:list(pool.map(load,codes))
 if not any(leagues.values()):errors.append('Brak aktywnych lig piłkarskich')
 feed=[]
 api=os.getenv('ARBISCAN_API_KEY')
 if api:
  try:
   req=http.Request('https://api.arbiscan.pl/v1/odds?bookmakers=betclic&markets=h2h&max_age_seconds=900&limit=100',headers={'X-API-Key':api})
   result=json.loads(get(req))
   feed=list(betclic(result,contexts))
   if result.get('has_more'):errors.append('Betclic · niepełny zakres oferty')
  except Exception:errors.append('Betclic · nie udało się odczytać oferty')
 url=os.getenv('ODDS_URL','')
 if url.startswith('https://'):
  try:
   z=json.loads(get(url))
   if not isinstance(z,list):raise ValueError()
   feed.extend(x for x in z if isinstance(x,dict) and x.get("book")=="Betclic")
  except Exception:errors.append('Błąd źródła kursów')
 public_count=None
 if not api and not url and os.getenv('GITHUB_ACTIONS')=='true':
  try:
   from betclic_public import match
   public=json.loads(Path('/tmp/forma-public.json').read_text())
   public=[o for o in public if 0<=(clock()-datetime.fromisoformat(o['at'])).total_seconds()<=900]
   feed=list(match(public,contexts,norm))
   public_count=len(public)
  except Exception:public_count=-1
 from forma_ensemble import prepare
 try:
  ensemble=prepare(d)
  d['intelligence']=ensemble[0]
 except (OSError,ValueError,TypeError,KeyError,EOFError):
  ensemble=None
  d.pop('intelligence',None)
  errors.append('Walidacja niedostępna')
 now=clock()
 if date!=now.date().isoformat():raise RuntimeError('Zmiana dnia')
 run(d,leagues,market,now,True,contexts,feed,demo=not(api or url),ensemble=ensemble)
 from forma_lab import process
 d['engine']='4.0'
 from forma40 import budget,evaluate
 d.setdefault('trial40',dict(start=d['updated']))
 paused=os.getenv('PAUSE')=='1'
 if new43 is not None:attempt43('Piłka nożna',ts.football,new43,d,lab,leagues,now,settle,paused)
 if new50 is not None:attempt50('Piłka nożna',forma50.football,new50,d,lab,leagues,now,settle,paused)
 if trial is not None:attempt42('Piłka nożna',ts.football,trial,d,lab,leagues,now,settle,paused)
 process(d,lab,leagues,now,settle,paused)
 finish_round(d,lab,paused)
 d["cap"]=10000
 from forma_compare import publish
 publish(d,lab,comparison,leagues,now,settle,paused)
 labfile.write_text(json.dumps(lab,ensure_ascii=False,allow_nan=False))
 d.update(modelDemo=not(api or url),errors=errors,provider="Betclic",connected=any('Betclic' in e['prices'] for e in d['events']),offers=len(feed),matched=sum('Betclic' in e['prices'] for e in d['events']),external=bool(feed))
 report=Path('backtests/0.9.2.json')
 if report.exists():
  stats=json.loads(report.read_text())
  sets=stats.pop('sets')
  stats['available']=sum('n' in s for s in sets)
  stats['expected']=len(sets)
  d['backtest']=stats
 from forma_learning import learn
 try:
  d['learning']=learn(d)
 except (OSError,ValueError,TypeError,KeyError,EOFError) as exc:
  print('Learning unavailable',type(exc).__name__)
  d.pop('learning',None)
  errors.append('Uczenie · brak pełnych danych')
 from forma_review import audit,explain
 for event in d['events']:
  event['explanation']=explain(event)
  for kind in ('support','risks'):
   event['explanation'][kind].extend(event.get('evidence',{}).get(kind,[]))
 from forma_memory import archive
 d["memory"]=archive(d)
 settlement_times(d["bets"])
 try:d['review']=audit(d)
 except (OSError,ValueError,TypeError,KeyError,IndexError) as exc:
  print('Review unavailable',type(exc).__name__)
  d.pop('review',None)
  errors.append('Raport decyzji niedostępny')
 dashboard=summarize(d)
 save_reports(dashboard)
 d['dashboard']={**dashboard,'days':dict(list(dashboard['days'].items())[:31])}
 try:
  from forma_nba import scan,read
  nba_read=ts.shared(read)
  prior_nba=d.get('nba',{})
  nba=scan(prior_nba,paused,fetch=nba_read,reserved=budget(d,'nba'))
  if trial is not None:attempt42('NBA',ts.extra,trial,'nba',prior_nba,nba_read,paused)
  if new43 is not None:attempt43('NBA',ts.extra,new43,'nba',prior_nba,nba_read,paused)
  if new50 is not None:attempt50('NBA',ts.extra,new50,'nba',prior_nba,nba_read,paused)
  json.dumps(nba,allow_nan=False)
  d['nba']=nba
 except Exception as exc:
  print('NBA scan failed',type(exc).__name__,str(exc)[:120])
  errors.append('NBA · nie udało się odświeżyć danych')
  if 'nba' in d:d['nba']['errors']=['Ostatni skan nieudany · pokazano poprzednie dane']
 try:
  from forma_cs2 import scan as scan_cs2,fetch
  cs_read=ts.shared(fetch)
  prior_cs=d.get('cs2',{})
  cs2=scan_cs2(prior_cs,budget(d,'cs2'),paused,get=cs_read)
  if trial is not None:attempt42('CS2',ts.extra,trial,'cs2',prior_cs,cs_read,paused)
  if new43 is not None:attempt43('CS2',ts.extra,new43,'cs2',prior_cs,cs_read,paused)
  if new50 is not None:attempt50('CS2',ts.extra,new50,'cs2',prior_cs,cs_read,paused)
  json.dumps(cs2,allow_nan=False)
  d['cs2']=cs2
 except Exception as exc:
  print('CS2 unavailable',type(exc).__name__,str(exc)[:120])
  errors.append('CS2 · nie udało się odświeżyć danych')
  if 'cs2' in d:d['cs2']['errors']=['Ostatni skan nieudany · pokazano poprzednie dane']
 for sport in ('nhl','tennis','dota'):
  try:
   from forma_sports import scan as analyse
   cache=Path('memory')/(sport+'.json')
   state=json.loads(cache.read_text()) if cache.exists() else {}
   from forma_sports import read as sport_read
   fetch_sport=ts.shared(sport_read)
   archive43=deepcopy(state) if new43 is not None else None
   archive50=deepcopy(state) if new50 is not None else None
   archive42=deepcopy(state) if trial is not None else None
   result=analyse(sport,state,d.get(sport,{}),budget(d,sport),paused,get=fetch_sport)
   if trial is not None:attempt42(sport.upper(),ts.extra,trial,sport,{},fetch_sport,paused,archive42)
   if new43 is not None:attempt43(sport.upper(),ts.extra,new43,sport,{},fetch_sport,paused,archive43)
   if new50 is not None:attempt50(sport.upper(),ts.extra,new50,sport,{},fetch_sport,paused,archive50)
   json.dumps(result,allow_nan=False)
   cache.write_text(json.dumps(state,ensure_ascii=False,allow_nan=False,separators=(',',':')))
   d[sport]=result
   sports_memory[sport]=state
  except Exception as exc:
   print('MULTI',sport,type(exc).__name__,str(exc)[:110])
   errors.append(sport.upper()+' · problem z odczytem')
   if sport in d:d[sport]['errors']=['Nieudany odczyt · poprzednie dane']
 d['portfolio']=portfolio(d)
 try:d['ai']=ai_report(d,lab,sports_memory,model_data,clock())
 except Exception as exc:
  import traceback
  traceback.print_exc()
  errors.append('Rozwój AI · brak aktualizacji')
  d['ai']={'error':True}
 d['betclicStatus']=('Kursy dopasowane' if d['connected'] else 'Brak konfiguracji źródła' if not (api or url.startswith('https://')) else 'Błąd pobierania oferty' if any('odczytać oferty' in e or 'źródła kursów' in e for e in errors) else 'Brak dopasowań' if feed else 'Brak oferty dla tych spotkań')
 if public_count is not None:
  d['betclicPublic']=dict(count=max(0,public_count),available=public_count>=0)
  if not d['connected']:
   d['betclicStatus']=('Odczyt strony niedostępny' if public_count<0 else
        f'Odczytano {public_count} ofert 1X2 · brak dopasowań' if public_count else 'Brak potwierdzonych kursów na dziś')
 from forma_trial import snapshot
 if d.get('trial39'):
  d['trial39']=snapshot(d,comparison,now,clock(),d.get('trial39',{}))
 d['trial40']=evaluate(d,clock())
 if not d.get('trial42',{}).get('closed'):
  attempt42('Rozliczenie',ts.finish,trial,d,leagues,clock(),issues42)
 if new43 is not None:attempt43('Rozliczenie',forma43.finish,new43,d,clock(),issues43)
 if new50 is not None:
  issues50.extend(e for e in errors if 'nie udało się odświeżyć' in e or 'problem z odczytem' in e or e.startswith('ESPN '))
  attempt50('Rozliczenie',forma50.finish,new50,d,leagues,clock(),issues50)
 if issues50:
  errors.append('Test 5.0 · '+', '.join(issues50))
  if d.get('trial50'):d['trial50']['issues']=issues50
 if issues43:
  errors.append('Test 4.3 · '+', '.join(issues43))
  if d.get('trial43'):d['trial43']['issues']=issues43
 if errors42:
  errors.extend(errors42)
  if d.get('trial42'):d['trial42']['issues']=issues42
 file.write_text(json.dumps(d,ensure_ascii=False,indent=2))
