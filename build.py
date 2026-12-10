#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build single-file IELTS reading pages from issue JSON files.

Usage:
    python build.py                 # rebuild all issues + index + state
    python build.py issues/x.json   # rebuild one issue, refresh index/state

Each issue JSON -> exercises/<date>-<topic-slug>.html (fully self-contained).
Index page: index.html
State file: state.json  (topic rotation, used sources, last issue date)
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ISSUES = ROOT / "issues"
EXERCISES = ROOT / "exercises"
STATE = ROOT / "state.json"

TOPICS = ["环境", "科技", "社会", "教育", "心理", "商业", "历史", "健康", "文化", "城市"]
PROFILES = ["P1", "P2", "P3"]
SLUG = {"环境": "environment", "科技": "technology", "社会": "society", "教育": "education",
        "心理": "psychology", "商业": "business", "历史": "history",
        "健康": "health", "文化": "culture", "城市": "city"}

CSS = """
:root{
  color-scheme: only light;
  --bg:#ffffff; --card:#ffffff; --ink:#17202b; --muted:#5d6b7c; --line:#e3e8ee;
  --accent:#2f6f8f; --accent-soft:#eaf3f8; --warn:#b4562f; --ok:#2e7d5b; --bad:#b3453b;
  --radius:14px; --maxw:1240px;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;background:#ffffff}
body{margin:0;background:#ffffff;color:#17202b;
 font:16px/1.72 "Iowan Old Style","Palatino Linotype",Palatino,Georgia,"Songti SC","Noto Serif CJK SC",serif;}
a{color:var(--accent);text-underline-offset:3px}
.wrap{max-width:var(--maxw);margin:0 auto;padding:0 20px 80px}
header.top{padding:38px 0 10px}
.kicker{font:600 12px/1.4 -apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;
 letter-spacing:.16em;text-transform:uppercase;color:var(--muted)}
h1{font-size:31px;line-height:1.25;margin:.28em 0 .3em;letter-spacing:-.01em}
.sub{color:var(--muted);font-size:16px;margin:0 0 16px}
.meta{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px;font-family:-apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;font-size:13px}
.tag{background:var(--accent-soft);color:var(--accent);border-radius:999px;padding:3px 11px;font-weight:600;white-space:nowrap}
.tag.plain{background:#eef1f5;color:var(--muted);font-weight:500}
.tag.adapted{background:#fdf1e7;color:var(--warn);font-weight:600}
.srcbox{border:1px solid var(--line);background:var(--card);border-radius:var(--radius);padding:14px 16px;margin:0 0 26px;
 font-family:-apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;font-size:13.5px;line-height:1.6}
.srcbox b{color:var(--ink)}
.srcbox .note{color:var(--muted);margin-top:6px}
nav.toc{position:sticky;top:0;z-index:20;background:rgba(255,255,255,.95);backdrop-filter:blur(6px);
 border-bottom:1px solid var(--line);margin:0 0 24px;
 font-family:-apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;font-size:13px}
nav.toc .inner{max-width:var(--maxw);margin:0 auto;padding:9px 20px;display:flex;gap:6px;overflow-x:auto}
nav.toc a{white-space:nowrap;color:var(--muted);text-decoration:none;padding:4px 10px;border-radius:999px}
nav.toc a:hover{background:#e9eef4;color:var(--ink)}
section{margin:0 0 34px;scroll-margin-top:56px}
h2{font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin:0 0 12px;
 font-family:-apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif}
h3{font-size:17px;margin:24px 0 8px}
.card{background:#fff;border:1px solid var(--line);border-radius:var(--radius);padding:20px 22px;
 box-shadow:0 1px 2px rgba(16,24,40,.04),0 1px 3px rgba(16,24,40,.05)}
.qhead{font-family:-apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif}
.instruction{font-family:-apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;font-size:14px;
 color:var(--muted);background:#eef2f6;border-radius:10px;padding:11px 14px;margin:0 0 16px}
.q{border-top:1px solid var(--line);padding:15px 0 6px}
.q:first-of-type{border-top:0;padding-top:6px}
.qn{font:700 13px/1 -apple-system,"Segoe UI",Roboto,sans-serif;color:var(--accent);margin-right:8px}
.qtext{display:inline;font-size:16px}
.ctx{font-family:ui-monospace,"Cascadia Mono",Consolas,monospace;font-size:14px;color:var(--muted)}
.opts{margin:10px 0 4px;padding:0;list-style:none}
.opts li{margin:5px 0;padding-left:26px;position:relative;font-size:15.5px}
.opts li[data-k]{cursor:pointer;border-radius:8px;padding:6px 8px 6px 30px;border:1px solid transparent}
.opts li[data-k]:hover{background:#f4f8fb;border-color:var(--line)}
.opts li.sel{background:var(--accent-soft);border-color:var(--accent)}
.opts li.sel .k{color:var(--accent)}
.quizbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;padding:12px 0 4px;margin:0 0 6px}
.quizbar button{font:600 13.5px/1 -apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;
 padding:10px 15px;border-radius:9px;border:1px solid var(--line);background:#fff;color:var(--muted);cursor:pointer}
.quizbar button:hover{border-color:var(--accent);color:var(--accent)}
.quizbar button.primary{background:var(--accent);border-color:var(--accent);color:#fff}
.quizbar button.primary:hover{background:#275a75}
.quizbar button:disabled{opacity:.55;cursor:default}
.score{display:none;font:600 14px/1.6 -apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;
 background:#eef7f1;color:#20583f;border:1px solid #cfe6da;border-radius:10px;padding:10px 14px;margin:0 0 14px}
.score.show{display:block}
.badge{font:700 12.5px/1 -apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;
 display:block;width:fit-content;padding:4px 9px;border-radius:6px;margin:0 0 8px}
.badge.ok{background:#e6f3ec;color:var(--ok)}
.badge.bad{background:#fbeae8;color:var(--bad)}
details.ans.locked>summary{color:#9aa7b6;cursor:not-allowed}
details.ans.locked>summary::before{content:"🔒 "}
input.blank.ok{border-bottom-color:var(--ok);background:#f1f9f4}
input.blank.bad{border-bottom-color:var(--bad);background:#fdf4f3}
body.graded-mode .tfng button{pointer-events:none}
body.graded-mode .tfng button:not(.sel){opacity:.45}
.opts li.locked{cursor:default;pointer-events:none}
body.graded-mode .opts li[data-k]:not(.sel){opacity:.55}
input.blank.locked{pointer-events:none;cursor:default}
.opts .k{position:absolute;left:0;top:0;font:700 13px/1.9 -apple-system,"Segoe UI",sans-serif;color:var(--muted)}
.tfng{display:flex;gap:8px;margin:10px 0 2px}
.tfng button{font:600 13px/1 -apple-system,"Segoe UI",Roboto,sans-serif;padding:7px 13px;border-radius:8px;
 border:1px solid var(--line);background:#fbfcfd;color:var(--muted);cursor:pointer}
.tfng button:hover{border-color:var(--accent);color:var(--accent)}
.tfng button.sel{background:var(--accent-soft);border-color:var(--accent);color:var(--accent)}
details.ans{margin:10px 0 2px;border:1px dashed var(--line);border-radius:10px;background:#fbfcfd}
details.ans>summary{list-style:none;cursor:pointer;padding:9px 13px;
 font:600 13px/1.4 -apple-system,"Segoe UI",Roboto,sans-serif;color:var(--muted)}
details.ans>summary::-webkit-details-marker{display:none}
details.ans>summary::before{content:"▸ ";color:var(--accent)}
details.ans[open]>summary::before{content:"▾ "}
details.ans .body{padding:2px 15px 14px;font-family:-apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;
 font-size:14px;line-height:1.72;color:#243040}
details.ans .body p{margin:7px 0}
.ansline{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;margin:8px 0 4px}
.pill{font:700 12px/1 -apple-system,sans-serif;padding:5px 10px;border-radius:6px;background:#e7f0f6;color:var(--accent)}
.pill.ok{background:#e6f3ec;color:var(--ok)}
.pill.bad{background:#fbeae8;color:var(--bad)}
.lbl{font-weight:700;color:var(--ink)}
.passage p{margin:0 0 17px}
.passage p[data-id]::before{content:attr(data-id);float:left;width:24px;margin-left:-32px;
 font:700 14px/1.6 -apple-system,sans-serif;color:var(--accent)}
.passage{padding-left:32px}
details.zh{margin:-8px 0 18px}
details.zh>summary{list-style:none;cursor:pointer;display:inline-block;
 font:500 12.5px/1 -apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;color:var(--muted);
 border:1px solid var(--line);border-radius:999px;padding:5px 11px;background:#fbfcfd}
details.zh>summary::-webkit-details-marker{display:none}
details.zh[open]>summary{color:var(--accent);border-color:var(--accent)}
details.zh .body{margin:11px 0 0;padding:12px 15px;border-left:2px solid var(--accent-soft);background:#fbfcfd;
 font-size:15px;line-height:1.8;color:#33404f;font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
.summarytext p{margin:0 0 14px}
input.blank{width:130px;border:0;border-bottom:1.5px solid var(--accent);background:#fbfcfd;
 font:600 14px/1.6 -apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);padding:2px 6px;margin:0 3px;border-radius:4px 4px 0 0}
input.blank:focus{outline:none;background:var(--accent-soft);border-bottom-color:var(--ink)}
.vgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.v{border:1px solid var(--line);border-radius:12px;padding:13px 15px;background:#fff}
.v .w{font:700 16px/1.3 Georgia,serif}
.v .ipa{font:400 13px/1.4 -apple-system,"Segoe UI",sans-serif;color:var(--muted);margin-left:6px}
.v .cn{font-size:13.5px;color:#33404f;margin:5px 0 8px;font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
.v .ex{font-size:13.5px;color:#3c4a5a;line-height:1.6}
.v .excn{font-size:13px;color:var(--muted);line-height:1.6;margin-top:3px;font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
.sent{border-top:1px solid var(--line);padding:14px 0}
.sent:first-of-type{border-top:0}
.sent .en{font-size:15.5px}
.sent .row{font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;font-size:13.5px;color:#3c4a5a;margin-top:7px}
.sent .row b{color:var(--ink)}
table{width:100%;border-collapse:collapse;font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;font-size:14px}
th,td{text-align:left;padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);font-weight:600}
td.en{width:38%}
ol.check{padding-left:22px;font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;font-size:14.5px;line-height:1.85}
footer{color:var(--muted);font-size:13px;border-top:1px solid var(--line);padding-top:16px;
 font-family:-apple-system,"Segoe UI",sans-serif}
@media (max-width:600px){
  h1{font-size:25px} .wrap{padding:0 16px 60px} .passage{padding-left:26px}
  .passage p[data-id]::before{width:20px;margin-left:-26px;font-size:13px}
  .card{padding:16px 15px}
}
/* ---------- 原文 + 题目 双栏 ---------- */
.work-grid{display:block}
.collabel{font:700 12px/1.4 -apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;
 letter-spacing:.1em;text-transform:uppercase;color:#8b98a8;margin:0 0 8px}
.qpanel{background:#fff;border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px 16px;
 box-shadow:0 1px 2px rgba(16,24,40,.04),0 1px 3px rgba(16,24,40,.05)}
.qtabbar{display:flex;align-items:center;gap:6px;flex-wrap:wrap;padding-bottom:10px;margin:0 0 12px;
 border-bottom:1px solid var(--line)}
.qtab-btn{font:600 12.5px/1 -apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;padding:7px 11px;
 border-radius:999px;border:1px solid var(--line);background:#fff;color:var(--muted);cursor:pointer}
.qtab-btn:hover{border-color:var(--accent);color:var(--accent)}
.qtab-btn.active{background:var(--accent);border-color:var(--accent);color:#fff}
.qprog{margin-left:auto;font:600 12px/1 -apple-system,sans-serif;color:var(--muted)}
.savedhint{font:600 11.5px/1 -apple-system,"Microsoft YaHei",sans-serif;color:var(--ok);opacity:0;transition:opacity .2s}
.savedhint.on{opacity:1}
.qtab-panel{display:none}
.qtab-panel.active{display:block}
.optlist{background:#f7f9fb;border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:0 0 14px;
 font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;font-size:13.5px}
.optlist-h{font:700 11.5px/1.4 -apple-system,"Segoe UI",sans-serif;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.optlist ol,.optlist ul{margin:0;padding-left:20px}
.optlist li{margin:4px 0;line-height:1.55}
.optlist li b{color:var(--accent);margin-right:4px}
.shortline{margin:10px 0 4px}
.letteropts.cols2{display:grid;grid-template-columns:1fr 1fr;gap:2px 16px;list-style:none;padding-left:0}
.legacybar[hidden]{display:none}
.legacybar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;background:#fff8e8;border:1px solid #f0dfb8;
 color:#8a6a1f;border-radius:9px;padding:9px 11px;margin:0 0 12px;font:500 12.5px/1.5 -apple-system,"Microsoft YaHei",sans-serif}
.legacybar button{font:600 12px/1 -apple-system,"Microsoft YaHei",sans-serif;border:1px solid #e3cf9c;background:#fff;
 color:#8a6a1f;border-radius:7px;padding:6px 10px;cursor:pointer}
.legacybar button:hover{background:#fffdf6;border-color:#d9c07f}
.newtoast{position:fixed;right:18px;bottom:18px;z-index:80;display:flex;gap:10px;align-items:center;
 background:#17202b;color:#fff;border-radius:12px;padding:11px 14px;box-shadow:0 8px 24px rgba(16,24,40,.22);
 font:600 13px/1.4 -apple-system,"Microsoft YaHei",sans-serif}
.newtoast a{color:#8fd0ee;text-decoration:none;font-weight:700}
.newtoast button{background:none;border:0;color:#9aa7b6;font-size:16px;cursor:pointer;line-height:1}
@media (min-width:1000px){
  .work-grid{display:grid;grid-template-columns:minmax(0,1fr) 396px;gap:26px;align-items:start}
  .col-q{position:sticky;top:54px;max-height:calc(100vh - 76px);overflow-y:auto;overscroll-behavior:contain;padding-bottom:8px}
}
@media print{ .col-q{position:static;max-height:none;overflow:visible} .qtab-panel{display:block!important} }

/* ---------- 侧边目录 ---------- */
.shell{display:block}
.side{background:#fff;border-right:1px solid var(--line);padding:18px 14px 20px;
 font-family:-apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;overflow-y:auto}
.side-head{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:14px}
.side .brand{font:700 16px/1.2 Georgia,"Songti SC",serif;color:var(--ink);text-decoration:none}
.side-close{display:none;border:0;background:none;font-size:22px;line-height:1;color:var(--muted);cursor:pointer;padding:0 4px}
.side-label{font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;color:#93a0b0;margin:0 0 8px}
.side-list{display:flex;flex-direction:column;gap:4px}
.sitem{display:block;text-decoration:none;color:inherit;padding:9px 10px;border-radius:9px;border:1px solid transparent}
.sitem:hover{background:#f2f6f9}
.sitem.current{background:var(--accent-soft);border-color:#cfe2ec}
.sitem .sd{display:block;font-size:11.5px;color:var(--muted);letter-spacing:.04em}
.sitem .st{display:block;font-size:13.5px;line-height:1.4;margin-top:2px;color:#2a3645}
.sitem.current .st{font-weight:700;color:var(--accent)}
.side-foot{display:block;margin-top:16px;padding-top:12px;border-top:1px solid var(--line);
 font-size:12.5px;color:var(--muted);text-decoration:none}
.side-foot:hover{color:var(--accent)}
.overlay{display:none}
.sidetoggle{display:none;white-space:nowrap;flex:0 0 auto;border:1px solid var(--line);background:#fff;color:var(--muted);
 font:600 12.5px/1 -apple-system,"Segoe UI",sans-serif;border-radius:999px;padding:5px 11px;cursor:pointer;margin-right:4px}
@media (min-width:1440px){
  .shell{display:grid;grid-template-columns:240px minmax(0,1fr);align-items:start}
  .side{position:sticky;top:0;height:100vh}
  .wrap{margin:0 auto}
}
@media (max-width:1439px){
  .sidetoggle{display:inline-block}
  .side{position:fixed;left:0;top:0;bottom:0;width:80vw;max-width:310px;z-index:60;
   transform:translateX(-102%);transition:transform .22s ease;box-shadow:0 0 30px rgba(18,28,40,.12)}
  body.side-open .side{transform:none}
  .overlay{display:block;position:fixed;inset:0;background:rgba(18,28,40,.34);z-index:55;
   opacity:0;pointer-events:none;transition:opacity .2s}
  body.side-open .overlay{opacity:1;pointer-events:auto}
  .side-close{display:block}
}
@media print{
  .side,.overlay,.sidetoggle{display:none!important}
  nav.toc{display:none} body{background:#fff} details.ans,details.zh{display:block}
  details.ans .body,details.zh .body{display:block!important}
}
"""

