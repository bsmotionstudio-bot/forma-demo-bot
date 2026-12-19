from forma_review import *
from tempfile import TemporaryDirectory
from copy import deepcopy
f=dict(fixture='2026-12-19',league='L',home='A',away='B',actual=2,p=[.8,.1,.1],side=0)
e=dict(ctx=dict(state='in',minute=32),p=[.1,.1,.8],action='skip',reason='test')
r=dict(updated=f['fixture'],forecasts=[f,f],bets=[])
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    (root/'2026-12-19.jsonl').write_text((json.dumps(dict(match=identity(f),data=e))+'\n')*3)
    old=deepcopy(r)
    x=audit(r,root)
    assert x['groups']['skipped']['miss']==x['pairs']==x['better']==1 and r==old
    r['bets']=[dict(legs=[f])]
    x=audit(r,root)
    assert 'skipped' not in x['groups'] and x['groups']['high']['miss']==1
    r['bets']=[dict(f,actual=1)]
    assert audit(r,root)['conflicts']==1
    assert explain(dict(e,threshold=.55))['support']
print('Decision audit OK')
