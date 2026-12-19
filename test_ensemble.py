from forma_ensemble import *
p=[.3,.4,.3]
q=[.8,.1,.1]
assert not passes(evaluate_pairs([(p,q,0)]*99),100)
assert passes(evaluate_pairs([(p,q,0)]*100),100)
assert not passes(evaluate_pairs([(p,q,1)]*100),100)
assert not passes(evaluate_pairs([(p,p,1)]*100),100)
def row(i):
 return dict(date='2025-08-01' if i else '2024-08-01',league='L',team1=str(i),team2='B',actual=0,p=p,elo=q,dc=p,calibrated=p)
rows=[row(i) for i in range(1001)]
fs=[dict(fixture='2026-12-19',league='L',home=str(i),away='B',actual=0,p=p,metrics=dict(poisson=p,ensemble=q,blendVersion='1.0')) for i in range(100)]
r,cal=build(rows,fs+fs)
assert r['active'] and r['forward']['n']==100
assert valid(blend(p,row(0),cal))
assert not build(rows,fs[:-1])[0]['active']
assert build(rows,[])[0]['history']==r['history']
assert not build(rows,[dict(x,actual=1) for x in fs])[0]['active']
print('Ensemble validation OK')
