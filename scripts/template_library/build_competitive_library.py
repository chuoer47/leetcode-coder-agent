from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TopicDef:
    topic_id: str
    title: str
    summary: str
    keywords: tuple[str, ...]
    prerequisites: tuple[str, ...]
    not_to_use: tuple[str, ...]
    pitfalls: tuple[str, ...]


TOPICS: list[TopicDef] = [
    TopicDef(
        "array_prefix_sum",
        "前缀和与差分",
        "用于快速处理区间和、区间修改、二维区域统计。",
        ("prefix", "sum", "diff", "cumsum", "difference", "range"),
        ("数组", "循环"),
        ("需要动态在线复杂更新",),
        ("下标偏移", "初始化边界"),
    ),
    TopicDef(
        "binary_search",
        "二分与答案二分",
        "用于单调性判断、边界定位、参数最优化问题。",
        ("binary", "search", "boundary", "answer", "bisect"),
        ("单调性分析",),
        ("判定函数非单调",),
        ("左右边界收敛条件", "死循环"),
    ),
    TopicDef(
        "union_find",
        "并查集",
        "用于连通性维护、集合合并、离线图问题。",
        ("dsu", "union", "disjoint", "find", "connected"),
        ("图连通性",),
        ("需要删边在线维护",),
        ("路径压缩和按秩合并遗漏",),
    ),
    TopicDef(
        "fenwick_segment_tree",
        "树状数组与线段树",
        "用于区间查询与更新，支持多种聚合操作。",
        ("fenwick", "segment", "segtree", "lazy", "bit"),
        ("前缀思想", "递归/迭代树结构"),
        ("仅需静态 RMQ 可用稀疏表更快",),
        ("下标从 1 开始", "lazy 传播遗漏"),
    ),
    TopicDef(
        "ordered_structure",
        "有序数据结构",
        "用于维护动态有序集合、中位数、第 k 小。",
        ("treap", "sorted", "heap", "priority", "order", "statistic"),
        ("平衡树基础",),
        ("只需简单最大最小无需复杂结构",),
        ("重复元素处理", "旋转与分裂合并"),
    ),
    TopicDef(
        "graph_shortest_path",
        "最短路",
        "用于非负图最短路、多源最短路和带负边图。",
        ("dijkstra", "bellman", "floyd", "shortest", "spfa"),
        ("图建模",),
        ("负环未判定",),
        ("堆中旧状态判重",),
    ),
    TopicDef(
        "graph_traversal",
        "图遍历与拓扑",
        "用于可达性、层序搜索、DAG 顺序。",
        ("bfs", "dfs", "topo", "toposort", "cycle", "component"),
        ("队列/栈",),
        ("图过大递归深度不足",),
        ("vis 标记时机",),
    ),
    TopicDef(
        "graph_connectivity",
        "连通分量与割点桥",
        "用于 SCC/BCC、关键边点分析。",
        ("scc", "tarjan", "kosaraju", "bridge", "articulation", "component"),
        ("DFS 序",),
        ("有向无向算法混用",),
        ("low/link 更新规则",),
    ),
    TopicDef(
        "graph_matching_flow",
        "匹配与网络流",
        "用于二分图匹配、最大流、费用流。",
        ("hopcroft", "matching", "dinic", "flow", "mincost", "twosat"),
        ("残量网络",),
        ("规模小可直接暴力时无需重型算法",),
        ("反向边容量维护",),
    ),
    TopicDef(
        "tree_lca_hld",
        "树上查询（LCA/HLD）",
        "用于路径查询、子树查询、树上区间问题。",
        ("lca", "tree", "hld", "heavy", "light", "reroot"),
        ("树遍历",),
        ("图非树结构",),
        ("根节点约定不一致",),
    ),
    TopicDef(
        "tree_dp",
        "树形 DP",
        "用于树上计数、最优值转移、换根。",
        ("tree", "dp", "reroot", "subtree"),
        ("动态规划", "树遍历"),
        ("存在环未处理",),
        ("父子方向和状态定义不清"),
    ),
    TopicDef(
        "string_basic",
        "字符串基础算法",
        "用于模式匹配、最小表示、字符串哈希。",
        ("kmp", "z_function", "hash", "rotation", "suffix", "string"),
        ("字符串处理",),
        ("哈希冲突风险不可接受",),
        ("下标偏移与边界"),
    ),
    TopicDef(
        "string_automaton",
        "字符串自动机",
        "用于多模式匹配与子串统计。",
        ("aho", "automaton", "sam", "suffix", "trie", "palindrome"),
        ("Trie", "状态机构建"),
        ("仅单模式匹配可用 KMP",),
        ("fail 指针构建顺序",),
    ),
    TopicDef(
        "dp_linear_knapsack",
        "线性 DP 与背包",
        "用于序列优化、容量限制选择问题。",
        ("linear", "dp", "knapsack", "lis", "memo", "state"),
        ("状态设计",),
        ("状态空间爆炸",),
        ("滚动数组覆盖顺序"),
    ),
    TopicDef(
        "dp_digit_interval",
        "数位与区间 DP",
        "用于位约束计数、区间统计。",
        ("digit", "bit", "range", "count", "mask", "sos"),
        ("记忆化搜索",),
        ("无上界约束问题",),
        ("前导零与 tight 状态"),
    ),
    TopicDef(
        "dp_optimization",
        "DP 优化",
        "用于单调队列、斜率优化、分治优化等。",
        ("convex", "hull", "opt", "divide", "conquer", "slope"),
        ("基础 DP",),
        ("转移不满足优化条件",),
        ("判定条件证明不完整"),
    ),
    TopicDef(
        "math_number_theory",
        "数论基础",
        "用于 gcd、逆元、欧拉函数、筛法和 CRT。",
        ("gcd", "mod", "inv", "sieve", "phi", "crt", "prime"),
        ("整除与同余",),
        ("模数不互质却直接用费马逆元",),
        ("溢出和负模处理"),
    ),
    TopicDef(
        "math_polynomial",
        "多项式与变换",
        "用于卷积、生成函数、NTT/FWT。",
        ("fft", "ntt", "fst", "polynomial", "convolution"),
        ("复数与模运算",),
        ("数据规模太小不值得",),
        ("根和模数条件不满足"),
    ),
    TopicDef(
        "math_linear_algebra",
        "线性代数",
        "用于矩阵快速幂、线性方程组、异或线性基。",
        ("matrix", "linear", "xor", "basis", "gauss"),
        ("矩阵运算",),
        ("稀疏可图论替代",),
        ("矩阵维度和乘法顺序"),
    ),
    TopicDef(
        "geometry",
        "计算几何",
        "用于凸包、线段关系、向量与多边形。",
        ("geometry", "convex", "vector", "line", "polygon"),
        ("浮点误差处理",),
        ("整数几何更适合叉积判定",),
        ("eps 与共线边界"),
    ),
    TopicDef(
        "search_heuristic",
        "搜索与启发式",
        "用于状态空间搜索、局部优化。",
        ("search", "hill", "alpha", "beta", "branch", "bound"),
        ("剪枝策略",),
        ("无可行剪枝导致爆炸",),
        ("状态去重遗漏"),
    ),
    TopicDef(
        "misc_engineering",
        "竞赛工程工具",
        "用于 FastIO、随机对拍、调试辅助。",
        ("fastio", "stress", "random", "interactive", "bootstrap", "memoize"),
        ("脚本组织",),
        ("线上提交残留调试代码",),
        ("随机种子与可复现性"),
    ),
]

