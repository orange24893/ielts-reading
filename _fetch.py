import re
import sys
import html

path = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else None
raw = open(path, encoding='utf-8', errors='ignore').read()

# grab title / meta
t = re.search(r'<title>(.*?)</title>', raw, re.S)
print('TITLE:', html.unescape(t.group(1)).strip() if t else '?')
for m in re.finditer(r'<meta[^>]+(?:name|property)="([^"]+)"[^>]+content="([^"]*)"', raw):
    k, v = m.group(1), m.group(2)
    if k in ('author', 'article:published_time', 'description', 'og:title', 'og:description', 'article:author'):
        print(k, '::', html.unescape(v)[:300])

# strip scripts/styles
body = re.sub(r'<(script|style|noscript)[^>]*>.*?</\1>', ' ', raw, flags=re.S | re.I)
paras = re.findall(r'<p[^>]*>(.*?)</p>', body, re.S | re.I)
texts = []
for p in paras:
    txt = re.sub(r'<[^>]+>', '', p)
    txt = html.unescape(txt)
    txt = re.sub(r'\s+', ' ', txt).strip()
    if len(txt) > 60:
        texts.append(txt)
print('PARAS:', len(texts))
joined = '\n\n'.join(texts)
print('WORDS:', len(joined.split()))
if out:
    open(out, 'w', encoding='utf-8').write(joined)
    print('SAVED', out)
else:
    for i, x in enumerate(texts):
        print(f'--[{i}]', x)
