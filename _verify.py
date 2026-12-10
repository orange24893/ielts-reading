import json
import re

d = json.load(open('issues/2026-12-10-psychology.json', encoding='utf-8'))
text = ' '.join(p['en'] for p in d['passage'])
paras = {p['id']: p['en'] for p in d['passage']}
norm = lambda s: re.sub(r'\s+', ' ', s).replace('—', '-').replace('’', "'").strip()
text_n = norm(text)
for k, v in paras.items():
    paras[k] = norm(v)

qs = d['questions']
nums = []
for q in qs['tfng']:
    nums.append(q['n'])
    ok = norm(q['ev']) in paras.get(q['para'], '')
    print(f"Q{q['n']} tfng  ans={q['ans']:<9} para={q['para']} ev_ok={ok}")
for q in qs['mcq']:
    nums.append(q['n'])
    ok = norm(q['ev']) in paras.get(q['para'], '')
    print(f"Q{q['n']} mcq   ans={'ABCD'[q['ans']]}  para={q['para']} ev_ok={ok} opts={len(q['opts'])}")
g_items = qs['gapfill']['items']
for it in g_items:
    nums.append(it['n'])
    ok = norm(it['ev']) in paras.get(it['para'], '')
    ph = ('[[%d]]' % it['n']) in it['stem']
    print(f"Q{it['n']} gap   ans={it['ans']:<12} para={it['para']} ev_ok={ok} placeholder={ph}")
s = qs['summary']
for it in s['items']:
    nums.append(it['n'])
    ok = norm(it['ev']) in paras.get(it['para'], '')
    ph = ('[[%d]]' % it['n']) in ' '.join(s['parts'])
    oneword = len(it['ans'].split()) == 1
    print(f"Q{it['n']} sum   ans={it['ans']:<12} para={it['para']} ev_ok={ok} placeholder={ph} oneword={oneword}")

print('nums', nums, 'ok_seq', nums == list(range(1, 14)))
print('vocab', len(d['vocab']), 'sentences', len(d['sentences']), 'synonyms', len(d['synonyms']), 'checklist', len(d['checklist']))
print('paras', list(paras.keys()), 'words', len(text.split()))
