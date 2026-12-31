"""Publiczna sekcja Dzisiaj. Odczyt bez logowania i bez interakcji z kuponem."""
import json,re,time,subprocess,os
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.request import Request,urlopen
from pathlib import Path
PL=ZoneInfo('Europe/Warsaw')
URL='https://www.betclic.pl/pilka-nozna-s1'
SCRIPT=r"""
if(![...document.querySelectorAll('[aria-pressed=true]')].some(n=>
 n.textContent.trim().replace(/\s+/g,' ')==='Wynik meczu (z wyłączeniem dogrywki)'))return null;
let today=false,rows=[];
for(const a of document.querySelectorAll('h2,a[aria-label][href*="-m"]')){
 if(a.tagName==='H2'){today=a.textContent.trim()==='Dzisiaj';continue}
 if(!today||!a.getBoundingClientRect().width)continue;
 const b=[...a.querySelectorAll('button')];
 if(b.length!==3||b.some(x=>x.disabled||x.getAttribute('aria-disabled')==='true'||!x.getBoundingClientRect().width))continue;
 const times=a.textContent.match(/\b\d{2}:\d{2}\b/g)||[];
 if(times.length!==1)continue;
 rows.push([a.pathname,a.getAttribute('aria-label'),times[0],b.map(x=>x.textContent.trim())]);
}
return rows;
"""

def read():
    def call(path,payload=None):
        data=json.dumps(payload).encode() if payload is not None else None
        req=Request('http://127.0.0.1:9515'+path,data,{'Content-Type':'application/json'})
        with urlopen(req,timeout=22) as r:return json.load(r)['value']
    proc=subprocess.Popen(['chromedriver','--port=9515'],env={'PATH':os.environ['PATH'],'HOME':os.environ['HOME'],'TZ':'Europe/Warsaw'},
                          stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for i in range(25):
            if proc.poll() is not None:raise RuntimeError('Sterownik niedostępny')
            try:
                if call('/status')['ready']:break
            except OSError:time.sleep(.2)
        session=call('/session',{'capabilities':{'alwaysMatch':{'browserName':'chrome','pageLoadStrategy':'eager',
             'goog:chromeOptions':{'args':['--headless=new','--window-size=1440,1080','--lang=pl-PL']}}}})
        base='/session/'+session['sessionId']
        call(base+'/url',{'url':URL})
        for i in range(12):
            data=call(base+'/execute/sync',{'script':SCRIPT,'args':[]})
            if data:break
            time.sleep(1)
        if data is None:
            diagnosis=call(base+'/execute/sync',{'script':"""
              const text=document.body.innerText;
              const blocked=/not available in your country|lokalizacj|niedostępna w|region|territory|country|geographic|kraju/i.test(text);
              const challenge=/access denied|blocked|captcha|attention required|forbidden|403|just a moment|weryfikacja użytkownika/i.test(text+' '+document.title);
              return {region:blocked,verification:challenge,title:document.title.slice(0,90),
                      market:text.includes('Wynik meczu'),links:document.querySelectorAll('a[href*="-m"]').length,
                      labels:[...document.querySelectorAll('[aria-pressed=true]')].map(x=>x.textContent.trim().slice(0,60)).slice(0,6)};
            """,'args':[]})
            print('Betclic · diagnostyka',diagnosis)
            raise ValueError('Brak potwierdzenia rynku')
        return data
    finally:
        proc.terminate()
        proc.wait(timeout=5)

def parse(rows,now):
    offers={}
    for path,title,hour,buttons in rows:
        try:
            if not re.fullmatch(r'/pilka-nozna-[^/]+/[^/]+/[^/]+-m[0-9]+',path):continue
            home,away=title.split(' - ')
            kick=datetime.fromisoformat(now.date().isoformat()+'T'+hour).replace(tzinfo=PL)
            if (kick-now).total_seconds()<300 or len(buttons)!=3:continue
            odds=[]
            for text,name in zip(buttons,[home,'Remis',away]):
                found=re.search(r'([0-9]{1,3},[0-9]{2})$',text)
                if not found or text[:found.start()].strip()!=name:break
                odds.append(float(found[1].replace(',','.')))
            if len(odds)!=3 or min(odds)<=1 or not .97<sum(1/x for x in odds)<1.35:continue
            offers[path]=dict(id=path.split('-m')[-1],book='Betclic',home=home,away=away,live=False,active=True,
               market='1X2-90',at=now.isoformat(),kick=kick.isoformat(),odds=odds)
        except (ValueError,TypeError):continue
    return list(offers.values())

def match(offers,contexts,norm):
    for o in offers:
        names=norm(o['home']),norm(o['away'])
        hits=[(code,c[names]) for code,c in contexts.items() if names in c and c[names]['state']=='pre'
              and c[names]['start']==o['kick'][11:16]]
        if len(hits)==1:
            code,e=hits[0]
            yield dict(o,league=code,home=e['home'],away=e['away'])

if __name__=='__main__':
    before=datetime.now(PL)
    rows=read()
    now=datetime.now(PL)
    if before.date()!=now.date():raise ValueError('Zmiana dnia')
    offers=parse(rows,now)
    print('Betclic · widoczne pary',len(rows),'· poprawne kursy 1X2',len(offers))
    Path('/tmp/forma-public.json').write_text(json.dumps(offers))
