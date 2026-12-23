"""Public CS2Odds match data. Virtual portfolio only."""
import json,re,urllib.request
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
BASE='https://cs2odds.com/api/matches'
UA='FORMA/1.0 (+https://github.com/bsmotionstudio-bot/forma-demo-bot)'
PL=ZoneInfo('Europe/Warsaw')

def fetch(suffix=''):
    req=urllib.request.Request(BASE+suffix,headers={'User-Agent':UA,'Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=8) as response:
        return json.loads(response.read(12000000))

def check_source():
    data=fetch()
    def shape(x):
        if isinstance(x,list):return [len(x),shape(x[0]) if x else None]
        if isinstance(x,dict):return {k:shape(v) for k,v in x.items()}
        return str(x)[:60]
    print('CS2 listing',json.dumps(shape(data))[:2600])
    rows=data if isinstance(data,list) else next((v for v in data.values() if isinstance(v,list)),[])
    print('CS2 examples',[(r.get('slug'),r.get('status')) for r in rows[:40]])
    for r in rows:
        slug=r.get('slug','')
        if re.fullmatch('[a-zA-Z0-9_-]+',slug):
            details=fetch('/'+slug+'/odds')
            print('CS2 odds',json.dumps(shape(details.get('sections')))[:1900])
            break