JS = """
(function(){
  var date = document.body.getAttribute('data-date') || 'x';
  var KEY = 'ielts-answers-' + date + '-' + (document.body.getAttribute('data-qv') || 'x');
  var GKEY = KEY + '-graded';
  var SNAPKEY = KEY + '-snap';
  var state = {};
  try { state = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch(e){ state = {}; }
  var qBlocks = Array.prototype.slice.call(document.querySelectorAll('.q[data-q]'));

  function save(){
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch(e){}
    flashHint('已保存 ✓');
  }
  function flashHint(text){
    var el = document.getElementById('savedhint');
    if (!el) return;
    el.textContent = text; el.classList.add('on');
    clearTimeout(el._t);
    el._t = setTimeout(function(){ el.classList.remove('on'); }, 1800);
  }
  function norm(s){ return String(s || '').toLowerCase().replace(/\\s+/g,' ').replace(/[.,;:!?"'\\u2019()]/g,'').trim(); }

  function isGraded(){ try { return localStorage.getItem(GKEY) === '1'; } catch(e){ return false; } }

  // 交卷后一律以「交卷那一刻的快照」为准，之后不能再改
  function answersNow(){
    if (isGraded()){
      try { return JSON.parse(localStorage.getItem(SNAPKEY) || '{}') || {}; } catch(e){}
    }
    return state;
  }

  function lockUI(on){
    Array.prototype.forEach.call(document.querySelectorAll('.tfng button'), function(b){ b.disabled = on; });
    Array.prototype.forEach.call(document.querySelectorAll('.opts li[data-k]'), function(li){ li.classList.toggle('locked', on); });
    Array.prototype.forEach.call(document.querySelectorAll('input.blank'), function(i){
      i.readOnly = on; i.classList.toggle('locked', on);
    });
    Array.prototype.forEach.call(document.querySelectorAll('.quizbar [data-action="grade"]'), function(b){
      b.disabled = on; b.textContent = on ? '已交卷' : '交卷批改';
    });
    document.body.classList.toggle('graded-mode', on);
  }

  function apply(){
    var cur = answersNow();
    qBlocks.forEach(function(q){
      var v = cur[q.dataset.q];
      var tf = q.querySelector('.tfng');
      if (tf) { Array.prototype.forEach.call(tf.querySelectorAll('button'), function(b){
        b.classList.toggle('sel', v != null && b.textContent.trim() === v); }); }
      var opts = q.querySelector('.opts');
      if (opts) { Array.prototype.forEach.call(opts.querySelectorAll('li'), function(li){
        li.classList.toggle('sel', v != null && li.dataset.k === v); }); }
    });
    Array.prototype.forEach.call(document.querySelectorAll('input.blank'), function(inp){
      var v = cur['b' + inp.dataset.q];
      if (v != null && inp.value !== v) inp.value = v;
    });
    updateProg();
  }

  function updateProg(){
    var cur = answersNow(), n = 0;
    qBlocks.forEach(function(q){
      var v = q.dataset.kind === 'blank' ? cur['b' + q.dataset.q] : cur[q.dataset.q];
      if (v != null && String(v).trim() !== '') n++;
    });
    var el = document.getElementById('qprog');
    if (el) el.textContent = n + ' / ' + qBlocks.length;
  }

  function mark(q, ok, got, ans){
    var badge = q.querySelector('.badge');
    if (!badge){ badge = document.createElement('div'); badge.className = 'badge'; q.insertBefore(badge, q.firstChild); }
    badge.className = 'badge ' + (ok ? 'ok' : 'bad');
    badge.textContent = ok ? '✓ 正确' : (got ? '✗ 你的答案：' + got + '　正确：' + ans : '✗ 未作答　正确：' + ans);
    q.classList.toggle('ok', ok);
    q.classList.toggle('bad', !ok);
  }

  function grade(silent){
    if (!isGraded()){ try { localStorage.setItem(SNAPKEY, JSON.stringify(state)); } catch(e){} }
    var cur = answersNow();
    var right = 0;
    qBlocks.forEach(function(q){
      var ans = q.dataset.ans || '';
      var got = q.dataset.kind === 'blank' ? (cur['b' + q.dataset.q] || '') : (cur[q.dataset.q] || '');
      var alt = q.dataset.alt || '';
      var ok = norm(got) !== '' && (norm(got) === norm(ans) || (alt && norm(got).toUpperCase() === alt.toUpperCase()));
      if (ok) right++;
      mark(q, ok, got, ans);
      var d = q.querySelector('details.ans');
      if (d){ d.classList.remove('locked'); if (!ok) d.open = true; }
    });
    Array.prototype.forEach.call(document.querySelectorAll('input.blank'), function(inp){
      var v = inp.value, alt = inp.dataset.alt || '';
      var ok = norm(v) !== '' && (norm(v) === norm(inp.dataset.ans) || (alt && norm(v).toUpperCase() === alt.toUpperCase()));
      inp.classList.toggle('ok', ok);
      inp.classList.toggle('bad', !ok);
    });
    var el = document.querySelector('.score');
    var pct = Math.round(right / qBlocks.length * 100);
    var hint = right === qBlocks.length ? '全对，下一期可以试试更难的题材'
      : (pct >= 85 ? '很稳，重点看错题是哪个替换没认出来'
      : (pct >= 60 ? '过线边缘，先把错题的同义替换点抄下来' : '先不追速度，把原文重读一遍再重做'));
    var msg = '答对 ' + right + ' / ' + qBlocks.length + '（' + pct + '%）· ' + hint
      + '　｜　已交卷，答案已锁定，显示的就是你交卷时的选择；要重做请点「重做」。'
      + '　｜　想让我逐题讲错因：点「复制答案记录」，把那行贴到聊天里。';
    Array.prototype.forEach.call(document.querySelectorAll('.score'), function(s){
      s.textContent = msg; s.classList.add('show');
    });
    Array.prototype.forEach.call(document.querySelectorAll('.quizbar'), function(bar){
      bar.classList.add('graded');
    });
    try { localStorage.setItem(GKEY, '1'); } catch(e){}
    lockUI(true);
    if (!silent && window.innerWidth < 1000) window.scrollTo({ top: document.getElementById('questions').offsetTop - 40, behavior: 'smooth' });
  }

  function reset(){
    state = {};
    try { localStorage.removeItem(KEY); } catch(e){}
    try { localStorage.removeItem(GKEY); } catch(e){}
    try { localStorage.removeItem(SNAPKEY); } catch(e){}
    lockUI(false);
    qBlocks.forEach(function(q){
      q.classList.remove('ok','bad');
      var b = q.querySelector('.badge'); if (b) b.remove();
      var d = q.querySelector('details.ans'); if (d){ d.classList.add('locked'); d.open = false; }
    });
    Array.prototype.forEach.call(document.querySelectorAll('input.blank'), function(inp){
      inp.value = ''; inp.classList.remove('ok','bad');
    });
    var el = document.querySelector('.score');
    Array.prototype.forEach.call(document.querySelectorAll('.score'), function(s){
      s.textContent = ''; s.classList.remove('show');
    });
    Array.prototype.forEach.call(document.querySelectorAll('.quizbar'), function(bar){ bar.classList.remove('graded'); });
    apply();
    window.scrollTo({ top: document.getElementById('questions').offsetTop - 40, behavior: 'smooth' });
  }

  function unlockAll(){
    Array.prototype.forEach.call(document.querySelectorAll('details.ans'), function(d){ d.classList.remove('locked'); });
    Array.prototype.forEach.call(document.querySelectorAll('.quizbar'), function(bar){ bar.classList.add('graded'); });
  }

  function copyRecord(btn){
    var cur = answersNow();
    var lines = [];
    qBlocks.forEach(function(q){
      var got = q.dataset.kind === 'blank' ? (cur['b' + q.dataset.q] || '') : (cur[q.dataset.q] || '');
      lines.push('Q' + q.dataset.q + ' ' + (got || '—'));
    });
    var txt = 'IELTS Reading ' + date + ' 我的答案：' + lines.join(' / ') + '　（做完批改后想让你讲讲错题）';
    var done = function(){ if (btn){ var old = btn.textContent; btn.textContent = '已复制'; setTimeout(function(){ btn.textContent = old; }, 1600); } };
    if (navigator.clipboard && navigator.clipboard.writeText){
      navigator.clipboard.writeText(txt).then(done, function(){ window.prompt('复制下面这段发给小橘子：', txt); });
    } else { window.prompt('复制下面这段发给小橘子：', txt); }
  }

  document.addEventListener('click', function(e){
    if (isGraded() && (e.target.closest('.tfng') || e.target.closest('.opts'))) return;
    var b = e.target.closest('.tfng button');
    if (b){ var q1 = b.closest('.q'); state[q1.dataset.q] = b.textContent.trim(); apply(); save(); return; }
    var li = e.target.closest('.opts li');
    if (li){ var q2 = li.closest('.q'); state[q2.dataset.q] = li.dataset.k; apply(); save(); return; }
    var act = e.target.closest('[data-action]');
    if (act){
      var a = act.getAttribute('data-action');
      if (a === 'grade') grade();
      else if (a === 'reset') reset();
      else if (a === 'unlock') unlockAll();
      else if (a === 'copy') copyRecord(act);
    }
  });

  document.addEventListener('input', function(e){
    if (isGraded()) return;
    if (e.target.matches && e.target.matches('input.blank')){
      state['b' + e.target.dataset.q] = e.target.value;
      e.target.classList.remove('ok','bad');
      save(); updateProg();
    }
  });

  // 未批改时，解析默认锁住
  Array.prototype.forEach.call(document.querySelectorAll('details.ans.locked > summary'), function(s){
    s.setAttribute('title', '先做完这题，再点「交卷批改」解锁解析');
  });
  Array.prototype.forEach.call(document.querySelectorAll('details.ans.locked'), function(d){
    d.addEventListener('toggle', function(){
      if (d.open && d.classList.contains('locked')) { d.open = false; }
    });
  });

  // 旧版存储键的作答（我用过两版键名），能捞就捞
  function legacyCandidates(){
    var found = [];
    try {
      for (var i = 0; i < localStorage.length; i++){
        var k = localStorage.key(i);
        var base = 'ielts-answers-' + date;
        if (!k || (k !== base && k.indexOf(base + '-') !== 0)) continue;
        if (k === KEY || /-(graded|snap|tab)$/.test(k)) continue;
        var raw = localStorage.getItem(k);
        if (!raw || raw === '{}') continue;
        var obj = null;
        try { obj = JSON.parse(raw); } catch(e){ continue; }
        if (!obj) continue;
        var valid = {};
        qBlocks.forEach(function(q){
          var v = obj[q.dataset.q];
          var vb = obj['b' + q.dataset.q];
          if (v != null && String(v).trim() !== '') valid[q.dataset.q] = v;
          if (vb != null && String(vb).trim() !== '') valid['b' + q.dataset.q] = vb;
        });
        if (Object.keys(valid).length) found.push({ key: k, vals: valid });
      }
    } catch(e){}
    return found;
  }

  function offerLegacy(){
    var bar = document.getElementById('legacybar');
    if (!bar) return;
    var found = legacyCandidates();
    if (!found.length) return;
    var merged = {}, n = 0;
    found.sort(function(a, b){ return a.key.length - b.key.length; });
    found.forEach(function(f){
      Object.keys(f.vals).forEach(function(k){ if (!(k in merged)){ merged[k] = f.vals[k]; } });
    });
    n = Object.keys(merged).length;
    if (!n) return;
    bar.hidden = false;
    bar.innerHTML = '<span>找到一份旧版作答记录（' + n + ' 条），要恢复吗？恢复后仍需重新点「交卷批改」。</span>' +
      '<button type="button" data-legacy="restore">恢复</button>' +
      '<button type="button" data-legacy="dismiss">忽略</button>';
    bar._merged = merged;
    bar.addEventListener('click', function(ev){
      var b = ev.target.closest('[data-legacy]');
      if (!b) return;
      if (b.dataset.legacy === 'dismiss'){ bar.hidden = true; return; }
      var m = bar._merged || {};
      Object.keys(m).forEach(function(k){ state[k] = m[k]; });
      save(); apply(); bar.hidden = true;
      flashHint('已恢复 ' + Object.keys(m).length + ' 条');
    });
  }

  // 轮询版本文件：新一期上线就提示（不自动刷新，避免冲掉作答）
  (function(){
    var myDate = date;
    function showToast(issue){
      if (document.getElementById('newtoast')) return;
      var t = document.createElement('div');
      t.className = 'newtoast'; t.id = 'newtoast';
      t.innerHTML = '<span>新一期已上线：' + issue.date + ' · ' + issue.topic + '</span>' +
        '<a href="' + issue.file + '">打开 →</a>' +
        '<button type="button" aria-label="关闭">×</button>';
      t.querySelector('button').addEventListener('click', function(){ t.remove(); });
      document.body.appendChild(t);
    }
    function check(){
      fetch('../state.json?ts=' + Date.now(), { cache: 'no-store' })
        .then(function(r){ return r.ok ? r.json() : null; })
        .then(function(s){
          if (!s || !s.issues || !s.issues.length) return;
          var top = s.issues[s.issues.length - 1];
          if (top && top.date > myDate) showToast(top);
        }).catch(function(){});
    }
    check();
    setInterval(check, 120000);
    document.addEventListener('visibilitychange', function(){ if (!document.hidden) check(); });
  })();

  // 侧边目录开合（窄屏）
  var tgl = document.getElementById('sidetoggle'), ovl = document.getElementById('overlay'), scl = document.getElementById('sideclose');
  if (tgl) tgl.addEventListener('click', function(){ document.body.classList.toggle('side-open'); });
  if (ovl) ovl.addEventListener('click', function(){ document.body.classList.remove('side-open'); });
  if (scl) scl.addEventListener('click', function(){ document.body.classList.remove('side-open'); });

  // 题型标签页
  var tabBtns = Array.prototype.slice.call(document.querySelectorAll('.qtab-btn'));
  function showTab(name){
    tabBtns.forEach(function(b){ b.classList.toggle('active', b.dataset.tab === name); });
    Array.prototype.forEach.call(document.querySelectorAll('.qtab-panel'), function(pn){
      pn.classList.toggle('active', pn.dataset.panel === name);
    });
    try { localStorage.setItem(KEY + '-tab', name); } catch(e){}
  }
  tabBtns.forEach(function(b){ b.addEventListener('click', function(){ showTab(b.dataset.tab); }); });
  try { var savedTab = localStorage.getItem(KEY + '-tab'); if (savedTab) showTab(savedTab); } catch(e){}

  apply();
  (function(){
    var cur = answersNow(), n = 0;
    qBlocks.forEach(function(q){
      var v = q.dataset.kind === 'blank' ? cur['b' + q.dataset.q] : cur[q.dataset.q];
      if (v != null && String(v).trim() !== '') n++;
    });
    if (n > 0) flashHint('已恢复 ' + n + ' 条作答');
    else offerLegacy();
  })();
  // 刷新后恢复「已批改」状态
  try { if (localStorage.getItem(GKEY) === '1') grade(true); } catch(e){}
})();
"""

