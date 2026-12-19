"""FORMA 1.0: frozen pre-match blend, chronological and prospective gates."""
import gzip,json,math
from forma_learning import fit,apply,brier,valid

WEIGHTS={'p':.15,'elo':.40,'dc':.10,'calibrated':.15,'adjusted':.20}
MIN_NEW=100

def blend(p,models,cal):
    inputs={**models,'p':p,'adjusted':apply(p,cal)}
    if not all(valid(inputs.get(k)) for k in WEIGHTS):raise ValueError('bad probabilities')
    q=[sum(w*inputs[k][i] for k,w in WEIGHTS.items()) for i in range(3)]
    if not valid(q):raise ValueError('bad ensemble')
    return q

def evaluate_pairs(rows):
    if not rows:return {'n':0}
    out=dict(n=len(rows))
    for j,key in enumerate(('base','ensemble')):
        loss=err=hits=0
        for row in rows:
            p,y=row[j],row[2]
            err+=brier(p,y)
            loss-=math.log(max(1e-15,p[y]))
            hits+=int(p.index(max(p))==y)
        out[key]=dict(brier=round(err/len(rows),6),logLoss=round(loss/len(rows),6),hits=hits)
    return out

def passes(result,minimum):
    return result['n']>=minimum and all(result['ensemble'][m]<result['base'][m] for m in ('brier','logLoss'))

def build(rows,forecasts):
    train=[];test=[];seen=set()
    for r in rows:
        key=tuple(r[k] for k in ('date','league','team1','team2'))
        if key in seen or not valid(r['p']) or r['actual'] not in (0,1,2):raise ValueError('bad history')
        seen.add(key)
        if r['date']<'2025-07-01':train.append((r['p'],r['actual']))
        elif r['date']<'2026-07-01':test.append(r)
    if not train or not test:raise ValueError('missing season')
    cal=fit(train)
    history=evaluate_pairs([(r['p'],blend(r['p'],r,cal),r['actual']) for r in test])
    current={};additional={}
    for f in forecasts:
        y=f.get('actual')
        if y not in (0,1,2) or f['fixture']<'2026-07-01':continue
        k=tuple(f[x] for x in ('fixture','league','home','away'))
        m=f.get('metrics',{})
        raw=m.get('poisson',f.get('p'))
        if valid(raw):additional.setdefault(k,(raw,y))
        if m.get('blendVersion')=='1.0' and valid(m.get('ensemble')) and valid(raw):
            current.setdefault(k,(raw,m['ensemble'],y))
    forward=evaluate_pairs(list(current.values()))
    active=passes(history,1000) and passes(forward,MIN_NEW)
    report=dict(history=history,forward=forward,active=active,minimum=MIN_NEW,weights=WEIGHTS)
    return report,fit(train+[(r['p'],r['actual']) for r in test]+list(additional.values()))

def prepare(d):
    with gzip.open('backtests/0.9.2.jsonl.gz','rt',encoding='utf8') as f:
        return build((json.loads(line) for line in f),d.get('forecasts',[]))
