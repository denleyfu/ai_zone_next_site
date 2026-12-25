# 领域 / 分支扩展 · 80/20 知识地图提示词

> 用途：把一个种子领域或分支，扩展成"专家会讨论什么、外行该抓到什么"的知识地图草案，作为图谱生长的骨架。
> 注意：只生成**草案**（多数节点先放 support / periphery / question），具体深挖必须等每日讨论和精讲，不要一次灌满。

## 输入

- 工作区：`/Users/denleyfu/data/work/workspace4ai/ai_zone_next`
- 范围：领域 id（`ai-frontend` / `med-crm`）或分支 id（如 `med.quality`）
- 已有图谱：`data/graph.json`（避免重复；已有节点要复用 id）
- 可选：用户提供的真实工作问题或会议纪要

## 输出 1：地图说明（Markdown，写入 `docs/maps/<范围id>.md` 或不落盘直接展示）

1. **这个领域的核心问题**：一句话。
2. **专家日常在争论/决策什么**：3–5 条（用来检验地图是不是"专家的地图"，不是教科书目录）。
3. **分支清单**：每个分支一句话 + 3–5 个 `key_questions`。
4. **20/80 判断**：哪些节点是 core（说明对话频率/误解代价/连接度理由），哪些故意放到 periphery。
5. **常见外行误区**：3–5 条。
6. **术语表**：10–20 个一定会听到的词/缩写，一句话白话解释。
7. **来源**：每个事实性判断给可核实来源。

## 输出 2：图谱补丁 JSON（`patches/YYYY-MM-DD-map-<范围>.json`）

- 复用已有 domain / branch 节点 id；
- 新增概念节点建议数量：一次 ≤ 15 个，且**大部分 layer 为 support / periphery**，core 节点 ≤ 3 个并写清 `layer_rationale`；
- 每个新节点至少连 1 条边（`contains` + 1 条 `prerequisite` / `contrasts` / `relates` / `measures`）；
- 不确定是否该有的内容，以 `type: question`、`layer: inbox` 放进种子，不要硬造 facts；
- 所有 `sources` 必须真实可核实；核不到就留空，并在 `summary` 里不写具体数字。

## 规则

- 目标是"能和专家对话的地图"，不是考试大纲：每个节点都要能回答"不懂它会在什么对话/决策里吃亏"（写入 `why`）。
- 广度优先：先保证每个分支有骨架，再挑 1–2 个节点深挖；不要在一个分支里一次性铺 20 个节点。
- 若用户同时给出多个领域，按"当前工作最相关"排序，先做 1 个。

## 合并后

运行：
```
python3 scripts/azn.py import patches/YYYY-MM-DD-map-<范围>.json
python3 scripts/azn.py validate
python3 scripts/azn.py status
python3 scripts/azn.py tree --domain <领域id>
```
并把新地图的 `key_questions` 展示给用户，请其确认分层是否合理（尤其 core 节点）。
