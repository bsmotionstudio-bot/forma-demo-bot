from bot import *
t=datetime(2026,12,18,19,45,tzinfo=zone)
s='OFERTA KURSOWA\nPIĄTEK 2026-12-18\nMecz 1 X 2 1X X2 12\n3318 Bayern Monachium - Werder Brema 1.35 6.00 7.50 1.11 3.35 1.15 20:30'
o=offers(s,'2026-12-18')
m=dict(team1='FC Bayern München',team2='SV Werder Bremen',date='2026-12-18')
z=[dict(m,date='2026-11-%02d'%i,score={'ft':[3,0]}) for i in range(1,11)]+[m]
d={'bets':[]}
def step(now=t,pause=False):
 run(d,{'de.1':z},o,now,pause)
 return 100000+sum(b.get('ret',0)-b['stake'] for b in d['bets'])
assert step(t,True)==100000
assert step(t.replace(hour=21))==100000
assert step()==step()==90000,d
m['score']={'ft':[2,1]}
assert step(t.replace(day=19))==step(t.replace(day=19))==103500
print('OK')
assert step(t.replace(day=26))==103500 and not d['finished']
print('7 days OK')
m.pop('score')
z2=[dict(r,team1='Test A',team2='Test B',score=[3,0]) for r in z[:-1]]+[dict(m,team1='Test A',team2='Test B')]
leagues={'de.1':z,'en.1':z2}
o[key(z2[-1])]=('3456',[1.4,5,7],'20:30')
z3=[dict(r,team1='Team C',team2='Team D') for r in z]
three={**leagues,'es.1':z3}
market3={**o,key(z3[-1]):('777',[1.5,4,6],'20:00')}
trial={'bets':[]}
for _ in range(2):run(trial,three,market3,t)
ticket,=trial['bets']
assert {x['league'] for x in ticket['legs']}==set(three) and ticket['od']==2.835
for rows3 in three.values():rows3[-1]['score']=[2,0]
run(trial,three,market3,t.replace(day=19))
assert ticket['ret']==28350
for rows3 in three.values():rows3[-1].pop('score')
a={'bets':[]}
for _ in range(2):run(a,leagues,o,t)
assert len(a['bets'])==1 and a['bets'][0]['od']==1.89
b=a['bets'][0]
m['score']=[1,0]
run(a,leagues,o,t.replace(day=19))
assert 'ret' not in b
z2[-1]['score']={'ft':[3,0]}
run(a,leagues,o,t.replace(day=19))
assert b['ret']==18900
m.pop('score')
live={'de.1':{key(m):dict(state='in',score=[2,0],minute=55,start='18:45')}}
r=dict(league='de.1',home=m['team1'],away=m['team2'],book='Betclic',live=True,active=True,market='1X2-90',score=[2,0],minute=55,kick=t.replace(hour=18).isoformat(),at=t.isoformat(),id='1',odds=[1.10,10,25])
a={'bets':[]}
run(a,leagues,o,t.replace(minute=47),False,live,[r])
assert not a['bets']
run(a,leagues,o,t,False,live,[r])
assert a['bets'][0]['book']=='Betclic'
print('AKO / LIVE OK')
assert not offers(s.replace('Mecz 1','1. połowa 1'),'2026-12-18')
many={};prices={}
for letter in 'abcdefghijkl':
 team='Team '+letter
 rows=[dict(x,team1=team) for x in z]
 many[letter]=rows
 prices[key(rows[-1])]=(letter,[1.35,6,7.5],'20:30')
os.environ['AKO']='0'
d={'bets':[]}
for _ in range(2):run(d,many,prices,t)
assert len(d['bets'])==10 and all(b['stake']==10000 for b in d['bets'])
d={'bets':[]}
pre={'de.1':{key(m):dict(state='pre',start='20:30',home=m['team1'],away=m['team2'])}}
for _ in range(2):run(d,{'de.1':z},{},t,False,pre)
assert len(d['forecasts'])==1 and not d['bets']
m.update(confirmed=True,score=[1,0])
run(d,{'de.1':z},{},t)
assert d['forecasts'][0]['actual']==0
print('100 PLN, 10 singles, forecasts OK')
def market_case(h,d,a):
 return dict(provider={'name':'DraftKings'},moneyline={k:{'close':{'odds':v}} for k,v in zip(['home','draw','away'],[h,d,a])})
assert reference({'odds':[market_case('-200','+300','+500')]})==[1.5,4,6]
assert reference({'odds':[market_case('-200',None,'+500')]}) is None
m.pop('score')
pre['de.1'][key(m)].update(reference=[1.5,4,6],observed=t.isoformat(),event='1234')
d={'bets':[]}
run(d,{'de.1':z},{},t,False,pre)
run(d,{'de.1':z},o,t,False,pre)
assert len(d['bets'])==1 and d['bets'][0]['book']=='DraftKings (ESPN)'
print('ESPN fallback OK')
