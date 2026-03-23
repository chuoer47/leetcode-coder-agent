from __future__ import annotations

import ast
import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from activity_log import EventLogger, NOOP_EVENT_LOGGER
from .model import LeetCodeCacheResult


LEETCODE_CN_GRAPHQL = "https://leetcode.cn/graphql/"
QUESTION_QUERY = """
query questionData($titleSlug: String!) {
  question(titleSlug: $titleSlug) {
    questionId
    questionFrontendId
    title
    translatedTitle
    titleSlug
    content
    translatedContent
    difficulty
    isPaidOnly
    topicTags {
      name
      slug
      translatedName
    }
    codeSnippets {
      lang
      langSlug
      code
    }
    sampleTestCase
    metaData
    hints
  }
}
""".strip()

def extract_leetcode_slug(url_or_slug: str) -> str:
    value = (url_or_slug or "").strip()
    if not value:
        raise ValueError("空 URL/slug")

    if value.startswith("http://") or value.startswith("https://"):
        parsed = urlparse(value)
        if parsed.netloc not in {"leetcode.cn", "www.leetcode.cn"}:
            raise ValueError(f"仅支持 leetcode.cn，当前域名: {parsed.netloc}")
        m = re.search(r"/problems/([^/]+)/?", parsed.path)
        if not m:
            raise ValueError(f"无法从 URL 解析题目 slug: {value}")
        return m.group(1).strip().lower()

    return value.strip("/").lower()


def fetch_leetcode_cn_question(
    slug: str,
    timeout_seconds: float = 30.0,
    event_logger: EventLogger | None = None,
) -> dict[str, Any]:
    logger = event_logger or NOOP_EVENT_LOGGER
    logger.event(
        "leetcode_core.fetch_question.start",
        status="start",
        component="leetcode_core",
        slug=slug,
        timeout_seconds=timeout_seconds,
    )
    payload = json.dumps(
        {
            "query": QUESTION_QUERY,
            "variables": {"titleSlug": slug},
        },
        ensure_ascii=False,
    ).encode("utf-8")

    req = Request(
        LEETCODE_CN_GRAPHQL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Referer": f"https://leetcode.cn/problems/{slug}/description/",
            "Origin": "https://leetcode.cn",
            "User-Agent": "leetcode-multi-agent/0.1",
        },
        method="POST",
    )

    with urlopen(req, timeout=timeout_seconds) as resp:
        raw = json.loads(resp.read().decode("utf-8"))

    errors = raw.get("errors")
    if errors:
        logger.event(
            "leetcode_core.fetch_question.end",
            level="ERROR",
            status="error",
            component="leetcode_core",
            slug=slug,
            error_type="GraphQLError",
            error_msg=str(errors),
        )
        raise RuntimeError(f"GraphQL 返回错误: {errors}")
    question = raw.get("data", {}).get("question")
    if not question:
        logger.event(
            "leetcode_core.fetch_question.end",
            level="ERROR",
            status="error",
            component="leetcode_core",
            slug=slug,
            error_type="NotFound",
            error_msg=f"未找到题目: {slug}",
        )
        raise RuntimeError(f"未找到题目: {slug}")
    logger.event(
        "leetcode_core.fetch_question.end",
        status="ok",
        component="leetcode_core",
        slug=slug,
        question_id=str(question.get("questionId", "")),
    )
    return question


