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
fourth=[dict(r,team1='Team E',team2='Team F') for r in z]
pairs={'bets':[]}
run(pairs,{**three,'it.1':fourth},{**market3,key(fourth[-1]):('888',[1.5,4,6],'20:00')},t)
assert [len(x['legs']) for x in pairs['bets']]==[2,2]
assert sum(x['stake'] for x in pairs['bets'])==20000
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
assert abs(sum(a['events'][0]['metrics']['liveEdge']))<.0001
for bad in (dict(r,minute=61),dict(r,score=[1,0]),dict(r,active=False),dict(r,at=t.replace(minute=46).isoformat()),dict(r,live=False)):
 trial={'bets':[]}
 run(trial,leagues,o,t,False,live,[bad])
 assert not trial['bets'] and not trial['events'][0]['prices']
trial={'bets':[]}
run(trial,leagues,o,t,False,live,[r,dict(r,odds=[1.11,9,24])])
assert not trial['bets']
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
assert len(d['bets'])==7 and all(b['stake']==10000 for b in d['bets'])
d={'bets':[]}
pre={'de.1':{key(m):dict(state='pre',start='20:30',home=m['team1'],away=m['team2'])}}
for _ in range(2):run(d,{'de.1':z},{},t,False,pre)
assert len(d['forecasts'])==1 and not d['bets']
m.update(confirmed=True,score=[1,0])
run(d,{'de.1':z},{},t)
assert d['forecasts'][0]['actual']==0
print('100 PLN, 7 singles + reserve, forecasts OK')
m.pop('score')
ctx=pre['de.1'][key(m)]
ctx.update(reference=[1.5,4,6],observed=t.isoformat(),event='1234')
d={'bets':[]}
run(d,{'de.1':z},{},t,False,pre)
assert not d['bets']
market=dict(key='h2h',last_update=t.isoformat(),outcomes=[dict(name=n,price=x) for n,x in [('Draw',4),(m['team2'],6),(m['team1'],1.5)]])
event=dict(sport='Football',id='123',commence_time=t.replace(hour=20,minute=30).isoformat(),home_team=m['team1'],away_team=m['team2'],bookmakers=[dict(key='Betclic',markets=[market])])
feed=list(betclic({'events':[event]},pre))
assert feed[0]['odds']==[1.5,4,6]
run(d,{'de.1':z},{},t,False,pre,[dict(feed[0],book='STS')])
assert not d['bets']
run(d,{'de.1':z},{},t,False,pre,feed)
assert d['bets'][0]['book']=='Betclic'
print('Betclic OK')

demo_trial={'bets':[]}
for _ in range(2):
 run(demo_trial,{'de.1':z},{},t,False,pre,[],demo=True)
assert len(demo_trial['bets'])==1 and 'modelowy' in demo_trial['bets'][0]['book']
live['de.1'][key(m)]['score']=[0,0]
demo_trial={'bets':[]}
for _ in range(2):
 run(demo_trial,{'de.1':z},{},t,False,live,[],demo=True)
assert len(demo_trial['bets'])==1 and 'modelowy' in demo_trial['bets'][0]['book']

for status in ('STATUS_FINAL','STATUS_FULL_TIME'):
 assert is_final({'type':dict(name=status,completed=True,state='post')})
for status in ('STATUS_POSTPONED','STATUS_CANCELED','STATUS_ABANDONED','STATUS_FINAL_PEN'):
 assert not is_final({'type':dict(name=status,completed=True,state='post')})
assert not is_final({'type':dict(name='STATUS_FULL_TIME',completed=False,state='post')})
for side,ret in [(0,0),(1,20125),(2,0)]:
 slip=dict(league='en.2',home='A',away='B',fixture='2026-12-19',side=side,od=1.61,stake=12500)
 row=dict(date=slip['fixture'],team1='A',team2='B',confirmed=True,score=[0,0])
 for _ in range(2):settle(slip,{'en.2':[row]},row['date'])
 assert slip['ret']==ret