QUIZBAR = """
    <div class="quizbar">
      <button type="button" class="primary" data-action="grade">交卷批改</button>
      <button type="button" class="ghost" data-action="reset">重做</button>
      <button type="button" class="ghost" data-action="unlock">直接看全部解析</button>
      <button type="button" class="ghost" data-action="copy">复制答案记录</button>
    </div>
    <div class="score"></div>
"""



def esc(s: str) -> str:
    return html.escape(str(s), quote=False)


def word_count(issue: dict) -> int:
    return sum(len(p["en"].split()) for p in issue["passage"])


def render_question_block(q: dict) -> str:
    return f"""
    <div class="q" id="q{q['n']}" data-q="{q['n']}" data-kind="tfng" data-ans="{esc(q['ans'])}">
      <div class="qtext"><span class="qn">Q{q['n']}</span>{esc(q['stmt'])}</div>
      <div class="tfng" data-q="{q['n']}">
        <button type="button">TRUE</button><button type="button">FALSE</button><button type="button">NOT GIVEN</button>
      </div>
      <details class="ans locked"><summary>答案与解析</summary><div class="body">
        <div class="ansline"><span class="pill ok">{esc(q['ans'])}</span><span class="lbl">定位</span> 段落 {esc(q['para'])}</div>
        <p><span class="lbl">原文依据：</span>“{esc(q['ev'])}”</p>
        <p><span class="lbl">同义替换：</span>{esc(q['syn'])}</p>
        <p><span class="lbl">干扰项分析：</span>{esc(q['why'])}</p>
      </div></details>
    </div>"""


