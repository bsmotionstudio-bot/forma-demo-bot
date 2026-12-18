import os,json,re,math,unicodedata,subprocess,urllib.request as http
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
zone=ZoneInfo('Europe/Warsaw')
def clock():return datetime.now(zone)
def get(url):
 with http.urlopen(url,timeout=22) as r:return r.read(16000000)
def norm(s):
 s=unicodedata.normalize('NFKD',s.lower().replace('ł','l')).encode('ascii','ignore').decode()
 s=' '.join(re.findall('[a-z]+',s))
 s=' '.join(w for w in s.split() if w not in 'fc sv cf afc ac sc vfb vfl fsv fk tsg bsc ssc as ud cd rc us cf rbv'.split())
 return {'bayern monachium':'bayern munchen','werder brema':'werder bremen','bayer leverkusen':'bayer leverkusen','inter mediolan':'inter','internazionale milano':'inter','internazionale':'inter','juventus turyn':'juventus','real madryt':'real madrid','atletico madryt':'atletico madrid','paris saint germain':'psg','olympique lyonnais':'lyon','west bromwich':'west bromwich albion','manchester utd':'manchester united','tottenham hotspur':'tottenham','hamburger':'hamburg','wolfsburg':'wolfsburg','borussia monchengladbach':'borussia monchengladbach'}.get(s,s)
def key(m):return norm(m['team1']),norm(m['team2'])
def offers(text,date):
 if not re.search(r'OFERTA\s+KURSOWA\s+\S+\s+'+date,text[:450],re.I):raise ValueError('date')
 result={}
 for s in text.splitlines():
  r=re.fullmatch(r'\s*(\d+)\s+(.+?)\s+[-–]\s+(.+?)\s+((?:\d+[.,]\d{2}\s+){6})([012]\d:[0-5]\d)\s*',s)
  if not r:continue
  num,h,a,od,t=r.groups()
  if int(t[:2])>23:continue
  k=norm(h),norm(a)
  if not all(k) or k[0]==k[1] or '(' in a:continue
  result[k]=None if k in result else (num,list(map(float,od.replace(',','.').split()[:3])),t)
 return result
def predict(rows,m,ctx):
 def form(team):
  z=[r for r in rows if team in (r['team1'],r['team2'])][:10]
  if len(z)<8:raise ValueError('history')
  pairs=[ft(r)[::1 if team==r['team1'] else -1] for r in z]
  return [(sum(v)+6)/(len(z)+5) for v in zip(*pairs)]
 a,b=form(m['team1']),form(m['team2'])
 x,y=min(6,.55*(a[0]+b[1])),min(6,.45*(a[1]+b[0]))
 def poi(v):return [math.exp(-v)*v**i/math.factorial(i) for i in range(32)]
 p=[0.,0.,0.]
 remaining=1-ctx.get('minute',0)/90
 h,a=ctx.get('score',[0,0])
 x*=remaining;y*=remaining
 for i,u in enumerate(poi(x)):
  for j,v in enumerate(poi(y)):p[0 if i+h>j+a else 1 if i+h==j+a else 2]+=u*v
 return p
def ft(m):
 s=m.get('score')
 if isinstance(s,dict):s=s.get('ft')
 if isinstance(s,list) and len(s)==2 and all(type(x)==int and 0<=x<100 for x in s):return s