def normalize_leetcode_cn_question(question: dict[str, Any]) -> dict[str, Any]:
    slug = str(question.get("titleSlug", "")).strip().lower()
    if not slug:
        raise ValueError("question.titleSlug 缺失")

    title = str(question.get("translatedTitle") or question.get("title") or "").strip()
    if not title:
        raise ValueError("question.title 缺失")

    raw_html = str(question.get("translatedContent") or question.get("content") or "")
    description = _html_to_text(raw_html)
    constraints = _extract_constraints(description)
    meta = _parse_metadata(question.get("metaData"))

    function_name = _extract_function_name(meta, question.get("codeSnippets", []))
    signature = _extract_signature(meta, question.get("codeSnippets", []), function_name)
    param_names = [item["name"] for item in meta.get("params", []) if item.get("name")]
    tests = _extract_tests(description, param_names)
    if not tests:
        raise RuntimeError("未能从题面示例提取测试样例，请手动补充 tests 后再运行")

    return {
        "schema_version": "v1",
        "source": "leetcode_cn",
        "source_url": f"https://leetcode.cn/problems/{slug}/description/",
        "source_question_id": str(question.get("questionId", "")),
        "frontend_id": str(question.get("questionFrontendId", "")),
        "slug": slug,
        "title": title,
        "description": description,
        "function_name": function_name,
        "signature": signature,
        "constraints": constraints,
        "tests": tests,
        "metadata": {
            "difficulty": question.get("difficulty"),
            "is_paid_only": bool(question.get("isPaidOnly", False)),
            "topic_tags": [item.get("translatedName") or item.get("name") for item in question.get("topicTags", [])],
            "hints": question.get("hints") or [],
            "sample_test_case": question.get("sampleTestCase") or "",
        },
    }