def render_mcq(q: dict) -> str:
    letters = "ABCD"
    opts = "".join(
        f'<li data-k="{letters[i]}"><span class="k">{letters[i]}</span>{esc(o)}</li>' for i, o in enumerate(q["opts"])
    )
    return f"""
    <div class="q" id="q{q['n']}" data-q="{q['n']}" data-kind="mcq" data-ans="{letters[q['ans']]}">
      <div class="qtext"><span class="qn">Q{q['n']}</span>{esc(q['q'])}</div>
      <ul class="opts">{opts}</ul>
      <details class="ans locked"><summary>答案与解析</summary><div class="body">
        <div class="ansline"><span class="pill ok">{letters[q['ans']]}</span><span class="lbl">定位</span> 段落 {esc(q['para'])}</div>
        <p><span class="lbl">原文依据：</span>“{esc(q['ev'])}”</p>
        <p><span class="lbl">同义替换：</span>{esc(q['syn'])}</p>
        <p><span class="lbl">干扰项分析：</span>{esc(q['why'])}</p>
      </div></details>
    </div>"""


def render_summary(summary: dict) -> str:
    items = {it["n"]: it for it in summary["items"]}
    parts = []
    for raw in summary["parts"]:
        def repl(m):
            n = int(m.group(1))
            return (f'<input class="blank" id="b{n}" data-q="{n}" inputmode="text" '
                    f'autocomplete="off" spellcheck="false" aria-label="Q{n}" '
                    f'data-ans="{esc(items[n]["ans"])}">')
        seg = re.sub(r"\[\[(\d+)\]\]", repl, esc(raw))
        parts.append(f"<p>{seg}</p>")
    body = "".join(parts)
    blocks = "".join(f"""
      <div class="q" id="q{it['n']}" data-q="{it['n']}" data-kind="blank" data-ans="{esc(it['ans'])}">
        <div class="qtext"><span class="qn">Q{it['n']}</span><span class="ctx">{esc(it.get('ctx','摘要中的一个空格'))}</span></div>
        <details class="ans locked"><summary>答案与解析</summary><div class="body">
          <div class="ansline"><span class="pill ok">{esc(it['ans'])}</span><span class="lbl">定位</span> 段落 {esc(it['para'])}</div>
          <p><span class="lbl">原文依据：</span>“{esc(it['ev'])}”</p>
          <p><span class="lbl">同义替换：</span>{esc(it['syn'])}</p>
          <p><span class="lbl">失分提醒：</span>{esc(it['note'])}</p>
        </div></details>
      </div>""" for it in summary["items"])
    return f'<div class="summarytext">{body}</div>{blocks}'



