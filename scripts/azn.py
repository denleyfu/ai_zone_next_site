#!/usr/bin/env python3
"""ai_zone_next 知识图谱命令行工具（仅使用 Python 标准库）。

常用命令见 `python3 scripts/azn.py --help`，或项目根目录 README.md。
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRAPH_PATH = ROOT / "data" / "graph.json"
CONFIG_PATH = ROOT / "config" / "learning-parameters.json"
TEMPLATE_PATH = ROOT / "scripts" / "templates" / "knowledge-tree.html"
VIEWS_DIR = ROOT / "views"
SESSIONS_PATH = ROOT / "review" / "sessions.jsonl"
ANSWER_LOG_PATH = ROOT / "review" / "answer-log.md"
JOURNAL_PATH = ROOT / "review" / "journal.jsonl"
SESSION_KINDS = ["lesson", "review", "seed", "dialogue", "apply"]
SESSION_KIND_LABELS = {
    "lesson": "精讲", "review": "复习", "seed": "种子归位",
    "dialogue": "专家演练", "apply": "工作应用",
}


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            out.append(item)
    return out


def _parse_answer_log() -> list[dict]:
    if not ANSWER_LOG_PATH.exists():
        return []
    rows = []
    for line in ANSWER_LOG_PATH.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 9 or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cells[0]):
            continue
        rows.append({
            "date": cells[0], "node_id": cells[1], "topic": cells[2],
            "mechanism": cells[3], "transfer": cells[4], "boundary": cells[5],
            "total": cells[6], "mastery": cells[7], "note": cells[8],
        })
    return rows


def build_history() -> dict:
    """给导出视图用的按节点可关联学习记录（缺失文件自动跳过）。"""
    journal = _read_jsonl(JOURNAL_PATH)
    for item in journal:
        body_path = item.get("body_path")
        if body_path and not item.get("body"):
            path = ROOT / str(body_path)
            if path.exists() and path.is_file():
                item["body"] = path.read_text(encoding="utf-8")
    return {
        "sessions": _read_jsonl(SESSIONS_PATH),
        "answer_log": _parse_answer_log(),
        "journal": journal,
    }

NODE_TYPES = [
    "domain", "branch", "question", "concept", "mechanism",
    "metric", "framework", "entity", "case", "debate",
]
LAYERS = ["structure", "inbox", "core", "support", "periphery"]
KNOWLEDGE_LAYERS = ["core", "support", "periphery"]
STATUSES = ["seed", "active", "stable", "archived"]
EDGE_TYPES = [
    "contains", "prerequisite", "relates", "contrasts",
    "causes", "measures", "applies_to", "analogy",
]
MASTERY_NAMES = {0: "未知", 1: "认知", 2: "理解", 3: "判断", 4: "引领"}

DEFAULT_CONFIG = {
    "breadth_domain": "general",
    "layers": {
        "core": {"target_mastery": 3, "pillar_target_mastery": 4},
        "support": {"target_mastery": 2, "pillar_target_mastery": 2},
        "periphery": {"target_mastery": 1, "pillar_target_mastery": 1},
    },
    "scoring": {
        "weights": {"mechanism": 0.40, "transfer": 0.35, "boundary": 0.25},
        "pass_total": 0.80,
        "pass_mechanism_min": 0.50,
    },
    "review": {"intervals_days": [1, 3, 7, 14, 30, 60, 120], "fail_reset_days": 1},
}


# ---------- 基础读写 ----------

def today_str() -> str:
    return date.today().isoformat()


def load_config() -> dict:
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if loaded.get("breadth_domain"):
                cfg["breadth_domain"] = loaded["breadth_domain"]
            for key in ("layers", "scoring", "review"):
                if isinstance(loaded.get(key), dict):
                    cfg[key].update(loaded[key])
        except json.JSONDecodeError as exc:
            print(f"⚠ 配置文件解析失败，使用默认参数：{exc}", file=sys.stderr)
    return cfg


def load_graph() -> dict:
    if not GRAPH_PATH.exists():
        fail(f"找不到图谱文件：{GRAPH_PATH}")
    try:
        graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"graph.json 不是合法 JSON：{exc}")
    graph.setdefault("nodes", [])
    graph.setdefault("edges", [])
    return graph


def save_graph(graph: dict) -> None:
    graph["updated"] = today_str()
    GRAPH_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = GRAPH_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(GRAPH_PATH)


def fail(message: str) -> None:
    print(f"✗ {message}", file=sys.stderr)
    sys.exit(1)


def find_node(graph: dict, node_id: str) -> dict:
    for node in graph["nodes"]:
        if node.get("id") == node_id:
            return node
    fail(f"找不到节点：{node_id}")


def target_mastery(node: dict, cfg: dict) -> int | None:
    layer = node.get("layer")
    if layer not in KNOWLEDGE_LAYERS:
        return None
    layer_cfg = cfg["layers"].get(layer, {})
    if node.get("pillar"):
        return layer_cfg.get("pillar_target_mastery", layer_cfg.get("target_mastery", 1))
    return layer_cfg.get("target_mastery", 1)


def children_map(graph: dict) -> dict[str, list[str]]:
    mapping: dict[str, list[str]] = {}
    for edge in graph["edges"]:
        if edge.get("type") == "contains":
            mapping.setdefault(edge["from"], []).append(edge["to"])
    return mapping


# ---------- 打卡记录（review/sessions.jsonl） ----------

def parse_day(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        fail(f"日期格式应为 YYYY-MM-DD：{text}")


def load_sessions() -> list[dict]:
    if not SESSIONS_PATH.exists():
        return []
    items: list[dict] = []
    for line in SESSIONS_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return items


def append_session(entry: dict) -> None:
    SESSIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with SESSIONS_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def append_journal(entry: dict) -> None:
    JOURNAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with JOURNAL_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def append_answer_log(row: dict) -> None:
    ANSWER_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not ANSWER_LOG_PATH.exists():
        ANSWER_LOG_PATH.write_text(
            "# 答题记录与难度校准日志\n\n"
            "| 日期 | 节点 id | 主题 | 机制题 | 迁移题 | 边界题 | 综合 | 掌握度变化 | 主要误区 / 备注 |\n"
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n",
            encoding="utf-8",
        )
    keys = ("date", "node_id", "topic", "mechanism", "transfer", "boundary", "total", "mastery", "note")
    cells = [str(row.get(k, "")).replace("|", "／").replace("\n", " ") for k in keys]
    with ANSWER_LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write("| " + " | ".join(cells) + " |\n")


def _auto_export() -> None:
    """写入类命令后自动刷新知识树视图，使学习记录即时可见。"""
    if TEMPLATE_PATH.exists():
        cmd_export(argparse.Namespace())


def compute_streak(sessions: list[dict], ref: date | None = None) -> tuple[int, str | None]:
    days = {s.get("date") for s in sessions if s.get("date")}
    ref = ref or date.today()
    if ref.isoformat() not in days:
        ref = ref - timedelta(days=1)
    streak = 0
    cur = ref
    while cur.isoformat() in days:
        streak += 1
        cur = cur - timedelta(days=1)
    return streak, (max(days) if days else None)


def axis_knowledge(graph: dict, cfg: dict) -> list[dict]:
    breadth = cfg.get("breadth_domain", "general")
    return [
        n for n in graph["nodes"]
        if n.get("layer") in KNOWLEDGE_LAYERS
        and n.get("domain") != breadth
        and n.get("status") != "archived"
    ]


# ---------- 校验 ----------

def validate_graph(graph: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    nodes = graph.get("nodes")
    edges = graph.get("edges")
    if not isinstance(nodes, list) or not isinstance(edges, list):
        return ["nodes / edges 必须是数组"], warnings

    by_id: dict[str, dict] = {}
    for i, node in enumerate(nodes):
        nid = node.get("id")
        if not isinstance(nid, str) or not nid.strip():
            errors.append(f"nodes[{i}] 缺少合法 id")
            continue
        if nid in by_id:
            errors.append(f"节点 id 重复：{nid}")
        by_id[nid] = node
        if node.get("type") not in NODE_TYPES:
            errors.append(f"{nid}: 非法 type：{node.get('type')}")
        if node.get("layer") not in LAYERS:
            errors.append(f"{nid}: 非法 layer：{node.get('layer')}")
        if node.get("status") not in STATUSES:
            errors.append(f"{nid}: 非法 status：{node.get('status')}")
        mastery = node.get("mastery")
        if not isinstance(mastery, int) or isinstance(mastery, bool) or not 0 <= mastery <= 4:
            errors.append(f"{nid}: mastery 必须是 0-4 的整数，当前为 {mastery!r}")
        if node.get("layer") == "structure" and node.get("type") not in ("domain", "branch"):
            errors.append(f"{nid}: structure 层只能是 domain 或 branch 类型")
        if node.get("layer") == "inbox" and node.get("type") != "question":
            errors.append(f"{nid}: inbox 层只能是 question 类型")
        if node.get("type") == "domain" and node.get("domain") != nid:
            errors.append(f"{nid}: domain 节点的 domain 字段必须指向自身")

    domain_ids = {nid for nid, n in by_id.items() if n.get("type") == "domain"}
    if not domain_ids:
        warnings.append("图谱里还没有 domain 节点")
    for nid, node in by_id.items():
        if node.get("type") == "domain":
            continue
        if node.get("domain") not in domain_ids:
            errors.append(f"{nid}: domain 指向不存在的领域：{node.get('domain')}")
        if node.get("domain") == nid and node.get("type") != "domain":
            errors.append(f"{nid}: 非 domain 节点不能以自身作为 domain")

    valid_edge_keys: set[tuple[str, str, str]] = set()
    indegree: dict[str, int] = {}
    connected: set[str] = set()
    for i, edge in enumerate(edges):
        src, dst, etype = edge.get("from"), edge.get("to"), edge.get("type")
        if etype not in EDGE_TYPES:
            errors.append(f"edges[{i}]: 非法 type：{etype}")
        if src not in by_id:
            errors.append(f"edges[{i}]: from 不存在：{src}")
        if dst not in by_id:
            errors.append(f"edges[{i}]: to 不存在：{dst}")
        if src == dst:
            errors.append(f"edges[{i}]: 不允许自环：{src}")
        key = (src, dst, etype)
        if key in valid_edge_keys:
            warnings.append(f"重复边：{src} -[{etype}]-> {dst}")
        valid_edge_keys.add(key)
        if etype == "analogy" and not str(edge.get("note", "")).strip():
            errors.append(f"edges[{i}]: analogy 边必须有 note（相似点 + 不可迁移差异）")
        if etype == "contains":
            indegree[dst] = indegree.get(dst, 0) + 1
        connected.add(src)
        connected.add(dst)

    for nid, node in by_id.items():
        if indegree.get(nid, 0) > 1:
            warnings.append(f"{nid}: 有多条 contains 入边（建议只归属一个父节点）")
        if node.get("layer") in KNOWLEDGE_LAYERS:
            if nid not in connected:
                warnings.append(f"{nid}: 孤立知识节点（没有任何连线）")
            if not str(node.get("summary", "")).strip():
                warnings.append(f"{nid}: 缺少 summary")

    # 环检测：contains 与 prerequisite 不允许成环
    for etype in ("contains", "prerequisite"):
        adj: dict[str, list[str]] = {}
        for edge in edges:
            if edge.get("type") == etype:
                adj.setdefault(edge["from"], []).append(edge["to"])
        color: dict[str, int] = {}

        def dfs(u: str) -> bool:
            color[u] = 1
            for v in adj.get(u, []):
                if color.get(v) == 1:
                    return True
                if color.get(v, 0) == 0 and dfs(v):
                    return True
            color[u] = 2
            return False

        for nid in list(adj):
            if color.get(nid, 0) == 0 and dfs(nid):
                errors.append(f"{etype} 关系存在环，涉及节点：{nid}")
                break

    return errors, warnings


# ---------- 命令实现 ----------

def cmd_validate(args: argparse.Namespace) -> None:
    graph = load_graph()
    errors, warnings = validate_graph(graph)
    for w in warnings:
        print(f"⚠ {w}")
    if errors:
        for e in errors:
            print(f"✗ {e}")
        fail(f"校验失败：{len(errors)} 个错误，{len(warnings)} 个警告")
    print(f"✓ 校验通过：{len(graph['nodes'])} 个节点，{len(graph['edges'])} 条边，{len(warnings)} 个警告")


def cmd_status(args: argparse.Namespace) -> None:
    graph = load_graph()
    cfg = load_config()
    nodes = graph["nodes"]
    edges = graph["edges"]
    days = today_str()

    domains = [n for n in nodes if n.get("type") == "domain"]
    structures = [n for n in nodes if n.get("layer") == "structure"]
    inbox = [n for n in nodes if n.get("layer") == "inbox"]
    breadth_id = cfg.get("breadth_domain", "general")
    all_knowledge = [n for n in nodes if n.get("layer") in KNOWLEDGE_LAYERS]
    knowledge = [n for n in all_knowledge if n.get("domain") != breadth_id]
    breadth_nodes = [n for n in all_knowledge if n.get("domain") == breadth_id]
    due = [n for n in knowledge if n.get("next_review") and n["next_review"] <= days]

    print(f"ai_zone_next · 图谱状态  ({days})")
    print("─" * 52)
    print(f"领域 {len(domains)} 个 · 结构节点 {len(structures)} 个 · 深度轴知识节点 {len(knowledge)} 个 · 通识节点 {len(breadth_nodes)} 个 · 种子问题 {len(inbox)} 个 · 连线 {len(edges)} 条")

    if knowledge:
        print("\n掌握度分布（知识节点）：")
        counts = {i: 0 for i in range(5)}
        for n in knowledge:
            counts[n.get("mastery", 0)] += 1
        print("  " + "  ".join(f"L{i}:{counts[i]}" for i in range(5)))
        print("\n分层达标情况：")
        for layer in KNOWLEDGE_LAYERS:
            group = [n for n in knowledge if n.get("layer") == layer]
            reached = [n for n in group if n.get("mastery", 0) >= (target_mastery(n, cfg) or 1)]
            target = cfg["layers"][layer]["target_mastery"]
            print(f"  {layer:<10} {len(reached)}/{len(group)} 达标  (目标 L{target})")

    print("\n各领域：")
    for d in domains:
        dk = [n for n in all_knowledge if n.get("domain") == d["id"]]
        if d["id"] == breadth_id:
            print(f"  - {d['id']:<14} {d.get('name', ''):<16} 通识节点 {len(dk):>2}（广度底座，不参与 20/80 考核）")
            continue
        reached = [n for n in dk if n.get("mastery", 0) >= (target_mastery(n, cfg) or 1)]
        print(f"  - {d['id']:<14} {d.get('name', ''):<16} 知识节点 {len(dk):>2} · 达标 {len(reached):>2}")

    print(f"\n待复习（今天及之前到期）：{len(due)} 个")
    for n in sorted(due, key=lambda x: x.get("next_review", ""))[:6]:
        print(f"  - {n['id']}  {n.get('name', '')}  (L{n.get('mastery', 0)}, 到期 {n['next_review']})")

    print("\n下一步建议：")
    if not knowledge:
        print("  1) 读今日启发 articles/<今天>.md，和 AI 讨论后把值得留下的内容沉淀为图谱补丁")
        print("  2) 或随手记一个问题：python3 scripts/azn.py seed \"你的问题\" --domain med-crm")
        print("  3) 用 prompts/04-domain-map.md 把某个分支扩成 80/20 地图草案")
    else:
        if due:
            print("  有到期复习节点：先用 prompts/02-review.md 做一轮提取复习")
        print("  看下一个该攻的节点：python3 scripts/azn.py frontier")
    if inbox:
        print(f"  还有 {len(inbox)} 个种子问题等待归类，可用 azn.py tree 查看")


def cmd_tree(args: argparse.Namespace) -> None:
    graph = load_graph()
    cfg = load_config()
    by_id = {n["id"]: n for n in graph["nodes"]}
    kids = children_map(graph)
    layer_order = {"core": 0, "support": 1, "periphery": 2, "inbox": 3, "structure": 4}

    def sort_key(nid: str) -> tuple:
        node = by_id.get(nid, {})
        return (layer_order.get(node.get("layer"), 9), node.get("name", nid))

    def label(node: dict) -> str:
        suffix = ""
        layer = node.get("layer")
        if layer in KNOWLEDGE_LAYERS:
            target = target_mastery(node, cfg) or 1
            m = node.get("mastery", 0)
            mark = "✓" if m >= target else "→"
            suffix = f"  [{layer} L{m}/{target}{mark}]"
        elif node.get("type") == "branch":
            suffix = "  [branch]"
        return f"{node.get('name', node['id'])}{suffix}"

    domain_filter = getattr(args, "domain", None)
    roots = [n for n in graph["nodes"] if n.get("type") == "domain" and not domain_filter or (n.get("type") == "domain" and n["id"] == domain_filter)]
    if args.domain and not roots:
        fail(f"找不到领域：{args.domain}")
    if not domain_filter:
        roots = [n for n in graph["nodes"] if n.get("type") == "domain"]

    visited: set[str] = set()

    def render(nid: str, prefix: str = "", is_last: bool = True, is_root: bool = False) -> None:
        node = by_id.get(nid)
        if node is None or nid in visited:
            return
        visited.add(nid)
        if is_root:
            print(label(node))
        else:
            branch_char = "└─ " if is_last else "├─ "
            print(prefix + branch_char + label(node))
            prefix = prefix + ("   " if is_last else "│  ")
        child_ids = sorted(kids.get(nid, []), key=sort_key)
        for idx, cid in enumerate(child_ids):
            render(cid, prefix, idx == len(child_ids) - 1)

    for r in roots:
        render(r["id"], is_root=True)

    # 未归类的节点
    unparented = [
        n for n in graph["nodes"]
        if n.get("type") not in ("domain",)
        and n.get("layer") != "inbox"
        and n["id"] not in visited
        and not any(e.get("to") == n["id"] and e.get("type") == "contains" for e in graph["edges"])
    ]
    if unparented and not domain_filter:
        print("\n未归类（没有 contains 父节点）：")
        for n in sorted(unparented, key=sort_key):
            print("· " + label(n))
            visited.add(n["id"])

    inbox_nodes = [n for n in graph["nodes"] if n.get("layer") == "inbox"]
    if inbox_nodes and not domain_filter:
        print(f"\n种子问题（inbox，{len(inbox_nodes)} 个）：")
        for n in inbox_nodes:
            print(f"· {n['id']}  {n.get('summary', n.get('name', ''))}")


def cmd_seed(args: argparse.Namespace) -> None:
    graph = load_graph()
    text = args.text.strip()
    if not text:
        fail("问题内容不能为空")
    domain = args.domain
    domain_ids = {n["id"] for n in graph["nodes"] if n.get("type") == "domain"}
    if domain is None:
        if not domain_ids:
            fail("图谱里还没有领域，请先用 --domain 指定一个已存在的领域")
        domain = sorted(domain_ids)[0]
    if domain not in domain_ids:
        fail(f"领域不存在：{domain}，可选：{', '.join(sorted(domain_ids))}")

    stamp = date.today().strftime("%Y%m%d")
    existing = {n["id"] for n in graph["nodes"]}
    seq = 1
    while f"q.{stamp}.{seq}" in existing:
        seq += 1
    qid = f"q.{stamp}.{seq}"
    name = text if len(text) <= 32 else text[:31] + "…"
    graph["nodes"].append({
        "id": qid,
        "name": name,
        "type": "question",
        "domain": domain,
        "layer": "inbox",
        "summary": text,
        "status": "seed",
        "mastery": 0,
        "created": today_str(),
        "updated": today_str(),
    })
    errors, warnings = validate_graph(graph)
    if errors:
        for e in errors:
            print(f"✗ {e}", file=sys.stderr)
        fail("校验失败，未写入")
    save_graph(graph)
    print(f"✓ 已记录种子问题：{qid}（domain={domain}）")
    print(f"  {text}")


def cmd_record(args: argparse.Namespace) -> None:
    graph = load_graph()
    cfg = load_config()
    node = find_node(graph, args.node_id)
    if node.get("layer") not in KNOWLEDGE_LAYERS:
        fail(f"{args.node_id} 不是知识节点（layer={node.get('layer')}），不能记分；请先用补丁把它归类到 core/support/periphery")

    try:
        parts = [float(x.strip()) for x in args.scores.split(",")]
    except ValueError:
        fail("scores 格式应为 0,1,0.5（机制,迁移,边界）")
    if len(parts) != 3 or any(p not in (0.0, 0.5, 1.0) for p in parts):
        fail("scores 需要 3 个 0/0.5/1 的分数：机制,迁移,边界")
    mech, transfer, boundary = parts

    day = args.date or today_str()
    try:
        day_obj = date.fromisoformat(day)
    except ValueError:
        fail(f"日期格式应为 YYYY-MM-DD：{day}")

    weights = cfg["scoring"]["weights"]
    total = round(mech * weights["mechanism"] + transfer * weights["transfer"] + boundary * weights["boundary"], 4)
    passed = total >= cfg["scoring"]["pass_total"] and mech >= cfg["scoring"]["pass_mechanism_min"]

    old_mastery = node.get("mastery", 0)
    new_mastery = old_mastery
    if passed and not args.no_advance:
        new_mastery = min(4, old_mastery + 1)

    intervals = cfg["review"]["intervals_days"]
    old_step = int(node.get("review_step", 0))
    if passed:
        step = old_step
        next_review = day_obj + timedelta(days=intervals[min(step, len(intervals) - 1)])
        node["review_step"] = min(step + 1, len(intervals))
    else:
        next_review = day_obj + timedelta(days=cfg["review"]["fail_reset_days"])
        node["review_step"] = 0

    node["mastery"] = new_mastery
    node["last_reviewed"] = day
    node["next_review"] = next_review.isoformat()
    node["updated"] = today_str()
    node.setdefault("evidence", []).append({
        "date": day,
        "type": "session",
        "scores": {"mechanism": mech, "transfer": transfer, "boundary": boundary},
        "total": total,
        "passed": passed,
        "note": args.note or "",
    })

    save_graph(graph)
    append_answer_log({
        "date": day,
        "node_id": args.node_id,
        "topic": node.get("name", args.node_id),
        "mechanism": f"{mech:g}",
        "transfer": f"{transfer:g}",
        "boundary": f"{boundary:g}",
        "total": f"{total:.2f}",
        "mastery": f"L{old_mastery}→L{new_mastery}",
        "note": args.note or "",
    })
    verdict = "通过" if passed else "未通过"
    print(f"{'✓' if passed else '·'} {node['name']}（{node['id']}）: {verdict}，综合得分 {total:.2f}")
    print(f"  掌握度：L{old_mastery} {MASTERY_NAMES.get(old_mastery, '')} → L{new_mastery} {MASTERY_NAMES.get(new_mastery, '')}")
    print(f"  下次复习：{node['next_review']}")
    if not passed and mech < cfg["scoring"]["pass_mechanism_min"]:
        print("  建议：机制题未过，下一轮先补前置概念（见 prompts/01-node-lesson.md 第二节）。")
    _auto_export()


def cmd_due(args: argparse.Namespace) -> None:
    graph = load_graph()
    day = args.date or today_str()
    due = [
        n for n in graph["nodes"]
        if n.get("layer") in KNOWLEDGE_LAYERS and n.get("next_review") and n["next_review"] <= day
    ]
    if not due:
        print(f"✓ {day} 没有到期复习节点")
        return
    due.sort(key=lambda n: (n.get("next_review", ""), n.get("layer", "")))
    print(f"{day} 到期复习节点（{len(due)} 个），配合 prompts/02-review.md 使用：")
    for n in due:
        print(f"- {n['id']}  {n.get('name', '')}  [L{n.get('mastery', 0)} · {n.get('layer')}]  到期 {n['next_review']}")


def cmd_agenda(args: argparse.Namespace) -> None:
    graph = load_graph()
    cfg = load_config()
    day = args.date or today_str()
    day_obj = parse_day(day)
    sessions = load_sessions()
    streak, last = compute_streak(sessions, day_obj)
    know = axis_knowledge(graph, cfg)
    due = sorted(
        [n for n in know if n.get("next_review") and n["next_review"] <= day],
        key=lambda n: n["next_review"],
    )
    ranked = frontier_rank(graph, cfg)
    inbox = [n for n in graph["nodes"] if n.get("layer") == "inbox"]
    done_today = [s for s in sessions if s.get("date") == day]

    print(f"ai_zone_next · 今日深度议程（{day}）")
    print("─" * 52)
    if done_today:
        mins = sum(int(s.get("minutes") or 0) for s in done_today)
        print(f"✓ 今天已打卡 {len(done_today)} 次 · {mins} 分钟 · 连续 {streak} 天")
    else:
        tail = f" · 上次 {last}" if last else ""
        print(f"· 今天尚未打卡 · 连续 {streak} 天{tail}")
    print(f"  深度轴节点 {len(know)} 个 · 待复习 {len(due)} 个 · 种子问题 {len(inbox)} 个")

    print("\n【今日 1 件事】" + ("（已打卡，可停；想做可看备选）" if done_today else "（约 8 分钟）"))
    if due:
        n = due[0]
        print(f"  动作：复习  {n.get('name', '')}  [{n['id']}]")
        print(f"  现状：{n.get('layer')} · L{n.get('mastery', 0)} · 到期 {n['next_review']} · 已排 {n.get('review_step', 0)} 轮")
        print("  做法：把 prompts/02-review.md 交给 AI，先出题再看答案；不重读原文")
        print(f"  收尾：python3 scripts/azn.py record {n['id']} --scores 机制,迁移,边界")
        print(f"        python3 scripts/azn.py checkin {n['id']} --kind review --minutes 6")
    elif ranked:
        _, n, target, reasons = ranked[0]
        print(f"  动作：精讲  {n.get('name', '')}  [{n['id']}]")
        print(f"  现状：{n.get('layer')} · L{n.get('mastery', 0)}→L{target} · {'，'.join(reasons[:2])}")
        if n.get("summary"):
            print(f"  一句话：{n['summary']}")
        print("  做法：把 prompts/01-node-lesson.md 交给 AI，目标节点 = 上面的 id；三题后记分")
        print(f"  收尾：python3 scripts/azn.py record {n['id']} --scores 机制,迁移,边界")
        print(f"        python3 scripts/azn.py checkin {n['id']} --kind lesson --minutes 8")
    elif inbox:
        q = inbox[0]
        print(f"  动作：把种子问题升级成节点  [{q['id']}] {q.get('summary', q.get('name', ''))}")
        print("  做法：回复 AI 一句话——这问题到底在问什么、值得挂在哪个分支；由 AI 出补丁")
        print(f"  收尾：python3 scripts/azn.py checkin {q['id']} --kind seed --minutes 5")
    else:
        print("  动作：扩图（当前无可推进节点，也没有种子）")
        print("  做法：用 prompts/04-domain-map.md 给某个分支画 80/20 地图草案；或先 seed 一个工作里卡住你的问题")

    if not done_today and ranked:
        extra = [f"{n.get('name', '')}[{n['id']}]" for _, n, _, _ in ranked[1:3]]
        if extra:
            print("\n备选（还有力气再做）：" + "；".join(extra))
    if len(inbox) >= 5 and not due:
        print(f"\n⚠ 种子问题已积压 {len(inbox)} 个：本周至少让 AI 把 1 个升级成节点")
    print("\n规则：一次只做上面这一件事；完成就在对话里说一句，AI 负责记分与打卡。")


def cmd_checkin(args: argparse.Namespace) -> None:
    graph = load_graph()
    day = args.date or today_str()
    parse_day(day)
    if args.kind not in SESSION_KINDS:
        fail(f"kind 需为：{'/'.join(SESSION_KINDS)}")
    node_id = args.node
    if node_id in ("", "-", "none"):
        node_id = None
    if node_id:
        find_node(graph, node_id)
    entry = {
        "date": day,
        "kind": args.kind,
        "node": node_id or "",
        "minutes": args.minutes,
        "note": args.note or "",
    }
    append_session(entry)
    sessions = load_sessions()
    streak, _ = compute_streak(sessions, parse_day(day))
    label = SESSION_KIND_LABELS.get(args.kind, args.kind)
    if node_id:
        node = next((n for n in graph["nodes"] if n.get("id") == node_id), None)
        append_journal({
            "date": day,
            "node_id": node_id,
            "kind": args.kind,
            "title": label + "：" + (node.get("name") if node else node_id),
            "summary": args.note or "",
            "minutes": args.minutes,
        })
    tail = f" · {node_id}" if node_id else ""
    print(f"✓ 已打卡：{label}{tail} · {args.minutes} 分钟 · {day}")
    print(f"  连续 {streak} 天 · 累计 {len(sessions)} 次")
    _auto_export()


def cmd_sessions(args: argparse.Namespace) -> None:
    sessions = load_sessions()
    if not sessions:
        print("还没有任何打卡记录（review/sessions.jsonl 为空）。")
        return
    streak, last = compute_streak(sessions)
    print(f"累计 {len(sessions)} 次 · 连续 {streak} 天 · 最近 {last}")
    for s in sessions[-args.n:]:
        label = SESSION_KIND_LABELS.get(s.get("kind"), s.get("kind", ""))
        note = f" · {s['note']}" if s.get("note") else ""
        print(f"  {s.get('date')}  {label:<4} {(s.get('node') or '-'):<24} {s.get('minutes', 0)}min{note}")


def _evidence_in_window(graph: dict, start_s: str, end_s: str) -> list[tuple[dict, dict]]:
    rows = []
    for n in graph["nodes"]:
        for ev in n.get("evidence", []) or []:
            d = ev.get("date") or ""
            if start_s <= d <= end_s:
                rows.append((n, ev))
    return rows


def _axis_table(graph: dict, cfg: dict) -> None:
    breadth = cfg.get("breadth_domain", "general")
    allk = [n for n in graph["nodes"] if n.get("layer") in KNOWLEDGE_LAYERS and n.get("status") != "archived"]
    for d in [n for n in graph["nodes"] if n.get("type") == "domain"]:
        if d["id"] == breadth:
            continue
        dk = [n for n in allk if n.get("domain") == d["id"]]
        if not dk:
            print(f"  - {d['id']:<14} 暂无知识节点")
            continue
        reached = [n for n in dk if n.get("mastery", 0) >= (target_mastery(n, cfg) or 1)]
        avg = sum(n.get("mastery", 0) for n in dk) / len(dk)
        print(f"  - {d['id']:<14} 节点 {len(dk):>2} · 达标 {len(reached):>2} · 平均 L{avg:.1f}")


def cmd_weekly(args: argparse.Namespace) -> None:
    graph = load_graph()
    cfg = load_config()
    sessions = load_sessions()
    end = parse_day(args.end or today_str())
    start = end - timedelta(days=6)
    s, e = start.isoformat(), end.isoformat()
    win = [x for x in sessions if s <= (x.get("date") or "") <= e]
    know = axis_knowledge(graph, cfg)
    allk = [n for n in graph["nodes"] if n.get("layer") in KNOWLEDGE_LAYERS and n.get("status") != "archived"]
    new_nodes = [n for n in allk + [x for x in graph["nodes"] if x.get("layer") == "inbox"] if s <= (n.get("created") or "") <= e]
    evid = _evidence_in_window(graph, s, e)
    passed = [(n, ev) for n, ev in evid if ev.get("passed")]
    failed = [(n, ev) for n, ev in evid if not ev.get("passed")]
    reviewed = [n for n in know if s <= (n.get("last_reviewed") or "") <= e]
    due_now = sorted([n for n in know if n.get("next_review") and n["next_review"] <= e], key=lambda x: x["next_review"])
    inbox = [n for n in graph["nodes"] if n.get("layer") == "inbox"]
    zero = [n for n in know if n.get("mastery", 0) == 0]
    ranked = frontier_rank(graph, cfg)
    active_days = {x.get("date") for x in win}
    miss = [(start + timedelta(days=i)).isoformat() for i in range(7) if (start + timedelta(days=i)).isoformat() not in active_days]

    print(f"ai_zone_next · 周复盘数据  {s} → {e}")
    print("═" * 52)
    print(f"【打卡】{len(win)} 次 · {sum(int(x.get('minutes') or 0) for x in win)} 分钟 · 覆盖 {len(active_days)}/7 天")
    kinds: dict[str, int] = {}
    for x in win:
        kinds[x.get("kind")] = kinds.get(x.get("kind"), 0) + 1
    if kinds:
        print("  构成：" + " · ".join(f"{SESSION_KIND_LABELS.get(k, k)} {v}" for k, v in kinds.items()))
    print(f"  未打卡日：{', '.join(miss) if miss else '无（全勤）'}")

    print(f"\n【图谱变化】新节点 {len(new_nodes)} 个")
    for n in new_nodes[:12]:
        print(f"  + {n.get('name', '')} [{n['id']}] · {n.get('layer')}")
    if len(new_nodes) > 12:
        print(f"  … 其余 {len(new_nodes) - 12} 个略")

    print(f"\n【答题】通过 {len(passed)} · 未通过 {len(failed)}")
    for n, ev in evid:
        mark = "✓" if ev.get("passed") else "✗"
        note = f" · {ev.get('note')}" if ev.get("note") else ""
        print(f"  {mark} {n.get('name', '')} [{n['id']}] 得分 {ev.get('total', 0):.2f} → L{n.get('mastery', 0)}{note}")

    print(f"\n【复习】本周到期（截至 {e}）{len(due_now)} 个 · 本周实际复习 {len(reviewed)} 个")
    for n in due_now[:6]:
        flag = "已复习" if n in reviewed else "未处理"
        print(f"  - {n.get('name', '')} [{n['id']}] 到期 {n['next_review']}（{flag}）")

    print(f"\n【积压】种子问题 {len(inbox)} 个 · L0 深度节点 {len(zero)} 个")
    if inbox:
        print("  种子：" + "；".join(f"{q.get('summary', q.get('name', ''))}" for q in inbox[:4]))

    print("\n【各深度轴】")
    _axis_table(graph, cfg)

    print("\n【下周候选】（frontier 前 3）")
    if not ranked:
        print("  （无：先读今日启发并把讨论沉淀成节点，或用 04-domain-map 扩图）")
    for idx, (score, n, target, reasons) in enumerate(ranked[:3], 1):
        print(f"  {idx}. {n.get('name', '')} [{n['id']}] · {n.get('layer')} · L{n.get('mastery', 0)}→L{target} · {'，'.join(reasons[:2])}")
    print("\n→ 把以上数据交给 prompts/06-weekly-review.md，生成 10 分钟复盘卡（5 问 + 1 个下周主轴）。")


def cmd_monthly(args: argparse.Namespace) -> None:
    graph = load_graph()
    cfg = load_config()
    sessions = load_sessions()
    end = parse_day(args.end or today_str())
    start = end - timedelta(days=29)
    s, e = start.isoformat(), end.isoformat()
    win = [x for x in sessions if s <= (x.get("date") or "") <= e]
    breadth = cfg.get("breadth_domain", "general")
    allk = [n for n in graph["nodes"] if n.get("layer") in KNOWLEDGE_LAYERS and n.get("status") != "archived"]
    know = axis_knowledge(graph, cfg)
    breadth_nodes = [n for n in allk if n.get("domain") == breadth]
    new_breadth = [n for n in breadth_nodes if s <= (n.get("created") or "") <= e]
    inbox = [n for n in graph["nodes"] if n.get("layer") == "inbox"]
    evid = _evidence_in_window(graph, s, e)
    passed = [1 for _, ev in evid if ev.get("passed")]
    failed = [1 for _, ev in evid if not ev.get("passed")]
    ranked = frontier_rank(graph, cfg)
    connected: set[str] = set()
    for edge in graph["edges"]:
        connected.add(edge.get("from"))
        connected.add(edge.get("to"))
    dormant = [
        n for n in know
        if n.get("mastery", 0) < (target_mastery(n, cfg) or 1) and (n.get("updated") or "") < (start.isoformat())
    ]
    isolated = [n for n in allk if n["id"] not in connected]
    deep_edges: dict[str, int] = {}
    for edge in graph["edges"]:
        if edge.get("type") != "contains":
            deep_edges[edge.get("type")] = deep_edges.get(edge.get("type"), 0) + 1

    print(f"ai_zone_next · 月复盘数据  {s} → {e}")
    print("═" * 52)
    print(f"【打卡】{len(win)} 次 · {sum(int(x.get('minutes') or 0) for x in win)} 分钟 · 覆盖 {len({x.get('date') for x in win})}/30 天")
    print(f"【答题】通过 {len(passed)} · 未通过 {len(failed)}")
    print("\n【深度轴规模】" + f"知识节点 {len(know)} 个")
    dist = {i: 0 for i in range(5)}
    for n in know:
        dist[n.get("mastery", 0)] += 1
    print("  掌握度分布：" + "  ".join(f"L{i}:{dist[i]}" for i in range(5)))

    print("\n【分层比例】（仅深度轴知识节点；目标 core 20% / support 30% / periphery 50%）")
    for layer in KNOWLEDGE_LAYERS:
        group = [n for n in know if n.get("layer") == layer]
        share = (len(group) / len(know)) if know else 0.0
        target_share = cfg["layers"][layer].get("share_of_nodes", 0)
        reached = [n for n in group if n.get("mastery", 0) >= (target_mastery(n, cfg) or 1)]
        flag = " ⚠偏离目标" if know and abs(share - target_share) > 0.10 else ""
        print(f"  {layer:<10} {len(group):>2} 个 · 占 {share*100:>4.0f}%（目标 {target_share*100:.0f}%）· 达标 {len(reached)}/{len(group)}{flag}")

    print(f"\n【结构问题】休眠（30 天未动且未达标）{len(dormant)} 个 · 孤立节点 {len(isolated)} 个 · 种子积压 {len(inbox)} 个")
    for n in dormant[:8]:
        print(f"  休眠：{n.get('name', '')} [{n['id']}] · L{n.get('mastery', 0)}/{target_mastery(n, cfg)} · 最后更新 {n.get('updated', '')}")
    if isolated:
        print("  孤立：" + "；".join(f"{n.get('name', '')}[{n['id']}]" for n in isolated[:6]))
    if inbox:
        oldest = min(inbox, key=lambda n: n.get("created", "9999"))
        print(f"  最老种子：{oldest.get('name', '')} [{oldest['id']}]（{oldest.get('created', '?')}）")

    print("\n【深边】（非 contains 连线，深度主要看这些）")
    if deep_edges:
        print("  " + " · ".join(f"{k} {v}" for k, v in sorted(deep_edges.items())))
    else:
        print("  ⚠ 一条深边都没有：图谱还只是树，没有 prerequisite / contrasts / causes")

    print("\n【各深度轴】")
    _axis_table(graph, cfg)

    print(f"\n【通识底座】节点 {len(breadth_nodes)} 个 · 本月新增 {len(new_breadth)} 个")
    for n in new_breadth[:10]:
        print(f"  + {n.get('name', '')} [{n['id']}]")
    print("  晋升候选自查：有没有同一主题反复出现 ≥3 次？有 → 用 docs/01-方法论 §1.5 的晋升补丁流程。")

    print("\n【下月候选】（frontier 前 3）")
    for idx, (score, n, target, reasons) in enumerate(ranked[:3], 1):
        print(f"  {idx}. {n.get('name', '')} [{n['id']}] · {n.get('layer')} · L{n.get('mastery', 0)}→L{target}")
    print("\n→ 把以上数据交给 prompts/07-monthly-review.md，生成 20 分钟月复盘（诊断 + 1–2 个调整补丁 + 下月主轴）。")


def frontier_rank(graph: dict, cfg: dict) -> list[tuple[float, dict, int, list[str]]]:
    nodes = {n["id"]: n for n in graph["nodes"]}
    prereqs: dict[str, list[str]] = {}
    for edge in graph["edges"]:
        if edge.get("type") == "prerequisite":
            prereqs.setdefault(edge["to"], []).append(edge["from"])

    def prereqs_ready(node_id: str) -> bool:
        needed = prereqs.get(node_id, [])
        if not needed:
            return True
        for pid in needed:
            pre = nodes.get(pid)
            if pre is None:
                return False
            need = min(2, target_mastery(pre, cfg) or 1)
            if pre.get("mastery", 0) < need:
                return False
        return True

    layer_weight = {"core": 3.0, "support": 2.0, "periphery": 1.0}
    candidates = []
    for n in graph["nodes"]:
        if n.get("layer") not in KNOWLEDGE_LAYERS or n.get("status") == "archived":
            continue
        if n.get("domain") == cfg.get("breadth_domain", "general"):
            continue  # 通识底座只求广度，不进入深度精讲推荐
        target = target_mastery(n, cfg) or 1
        m = n.get("mastery", 0)
        if m >= target:
            continue
        if not prereqs_ready(n["id"]):
            continue
        gap = target - m
        score = layer_weight.get(n["layer"], 0) * 10 + gap * 2
        reasons = []
        if n.get("next_review") and n["next_review"] <= today_str():
            score += 4
            reasons.append("复习到期")
        if n.get("status") == "active":
            score += 1
            reasons.append("在学")
        if m == 0:
            reasons.append("未开始")
        else:
            reasons.append(f"待提升至 L{target}")
        if prereqs.get(n["id"]):
            reasons.append("前置已满足")
        candidates.append((score, n, target, reasons))

    candidates.sort(key=lambda item: (-item[0], item[1].get("name", "")))
    return candidates


def cmd_frontier(args: argparse.Namespace) -> None:
    graph = load_graph()
    cfg = load_config()
    top = frontier_rank(graph, cfg)[: args.n]
    if not top:
        print("暂时没有可推进的知识节点。")
        print("可以：1) 读今日启发并讨论，把内容沉淀成节点；2) 用 prompts/04-domain-map.md 扩展某个分支；3) 查看全部节点：azn.py tree")
        return
    print(f"下一个最该攻的节点（前 {len(top)} 个）：")
    for idx, (score, n, target, reasons) in enumerate(top, 1):
        print(f"{idx}. {n.get('name', '')}  [{n['id']}]")
        print(f"   {n.get('layer')} · L{n.get('mastery', 0)}→L{target} · 优先级分 {score:.0f} · {'，'.join(reasons)}")
        if n.get("summary"):
            print(f"   {n['summary']}")
    print("\n精讲命令示例：读取 prompts/01-node-lesson.md，目标节点取上面的 id；答题后用 azn.py record 记分，再用 azn.py checkin 打卡。")


def merge_patch(graph: dict, patch: dict) -> tuple[dict, list[str]]:
    merged = copy.deepcopy(graph)
    index = {n["id"]: n for n in merged["nodes"]}
    today = today_str()
    changes: list[str] = []

    for raw in patch.get("nodes", []):
        item = dict(raw)
        nid = item.get("id")
        if not nid:
            fail("补丁中某个节点缺少 id")
        if nid in index:
            node = index[nid]
            for key, value in item.items():
                node[key] = value
            node["updated"] = today
            changes.append(f"更新节点 {nid}")
        else:
            node = {
                "id": nid,
                "name": item.get("name", nid),
                "type": item.get("type", "question"),
                "domain": item.get("domain"),
                "layer": item.get("layer", "inbox"),
                "summary": item.get("summary", ""),
                "status": item.get("status", "seed"),
                "mastery": item.get("mastery", 0),
                "aliases": item.get("aliases", []),
                "tags": item.get("tags", []),
                "sources": item.get("sources", []),
                "evidence": item.get("evidence", []),
                "created": item.get("created", today),
                "updated": today,
            }
            node.update(item)
            merged["nodes"].append(node)
            index[nid] = node
            changes.append(f"新增节点 {nid}")

    existing_edges = {(e.get("from"), e.get("to"), e.get("type")): e for e in merged["edges"]}
    for raw in patch.get("edges", []):
        edge = dict(raw)
        key = (edge.get("from"), edge.get("to"), edge.get("type"))
        if key in existing_edges:
            if edge.get("note") is not None:
                existing_edges[key]["note"] = edge["note"]
        else:
            merged["edges"].append(edge)
            existing_edges[key] = edge
            changes.append(f"新增连线 {key[0]} -[{key[2]}]-> {key[1]}")

    for raw in patch.get("remove_edges", []):
        key = (raw.get("from"), raw.get("to"), raw.get("type"))
        edge = existing_edges.pop(key, None)
        if edge is not None and edge in merged["edges"]:
            merged["edges"].remove(edge)
            changes.append(f"移除连线 {key[0]} -[{key[2]}]-> {key[1]}")

    return merged, changes


def cmd_import(args: argparse.Namespace) -> None:
    graph = load_graph()
    path = Path(args.patch)
    if not path.is_absolute():
        path = Path.cwd() / path
    if not path.exists():
        fail(f"找不到补丁文件：{args.patch}")
    try:
        patch = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"补丁不是合法 JSON：{exc}")
    if not isinstance(patch, dict) or not (patch.get("nodes") or patch.get("edges")):
        fail("补丁需要包含 nodes 和/或 edges 数组")

    merged, changes = merge_patch(graph, patch)
    errors, warnings = validate_graph(merged)
    if errors:
        for e in errors:
            print(f"✗ {e}", file=sys.stderr)
        fail("补丁校验失败，未写入图谱（整体回滚）")

    save_graph(merged)
    print(f"✓ 补丁已合并：{len(changes)} 项变更")
    for c in changes[:20]:
        print(f"  · {c}")
    if len(changes) > 20:
        print(f"  … 其余 {len(changes) - 20} 项略")
    for w in warnings:
        print(f"⚠ {w}")
    print(f"当前：{len(merged['nodes'])} 个节点，{len(merged['edges'])} 条边")
    _auto_export()


def cmd_export(args: argparse.Namespace) -> None:
    graph = load_graph()
    VIEWS_DIR.mkdir(parents=True, exist_ok=True)

    if not TEMPLATE_PATH.exists():
        fail(f"找不到 HTML 模板：{TEMPLATE_PATH}")
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    if "/*__GRAPH_DATA__*/" not in template:
        fail("HTML 模板缺少占位符 /*__GRAPH_DATA__*/")
    data = json.dumps(graph, ensure_ascii=False)
    data = data.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    html = template.replace("/*__GRAPH_DATA__*/", data)
    if "/*__HISTORY_DATA__*/" in template:
        history = json.dumps(build_history(), ensure_ascii=False)
        history = history.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
        html = html.replace("/*__HISTORY_DATA__*/", history)
    html_path = VIEWS_DIR / "knowledge-tree.html"
    html_path.write_text(html, encoding="utf-8")

    # Mermaid 视图
    nodes = graph["nodes"]
    edges = graph["edges"]
    mermaid_lines = ["```mermaid", "flowchart LR"]
    def mermaid_id(i: int) -> str:
        return f"n{i}"
    nmap = {n["id"]: mermaid_id(i) for i, n in enumerate(nodes)}
    layer_class = {"core": "core", "support": "support", "periphery": "periphery", "inbox": "inbox"}
    for n in nodes:
        mid = nmap[n["id"]]
        label = n.get("name", n["id"])
        if n.get("layer") in KNOWLEDGE_LAYERS:
            label = f"{label}<br/>L{n.get('mastery', 0)}/{target_mastery(n, load_config()) or 1}"
        safe = label.replace('"', "'")
        if n.get("type") == "domain":
            mermaid_lines.append(f'  {mid}(["{safe}"])')
        elif n.get("type") == "branch":
            mermaid_lines.append(f'  {mid}[["{safe}"]]')
        else:
            mermaid_lines.append(f'  {mid}["{safe}"]')
    for e in edges:
        src, dst = nmap.get(e.get("from")), nmap.get(e.get("to"))
        if not src or not dst:
            continue
        rel = e.get("type", "relates")
        if rel == "contains":
            mermaid_lines.append(f"  {src} --> {dst}")
        elif rel == "relates":
            mermaid_lines.append(f"  {src} -.->|related| {dst}")
        else:
            mermaid_lines.append(f"  {src} -->|{rel}| {dst}")
    for layer, css in (
        ("core", "fill:#fee2e2,stroke:#dc2626"),
        ("support", "fill:#fef3c7,stroke:#d97706"),
        ("periphery", "fill:#e0f2fe,stroke:#0284c7"),
        ("inbox", "fill:#f3e8ff,stroke:#7c3aed,stroke-dasharray:4 3"),
    ):
        ids = [nmap[n["id"]] for n in nodes if layer_class.get(n.get("layer")) == layer]
        if ids:
            mermaid_lines.append(f"  classDef {layer} {css}")
            mermaid_lines.append(f"  class {','.join(ids)} {layer}")
    mermaid_lines.append("```")
    md_path = VIEWS_DIR / "knowledge-tree.md"
    md_path.write_text(
        f"# 知识图谱视图（自动生成）\n\n> 生成日期：{today_str()} · 共 {len(nodes)} 个节点 / {len(edges)} 条边\n\n"
        + "\n".join(mermaid_lines) + "\n",
        encoding="utf-8",
    )
    print(f"✓ 已导出：{html_path.relative_to(ROOT)}")
    print(f"✓ 已导出：{md_path.relative_to(ROOT)}")


# ---------- 入口 ----------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="azn",
        description="ai_zone_next 知识图谱命令行工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("status", help="图谱总览")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("tree", help="打印知识树")
    p.add_argument("--domain", help="只看某个领域，如 ai-frontend")
    p.set_defaults(func=cmd_tree)

    p = sub.add_parser("seed", help="记录一个种子问题（layer=inbox）")
    p.add_argument("text", help="问题描述")
    p.add_argument("--domain", help="所属领域 id；省略时取按字母序第一个领域")
    p.set_defaults(func=cmd_seed)

    p = sub.add_parser("frontier", help="推荐下一个该学的节点")
    p.add_argument("--n", type=int, default=5, help="返回数量，默认 5")
    p.set_defaults(func=cmd_frontier)

    p = sub.add_parser("due", help="列出到期复习节点")
    p.add_argument("--date", help="指定日期 YYYY-MM-DD，默认今天")
    p.set_defaults(func=cmd_due)

    p = sub.add_parser("agenda", help="今日深度议程：给出今天唯一要做的深度事")
    p.add_argument("--date", help="指定日期 YYYY-MM-DD，默认今天")
    p.set_defaults(func=cmd_agenda)

    p = sub.add_parser("checkin", help="记录一次深度打卡（写入 review/sessions.jsonl）")
    p.add_argument("node", nargs="?", default="-", help="关联节点 id；没有就省略或用 -")
    p.add_argument("--kind", default="lesson", help="lesson / review / seed / dialogue / apply")
    p.add_argument("--minutes", type=int, default=8, help="用时（分钟），默认 8")
    p.add_argument("--note", default="", help="一句话说明")
    p.add_argument("--date", help="指定日期 YYYY-MM-DD，默认今天")
    p.set_defaults(func=cmd_checkin)

    p = sub.add_parser("sessions", help="查看最近打卡与连续天数")
    p.add_argument("--n", type=int, default=10, help="显示最近多少条，默认 10")
    p.set_defaults(func=cmd_sessions)

    p = sub.add_parser("weekly", help="生成周复盘数据包（近 7 天）")
    p.add_argument("--end", help="截止日期 YYYY-MM-DD，默认今天")
    p.set_defaults(func=cmd_weekly)

    p = sub.add_parser("monthly", help="生成月复盘数据包（近 30 天）")
    p.add_argument("--end", help="截止日期 YYYY-MM-DD，默认今天")
    p.set_defaults(func=cmd_monthly)

    p = sub.add_parser("record", help="记录一次三题得分并更新掌握度与复习排程")
    p.add_argument("node_id")
    p.add_argument("--scores", required=True, help="机制,迁移,边界，取值 0/0.5/1，例如 1,1,0.5")
    p.add_argument("--note", default="", help="本次备注/误区")
    p.add_argument("--date", help="日期 YYYY-MM-DD，默认今天")
    p.add_argument("--no-advance", action="store_true", help="通过也不提升掌握度（只推进复习排程）")
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("import", help="合并图谱补丁 JSON")
    p.add_argument("patch", help="补丁文件路径，如 patches/2026-12-23-alert-fatigue.json")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("validate", help="校验图谱")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("export", help="导出知识树 HTML 与 Mermaid 视图到 views/")
    p.set_defaults(func=cmd_export)

    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
