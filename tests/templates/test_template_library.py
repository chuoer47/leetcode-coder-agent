from __future__ import annotations

import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_template_library_phase_report_targets_met() -> None:
    root = _repo_root()
    report = _load_json(root / "templates" / "index" / "phase_report.json")
    assert report["schema_version"] == "v2"
    assert int(report["total_templates"]) >= 150
    status = report.get("phase_status", {})
    assert status.get("phase1") is True
    assert status.get("phase2") is True
    assert status.get("phase3") is True
    assert status.get("phase4") is True


def test_template_index_paths_exist() -> None:
    root = _repo_root()
    payload = _load_json(root / "templates" / "index" / "template_index.json")
    assert payload["schema_version"] == "v2"
    templates = payload.get("templates", [])
    assert isinstance(templates, list)
    assert len(templates) >= 150

    missing: list[str] = []
    for item in templates:
        rel_path = str(item.get("rel_path", "")).strip()
        if not rel_path:
            missing.append("<empty>")
            continue
        abs_path = root / "templates" / rel_path
        if not abs_path.exists():
            missing.append(rel_path)
    assert not missing, f"missing template files: {missing[:10]}"


def test_template_library_python_files_compile() -> None:
    root = _repo_root()
    for file in sorted((root / "templates").rglob("*.py")):
        if "__pycache__" in file.as_posix():
            continue
        source = file.read_text(encoding="utf-8")
        compile(source, str(file), "exec")


def test_topic_map_and_knowledge_cards_consistent() -> None:
    root = _repo_root()
    topic_map = _load_json(root / "templates" / "index" / "topic_map.json")
    topics = topic_map.get("topics", [])
    assert isinstance(topics, list)
    assert len(topics) >= 20

    knowledge_root = root / "templates" / "knowledge" / "oi_wiki"
    assert knowledge_root.exists()

    for item in topics:
        topic_id = str(item.get("topic_id", "")).strip()
        assert topic_id
        card = knowledge_root / f"{topic_id}.md"
        assert card.exists(), f"missing knowledge card: {topic_id}"
        content = card.read_text(encoding="utf-8")
        assert "## 概念" in content
        assert "## 映射模板" in content


def test_vendor_license_files_exist() -> None:
    root = _repo_root()
    licenses_dir = root / "templates" / "vendor" / "licenses"
    assert (licenses_dir / "pyrival_LICENSE.txt").exists()
    assert (licenses_dir / "ac_library_python_LICENSE.txt").exists()
