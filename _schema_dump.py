import json
d = json.load(open('issues/2026-12-07-education.json', encoding='utf-8'))


def walk(o, p=''):
    if isinstance(o, dict):
        for k, v in o.items():
            walk(v, p + '.' + k)
    elif isinstance(o, list):
        print(p, '[list len', len(o), ']')
        if o:
            walk(o[0], p + '[0]')
    else:
        s = str(o)
        print(p, '=', s[:100].replace('\n', ' '))


walk(d)
