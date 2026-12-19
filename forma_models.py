"""Shadow 1X2 models. All learning takes place after the full matchday."""
import math
from collections import defaultdict, deque
from itertools import groupby

def norm_probs(weights):
    total=sum(weights)
    if not math.isfinite(total) or min(weights)<0 or total<=0:
        raise ValueError('Invalid weights')
    return [v/total for v in weights]

def dc(p,x,y,rho=-0.08):
    # Dixon-Coles tau changes only 0:0, 0:1, 1:0 and 1:1.
    rho=max(rho,-0.99/max(x,y,1))
    delta=math.exp(-x-y)*x*y*rho
    return norm_probs([p[0]+delta,p[1]-2*delta,p[2]+delta])

def scale(p,temp):
    return norm_probs([v**(1/temp) for v in p])

class Shadow:
    def __init__(self):
        self.rating=defaultdict(float)
        self.loss={t:4*math.log(t)**2 for t in (1.,.85,1.15,1.3,1.5,1.8,2.)}
        self.n=0

    def forecast(self,a,b,p,rates):
        ratio=10**((self.rating[a]-self.rating[b]+60)/400)
        elo=norm_probs([ratio,.7*math.sqrt(ratio),1])
        temp=min(self.loss,key=self.loss.get) if self.n>=30 else 1.
        return dict(elo=elo,dc=dc(p,*rates),calibrated=scale(p,temp),temperature=temp,samples=self.n)

    def update(self,a,b,k,p):
        expected=1/(1+10**((self.rating[b]-self.rating[a]-60)/400))
        delta=24*((1,.5,0)[k]-expected)
        self.rating[a]+=delta
        self.rating[b]-=delta
        if p is not None:
            self.n+=1
            for t in self.loss:
                self.loss[t]-=math.log(max(scale(p,t)[k],1e-15))

def replay(rows,predict,key,ft):
    model=Shadow()
    recent = defaultdict(lambda: deque(maxlen=10))
    counts = [1,1,1]
    result = []
    for date, matches in groupby(sorted(rows,key=lambda m:m['date']),key=lambda m:m['date']):
        batch = list(matches)
        predictions={}
        for m in batch:
            a,b = key(m)
            if min(len(recent[a]),len(recent[b])) < 8:
                continue
            past = {(r['date'],key(r)):r for r in [*recent[a],*recent[b]]}
            fixture = {k:m[k] for k in ('date','team1','team2')}
            metrics={}
            p = predict(sorted(past.values(),key=lambda r:r['date'],reverse=True),fixture,{},metrics)
            predictions[(a,b)]=p
            shadow=model.forecast(a,b,p,metrics["rates"])
            if not all(0<=v<=1.00000001 for v in p) or abs(sum(p)-1)>1e-6:
                raise ValueError('Invalid probability')
            x,y = ft(m)
            result.append(dict(**fixture,**shadow,p=p,baseline=[n/sum(counts) for n in counts],actual=0 if x>y else 1 if x==y else 2))
        for m in batch:
            x,y=ft(m)
            model.update(*key(m),0 if x>y else 1 if x==y else 2,predictions.get(key(m)))
            counts[0 if x>y else 1 if x==y else 2]+=1
            for team in key(m):
                recent[team].appendleft(m)
    return result,model

