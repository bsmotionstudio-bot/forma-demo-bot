"""Walk-forward evaluation of FORMA pre-match probabilities. No wallet access."""
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
from hashlib import sha256
from bot import codes, divs, history, get, predict, key, ft, clock
import json, math, gzip
from pathlib import Path

def evaluate(rows):
    recent = defaultdict(lambda: deque(maxlen=10))
    counts = [1,1,1]
    result = []
    for date, matches in groupby(sorted(rows,key=lambda m:m['date']),key=lambda m:m['date']):
        batch = list(matches)
        for m in batch:
            a,b = key(m)
            if min(len(recent[a]),len(recent[b])) < 8:
                continue
            past = {(r['date'],key(r)):r for r in [*recent[a],*recent[b]]}
            fixture = {k:m[k] for k in ('date','team1','team2')}
            p = predict(sorted(past.values(),key=lambda r:r['date'],reverse=True),fixture,{})
            if not all(0<=v<=1.00000001 for v in p) or abs(sum(p)-1)>1e-6:
                raise ValueError('Invalid probability')
            x,y = ft(m)
            result.append(dict(**fixture,p=p,baseline=[n/sum(counts) for n in counts],actual=0 if x>y else 1 if x==y else 2))
        for m in batch:
            x,y=ft(m)
            counts[0 if x>y else 1 if x==y else 2]+=1
            for team in key(m):
                recent[team].appendleft(m)
    return result

def summarize(rows):
    out={'n':len(rows)}
    for model in ('p','baseline'):
        hit=loss=brier=0
        for r in rows:
            p,k=r[model],r['actual']
            hit+=p.index(max(p))==k
            loss-=math.log(max(p[k],1e-15))
            brier+=sum((v-int(i==k))**2 for i,v in enumerate(p))
        out[model]=dict(hits=hit,brier=round(brier/len(rows),5),logLoss=round(loss/len(rows),5))
    return out

def season(job):
    code,year=job
    tag=f'{year}/{str(year+1)[-2:]}'
    url=f'https://www.football-data.co.uk/mmz4281/{year%100:02}{(year+1)%100:02}/{divs[code]}.csv'
    try:
        raw=get(url)
        matches=history(code,raw)
        ids={(m['date'],key(m)) for m in matches}
        if len(ids)!=len(matches) or len(matches)<200 or any(not ft(m) or not f'{year}-07-01'<=m['date']<f'{year+1}-07-01' for m in matches):
            raise ValueError('Invalid season')
        rows=evaluate(matches)
        return dict(league=code,season=tag,source=url,sha256=sha256(raw).hexdigest(),matches=len(matches),**summarize(rows)),rows
    except Exception as exc:
        print(code,tag,type(exc).__name__,str(exc)[:70])
        return dict(league=code,season=tag,error=type(exc).__name__),[]

def main():
    report=dict(version='0.9.1',at=clock().isoformat(),sets=[],leagues={},seasons={})
    observations=[]
    with ThreadPoolExecutor(4) as pool:
        for info,rows in pool.map(season,[(c,y) for c in codes for y in range(2020,2026)]):
            report['sets'].append(info)
            observations.extend(dict(r,league=info['league'],season=info['season']) for r in rows)
    report.update(summarize(observations))
    report['matches']=sum(s.get('matches',0) for s in report['sets'])
    for field in ('league','season'):
        for k in sorted({r[field] for r in observations}):
            report[field+'s'][k]=summarize([r for r in observations if r[field]==k])
    print('Evaluated',report['n'],report['p'],report['baseline'])
    out=Path('backtests')
    out.mkdir(exist_ok=True)
    file=out/'0.9.1.json'
    if file.exists() and json.loads(file.read_text())['n']>report['n']:
        raise RuntimeError('Existing report has better coverage')
    with gzip.open(out/'0.9.1.jsonl.gz','wt',encoding='utf8') as f:
        for row in observations:
            print(json.dumps(row,ensure_ascii=False),file=f)
    file.write_text(json.dumps(report,indent=2))

if __name__=='__main__':
    main()
