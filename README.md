# 雅思阅读 · 每 3 天一篇

单文件网页的雅思阅读练习站，本机跑在 `http://127.0.0.1:8780/`，同时发布到 GitHub Pages：
`https://orange24893.github.io/ielts-reading/`

## 目录结构

```
ielts-reading/
├─ issues/<日期>-<主题>.json     # 每期内容（唯一需要手写/生成的文件）
├─ build.py                      # 把 JSON 渲染成单文件网页 + 首页 + state.json + docs/
├─ exercises/*.html              # 生成结果（单文件，可单独拷走）
├─ docs/                         # GitHub Pages 发布目录（build.py 自动同步）
├─ index.html                    # 首页（期号列表）
├─ state.json                    # 主题轮换、已用来源、最新一期日期
├─ serve.py                      # 本地服务器 127.0.0.1:8780
└─ 打开雅思阅读.bat               # 双击启动 + 打开浏览器
```

## 生成新一期的流程

1. 读 `state.json`：`next_topic` 是本期题材，`last_date` 用来判断是否到期（每 3 天一期）。
2. 挑一篇**真实、可抓取**的英文长报道（见下方「可用来源」）。
3. 写 `issues/<YYYY-MM-DD>-<slug>.json`，字段照抄 `issues/2026-11-27-environment.json`。
4. 跑 `py -3.11 build.py`，控制台会打印词数；词数须在 800–1000 之间，不够就补段、超了就压段。
5. 校验：`py -3.11 -c "import json;json.load(open('state.json',encoding='utf-8'))"`，然后在浏览器打开新页面看一遍。
6. 发布：`bash publish.sh "issue: <日期> <主题>"`（= build.py + publish.py，走 api.github.com 推 commit），Pages 约 1 分钟后生效。**不要用 `git push`**：这台机器到 github.com 的 git 连接经常被 reset，API 才稳。

## 内容硬性要求

- 页面顺序固定：**英文原文（A–H 段，每段折叠中文译文）→ 13 道题 → 词汇 → 长难句 → 同义替换表 → 今日流程**。原文必须在题目之前。
- 题目可交互：T/F/NG 点选、单选点选项、填空直接输入，点「交卷批改」即时判分（13 题一起算），错题的解析自动展开；未批改前解析锁住（`.ans.locked`）。答案存 localStorage（键 `ielts-answers-<date>`），刷新不丢。
- 13 题固定配比（2026-12 起）：**Q1–Q4 TRUE/FALSE/NOT GIVEN（最多 4 道）· Q5–Q7 单选 · Q8–Q9 句子完成（NO MORE THAN TWO WORDS）· Q10–Q13 摘要填空（ONE WORD ONLY）**。
  判断题曾是 6 道，体感偏难（雅思真考里 T/F/NG 通常只占 1/3），已降为 4 道并补上句子完成。
- `gapfill` 字段：`{"intro": "Complete the sentences below...", "items": [{"n": 8, "stem": "含 [[8]] 占位符的句子", "ans": "", "para": "D", "ev": "", "syn": "", "note": ""}]}`；答案必须能在原文逐字找到。
- 题目与选项必须同义改写，不能照抄原文句子；答案须给段落定位 + 同义替换点 + 干扰项分析。
- 每段给中文翻译，段落标 A/B/C…；译文默认折叠。
- 词汇 12–16 个：词、音标、词性/释义、英文例句 + 中文译文（不写用法提示）。
- 长难句 3–5 句：标注结构 + 怎么抓主干。
- 同义替换表 10 行以上：原文表达 ↔ 题目替换 ↔ 中文释义。
- 顶部必须给可点击来源链接；若为改写，标「教学改写」并写明改写范围，不得虚构来源或数据。

## 可用来源（本机网络实测）

- 可访问：`e360.yale.edu`（环境/气候）、`news.mit.edu`（科技）、`aeon.co`（社会/心理）、`hbr.org`（商业）、
  `sciencenews.org`、`quantamagazine.org`、`ourworldindata.org`、`sciencedaily.com`、`nationalarchives.gov.uk`（历史）、`apa.org`（心理）。
- 连不上：theguardian.com、bbc.com、wikipedia.org、phys.org、science.org、npr.org、pewresearch.org（curl 超时或被墙）。
- 抓正文用 `curl -sL -A "Mozilla/5.0 ... Chrome/126"`，bbc 那类站即使换 UA 也不通，别浪费轮次。

## 主题循环

环境 → 科技 → 社会 → 教育 → 心理 → 商业 → 历史 → 健康 → 文化 → 城市 → 环境 …（10 个题材，30 天一轮）
文风也要交替：叙事型 / 案例型 / 数据型，不要连续两期都是抽象理论文。
主题由 `state.json` 的 `next_topic` 决定，`build.py` 会自动推算下一期；不要跳题材、不要重复已用来源（见 `sources_used`）。


