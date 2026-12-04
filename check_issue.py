# -*- coding: utf-8 -*-
import json, re, html

p = json.load(open("issues/2026-12-04-society.json", encoding="utf-8"))
q = p["questions"]
print("tfng", len(q["tfng"]), "mcq", len(q["mcq"]), "summary", len(q["summary"]["items"]))
print("paras", "".join(x["id"] for x in p["passage"]))
print("vocab", len(p["vocab"]), "sent", len(p["sentences"]), "syn", len(p["synonyms"]), "check", len(p["checklist"]))

body = " ".join(x["en"] for x in p["passage"])
missing = []
for it in q["summary"]["items"]:
    if it["ans"].lower() not in body.lower():
        missing.append(it["ans"])
print("missing answers in passage:", missing)

for t in q["tfng"]:
    for k in ("n", "stmt", "ans", "para", "ev", "syn", "why"):
        if k not in t:
            print("tfng missing", t.get("n"), k)
for m in q["mcq"]:
    for k in ("n", "q", "opts", "ans", "para", "ev", "syn", "why"):
        if k not in m:
            print("mcq missing", m.get("n"), k)
    if len(m["opts"]) != 4:
        print("mcq opts", m["n"], len(m["opts"]))
for it in q["summary"]["items"]:
    for k in ("n", "ans", "para", "ev", "syn", "note", "ctx"):
        if k not in it:
            print("sum missing", it.get("n"), k)
for v in p["vocab"]:
    for k in ("w", "ipa", "pos", "cn", "ex", "ex_cn"):
        if k not in v:
            print("vocab missing", v.get("w"), k)

h = open("exercises/2026-12-04-society.html", encoding="utf-8").read()
print("title in html:", p["title"] in h)
print("q blocks:", h.count('class="q" id="q'))
print("answers:", [t["ans"] for t in q["tfng"]], [m["ans"] for m in q["mcq"]], [i["ans"] for i in q["summary"]["items"]])
