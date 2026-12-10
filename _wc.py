import json
d = json.load(open('issues/2026-12-10-psychology.json', encoding='utf-8'))
tot = 0
for p in d['passage']:
    n = len(p['en'].split())
    tot += n
    print(p['id'], n)
print('TOTAL', tot)
