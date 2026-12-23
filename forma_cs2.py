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

def listing(data):
    return [m for s in data['sections'] for m in s['matches']]

def check_source():
    data=fetch()
    for s in data['sections']:
        print('CS2 section',s['key'],len(s['matches']),[(x.get('status'),x.get('displayState')) for x in s['matches'][:2]])
    print('CS2 paging',str({k:v for k,v in data.items() if k!='sections'})[:540])
    for m in listing(data):
        if not m.get('availableBrandCount') or m.get('result') or not re.fullmatch('[a-zA-Z0-9_-]+',m['slug']):continue
        print('CS2 active',m['slug'],m['status'],m['displayState'],str(m['headline'])[:600])
        details=fetch('/'+m['slug']+'/odds')
        print('CS2 detail',list(details['match']),str(details['sections'][0])[:1510])
        break
    prior=fetch('?date='+(datetime.now(PL)-timedelta(days=7)).date().isoformat())
    print('CS2 archive',len(listing(prior)),listing(prior)[0]['scheduledStartAt'])