PHASE_THRESHOLDS = {
    "phase1": 40,
    "phase2": 100,
    "phase3": 140,
    "phase4": 150,
}


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def templates_root() -> Path:
    return repo_root() / "templates"


def _clear_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def _copy_tree(src: Path, dst: Path) -> int:
    count = 0
    for file in sorted(src.rglob("*.py")):
        if "__pycache__" in file.parts:
            continue
        rel = file.relative_to(src)
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(file.read_text(encoding="utf-8"), encoding="utf-8")
        count += 1
    return count


def _slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9_]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text or "unknown"


def _extract_brief_description(content: str) -> str:
    text = content.lstrip()
    if text.startswith('"""'):
        end = text.find('"""', 3)
        if end > 3:
            block = text[3:end].strip().splitlines()
            for line in block:
                s = line.strip().strip("-:：")
                if s:
                    return s[:120]
    if text.startswith("'''"):
        end = text.find("'''", 3)
        if end > 3:
            block = text[3:end].strip().splitlines()
            for line in block:
                s = line.strip().strip("-:：")
                if s:
                    return s[:120]
    first = text.splitlines()[0].strip() if text.splitlines() else ""
    return first[:120]


def _infer_topics(rel_path: str, desc: str) -> list[str]:
    hay = f"{rel_path.lower()} {desc.lower()}"
    matched: list[str] = []
    for topic in TOPICS:
        if any(k in hay for k in topic.keywords):
            matched.append(topic.topic_id)
    if not matched:
        matched.append("misc_engineering")
    return sorted(set(matched))


def _infer_tags(rel_path: str) -> list[str]:
    p = rel_path.lower()
    parts = [x for x in re.split(r"[/_.-]+", p) if x]
    tags = set(parts)
    alias = {
        "dsu": "union_find",
        "segtree": "segment_tree",
        "bit": "fenwick",
        "ntt": "polynomial",
        "fft": "polynomial",
        "lca": "tree_query",
        "kmp": "string_match",
        "aho": "string_automaton",
    }
    for key, value in alias.items():
        if key in tags:
            tags.add(value)
    return sorted(tags)