def render_gapfill(group: dict) -> str:
    """句子完成：每条一个句子 + 一个空，空里填原文词。"""
    out = []
    for it in group["items"]:
        n = it["n"]
        stem = esc(it["stem"]).replace("[[%d]]" % n,
            f'<input class="blank" id="b{n}" data-q="{n}" inputmode="text" '
            f'autocomplete="off" spellcheck="false" aria-label="Q{n}" '
            f'data-ans="{esc(it["ans"])}">')
        out.append(f"""
      <div class="q" id="q{n}" data-q="{n}" data-kind="blank" data-ans="{esc(it['ans'])}">
        <div class="qtext"><span class="qn">Q{n}</span>{stem}</div>
        <details class="ans locked"><summary>答案与解析</summary><div class="body">
          <div class="ansline"><span class="pill ok">{esc(it['ans'])}</span><span class="lbl">定位</span> 段落 {esc(it['para'])}</div>
          <p><span class="lbl">原文依据：</span>“{esc(it['ev'])}”</p>
          <p><span class="lbl">同义替换：</span>{esc(it['syn'])}</p>
          <p><span class="lbl">失分提醒：</span>{esc(it['note'])}</p>
        </div></details>
      </div>""")
    return "".join(out)


def _ansbox(it: dict) -> str:
    para = it.get("para_ref") or it.get("para") or ""
    tail = it.get("why") or it.get("note") or ""
    return f"""<details class="ans locked"><summary>答案与解析</summary><div class="body">
          <div class="ansline"><span class="pill ok">{esc(it['ans'])}</span><span class="lbl">定位</span> 段落 {esc(para)}</div>
          <p><span class="lbl">原文依据：</span>“{esc(it.get('ev', ''))}”</p>
          <p><span class="lbl">同义替换：</span>{esc(it.get('syn', ''))}</p>
          <p><span class="lbl">干扰项分析：</span>{esc(tail)}</p>
        </div></details>"""


