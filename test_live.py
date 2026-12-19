from forma_live import enrich,extract,trend
from copy import deepcopy
ids=['1','2']
def team(i,n):
 return dict(team=dict(id=i),statistics=[dict(name='totalShots',displayValue=str(n)),dict(name='shotsOnTarget',displayValue='2'),dict(name='possessionPct',displayValue='50%')])
teams=[team(2,5),team(1,7)]
c=dict(eventId='44',minute=51,score=[1,0],observed='2026-12-19T13:51:00+01:00')
comp=dict(status=dict(clock=3060,type=dict(state='in')),competitors=[dict(homeAway='away',team=dict(id='2'),score='0'),dict(homeAway='home',team=dict(id='1'),score='1')])
d=dict(header=dict(competitions=[comp]),boxscore=dict(teams=teams))
assert enrich(c,d,ids)=='ok'
assert c['stats']==dict(shots=[7,5],target=[2,2],possession=[50,50])
assert enrich(c,d,ids[::-1])=='teams'
assert enrich(dict(c,score=[0,0]),d,ids)=='score'
assert enrich(dict(c,minute=48),d,ids)=='minute'
assert enrich(c,{},ids)=='missing'
assert extract([team(1,1)],ids)=={}
old=deepcopy(c)
old.update(minute=46,observed='2026-12-19T13:46:00+01:00')
old['stats']['shots']=[5,4]
trend(c,old)
assert c.pop('trend')['delta']['shots']==[2,1]
trend(c,dict(old,eventId='55'))
assert 'trend' not in c
print('LIVE statistics OK')