def _template_origin_and_license(rel_path: str) -> tuple[str, str, str]:
    if rel_path.startswith("vendor/pyrival/"):
        return ("vendor_pyrival", "MIT", "https://github.com/cheran-senthil/PyRival")
    if rel_path.startswith("vendor/atcoder/"):
        return ("vendor_atcoder", "CC0-1.0", "https://github.com/not522/ac-library-python")
    return ("custom", "internal", "local")


def _collect_templates() -> list[dict[str, Any]]:
    root = templates_root()
    entries: list[dict[str, Any]] = []
    for file in sorted(root.rglob("*.py")):
        rel = file.relative_to(root).as_posix()
        if rel.startswith("tests/"):
            continue
        if "__pycache__" in rel:
            continue
        content = file.read_text(encoding="utf-8")
        brief = _extract_brief_description(content)
        topics = _infer_topics(rel, brief)
        origin, license_name, source_repo = _template_origin_and_license(rel)
        template_id = _slugify(rel[:-3].replace("/", "__"))
        entries.append(
            {
                "template_id": template_id,
                "rel_path": rel,
                "origin": origin,
                "license": license_name,
                "source_repo": source_repo,
                "topics": topics,
                "tags": _infer_tags(rel),
                "description": brief,
                "language": "python",
                "quality_tier": "stable" if origin == "custom" else "external",
            }
        )
    return entries


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _build_topic_map(entries: list[dict[str, Any]]) -> dict[str, Any]:
    mapping: dict[str, list[str]] = {topic.topic_id: [] for topic in TOPICS}
    for item in entries:
        for topic_id in item.get("topics", []):
            mapping.setdefault(topic_id, []).append(item["template_id"])
    for key in list(mapping.keys()):
        mapping[key] = sorted(set(mapping[key]))

    topics_payload = []
    by_id = {topic.topic_id: topic for topic in TOPICS}
    for topic_id in sorted(mapping.keys()):
        topic = by_id.get(topic_id)
        topics_payload.append(
            {
                "topic_id": topic_id,
                "title": topic.title if topic else topic_id,
                "keywords": list(topic.keywords) if topic else [],
                "template_ids": mapping[topic_id],
            }
        )
    return {
        "schema_version": "v2",
        "topics": topics_payload,
    }


def _build_routing_rules() -> dict[str, Any]:
    rules = []
    for topic in TOPICS:
        rules.append(
            {
                "topic_id": topic.topic_id,
                "keywords": list(topic.keywords),
                "priority": 100,
            }
        )
    return {
        "schema_version": "v2",
        "rules": rules,
    }


def _write_knowledge_cards(topic_map: dict[str, Any]) -> None:
    knowledge_root = templates_root() / "knowledge" / "oi_wiki"
    _clear_dir(knowledge_root)
    by_topic: dict[str, dict[str, Any]] = {
        item["topic_id"]: item for item in topic_map.get("topics", []) if isinstance(item, dict)
    }

    for topic in TOPICS:
        mapped = by_topic.get(topic.topic_id, {}).get("template_ids", [])
        path = knowledge_root / f"{topic.topic_id}.md"
        lines = [
            f"# {topic.title}",
            "",
            "## 概念",
            topic.summary,
            "",
            "## 触发信号",
            *[f"- `{kw}`" for kw in topic.keywords],
            "",
            "## 前置知识",
            *[f"- {x}" for x in topic.prerequisites],
            "",
            "## 不适用场景",
            *[f"- {x}" for x in topic.not_to_use],
            "",
            "## 常见坑点",
            *[f"- {x}" for x in topic.pitfalls],
            "",
            "## 映射模板",
        ]
        if mapped:
            lines.extend([f"- `{tpl}`" for tpl in mapped[:24]])
        else:
            lines.append("- （待补充）")
        lines.append("")
        path.write_text("\n".join(lines), encoding="utf-8")