codes=dict(zip('de.1 en.1 en.2 es.1 fr.1 it.1 nl.1 pt.1'.split(),'ger.1 eng.1 eng.2 esp.1 fra.1 ita.1 ned.1 por.1'.split()))
def context(code,date):
 base='https://site.api.espn.com/apis/site/v2/sports/soccer/'+codes[code]+'/'
 result={}
 for e in json.loads(get(base+'scoreboard'))['events']:
  start=datetime.fromisoformat(e['date'].replace('Z','+00:00')).astimezone(zone)
  if start.date().isoformat()!=date:continue
  c=e['competitions'][0];state=c['status']['type']['state']
  if state not in ('in','pre'):continue
  teams={t['homeAway']:t for t in c['competitors']}
  pair=[teams[k] for k in ('home','away')]
  names=tuple(norm(t['team']['displayName']) for t in pair)
  info=dict(start=start.strftime('%H:%M'),state=state,teams=' – '.join(t['team']['displayName'] for t in pair))
  if state=='in':
   info.update(score=[int(t['score']) for t in pair],minute=int(c['status']['clock']//60))
  if abs((start-clock()).total_seconds())<10800:
   try:
    data=json.loads(get(base+'summary?event='+str(int(e['id']))))
    lineups={r['homeAway']:[a['athlete']['displayName'] for a in r['roster'] if a.get('starter')] for r in data['rosters']}
    if all(len(lineups[k])==11 for k in ('home','away')):info['lineups']=lineups
   except Exception:pass
   try:
    from urllib.parse import quote
    city=c['venue']['address']['city']
    places=json.loads(get('https://geocoding-api.open-meteo.com/v1/search?count=10&name='+quote(city)))['results']
    country={'de':'DE','en':'GB','it':'IT','nl':'NL','pt':'PT','es':'ES','fr':'FR'}[code[:2]]
    loc,=[p for p in places if p['country_code']==country and norm(p['name'])==norm(city)]
    weather=json.loads(get('https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&current=temperature_2m,wind_speed_10m,precipitation'%(loc['latitude'],loc['longitude'])))['current']
    info['weather']=dict(city=city,temp=weather['temperature_2m'],wind=weather['wind_speed_10m'],rain=weather['precipitation'])
   except Exception:pass
  result[names]=info
 return result

def legs(b):return b.get('legs') or [b]
def identity(b):return b['league'],b['fixture'],b['home'],b['away']
def settle(b,leagues,date):
 if 'ret' in b:return
 for l in legs(b):
  done=[m for m in leagues.get(l['league'],[]) if m['date']==l['fixture']<date and m['team1']==l['home'] and m['team2']==l['away'] and ft(m)]
  if len(done)==1:
   x,y=ft(done[0]);l.update(actual=0 if x>y else 1 if x==y else 2,result=f'{x}:{y}')
 if all('actual' in l for l in legs(b)):
  win=all(l['side']==l['actual'] for l in legs(b))
  if 'legs' in b:b['result']='Trafiony' if win else 'Nietrafiony'
  b.update(closed=date,ret=round(b['stake']*b['od']) if win else 0)

def quotes(feed,code,m,now,ctx):
 for r in feed:
  try:
   if r['league']!=code or r['home']!=m['team1'] or r['away']!=m['team2'] or r['book'] not in ('STS','Betclic'):continue
   live=ctx.get('state')=='in'
   if r['live'] is not live or r['market']!='1X2-90' or r['active'] is not True:continue
   if not 0<=(now-datetime.fromisoformat(r['at'])).total_seconds()<=(60 if live else 900):continue
   kick=datetime.fromisoformat(r['kick'])
   if not kick.tzinfo or kick.astimezone(zone).date()!=now.date():continue
   t=kick.astimezone(zone).strftime('%H:%M')
   if live and (r['score']!=ctx['score'] or abs(r['minute']-ctx['minute'])>1 or t!=ctx['start']):continue
   odds=r['odds']
   if len(odds)==3 and all(type(x) in (float,int) and 1<x<1000 for x in odds):yield r['book'],str(r['id']),odds,t,r['at']
  except (ValueError,TypeError,KeyError):continue

def run(d,leagues,market,now,paused=False,contexts=None,feed=()):
 date=now.date().isoformat();at=now.isoformat(timespec='seconds')
 d.setdefault('started',at)
 d['finished']=now.timestamp()>=datetime.fromisoformat(d['started']).timestamp()+604800
 paused=paused or d['finished']
 bets=d['bets'];reasons={};picks=[];events=[]
 for b in bets:settle(b,leagues,date)
 used={identity(l) for b in bets for l in legs(b)}
 def skip(s):reasons[s]=reasons.get(s,0)+1
 for code,rows in leagues.items():
  past=sorted([m for m in rows if m['date']<date and ft(m)],key=lambda m:m['date'],reverse=True)
  for m in rows:
   if m['date']!=date or ft(m):continue
   ctx=(contexts or {}).get(code,{}).get(key(m),{})
   live=ctx.get('state')=='in'
   ev=dict(name=m['team1']+' – '+m['team2'],league=code,ctx=ctx,prices={})
   events.append(ev)
   if live and not 1<=ctx['minute']<=85:skip('LIVE poza zakresem minut');continue
   options=list(quotes(feed,code,m,now,ctx))
   if not live and market.get(key(m)) and not any(o[0]=='STS' for o in options):options.append(('STS',*market[key(m)],at))
   valid=[]
   for book,num,od,t,stamp in options:
    if any(not 1<x<1000 for x in od) or not .97<sum(1/x for x in od)<1.35:continue
    if ctx.get('start',t)!=t:continue
    ev['prices'][book]=od
    start=datetime.fromisoformat(date+'T'+t).replace(tzinfo=zone)
    if live or 5<=(start-now).total_seconds()/60<=180:valid.append((book,num,od,t,stamp))
   try:p=predict(past,m,ctx)
   except ValueError:skip('Mniej niż 8 meczów historii');continue
   ev['p']=p
   if not valid:skip('Brak aktualnych kursów LIVE' if live else 'Brak pasującego kursu lub poza oknem 5–180 min');continue
   k=p.index(max(p))
   if paused or (code,date,m['team1'],m['team2']) in used:continue
   if p[k]<.55:skip('Prognoza poniżej 55%');continue
   book,num,od,t,stamp=max(valid,key=lambda z:z[2][k])
   picks.append(dict(name=ev['name'],home=m['team1'],away=m['team2'],fixture=date,date=date,at=at,kick=date+'T'+t,league=code,sts=num,book=book,quoted=stamp,side=k,p=p,od=od[k],version='Poisson 2'+(' LIVE' if live else ''),ctx=ctx))
 picks.sort(key=lambda b:-max(b['p']))
 cap=max(1,min(20,int(os.getenv('MAX_PLN') or 20)))*100
 d.update(updated=at,paused=paused,reasons=reasons,events=events,leagues=list(leagues),cap=cap)
 while picks:
  b=picks.pop(0)
  if any(x['book']==b['book'] and x['sts']==b['sts'] for x in picks):
   picks=[x for x in picks if (x['book'],x['sts'])!=(b['book'],b['sts'])];skip('Niejednoznaczny kurs');continue
  if sum(z['date']==date for z in bets)>=3:skip('Limit dzienny');break
  cash=100000+sum(z.get('ret',0)-z['stake'] for z in bets)
  room=5000-sum(z['stake'] for z in bets if 'ret' not in z)
  ctx=b['ctx']
  rate=.02 if max(b['p'])>=.75 else .015 if max(b['p'])>=.65 else .01
  if not ctx.get('lineups') or not ctx.get('weather'):rate*=.75
  if ctx.get('weather',{}).get('wind',0)>=40 or ctx.get('weather',{}).get('rain',0)>=2:rate*=.5
  stake=min(room,cap,int(cash*rate))
  other=next((x for x in picks if x['book']==b['book'] and identity(x)!=identity(b) and x['sts']!=b['sts'] and not x['ctx'].get('minute') and not ctx.get('minute')),None)
  if other and os.getenv('AKO')!='0':
   picks.remove(other)
   b=dict(name='AKO · 2 mecze',legs=[b,other],kick=min(b['kick'],other['kick']),at=at,date=date,p=[],od=round(b['od']*other['od'],6),book=b['book'])
   stake=min(stake,500)
  if stake<100:skip('Limit ekspozycji');break
  b['stake']=stake;bets.append(b)

if __name__=='__main__':
 from concurrent.futures import ThreadPoolExecutor
 file=Path('ledger.json')
 d=json.loads(file.read_text()) if file.exists() else {'bets':[]}
 leagues={};errors=[];market={};contexts={};date=clock().date().isoformat()
 def load(c):
  try:
   rows=json.loads(get('https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/'+c+'.json'))['matches']
   leagues[c]=rows
  except Exception:errors.append('OpenFootball '+c);return
  if any(m['date']==date for m in rows):
   try:contexts[c]=context(c,date)
   except Exception:errors.append('ESPN '+c)
 with ThreadPoolExecutor(8) as pool:list(pool.map(load,codes))
 if not leagues:raise RuntimeError('Brak lig')
 try:
  pdf=get('https://www.sts.pl/userdata/files/pdf/oferta-dzisiaj-www.pdf')
  text=subprocess.run(['pdftotext','-raw','-','-'],input=pdf,capture_output=True,check=True,timeout=30).stdout.decode()
  market=offers(text,date)
  if not market:raise ValueError()
 except Exception:errors.append('STS · brak czytelnej oferty na dziś')
 feed=[]
 url=os.getenv('ODDS_URL','')
 if url.startswith('https://'):
  try:
   z=json.loads(get(url))
   if not isinstance(z,list):raise ValueError()
   feed=z
  except Exception:errors.append('Błąd źródła kursów')
 now=clock()
 if date!=now.date().isoformat():raise RuntimeError('Zmiana dnia')
 run(d,leagues,market,now,os.getenv('PAUSE')=='1',contexts,feed)
 d.update(errors=errors,offers=sum(bool(o) for o in market.values()),external=bool(feed))
 if d['finished']:
  z=d['bets']
  d['week']={'available':100000+sum(b.get('ret',0)-b['stake'] for b in z),'pending':sum(b['stake'] for b in z if 'ret' not in b)}
 file.write_text(json.dumps(d,ensure_ascii=False,indent=2))
