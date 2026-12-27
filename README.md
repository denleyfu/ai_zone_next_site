# ai_zone_next · 持续精进

[![知识树](https://img.shields.io/badge/知识树-在线交互-1d5f5a?style=flat-square)](https://denleyfu.github.io/ai_zone_next_site/) [![图谱规模](https://img.shields.io/badge/图谱-44%20节点%20%2F%2072%20连线-4338ca?style=flat-square)](data/graph.json) [![最近更新](https://img.shields.io/badge/更新-2026--12--27-0891b2?style=flat-square)](articles/)

> 不追泛知识，只长一棵属于自己的知识树。
> 用 20% 的时间，拿到一个专业 80% 的对话与协作能力。

## 一眼看懂（2026-12-27）

| 领域 | 分支 | 知识节点 | 种子问题 | 节点合计 |
| --- | ---: | ---: | ---: | ---: |
| `general` · 通识底座 / 苗圃 | 6 | 7 | — | 13 |
| `ai-frontend` · 深度轴 1 | 6 | 0 | — | 7 |
| `med-crm` · 深度轴 2 | 6 | 13 | 3 | 23 |
| **合计** | **18** | **20** | **3** | **44 节点 / 72 连线** |

[在线交互知识树](https://denleyfu.github.io/ai_zone_next_site/) ｜ [文字版知识树](views/knowledge-tree.md) ｜ [今日启发文章](articles/2026-12-27.html)

> 本仓库是**公开脱敏版**：保留方法论、提示词、图谱骨架与交互知识树，已移除个人记忆、具体客户/人物与业务经营口径。含完整工作笔记与个人记忆的私有仓库仅本人可见。

## 这个项目是什么

一个**长期生长**的个人专业知识图谱系统，服务一个明确目标：

> 不是成为某个领域的专家，而是能和专家无障碍对话，并用专业知识带领专业人员协作。

它由「**通识底座（广度）× 多个深度轴（深度）**」织成一张网，三股力量共同推动：

| 力量 | 作用 | 入口 |
| --- | --- | --- |
| **每日泛知识**（每日 1 篇，约 60% 完全跨域） | 提供广度与意外的连接，防止信息茧房；是知识图谱向外扩张的养分 | `prompts/00-serendipity.md` |
| **深度轴**（先固定 2 个主干域，后续可生长） | 在几个选定维度上扎深，形成判断力与专业协作能力 | `ai-frontend`、`med-crm` |
| **工作现场** | 真实问题变成种子问题，驱动图谱长出自己的枝 | `azn.py seed` |

> 没有泛知识，知识图谱只能在原地打转；没有深度轴，泛知识只是谈资。
> 知识树不是预先设计完的课程表：泛知识和日常工作不断带来新枝，你决定哪些枝值得深挖；
> 一旦深挖，它就变成图谱里的节点、连线，并进入间隔复习；一个主题反复出现或你决定深耕时，就长成新的深度轴。

当前图谱的根：

- **general** — 通识与跨学科（**liberal arts 式广度底座/苗圃**：自然科学、历史与文明、心理/认知/哲学、经济与社会、艺术与设计、工程/数学/系统）
- **ai-frontend** — AI 应用与前端技术（**深度轴 1**）
- **med-crm** — 医疗信息化与医院客户运营（**深度轴 2**）

**最终形态**：`general` 不是陪衬或"读完就忘"的边角料，而是未来深度轴的苗圃。随着通识底座不断增厚，某些主题会反复出现、彼此连接、被你持续追问——它们会**长成新的深度轴**。所以这个项目的演化方向是：从"2 个固定深度轴 + 通识底座" → "多个深度轴 + 更厚的 liberal arts 底座"。今天的泛知识看似无用，其实是未来深度轴的原料。

领域的边界不被提前锁死：**不以"先定完领域再开始"为前提**。广度来自每日泛知识与随机连接，深度由 2 个固定主干域起步，再从对话与通识底座里长出新维度。

## 核心设计（一句话版）

- **广度 × 深度**：每日一篇**泛知识**（约 60% 完全跨域，不要求与工作相关）负责广度和连接，防止信息茧房；2 个主干域是先行固定的**深度轴**，后续可从泛知识中长出新的深度轴。目标不是"一个领域钻到底"，而是**广度的底座 + 几个维度的深度**。
- **三层模型**：在深度轴内，核心层 Core 20% 求深度（目标 L3 判断级）、支撑层 Support 30% 求听懂（L2）、外围层 Periphery 50% 求知道存在（L1）；通识底座里的节点默认以 L1 认知为主，有价值的再长成深度。
- **掌握度 L0–L4**：L1 认知 → L2 理解 → L3 判断 → L4 引领；晋升只认答题、演练、工作产出等**证据**。
- **最近发展区**：每次只推进一个"跳一跳够得到"的节点，单次只引入 1 个核心概念 + 最多 3 个支撑概念。
- **深度轴到顶端的参考书**：某个维度要钻到顶级专家（L4 引领）时，按问题查《The Cambridge Handbook of Expertise and Expert Performance》（2nd ed.，本地全文在 `how_to_read/全书逐章/`）。它只管**单维度深入**，不承担广度；速查表与用法见 `docs/03-深度轴参考书-剑桥专家表现手册.md`。
- **可核实**：关键事实必须附真实来源；明确区分事实、推断、类比，并写出类比的失效边界。
- **对话即生长**：每天读一篇启发文章，和 AI 讨论；讨论中值得留下的问题、概念、类比，写入图谱（团队约定见 `docs/02-知识图谱规范.md`）。

## 每天 15–20 分钟怎么用

```
① 读「今日启发」（5 min）
   打开 articles/当天.md——每天 08:30 自动生成的一篇泛知识文章（不一定与工作有关）
② 回应与讨论（5 min）
   回答文末的"留给你的一句话"，说说你的直觉、经验或反对意见
③ 图谱生长（2 min）
   我把讨论里值得留下的内容整理成图谱补丁：
   - 纯泛知识 → 落到 general 对应的通识分支（默认 L1，不强行往工作上靠）
   - 与深度轴有真实连接 → 加 relates / applies_to / analogy 边
   - 同一主题反复出现或你想深耕 → 建议长成新的深度轴（新 domain）
   运行：python3 scripts/azn.py import patches/xxx.json
④ 深度推进（每天 12:30 推送，5–8 min；AI 替你选好唯一一件事）
   我每天跑 python3 scripts/azn.py agenda，推给你「今天只做这一件」：
   - 有到期复习 → 复习 1 个节点（prompts/02-review.md）
   - 否则 → 精讲 frontier 第 1 名（prompts/01-node-lesson.md）
   - 否则 → 把一个种子问题升级成节点 / 扩图
   你做完回一句话；我负责 record 记分 + checkin 打卡（连续天数记在 review/sessions.jsonl）
   每 1–2 周一次：prompts/03-expert-dialogue.md 做专家对话演练
⑤ 周期复盘（我推，你只回关键词）
   每周日 20:30 · 10 min：azn.py weekly → prompts/06-weekly-review.md → review/weekly-YYYY-MM-DD.md
   每月 1 日 20:30 · 20 min：azn.py monthly → prompts/07-monthly-review.md → review/monthly-YYYY-MM.md
```

**最小可行日常**：只做 ① + ②。哪怕不写代码、不动图谱文件，也比中断好。
讨论后告诉我"把今天的内容整理进图谱"，我会负责生成补丁并导入。
深度推进与复盘怎么运转、断档怎么降级，见 `docs/04-推进机制.md`。

## 目录结构

```text
ai_zone_next/
├── README.md
├── docs/
│   ├── 00-启动资料评估与调整.md   # 旧方案哪些保留、哪些推翻、为什么
│   ├── 01-方法论.md               # 目标拆解、三层模型、图谱生长机制
│   ├── 02-知识图谱规范.md         # 节点/边/层级/掌握度/补丁格式
│   ├── 03-深度轴参考书-剑桥专家表现手册.md  # 单维度冲 L4 时按问题查章
│   └── 04-推进机制.md             # 深度怎么推、周/月复盘、断档降级、AI 督促分工
├── prompts/
│   ├── 00-serendipity.md          # 每日随机启发文章（核心入口）
│   ├── 01-node-lesson.md          # 单节点精讲 + 三题检验
│   ├── 02-review.md               # 间隔复习出题
│   ├── 03-expert-dialogue.md      # 专家对话 / 协作演练
│   ├── 04-domain-map.md           # 领域/分支扩展成 80/20 地图
│   ├── 05-daily-depth.md          # 每日深度推进（唯一一件事 + 降级规则）
│   ├── 06-weekly-review.md        # 周复盘（10 min，5 问）
│   └── 07-monthly-review.md       # 月复盘（20 min，体检 + 调整）
├── config/
│   └── learning-parameters.json   # 时间预算、层级目标、评分、复习间隔、节律与督促规则
├── data/
│   └── graph.json                 # 知识图谱（唯一事实来源）
├── articles/                      # 每日启发文章，按日期命名：YYYY-MM-DD.md
├── patches/                       # 图谱补丁（由 AI 生成，可审计）
├── review/
│   ├── answer-log.md              # 答题与难度校准日志（人可读归档）
│   ├── sessions.jsonl             # 每日深度打卡流水（checkin 追加）
│   ├── weekly-YYYY-MM-DD.md       # 周复盘存档（AI 生成）
│   └── monthly-YYYY-MM.md         # 月复盘存档（AI 生成）
├── sources/
│   └── references.md              # 全局来源库
├── scripts/
│   ├── azn.py                     # 图谱命令行工具（仅标准库）
│   └── templates/knowledge-tree.html
└── views/
    └── knowledge-tree.html        # 自动生成的知识树可视化
```

## 常用命令

```bash
cd ~/data/work/workspace4ai/ai_zone_next

python3 scripts/azn.py status                 # 图谱总览：节点数、分层、达标情况、待复习
python3 scripts/azn.py tree                   # 打印知识树
python3 scripts/azn.py frontier --n 5         # 下一个最该学的节点（前置满足 + 未达标 + 优先级）
python3 scripts/azn.py due                    # 今天到期的复习节点
python3 scripts/azn.py seed "问题…" --domain med-crm   # 随手记一个种子问题
python3 scripts/azn.py record <节点id> --scores 1,1,0.5 --note "…"  # 记录一次答题，自动升降掌握度与复习日期
python3 scripts/azn.py agenda                 # 今日深度议程：今天唯一要做的深度事
python3 scripts/azn.py checkin <节点id> --kind lesson|review|seed|dialogue|apply --minutes 8 --note "…"
python3 scripts/azn.py sessions               # 最近打卡与连续天数
python3 scripts/azn.py weekly                 # 周复盘数据包（近 7 天）
python3 scripts/azn.py monthly                # 月复盘数据包（近 30 天）
python3 scripts/azn.py import patches/xxx.json # 合并图谱补丁（新增/更新节点与连线）
python3 scripts/azn.py validate               # 校验图谱完整性
python3 scripts/azn.py export                 # 生成 views/knowledge-tree.html 与 .md
```

## 当前状态（2026-12-23）

- 框架已搭好：方法论、提示词、图谱数据结构、CLI、可视化、每日 08:30 泛知识启发文章自动化。
- 推进机制已就位（`docs/04-推进机制.md`）：每天 12:30 深度议程 + `checkin` 打卡；每周日 20:30 周复盘（10 min）；每月 1 日 20:30 月复盘（20 min）；断档按 1/2/7/14 天自动降级。三个自动化与广度文章一起构成"早广度、午深度、晚复盘"的节律。
- 图谱根：`general`（liberal arts 通识底座，6 个分支）+ `ai-frontend`、`med-crm`（2 个深度轴，各 6 个分支草案）。**最终形态**：随着通识底座增厚，部分主题晋升为新的深度轴（机制见 `docs/01-方法论.md` §1.5）。具体节点从每日讨论和工作中长出，不预先灌水。
- 首篇随机启发文章：`articles/2026-12-23.md`（泛知识主题：默会知识 / 波拉尼悖论）。
- 下一步：直接读首篇文章并回复你的想法，我们把它聊成图谱里的第一批节点。