def render_pick(group: dict, buttons: list[str], label, opts_html: str = "") -> str:
    """字母选择题：标题匹配 / 信息匹配 / 特征匹配 / 句子结尾。按钮复用判断题的交互。"""
    rows = []
    for it in group["items"]:
        btns = "".join(f'<button type="button">{esc(b)}</button>' for b in buttons)
        rows.append(f"""
      <div class="q" id="q{it['n']}" data-q="{it['n']}" data-kind="tfng" data-ans="{esc(it['ans'])}">
        <div class="qtext"><span class="qn">Q{it['n']}</span>{esc(label(it))}</div>
        <div class="tfng pickle">{btns}</div>
        {_ansbox(it)}
      </div>""")
    return opts_html + "".join(rows)


def headings_options(options: list[dict]) -> str:
    items = "".join(f'<li><b>{esc(o["k"])}</b> {esc(o["t"])}</li>' for o in options)
    return f'<div class="optlist"><div class="optlist-h">List of Headings</div><ol>{items}</ol></div>'


def list_options(options: list[dict], title: str) -> str:
    items = "".join(f'<li><b>{esc(o["k"])}</b> {esc(o["t"])}</li>' for o in options)
    return f'<div class="optlist"><div class="optlist-h">{esc(title)}</div><ul class="letteropts">{items}</ul></div>'


def render_short(group: dict) -> str:
    out = []
    for it in group["items"]:
        n = it["n"]
        out.append(f"""
      <div class="q" id="q{n}" data-q="{n}" data-kind="blank" data-ans="{esc(it['ans'])}">
        <div class="qtext"><span class="qn">Q{n}</span>{esc(it['q'])}</div>
        <div class="shortline"><input class="blank" id="b{n}" data-q="{n}" inputmode="text"
          autocomplete="off" spellcheck="false" aria-label="Q{n}" data-ans="{esc(it['ans'])}"></div>
        {_ansbox(it)}
      </div>""")
    return "".join(out)


def render_wordbank(group: dict) -> str:
    """摘要选词填空：上面给 Word list（A–J），下面摘要里挖空，填词或填字母都算对。"""
    items = {it["n"]: it for it in group["items"]}
    opts = "".join(f'<li><b>{esc(o["k"])}</b> {esc(o["t"])}</li>' for o in group["options"])
    opts_html = f'<div class="optlist"><div class="optlist-h">Word list</div><ul class="letteropts cols2">{opts}</ul></div>'
    parts = []
    for raw in group["parts"]:
        def repl(m):
            n = int(m.group(1))
            it = items[n]
            return (f'<input class="blank" id="b{n}" data-q="{n}" inputmode="text" autocomplete="off" '
                    f'spellcheck="false" aria-label="Q{n}" data-ans="{esc(it["ans"])}" data-alt="{esc(it.get("key", ""))}">')
        seg = re.sub(r"\[\[(\d+)\]\]", repl, esc(raw))
        parts.append(f"<p>{seg}</p>")
    blocks = "".join(f"""
      <div class="q" id="q{it['n']}" data-q="{it['n']}" data-kind="blank" data-ans="{esc(it['ans'])}" data-alt="{esc(it.get('key', ''))}">
        <div class="qtext"><span class="qn">Q{it['n']}</span><span class="ctx">{esc(it.get('ctx', '选词填空'))}</span></div>
        {_ansbox(it)}
      </div>""" for it in group["items"])
    return opts_html + f'<div class="summarytext">{"".join(parts)}</div>' + blocks