def fetch_normalize_and_cache(
    url_or_slug: str,
    cache_dir: Path,
    refresh: bool = False,
    output_path: Path | None = None,
    timeout_seconds: float = 30.0,
    event_logger: EventLogger | None = None,
) -> LeetCodeCacheResult:
    logger = event_logger or NOOP_EVENT_LOGGER
    slug = extract_leetcode_slug(url_or_slug)
    logger.event(
        "leetcode_core.fetch_normalize.start",
        status="start",
        component="leetcode_core",
        slug=slug,
        refresh=refresh,
        cache_dir=str(cache_dir),
    )
    raw_dir = cache_dir / "raw"
    normalized_dir = cache_dir / "normalized"
    raw_dir.mkdir(parents=True, exist_ok=True)
    normalized_dir.mkdir(parents=True, exist_ok=True)

    raw_path = raw_dir / f"{slug}.raw.json"
    cache_problem_path = normalized_dir / f"{slug}.json"
    final_problem_path = output_path or cache_problem_path

    if (not refresh) and raw_path.exists() and cache_problem_path.exists():
        normalized = json.loads(cache_problem_path.read_text(encoding="utf-8"))
        if output_path and output_path.resolve() != cache_problem_path.resolve():
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.event(
            "leetcode_core.fetch_normalize.end",
            status="ok",
            component="leetcode_core",
            slug=normalized["slug"],
            cache_hit=True,
            tests_count=len(normalized.get("tests", [])),
        )
        return LeetCodeCacheResult(
            slug=normalized["slug"],
            title=normalized["title"],
            tests_count=len(normalized.get("tests", [])),
            raw_path=raw_path,
            normalized_path=final_problem_path,
            cache_hit=True,
        )

    question = fetch_leetcode_cn_question(
        slug=slug,
        timeout_seconds=timeout_seconds,
        event_logger=logger,
    )
    fetched_at = datetime.now(timezone.utc).isoformat()

    raw_payload = {
        "schema_version": "v1",
        "source": "leetcode_cn",
        "slug": slug,
        "fetched_at": fetched_at,
        "question": question,
    }
    normalized = normalize_leetcode_cn_question(question)
    normalized["fetched_at"] = fetched_at

    raw_path.write_text(json.dumps(raw_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    cache_problem_path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")

    if output_path and output_path.resolve() != cache_problem_path.resolve():
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")

    result = LeetCodeCacheResult(
        slug=normalized["slug"],
        title=normalized["title"],
        tests_count=len(normalized.get("tests", [])),
        raw_path=raw_path,
        normalized_path=final_problem_path,
        cache_hit=False,
    )
    logger.event(
        "leetcode_core.fetch_normalize.end",
        status="ok",
        component="leetcode_core",
        slug=result.slug,
        cache_hit=False,
        tests_count=result.tests_count,
        raw_path=str(result.raw_path),
        normalized_path=str(result.normalized_path),
    )
    return result


def _parse_metadata(raw_meta: Any) -> dict[str, Any]:
    if raw_meta is None:
        return {}
    if isinstance(raw_meta, dict):
        return raw_meta
    if isinstance(raw_meta, str):
        text = raw_meta.strip()
        if not text:
            return {}
        try:
            value = json.loads(text)
            if isinstance(value, dict):
                return value
        except Exception as exc:
            raise ValueError(f"metaData 解析失败: {exc}") from exc
    return {}


def _extract_function_name(meta: dict[str, Any], code_snippets: list[dict[str, Any]]) -> str:
    name = str(meta.get("name", "")).strip()
    if name:
        return name

    snippet = _pick_python_snippet(code_snippets)
    if snippet:
        m = re.search(r"def\s+([A-Za-z_]\w*)\s*\(", snippet)
        if m:
            return m.group(1)
    raise ValueError("无法推断 function_name")


def _extract_signature(meta: dict[str, Any], code_snippets: list[dict[str, Any]], function_name: str) -> str:
    snippet = _pick_python_snippet(code_snippets)
    if snippet:
        m = re.search(r"def\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*(?:->\s*([^:]+))?:", snippet)
        if m:
            _, params_raw, return_raw = m.groups()
            params = [item.strip() for item in params_raw.split(",") if item.strip() and item.strip() != "self"]
            ret = (return_raw or "").strip() or _type_to_python(str(meta.get("return", {}).get("type", "Any")))
            return f"def {function_name}({', '.join(params)}) -> {ret}:"

    params = []
    for item in meta.get("params", []):
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        params.append(f"{name}: {_type_to_python(str(item.get('type', 'Any')))}")
    ret = _type_to_python(str(meta.get("return", {}).get("type", "Any")))
    return f"def {function_name}({', '.join(params)}) -> {ret}:"


def _pick_python_snippet(code_snippets: list[dict[str, Any]]) -> str:
    for item in code_snippets:
        if str(item.get("langSlug", "")).lower() == "python3":
            return str(item.get("code", ""))
    for item in code_snippets:
        if str(item.get("langSlug", "")).lower() == "python":
            return str(item.get("code", ""))
    return ""


def _type_to_python(raw: str) -> str:
    value = raw.strip().lower().replace(" ", "")
    if not value:
        return "Any"
    if value.endswith("[]"):
        return f"list[{_type_to_python(value[:-2])}]"
    if value.startswith("list<") and value.endswith(">"):
        return f"list[{_type_to_python(value[5:-1])}]"

    mapping = {
        "int": "int",
        "integer": "int",
        "long": "int",
        "short": "int",
        "double": "float",
        "float": "float",
        "boolean": "bool",
        "bool": "bool",
        "char": "str",
        "character": "str",
        "string": "str",
        "str": "str",
        "any": "Any",
    }
    return mapping.get(value, "Any")


def _html_to_text(raw_html: str) -> str:
    text = raw_html or ""
    text = _rewrite_sup_tags(text)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</(p|div|li|h1|h2|h3|h4|h5|h6|pre)>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<li>", "- ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = _replace_unicode_superscripts(text)
    text = text.replace("\xa0", " ")
    lines = [line.strip() for line in text.splitlines()]
    compact: list[str] = []
    prev_blank = False
    for line in lines:
        if not line:
            if not prev_blank:
                compact.append("")
            prev_blank = True
            continue
        compact.append(line)
        prev_blank = False
    return "\n".join(compact).strip()


def _rewrite_sup_tags(raw_html: str) -> str:
    text = raw_html or ""

    def _format_exponent(raw_inner: str) -> str:
        inner = re.sub(r"<[^>]+>", "", raw_inner or "")
        inner = html.unescape(inner).strip()
        if not inner:
            return ""
        return f"^{inner}"

    # 标准 <sup>9</sup>
    text = re.sub(
        r"<\s*sup\s*>(.*?)<\s*/\s*sup\s*>",
        lambda m: _format_exponent(m.group(1)),
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    # 兜底处理异常 HTML（例如 <sup>9<sup>）
    text = re.sub(
        r"<\s*sup\s*>([^<\n]+)<\s*sup\s*>",
        lambda m: _format_exponent(m.group(1)),
        text,
        flags=re.IGNORECASE,
    )
    # 清理残留的 sup 标签，避免最终文本出现碎片
    text = re.sub(r"</?\s*sup\s*>", "", text, flags=re.IGNORECASE)
    return text


_SUPERSCRIPT_MAP = {
    "⁰": "0",
    "¹": "1",
    "²": "2",
    "³": "3",
    "⁴": "4",
    "⁵": "5",
    "⁶": "6",
    "⁷": "7",
    "⁸": "8",
    "⁹": "9",
    "⁺": "+",
    "⁻": "-",
}


def _replace_unicode_superscripts(text: str) -> str:
    if not text:
        return text

    pattern = "[" + "".join(re.escape(k) for k in _SUPERSCRIPT_MAP.keys()) + "]+"

    def _convert(match: re.Match[str]) -> str:
        raw = match.group(0)
        converted = "".join(_SUPERSCRIPT_MAP.get(ch, ch) for ch in raw).strip()
        if not converted:
            return raw
        return f"^{converted}"

    return re.sub(pattern, _convert, text)


def _extract_constraints(description: str) -> list[str]:
    m = re.search(
        r"(?:^|\n)(?:提示|Constraints?)\s*[:：]?\s*\n(.*?)(?=\n(?:进阶|Follow\s*up|相关|Related)|\Z)",
        description,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if not m:
        return []
    block = m.group(1)
    items: list[str] = []
    for line in block.splitlines():
        clean = line.strip()
        if not clean:
            continue
        clean = clean.lstrip("- ").strip()
        if clean:
            items.append(clean)
    return items


def _extract_tests(description: str, param_names: list[str]) -> list[dict[str, Any]]:
    blocks = re.findall(
        r"(?:示例|Example)\s*\d+\s*[:：]\s*(.*?)(?=(?:示例|Example)\s*\d+\s*[:：]|(?:提示|Constraints?|进阶|Follow\s*up)|\Z)",
        description,
        flags=re.IGNORECASE | re.DOTALL,
    )
    tests: list[dict[str, Any]] = []
    for block in blocks:
        input_match = re.search(
            r"(?:输入|Input)\s*[:：]\s*(.*?)(?=(?:输出|Output)\s*[:：])",
            block,
            flags=re.IGNORECASE | re.DOTALL,
        )
        output_match = re.search(
            r"(?:输出|Output)\s*[:：]\s*(.*?)(?=(?:解释|Explanation|示例|Example|提示|Constraints?|进阶|Follow\s*up)|\Z)",
            block,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if not input_match or not output_match:
            continue
        input_obj = _parse_input_expression(_clean_inline(input_match.group(1)), param_names)
        expected_obj = _parse_value(_clean_inline(output_match.group(1)))
        tests.append({"input": input_obj, "expected": expected_obj, "unordered": False})
    return tests


def _clean_inline(raw: str) -> str:
    value = raw.strip()
    value = value.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def _parse_input_expression(raw: str, param_names: list[str]) -> dict[str, Any]:
    text = raw.strip()
    text = text.replace("\\n", "\n")
    text = re.sub(r"\s*\n\s*", ", ", text)

    if "=" in text:
        pairs = _split_top_level(text, ",")
        result: dict[str, Any] = {}
        for item in pairs:
            if "=" not in item:
                continue
            key, value = item.split("=", 1)
            name = key.strip()
            if not name:
                continue
            result[name] = _parse_value(value.strip())
        if result:
            return result

    pieces = [item.strip() for item in _split_top_level(text, ",") if item.strip()]
    result = {}
    for idx, piece in enumerate(pieces):
        key = param_names[idx] if idx < len(param_names) else f"arg{idx + 1}"
        result[key] = _parse_value(piece)
    return result


def _split_top_level(text: str, sep: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    quote = ""
    escaped = False
    for ch in text:
        if quote:
            buf.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = ""
            continue

        if ch in {"'", '"'}:
            quote = ch
            buf.append(ch)
            continue

        if ch in "[{(":
            depth += 1
            buf.append(ch)
            continue
        if ch in "]})":
            depth = max(0, depth - 1)
            buf.append(ch)
            continue

        if ch == sep and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
            continue
        buf.append(ch)

    if buf:
        parts.append("".join(buf).strip())
    return [item for item in parts if item]


def _parse_value(raw: str) -> Any:
    value = raw.strip().strip("。")
    lower = value.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    if lower == "null":
        return None
    try:
        return ast.literal_eval(value)
    except Exception:
        return value
