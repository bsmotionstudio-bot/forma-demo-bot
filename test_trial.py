from forma_trial import *
from datetime import timedelta
start=dt('2026-12-25T10:00:00+01:00')
def bet(hours,**kw):
    return dict(id=str(hours),at=(start+timedelta(hours=hours)).isoformat(),p=[.65,.35],side=0,od=2,stake=10000,edge=.3,**kw)
d={'nba':{'bets':[bet(-1),bet(0,ret=20000),bet(24,ret=0,diagnostic=True),bet(48),bet(49,void=True,ret=10000),bet(72)]}}
a=snapshot(d,{},start,start+timedelta(hours=73),{})
assert a['days']==[1,1,2] and a['total']['net']==0 and a['total']['n']==2
assert a['groups']['shadow']['500 zł']['net']==50000 and a['total']['open']==1
assert snapshot(d,{},start+timedelta(days=4),start+timedelta(days=4),a)['days']==[1,1,2]