def render(issue: dict, siblings: list[dict] | None = None) -> str:
    src = issue["source"]
    wc = word_count(issue)
    qd = issue["questions"]
    panels = []

    def add(key, label, html, n, intro=""):
        panels.append((key, label, intro, html, n))

    if qd.get("headings"):
        g = qd["headings"]
        ks = [o["k"] for o in g["options"]]
        add("headings", "段落标题", None, len(g["items"]), g["intro"])
        panels[-1] = ("headings", "段落标题", g["intro"],
                      render_pick(g, ks, lambda it: "段落 " + it["para"], headings_options(g["options"])),
                      len(g["items"]))
    if qd.get("matchinfo"):
        g = qd["matchinfo"]
        letters = g.get("letters") or [chr(65 + i) for i in range(len({it["ans"] for it in g["items"]}) + 4)]
        add("matchinfo", "信息匹配", None, len(g["items"]))
        panels[-1] = ("matchinfo", "信息匹配", g["intro"],
                      render_pick(g, letters, lambda it: it["stmt"]), len(g["items"]))
    if qd.get("tfng"):
        tf_items = qd["tfng"]["items"] if isinstance(qd["tfng"], dict) else qd["tfng"]
        add("tfng", "判断题", "".join(render_question_block(q) for q in tf_items), len(tf_items),
            (qd["tfng"].get("intro") if isinstance(qd["tfng"], dict) else "")
            or "Do the following statements agree with the information given in the passage? Write TRUE / FALSE / NOT GIVEN.")
    if qd.get("ynng"):
        g = qd["ynng"]
        rows = "".join(f"""
      <div class="q" id="q{q['n']}" data-q="{q['n']}" data-kind="tfng" data-ans="{esc(q['ans'])}">
        <div class="qtext"><span class="qn">Q{q['n']}</span>{esc(q['stmt'])}</div>
        <div class="tfng"><button type="button">YES</button><button type="button">NO</button><button type="button">NOT GIVEN</button></div>
        {_ansbox(q)}
      </div>""" for q in g["items"])
        add("ynng", "观点判断", rows, len(g["items"]),
            "Do the following statements agree with the views of the writer? Write YES / NO / NOT GIVEN.")
    if qd.get("mcq"):
        add("mcq", "单选", "".join(render_mcq(q) for q in qd["mcq"]), len(qd["mcq"]),
            "Choose the best answer, A, B, C or D.")
    if qd.get("features"):
        g = qd["features"]
        ks = [o["k"] for o in g["options"]]
        add("features", "特征匹配", None, len(g["items"]))
        panels[-1] = ("features", "特征匹配", g["intro"],
                      render_pick(g, ks, lambda it: it["stmt"], list_options(g["options"], g.get("options_title", "Options"))),
                      len(g["items"]))
    if qd.get("endings"):
        g = qd["endings"]
        ks = [o["k"] for o in g["options"]]
        add("endings", "句子结尾", None, len(g["items"]))
        panels[-1] = ("endings", "句子结尾", g["intro"],
                      render_pick(g, ks, lambda it: it["stem"], list_options(g["options"], g.get("options_title", "Sentence endings"))),
                      len(g["items"]))
    if qd.get("gapfill"):
        g = qd["gapfill"]
        add("gapfill", "完成句子", render_gapfill(g), len(g["items"]), g["intro"])
    if qd.get("shortanswer"):
        g = qd["shortanswer"]
        add("shortanswer", "简答", render_short(g), len(g["items"]), g["intro"])
    if qd.get("wordbank"):
        g = qd["wordbank"]
        add("wordbank", "选词填空", render_wordbank(g), len(g["items"]), g["intro"])
    if qd.get("summary"):
        g = qd["summary"]
        add("blank", "摘要填空", render_summary(g), len(g["items"]), g["intro"])

    total_q = sum(pn[4] for pn in panels)
    fp = []
    for k in ("tfng", "mcq", "ynng"):
        grp = qd.get(k) or []
        if isinstance(grp, dict):
            grp = grp.get("items", [])
        for it in grp:
            fp.append(f"{k}:{it['n']}:{it.get('ans')}")
    for k in ("headings", "matchinfo", "features", "endings", "gapfill", "shortanswer", "summary", "wordbank"):
        for it in (qd.get(k) or {}).get("items", []):
            fp.append(f"{k}:{it['n']}:{it.get('ans')}")
    qv = hashlib.md5("|".join(fp).encode()).hexdigest()[:8]
    types_label = " · ".join(pn[1] for pn in panels)
    prof = issue.get("profile", "")
    prof_name = {"P1": "试卷第 1 篇 · 偏描述", "P2": "试卷第 2 篇 · 偏社科", "P3": "试卷第 3 篇 · 偏学术"}.get(prof, "")
    profile_tag = f'<span class="tag plain">{prof_name}</span>' if prof_name else ''
    tabs_html = "".join(
        f'<button type="button" class="qtab-btn{" active" if i == 0 else ""}" data-tab="{k}" role="tab">{label} · {n}</button>'
        for i, (k, label, _inst, _html, n) in enumerate(panels))
    panels_html = "".join(
        f'<div class="qtab-panel{" active" if i == 0 else ""}" data-panel="{k}">'
        f'<div class="instruction">{esc(inst)}</div>{html}</div>'
        for i, (k, _label, inst, html, _n) in enumerate(panels))

    passage = "".join(
        f'<p data-id="{p["id"]}">{esc(p["en"])}</p>'
        f'<details class="zh"><summary>译文 · 段落 {p["id"]}</summary>'
        f'<div class="body">{esc(p["zh"])}</div></details>'
        for p in issue["passage"]
    )

    vocab = "".join(f"""
      <div class="v">
        <div><span class="w">{esc(v['w'])}</span><span class="ipa">{esc(v['ipa'])}</span></div>
        <div class="cn">{esc(v['pos'])} {esc(v['cn'])}</div>
        <div class="ex">{esc(v['ex'])}</div>
        <div class="excn">{esc(v['ex_cn'])}</div>
      </div>""" for v in issue["vocab"])

    sents = "".join(f"""
      <div class="sent">
        <div class="en">{esc(s['en'])}</div>
        <div class="row"><b>结构：</b>{esc(s['struct'])}</div>
        <div class="row"><b>怎么抓主干：</b>{esc(s['main'])}</div>
        <div class="row"><b>参考译文：</b>{esc(s['zh'])}</div>
      </div>""" for s in issue["sentences"])

    synrows = "".join(
        f"<tr><td>{esc(s['src'])}</td><td>{esc(s['q'])}</td><td>{esc(s['cn'])}</td></tr>"
        for s in issue["synonyms"])

    checklist = "".join(f"<li>{esc(c)}</li>" for c in issue["checklist"])

    adapted = ('<span class="tag adapted">教学改写</span>' if src.get("adapted") else "")

    sibs = siblings or [issue]
    side_items = "".join(f"""
        <a class="sitem{' current' if s['date'] == issue['date'] else ''}" href="{esc(s.get('_file', '#'))}">
          <span class="sd">{esc(s['date'])} · {esc(s['topic'])}</span>
          <span class="st">{esc(s['title'])}</span>
        </a>""" for s in sibs)
    side_html = f"""
  <aside class="side" id="side">
    <div class="side-head">
      <a class="brand" href="../index.html">雅思阅读</a>
      <button class="side-close" id="sideclose" type="button" aria-label="收起目录">×</button>
    </div>
    <div class="side-label">目录 · 共 {len(sibs)} 期</div>
    <nav class="side-list">{side_items}
    </nav>
    <a class="side-foot" href="../index.html">← 回到目录页</a>
  </aside>
  <div class="overlay" id="overlay"></div>"""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="only light">
<meta name="theme-color" content="#ffffff">
<title>{esc(issue['title'])} · 雅思阅读 · {esc(issue['date'])}</title>
<meta name="description" content="{esc(issue['topic'])}类雅思阅读练习：13 题 + 逐题解析 + 逐段翻译 + 词汇与长难句。">
<style>{CSS}</style>
</head>
<body data-date="{esc(issue['date'])}" data-qv="{qv}">
<div class="shell">{side_html}
<div class="wrap">
<header class="top">
  <div class="kicker">IELTS Reading · 第 {issue.get('slot', 1)} 期 · {esc(issue['date'])}</div>
  <h1>{esc(issue['title'])}</h1>
  <p class="sub">{esc(issue['subtitle'])}</p>
  <div class="meta">
    <span class="tag">{esc(issue['topic'])}</span>
    <span class="tag plain">{esc(issue['difficulty'])}</span>
    {profile_tag}
    <span class="tag plain">{wc} 词</span>
    <span class="tag plain">{total_q} 题 · 建议 {issue.get('minutes', 20)} 分钟</span>
    <span class="tag plain">{types_label}</span>
  </div>
  <div class="srcbox">
    <b>来源：</b><a href="{esc(src['url'])}" target="_blank" rel="noopener">{esc(src['outlet'])} — “{esc(src['headline'])}”</a>
    {adapted}
    <div class="note">作者 {esc(src['author'])}，{esc(src['published'])}。{esc(src.get('note',''))}</div>
  </div>
</header>

<nav class="toc"><div class="inner">
  <button class="sidetoggle" id="sidetoggle" type="button" aria-label="打开目录">☰ 目录</button>
  <a href="#work">原文 · 题目</a><a href="#vocab">重点词汇</a>
  <a href="#sentences">长难句</a><a href="#synonyms">同义替换表</a><a href="#plan">今日流程</a>
</div></nav>

<section id="work">
  <h2>一 · 原文与题目（左边读、右边做）</h2>
  <div class="work-grid">
  <div class="col-passage">
    <div class="collabel">原文 · 段落 A–H</div>
    <div class="card passage">{passage}</div>
  </div>
  <aside class="col-q" id="questions">
    <div class="collabel">题目 · 13 道</div>
    <div class="qpanel">
      <div class="qtabbar" role="tablist">
        {tabs_html}
        <span class="savedhint" id="savedhint"></span>
        <span class="qprog" id="qprog">0 / {total_q}</span>
      </div>
      {QUIZBAR}
      <div class="legacybar" id="legacybar" hidden></div>
      {panels_html}
    </div>
  </aside>
  </div>
</section>

<section id="vocab">
  <h2>二 · 重点词汇 {len(issue['vocab'])} 个</h2>
  <div class="vgrid">{vocab}</div>
</section>

<section id="sentences">
  <h2>三 · 长难句解析</h2>
  <div class="card">{sents}</div>
</section>

