from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def _template_library_root() -> Path:
    return Path(__file__).resolve().parents[2] / "templates"


def _tokenize(text: str) -> list[str]:
    """Extract lowercase tokens (Chinese chars + ASCII words) from text."""
    return [t.lower() for t in re.findall(r"[一-鿿]+|[A-Za-z0-9_]+", text)]


def template_retrieve_search(query: str, top_k: int = 8) -> dict[str, Any]:
    """Deterministic template search: glob + keyword match, no LLM calls.

    Returns dict with 'templates' (list of code strings) and 'message' (matched topic).
    """
    query_text = str(query or "").strip()
    if not query_text:
        return {"templates": [], "message": ""}

    root = _template_library_root()
    if not root.exists():
        return {"templates": [], "message": ""}

    query_tokens = _tokenize(query_text)
    if not query_tokens:
        return {"templates": [], "message": ""}

    # Score each .py file by keyword overlap with path + content
    scored: list[tuple[float, Path]] = []
    for py_file in sorted(root.rglob("*.py")):
        if "__pycache__" in py_file.parts:
            continue
        rel = py_file.relative_to(root)
        path_tokens = set(_tokenize(str(rel)))
        # Read first 2KB for content matching (avoid huge files)
        try:
            content_preview = py_file.read_text(encoding="utf-8")[:2048]
        except Exception:
            content_preview = ""
        content_tokens = set(_tokenize(content_preview))
        all_tokens = path_tokens | content_tokens
        score = sum(1 for t in query_tokens if t in all_tokens)
        if score > 0:
            scored.append((float(score), py_file))

    if not scored:
        return {"templates": [], "message": ""}

    # Sort by score desc, take top_k
    scored.sort(key=lambda x: -x[0])
    templates: list[str] = []
    for _, py_file in scored[:top_k]:
        try:
            code = py_file.read_text(encoding="utf-8")
            if code.strip():
                templates.append(code)
        except Exception:
            continue

    # Infer topic message from top match path
    top_rel = str(scored[0][1].relative_to(root))
    message = f"匹配模板: {top_rel}"

    return {"templates": templates, "message": message}
