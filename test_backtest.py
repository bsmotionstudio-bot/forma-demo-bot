from backtest import evaluate, summarize
def fixture(i,a,b):
    return dict(date=f'2024-01-{i:02}',team1=a,team2=b,score=[2,0])
past=[fixture(i,a,b) for i in range(1,9) for a,b in [('Alpha','Beta'),('Gamma','Delta')]]
today=[fixture(9,'Alpha','Delta'),fixture(9,'Gamma','Beta')]
assert evaluate(past)==[]
base=evaluate(past+today)
assert len(base)==2
changed=evaluate(past+[dict(today[0],score=[0,5]),today[1],fixture(10,'Alpha','Beta')])
for a,b in zip(base,changed):
    assert a['p']==b['p'] and a['baseline']==b['baseline']
assert changed[0]['actual']!=base[0]['actual']
assert evaluate(list(reversed(past))+today)==base
assert summarize([dict(p=[1,0,0],baseline=[0,1,0],actual=0)])['baseline']['brier']==2
print('Chronology and scores OK')