def _write_templates_readme(entries: list[dict[str, Any]], topic_map: dict[str, Any]) -> None:
    total = len(entries)
    custom = sum(1 for x in entries if x["origin"] == "custom")
    pyrival = sum(1 for x in entries if x["origin"] == "vendor_pyrival")
    atcoder = sum(1 for x in entries if x["origin"] == "vendor_atcoder")

    lines = [
        "# 算法竞赛模板库（全面版）",
        "",
        "本目录用于支撑 Agent 的本地模板检索，覆盖竞赛常见算法与数据结构。",
        "",
        "## 统计",
        f"- 模板总数：`{total}`",
        f"- 本地自研模板：`{custom}`",
        f"- PyRival 同步模板：`{pyrival}`",
        f"- ac-library-python 同步模板：`{atcoder}`",
        "",
        "## 目录导航",
        "- `core/`：手工维护的高频模板（优先阅读）",
        "- `vendor/pyrival/`：PyRival 全量模板镜像",
        "- `vendor/atcoder/`：ac-library-python 模板镜像",
        "- `knowledge/oi_wiki/`：OI Wiki 风格知识卡片",
        "- `index/template_index.json`：模板索引",
        "- `index/topic_map.json`：主题到模板映射",
        "- `index/routing_rules.json`：关键词路由规则",
        "- `tests/`：模板语法与索引一致性测试样例",
        "",
        "## 检索建议（给 Agent）",
        "1. 先读取本文件，确认目录结构与统计。",
        "2. 读取 `index/routing_rules.json` 定位主题。",
        "3. 读取 `index/topic_map.json` 获取候选模板 ID。",
        "4. 在 `index/template_index.json` 查 `rel_path`，最后再读取具体 `.py`。",
        "",
        "## OI Wiki 主题覆盖",
    ]

    for item in topic_map.get("topics", []):
        topic_id = str(item.get("topic_id", ""))
        title = str(item.get("title", topic_id))
        count = len(item.get("template_ids", [])) if isinstance(item.get("template_ids"), list) else 0
        lines.append(f"- `{topic_id}` / {title}: `{count}`")

    lines.extend(
        [
            "",
            "## 许可证说明",
            "- `vendor/pyrival/`：来源 PyRival（MIT）。",
            "- `vendor/atcoder/`：来源 ac-library-python（CC0-1.0）。",
            "- 许可证文本见 `vendor/licenses/`。",
            "",
        ]
    )

    (templates_root() / "README.md").write_text("\n".join(lines), encoding="utf-8")


def _ensure_core_layout() -> None:
    root = templates_root()
    for name in ["core", "knowledge", "index", "vendor", "tests"]:
        (root / name).mkdir(parents=True, exist_ok=True)


def _migrate_existing_custom_templates() -> None:
    root = templates_root()
    core = root / "core"
    category_dirs = [
        "arrays",
        "binary_search",
        "data_structures",
        "dynamic_programming",
        "graph_search",
        "math",
        "strings",
        "trees",
    ]
    for category in category_dirs:
        src = root / category
        if not src.exists() or not src.is_dir():
            continue
        dst = core / category
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)


def _sync_vendor_templates() -> tuple[int, int]:
    import pyrival
    import atcoder

    root = templates_root()
    vendor_root = root / "vendor"
    pyrival_dst = vendor_root / "pyrival"
    atcoder_dst = vendor_root / "atcoder"
    licenses_dst = vendor_root / "licenses"

    _clear_dir(pyrival_dst)
    _clear_dir(atcoder_dst)
    licenses_dst.mkdir(parents=True, exist_ok=True)

    pyrival_src = Path(pyrival.__file__).resolve().parent
    atcoder_src = Path(atcoder.__file__).resolve().parent

    pyrival_count = _copy_tree(pyrival_src, pyrival_dst)
    atcoder_count = _copy_tree(atcoder_src, atcoder_dst)

    pyrival_license = Path(pyrival_src.parent) / "PyRival-0.2.0.dist-info" / "LICENSE"
    atcoder_license = Path(atcoder_src.parent) / "ac_library_python-0.1.0.dist-info" / "LICENSE"
    if pyrival_license.exists():
        (licenses_dst / "pyrival_LICENSE.txt").write_text(pyrival_license.read_text(encoding="utf-8"), encoding="utf-8")
    if atcoder_license.exists():
        (licenses_dst / "ac_library_python_LICENSE.txt").write_text(
            atcoder_license.read_text(encoding="utf-8"),
            encoding="utf-8",
        )

    return pyrival_count, atcoder_count


def _collect_phase_report(entries: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(entries)
    return {
        "schema_version": "v2",
        "total_templates": total,
        "phase_status": {
            key: (total >= threshold)
            for key, threshold in PHASE_THRESHOLDS.items()
        },
        "thresholds": PHASE_THRESHOLDS,
    }


def build() -> None:
    _ensure_core_layout()
    _migrate_existing_custom_templates()
    pyrival_count, atcoder_count = _sync_vendor_templates()

    entries = _collect_templates()
    topic_map = _build_topic_map(entries)
    routing_rules = _build_routing_rules()

    index_root = templates_root() / "index"
    _write_json(index_root / "template_index.json", {"schema_version": "v2", "templates": entries})
    _write_json(index_root / "topic_map.json", topic_map)
    _write_json(index_root / "routing_rules.json", routing_rules)
    _write_json(index_root / "phase_report.json", _collect_phase_report(entries))

    _write_knowledge_cards(topic_map)
    _write_templates_readme(entries, topic_map)

    print(
        json.dumps(
            {
                "templates_total": len(entries),
                "vendor_pyrival": pyrival_count,
                "vendor_atcoder": atcoder_count,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    build()
