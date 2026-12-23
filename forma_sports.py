"""Public data, simulation only."""
import json,urllib.request
from datetime import datetime,timedelta
from concurrent.futures import ThreadPoolExecutor
from forma_nba import PL,ET,stamp,prices
ESPN='https://site.api.espn.com/apis/site/v2/sports/'
DOTA='https://api.opendota.com/api/'
def read(url):
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'FORMA/1.0 (+https://github.com/bsmotionstudio-bot/forma-demo-bot)'})
        with urllib.request.urlopen(req,timeout=10) as r:return json.loads(r.read(24000000))
    except Exception as ex:
        print('MULTI',url.split('?')[0],type(ex).__name__,getattr(ex,'code',None))
        return None

def boards(now):
    today=now.astimezone(ET).date()
    return dict(nhl=ESPN+'hockey/nhl/scoreboard?dates='+today.strftime('%Y%m%d'),
                atp=ESPN+'tennis/atp/scoreboard',wta=ESPN+'tennis/wta/scoreboard',
                pro=DOTA+'proMatches',live=DOTA+'live')

def check():
    urls=boards(datetime.now(PL))
    urls.update(past=ESPN+'tennis/wta/scoreboard?dates=20261015',week=ESPN+'hockey/nhl/scoreboard?limit=150&dates=20261214-20261220')
    with ThreadPoolExecutor(5) as pool:
        for name,data in zip(urls,pool.map(read,urls.values())):
            if isinstance(data,list):
                print('MULTI',name,len(data),list(data[0]) if data else None)
                if name=='live':print('MULTI live teams',sum(bool(m.get('team_id_radiant')) for m in data))
            elif data:
                es=data.get('events',[])
                print('MULTI',name,len(es))
                if not es:continue
                e=es[0]
                print('MULTI event',name,e.get('name'),list(e))
                if e.get('groupings'):
                    print('MULTI group',list(e['groupings'][0]),str(e['groupings'][0])[:400])
                    e=e['groupings'][0]
                if e.get('competitions'):
                    c=e['competitions'][0]
                    print('MULTI comp',name,list(c),str(c.get('odds'))[:220],str(c.get('status'))[:240])
                    print('MULTI pair',name,str(c.get('competitors'))[:450])
