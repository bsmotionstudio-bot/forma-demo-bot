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
def predict(rows,m):
 def form(team):
  z=[r for r in rows if team in (r['team1'],r['team2'])][:10]
  if len(z)<8:raise ValueError('history')
  pairs=[r['score']['ft'][::1 if team==r['team1'] else -1] for r in z]
  return [(sum(v)+6)/(len(z)+5) for v in zip(*pairs)]
 a,b=form(m['team1']),form(m['team2'])
 x,y=min(6,.55*(a[0]+b[1])),min(6,.45*(a[1]+b[0]))
 def poi(v):return [math.exp(-v)*v**i/math.factorial(i) for i in range(32)]
 p=[0.,0.,0.]
 for i,u in enumerate(poi(x)):
  for j,v in enumerate(poi(y)):p[0 if i>j else 1 if i==j else 2]+=u*v
 return p
def ft(m):
    score = m.get('score')
    if isinstance(score, dict):
        score = score.get('ft')
    if isinstance(score, list) and len(score) == 2:
        if all(type(x) is int and x >= 0 for x in score):
            return score
    return None
def run(d,leagues,market,now,paused=False):
 date=now.date().isoformat()
 d.setdefault('started',now.isoformat(timespec='seconds'))
 end=datetime.fromisoformat(d['started']).timestamp()+7*86400
 d['finished']=now.timestamp()>=end
 paused=paused or d['finished']
 bets=d['bets'];reasons={};picks=[]
 def skip(s):reasons[s]=reasons.get(s,0)+1
 for code,rows in leagues.items():
  past=sorted([m for m in rows if m['date']<date and ft(m)],key=lambda m:m['date'],reverse=True)
  for b in bets:
   if b['league']!=code or 'ret' in b:continue
   done=[m for m in past if m['date']==b['fixture'] and m['team1']==b['home'] and m['team2']==b['away']]
   if len(done)!=1:continue
   i,j=ft(done[0]);k=0 if i>j else 1 if i==j else 2
   b.update(actual=k,result=f'{i}:{j}',closed=date,ret=round(b['stake']*b['od']) if k==b['side'] else 0)
  for m in rows:
   if m['date']!=date or m.get('score') or paused:continue
   offer=market.get(key(m))
   if not offer:skip('Brak jednoznacznego kursu STS');continue
   num,od,t=offer
   if any(x<=1 or x>1000 for x in od) or not .97<sum(1/x for x in od)<1.35:skip('Niespójne kursy');continue
   start=datetime.fromisoformat(date+'T'+t).replace(tzinfo=zone)
   if not 5<=(start-now).total_seconds()/60<=120:skip('Poza oknem 5–120 min');continue
   if any(b['date']==date and (b['sts']==num or (b['home'],b['away'])==(m['team1'],m['team2'])) for b in bets):continue
   try:p=predict(past,m)
   except ValueError:skip('Mniej niż 8 meczów historii');continue
   k=p.index(max(p))
   if p[k]<.55:skip('Prognoza poniżej 55%');continue
   picks.append(dict(name=m['team1']+' – '+m['team2'],home=m['team1'],away=m['team2'],fixture=date,date=date,at=now.isoformat(timespec='seconds'),kick=date+'T'+t,league=code,sts=num,side=k,p=p,od=od[k],version='Poisson 1'))
 for b in sorted(picks,key=lambda b:-max(b['p'])):
  if sum(z['date']==date for z in bets)>=3:skip('Limit dzienny');continue
  if sum(z['sts']==b['sts'] for z in picks)!=1:skip('Niejednoznaczny mecz');continue
  cash=100000+sum(z.get('ret',0)-z['stake'] for z in bets)
  if cash<100:skip('Niskie saldo');continue
  b['stake']=min(1000,cash//100);bets.append(b)
 d.update(updated=now.isoformat(timespec='seconds'),paused=paused,reasons=reasons)
if __name__=='__main__':
 file=Path('ledger.json')
 d=json.loads(file.read_text()) if file.exists() else {'bets':[]}
 leagues={};errors=[];market={};date=clock().date().isoformat()
 for c in ['de.1','en.1','en.2','it.1','fr.1','es.1']:
  try:leagues[c]=json.loads(get('https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/'+c+'.json'))['matches']
  except Exception:errors.append('OpenFootball '+c)
 try:
  pdf=get('https://www.sts.pl/userdata/files/pdf/oferta-dzisiaj-www.pdf')
  text=subprocess.run(['pdftotext','-layout','-','-'],input=pdf,capture_output=True,check=True,timeout=30).stdout.decode()
  market=offers(text,date)
  if not market:raise ValueError()
 except Exception:errors.append('STS · brak czytelnej oferty na dziś')
 now=clock()
 if date!=now.date().isoformat():market={}
 run(d,leagues,market,now,os.getenv('PAUSE')=='1')
 d.update(errors=errors,offers=sum(bool(o) for o in market.values()))
 if d['finished'] and 'week' not in d:
  z=d['bets']
  d['week']={'available':100000+sum(b.get('ret',0)-b['stake'] for b in z),'pending':sum(b['stake'] for b in z if 'ret' not in b)}
 file.write_text(json.dumps(d,ensure_ascii=False,indent=2))
