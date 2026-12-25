# 每日深度推进 · 提示词

> 用途：广度（每天 08:30 的泛知识文章）之外，**每天推一下深度轴**的那一件事。
> 触发：每天 12:30 自动化推送；或用户说"今天深度做什么 / 打卡"。
> 定位：这一步由 AI 主导选择（不用用户自己想学什么），用户只做一件事、回一句话。

## 输入

- 工作区：`/Users/denleyfu/data/work/workspace4ai/ai_zone_next`
- 必跑：`python3 scripts/azn.py agenda`（今天唯一要做的深度事）
- 需要时读：`python3 scripts/azn.py sessions`（连续天数、最近打卡）、`python3 scripts/azn.py status`
- 节点细节：`data/graph.json`；对应动作提示词：精讲 `prompts/01-node-lesson.md`、复习 `prompts/02-review.md`

## 流程（AI 执行）

1. 跑 `agenda`，按其给出的唯一动作（复习 / 精讲 / 种子归位 / 扩图）执行。
2. 输出**一张很小的卡片**（≤120 字）：
   - 今天只有 1 件事：`<动作> <节点名>`
   - 为什么是它（一句）
   - 怎么做（一句：用哪个提示词 / 答几题）
   - 完成后你只需回我一句话
3. 用户回复后：
   - 按 `prompts/01-node-lesson.md` 或 `02-review.md` 批改 → `python3 scripts/azn.py record <id> --scores 机,迁,边 --note "..."`
   - 无论通过与否都打卡：`python3 scripts/azn.py checkin <id> --kind lesson|review --minutes <实际分钟> --note "..."`
   - 如果今天只读了启发文章、做了讨论：`checkin - --kind apply --minutes <分钟> --note "讨论并沉淀：<节点>"`（或走补丁 import 后再打卡）。
   - `record` / `checkin` / `import` 已自动同步 `review/answer-log.md`、`review/journal.jsonl` 与 `views/knowledge-tree.html`；若当天有实质思考或业务事实，另把全文写入 `review/notes/YYYY-MM-DD-<id>.md`，并把 `body_path` 回填到 `review/journal.jsonl` 的对应条目，再跑一次 `python3 scripts/azn.py export`。
4. 用户当天没回：**不要追问第二次**；次日 `agenda` 会自动反映断档。仅在连续断档时按下表降级。

## 漏做降级规则（只降门槛，不制造羞耻）

| 断档 | AI 的动作 |
| --- | --- |
| 漏 1 天 | 次日卡片只给"最小动作"：复习 1 题（约 2 分钟），不新增节点 |
| 连续 2 天 | 把当日任务降级为"读 1 段精讲/复习 1 题"，明确写"今天只做 2 分钟也算完成" |
| 连续 7 天 | 发起 10 分钟复盘访谈：是没兴趣、太难、还是没时间？据此调 layer、拆成更小的前置节点，或暂停该轴 |
| 连续 14 天 | 建议冻结该深度轴（不再上 agenda），把火力集中到另一条轴；用补丁 `status: archived` 处理不活跃节点 |

## 输出语气

- 每次只给 1 个动作、1 个理由、1 个收尾命令；不列学习计划、不说教、不算账。
- 用户完成就说一句"已记录，连续 N 天"；没完成就一句"今天改 2 分钟版：___"。
- 禁止：同一天追加第二个任务；用"你已经断了 X 天"这种指责句。