<section id="synonyms">
  <h2>四 · 同义替换表</h2>
  <div class="card" style="overflow-x:auto">
    <table><thead><tr><th>原文表达</th><th>题目常见替换</th><th>中文释义</th></tr></thead>
    <tbody>{synrows}</tbody></table>
  </div>
</section>

<section id="plan">
  <h2>五 · 今日学习流程</h2>
  <div class="card"><ol class="check">{checklist}</ol></div>
</section>

<footer>教学材料，仅供个人练习使用。原文版权归 {esc(src['outlet'])} 所有；本页为依据原文所做的教学改写，事实与观点均来自原文。</footer>
</div>
</div>
<script>{JS}</script>
</body>
</html>
"""


def build_one(issue: dict, siblings: list[dict]) -> dict:
    out = EXERCISES / issue["_file"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(issue, siblings), encoding="utf-8")
    return issue


def build_index(issues: list[dict]) -> None:
    issues = sorted(issues, key=lambda i: i["date"], reverse=True)
    rows = "".join(f"""
      <a class="item" href="exercises/{esc(i['_file'])}">
        <div class="d">{esc(i['date'])}</div>
        <div class="t">{esc(i['title'])}</div>
        <div class="m"><span class="tag">{esc(i['topic'])}</span>
          <span class="tag plain">{word_count(i)} 词</span>
          <span class="tag plain">{esc(i['difficulty'])}</span></div>
      </a>""" for i in issues)
    latest_topic = issues[0]["topic"] if issues else ""
    cycle_html = "".join(
        '<span class="{}">{}</span>'.format("now" if t == latest_topic else "", esc(t))
        for t in TOPICS)
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>雅思阅读 · 每 3 天一篇</title>
<meta name="color-scheme" content="only light">
<meta name="theme-color" content="#ffffff">
<style>
:root{{color-scheme:only light;--bg:#ffffff;--card:#fff;--ink:#17202b;--muted:#5d6b7c;--line:#e3e8ee;--accent:#2f6f8f;--soft:#eaf3f8}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);
 font:16px/1.7 -apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif}}
.wrap{{max-width:760px;margin:0 auto;padding:48px 20px 80px}}
h1{{font-family:Georgia,"Songti SC",serif;font-size:30px;margin:0 0 8px;letter-spacing:-.01em}}
.lead{{color:var(--muted);margin:0 0 26px}}
.cycle{{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 30px;font-size:12.5px}}
.cycle span{{border:1px solid var(--line);border-radius:999px;padding:3px 10px;color:var(--muted);background:#fff}}
.cycle span.now{{background:var(--soft);border-color:var(--accent);color:var(--accent);font-weight:600}}
.item{{display:block;text-decoration:none;color:inherit;background:var(--card);border:1px solid var(--line);
 border-radius:14px;padding:18px 20px;margin:0 0 12px;transition:.15s;box-shadow:0 1px 2px rgba(16,24,40,.04)}}
.item:hover{{border-color:var(--accent);transform:translateY(-1px)}}
.item .d{{font-size:12.5px;color:var(--muted);letter-spacing:.08em}}
.item .t{{font-family:Georgia,"Songti SC",serif;font-size:20px;margin:4px 0 10px}}
.item .m{{display:flex;gap:8px;flex-wrap:wrap;font-size:12.5px}}
.tag{{background:#eef1f5;color:var(--muted);border-radius:999px;padding:3px 10px}}
.tag:first-child{{background:var(--soft);color:var(--accent);font-weight:600}}
.empty{{color:var(--muted);border:1px dashed var(--line);border-radius:14px;padding:24px;text-align:center}}
footer{{color:var(--muted);font-size:13px;margin-top:30px;border-top:1px solid var(--line);padding-top:16px}}
</style></head>
<body><div class="wrap">
<h1>雅思阅读 · 每 3 天一篇</h1>
<p class="lead">真实英文来源 → 教学改写 950 词左右 → 13 题 → 逐题解析、逐段翻译、词汇与长难句。题材按 环境 / 科技 / 社会 / 教育 / 心理 / 商业 / 历史 循环。</p>
<div class="cycle">{cycle_html}</div>
{rows or '<div class="empty">还没有生成练习。运行 <code>python build.py</code> 或等下一次定时任务。</div>'}
<footer>共 {len(issues)} 期 · 最新 {esc(issues[0]['date']) if issues else '—'}</footer>
</div>
<script>
(function(){{
  var count = {len(issues)};
  function check(){{
    fetch('state.json?ts=' + Date.now(), {{ cache: 'no-store' }})
      .then(function(r){{ return r.ok ? r.json() : null; }})
      .then(function(s){{
        if (!s || !s.issues) return;
        if (s.issues.length > count) {{
          var last = +(sessionStorage.getItem('idx-reload') || 0);
          if (Date.now() - last > 120000) {{
            try {{ sessionStorage.setItem('idx-reload', String(Date.now())); }} catch(e) {{}}
            location.reload();
          }}
        }}
      }}).catch(function(){{}});
  }}
  setInterval(check, 120000);
  document.addEventListener('visibilitychange', function(){{ if (!document.hidden) check(); }});
}})();
</script>
</body></html>
"""
    (ROOT / "index.html").write_text(doc, encoding="utf-8")


def build_state(issues: list[dict]) -> None:
    issues = sorted(issues, key=lambda i: i["date"])
    state = {
        "last_date": issues[-1]["date"] if issues else None,
        "last_topic": issues[-1]["topic"] if issues else None,
        "next_topic": TOPICS[(TOPICS.index(issues[-1]["topic"]) + 1) % len(TOPICS)] if issues and issues[-1]["topic"] in TOPICS else TOPICS[0],
        "last_profile": issues[-1].get("profile") if issues else None,
        "next_profile": PROFILES[(PROFILES.index(issues[-1]["profile"]) + 1) % len(PROFILES)]
        if issues and issues[-1].get("profile") in PROFILES else "P1",
        "issues": [{"date": i["date"], "topic": i["topic"], "title": i["title"], "file": i["_file"],
                    "profile": i.get("profile"), "source": i["source"]["url"]} for i in issues],
        "sources_used": [i["source"]["url"] for i in issues],
        "count": len(issues),
    }
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def publish(issues: list[dict]) -> None:
    """Mirror the site into docs/ so GitHub Pages can serve it."""
    docs = ROOT / "docs"
    (docs / "exercises").mkdir(parents=True, exist_ok=True)
    (docs / "index.html").write_text((ROOT / "index.html").read_text(encoding="utf-8"), encoding="utf-8")
    (docs / ".nojekyll").write_text("", encoding="utf-8")
    (docs / "state.json").write_text((ROOT / "state.json").read_text(encoding="utf-8"), encoding="utf-8")
    for i in issues:
        src = EXERCISES / i["_file"]
        (docs / "exercises" / i["_file"]).write_bytes(src.read_bytes())


def main(argv: list[str]) -> int:
    loaded = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(ISSUES.glob("*.json"))]
    for it in loaded:
        it["_file"] = f"{it['date']}-{SLUG.get(it['topic'], 'misc')}.html"
    # 侧边目录：新的在上
    sibs = sorted(loaded, key=lambda i: i["date"], reverse=True)
    issues = [build_one(it, sibs) for it in loaded]
    build_index(issues)
    build_state(issues)
    publish(issues)
    for i in issues:
        print(f"{i['date']}  {i['topic']:<3} {word_count(i):>4} 词  {i['_file']}")
    print(f"index.html + state.json + docs/ 已更新，共 {len(issues)} 期")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
