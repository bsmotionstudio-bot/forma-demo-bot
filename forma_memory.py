"""Append-only FORMA simulation journal. Never changes wallet data."""
import json
from pathlib import Path

def archive(d, root=Path('memory')):
    at = d['updated']
    today = at[:10]
    root.mkdir(exist_ok=True)
    daily = root / (today + '.jsonl')
    last = {}
    counts = dict(decisions=0, live=0, skipped=0)
    def remember(entry):
        if entry['kind'] != 'decision':
            return
        data = entry['data']
        last[tuple(entry['match'])] = {k:v for k,v in data.items() if k != 'quoted'}
        counts['decisions'] += 1
        counts['live'] += int(data['ctx'].get('state') == 'in')
        counts['skipped'] += int(data['action'] == 'skip')
    if daily.exists():
        with daily.open(encoding='utf8') as f:
            for line in f:
                remember(json.loads(line))
    def append(path, record):
        with path.open('a', encoding='utf8') as f:
            f.write(json.dumps(record,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
    for e in d['events']:
        match = [today,e['league'],e['home'],e['away']]
        data = dict(e,engine=d['engine'])
        if last.get(tuple(match)) == {k:v for k,v in data.items() if k!='quoted'}:
            continue
        entry = dict(kind='decision',at=at,match=match,data=data)
        append(daily,entry)
        remember(entry)
    # Separate historical facts from the observations used for predictions.
    facts = {}
    for kind,items in [('forecast',d.get('forecasts',[])),('ticket',d['bets'])]:
        for item in items:
            key = [kind,item['at'],[[l['fixture'],l['league'],l['home'],l['away']] for l in item.get('legs') or [item]]]
            path = root / ('facts-'+item['at'][:10]+'.jsonl')
            if path not in facts:
                facts[path] = {}
                if path.exists():
                    with path.open(encoding='utf8') as f:
                        for line in f:
                            row=json.loads(line)
                            facts[path][json.dumps(row['key'])]=row['data']
            prev=facts[path].get(json.dumps(key))
            if prev!=item:
                append(path,dict(kind=kind,at=at,key=key,data=item))
                facts[path][json.dumps(key)]=item
    return dict(counts,day=today)