print('FT OK')

def choice(i,state='pre',p=.86):
 return dict(book='FORMA · kurs modelowy',league=str(i),sts=str(i),home=str(i),away='Other',fixture='2026-12-19',ctx=dict(state=state,stats=dict(target=[4,1])),evidence=dict(support=["form"],risks=[]),p=[p,1-p,0])
assert len(demo_group(choice(0),[choice(i) for i in range(1,6)]))==4
assert len(demo_group(choice(0,'in'),[choice(i,'in') for i in range(1,6)]))==3
assert len(demo_group(choice(0,'in'),[choice(1),choice(0,'in'),choice(2,'in',.56)]))==1

from tempfile import TemporaryDirectory
from forma_memory import archive
with TemporaryDirectory() as tmp:
 root=Path(tmp)
 journal={'bets':[]}
 run(journal,{'de.1':z},{},t,True,live,[],demo=True)
 first=archive(journal,root)
 assert first['decisions']==first['live']==first['skipped']==1
 assert archive(journal,root)==first
 run(journal,{'de.1':z},{},t,False,live,[],demo=True)
 before=json.dumps(journal)
 assert archive(journal,root)['decisions']==2 and json.dumps(journal)==before
 assert journal['events'][0]['action']=='demo'
 journal['bets'][0]['ret']=0
 archive(journal,root);archive(journal,root)
 assert len(next(root.glob('facts-*')).read_text().splitlines())==2
 print('Memory OK')

assert len(demo_group(choice(0,p=.522),[choice(1,p=.502)]))==1
assert len(demo_group(choice(0),[dict(choice(1),evidence=dict(support=['form'],risks=['red']))]))==1
assert len(demo_group(choice(0,'in'),[dict(choice(1,'in'),ctx={'state':'in'})]))==1

for a,b in [('C.D. Nacional','Nacional'),('Vitória de Guimaraes','Guimaraes'),('Celta Vigo','Celta'),('Deportivo','La Coruna'),('Borussia Mönchengladbach',"M'gladbach"),('Feyenoord Rotterdam','Feyenoord'),('Ajax Amsterdam','Ajax'),('PEC Zwolle','Zwolle')]:
 assert norm(a)==norm(b)
assert norm('Deportivo')!=norm('Deportivo Alaves')
assert norm('Borussia Mönchengladbach')!=norm('Borussia Dortmund')

assert norm('Mansfield Town')==norm('Mansfield')
assert norm('Académico de Viseu')==norm('Academico Viseu')==norm('Viseu')
assert norm('Académico de Viseu')!=norm('Académica Coimbra')

# NBA regression tests run alongside the existing deployment checks.
import test_nba

from tempfile import TemporaryDirectory
with TemporaryDirectory() as tmp:
    sample=dict(at='2026-12-22T21:00:00+01:00',fixture='2026-12-22',league='en.1',home='A',away='B',ret=0)
    first='2026-12-23T00:01:00+01:00'
    (Path(tmp)/'facts-2026-12-22.jsonl').write_text(''.join(json.dumps(dict(kind='ticket',at=t,data=sample))+'\n' for t in (first,'2026-12-23T05:30:00+01:00')))
    settlement_times([sample],Path(tmp))
    assert sample['settledAt']==first

data=dict(initial=1000000,bets=[dict(stake=10000,ret=15500),dict(stake=10000,ret=0)],nba=dict(bets=[dict(stake=10000),dict(stake=20000,ret=20000)]))
a=portfolio(data)
assert (a['free'],a['held'],a['profit'],a['open'],a['closed'])==(985500,10000,-4500,1,3)
data['nba']['bets'][0]['ret']=18000
a=portfolio(data)
assert a['free']==1003500 and a['open']==0 and a['profit']==3500
import test_cs2  # includes timestamps and price tracking
import test_sports  # historical and prospective results

import test_ai

import test_trial
import test_40
import test_42
import test_43