## 三种试卷定位（profile 轮换）

每期模拟真考里的一篇，按 `state.json` 的 `next_profile` 轮换：**P1 → P2 → P3 → P1**。

| profile | 对应真考 | 文章类型 | 题量与题型（照真题版式） |
|---|---|---|---|
| **P1** | 第 1 篇（最易） | 描述/说明：地点、自然现象、工艺、物种、科普事件 | **13 题**：段落标题匹配 7（给 10 个标题，3 个用不上，留 1 段不匹配）· TRUE/FALSE/NOT GIVEN 6 |
| **P2** | 第 2 篇（中等） | 社科说明：教育、工作、城市、健康、商业 | **13 题**：摘要选词填空 5（Word list A–J）· TRUE/FALSE/NOT GIVEN 6 或 信息匹配 6 · 简答 2 |
| **P3** | 第 3 篇（最难） | 学术论证：心理学研究、理论之争、认知科学 | **14 题**：信息匹配 5（给 8–10 个选项，有剩余）· YES/NO/NOT GIVEN 9 |

题型覆盖（跨期轮换，不在同一篇里堆满）：段落标题匹配、信息匹配、特征匹配、句子结尾匹配、TRUE/FALSE/NOT GIVEN、YES/NO/NOT GIVEN、单选、句子完成、简答、摘要填空、摘要选词填空。

题型字段（`questions` 下的键，按试卷顺序渲染，标签页自动生成）：

```jsonc
"headings": {"intro": "Choose the correct heading for paragraphs A, C, E, F, G and H.",
             "options": [{"k": "i", "t": "标题文字"}, ...],
             "items": [{"n": 1, "para": "A", "ans": "ii", "para_ref": "A", "ev": "", "syn": "", "why": ""}]}

"matchinfo": {"intro": "Which paragraph contains the following information?",
              "letters": ["A","B","C","D","E","F","G","H"],
              "items": [{"n": 7, "stmt": "定位描述", "ans": "F", "para_ref": "F", "ev": "", "syn": "", "why": ""}]}

"ynng": {"intro": "Write YES / NO / NOT GIVEN.",
         "items": [{"n": 11, "stmt": "...", "ans": "NO", "para_ref": "D", "ev": "", "syn": "", "why": ""}]}

"features": {"intro": "Match each statement with the correct researcher.",
             "options_title": "List of Researchers",
             "options": [{"k": "A", "t": "Harold Pashler"}, ...],
             "items": [{"n": 15, "stmt": "...", "ans": "B", "para_ref": "G", "ev": "", "syn": "", "why": ""}]}

"endings": {"intro": "Complete each sentence with the correct ending, A–F.",
            "options": [{"k": "A", "t": "...句尾"}, ...],
            "items": [{"n": 19, "stem": "前半句 ……", "ans": "C", "para_ref": "H", "ev": "", "syn": "", "why": ""}]}

"wordbank": {"intro": "Complete the summary using the list of words, A–J, below.",
             "options": [{"k": "A", "t": "proof"}, ...],
             "parts": ["摘要文字，用 [[13]] 表示空格……"],
             "items": [{"n": 13, "ans": "proof", "key": "A", "para": "G", "ev": "", "syn": "", "note": ""}]}

"shortanswer": {"intro": "Answer the questions below with NO MORE THAN THREE WORDS AND/OR A NUMBER.",
                "items": [{"n": 8, "q": "How many ...?", "ans": "71", "para": "D", "ev": "", "syn": "", "note": ""}]}
```

旧的四题型写法（tfng / mcq / gapfill / summary）仍然兼容，历史期数不会坏。

## 两个定时任务

- **雅思阅读**（`bb0563cabf18`）：`30 10 */3 * *`，每 3 天 10:30 生成并发布，按时段自动出题。
- **雅思阅读兜底**（`65fa25189cda`）：每天 12:00 / 20:00 各查一次——距 `last_date` 不足 3 天就回 `[SILENT]`；到了 3 天却没上线（生成中途被打断、只写了 json 没 build、或根本没写）就补做并发布。
  上次就踩过：模型调用被中断 → `issues/YYYY-MM-DD-*.json` 写完了，但没执行 build/publish，网站少一期。
  排查顺序：`state.json` 的 `last_date` → `issues/` 有没有当天 json → `curl` 公开页是否 200。
- **两个任务会撞车**：兜底任务 12:00 补做时，主任务 10:30 那次可能只是延迟、仍在跑。写 `issues/` 前先 `ls -la` 看当天 json 的 mtime，若已被另一个任务写好，先 `py -3.11 build.py` 核验词数与题量，够格就直接 publish，不要重写内容（`write_file` 会拒绝覆盖其他会话刚写的文件）。
