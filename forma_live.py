"""ESPN match snapshots, ordered home then away. Missing values stay missing."""
import math
from datetime import datetime

FIELDS={
 'shots':('totalshots','shots','shotstotal'),
 'target':('shotsontarget','shotsongoal','ontargetscoringatt'),
 'possession':('possessionpct','possession','ballpossession'),
 'corners':('woncorners','cornerkicks','corners'),
 'yellow':('yellowcards',),'red':('redcards',),
 'xg':('expectedgoals','xg'),'saves':('saves','totalsaves'),
 'fouls':('foulscommitted','fouls'),'subs':('substitutions','substitution')
}

def values(team):
    raw={}
    for s in team.get('statistics') or []:
        try:
            v=float(str(s.get('displayValue',s.get('value'))).strip().rstrip('%').replace(',','.'))
            if not math.isfinite(v) or not 0<=v<=100:continue
            for field in ('name','label','displayName'):
                name=''.join(c for c in str(s.get(field,'')).lower() if c.isalpha())
                raw[name]=v
        except (ValueError,TypeError,AttributeError):continue
    return {k:next(raw[n] for n in names if n in raw) for k,names in FIELDS.items() if any(n in raw for n in names)}

def extract(teams,ids):
    lookup={str(t['team']['id']):values(t) for t in teams}
    a,b=[lookup.get(i,{}) for i in ids]
    stats={k:[a[k],b[k]] for k in FIELDS if k in a and k in b}
    if 'possession' in stats and abs(sum(stats['possession'])-100)>1:stats.pop('possession')
    if 'target' in stats and 'shots' in stats and any(t>s for t,s in zip(stats['target'],stats['shots'])):stats.pop('target')
    return stats

def enrich(ctx,data,ids):
    try:
        comp=data['header']['competitions'][0]
        teams={t['homeAway']:t for t in comp['competitors']}
        pair=[teams['home'],teams['away']]
        if [str(t['team']['id']) for t in pair]!=ids:return 'teams'
        if comp['status']['type']['state']!='in':return 'state'
        if [int(t['score']) for t in pair]!=ctx['score']:return 'score'
        if abs(int(comp['status']['clock']//60)-ctx['minute'])>1:return 'minute'
        extra=extract(data['boxscore']['teams'],ids)
        if extra:ctx['stats']=extra
        return 'ok' if extra else 'empty'
    except (KeyError,IndexError,TypeError,ValueError,AttributeError):return 'missing'

def trend(ctx,old):
    if not ctx.get('eventId') or ctx['eventId']!=old.get('eventId'):return
    gap=ctx['minute']-old.get('minute',0)
    if not 1<=gap<=15 or not old.get('observed'):return
    age=(datetime.fromisoformat(ctx['observed'])-datetime.fromisoformat(old['observed'])).total_seconds()
    if not 0<age<=1200:return
    delta={}
    for k in ('shots','target','corners','xg'):
        if k not in ctx['stats'] or k not in old.get('stats',{}):continue
        diff=[round(x-y,2) for x,y in zip(ctx['stats'][k],old['stats'][k])]
        if min(diff)>=0:delta[k]=diff
    if delta:ctx['trend']=dict(since=old['minute'],delta=delta)
