from __future__ import annotations

import re
from pathlib import Path


_EXPECTED_CATEGORY_DIRS = [
    "01_engineering_and_utils",
    "02_basic_data_structures",
    "03_advanced_data_structures",
    "04_graph_basic",
    "05_graph_advanced",
    "06_tree_algorithms",
    "07_string_algorithms",
    "08_dynamic_programming",
    "09_math_number_theory",
    "10_polynomial_and_transforms",
    "11_computational_geometry",
    "12_game_theory_and_construction",
    "13_search_and_pruning",
    "14_offline_and_query_optimization",
    "15_randomized_and_approximation",
    "16_python_competitive_impl",
]

_HEADER_PATTERN = re.compile(
    r'^"""\n'
    r'\[模板元信息 v1\]\n'
    r'模板名: .+\n'
    r'所属类别: .+\n'
    r'说明: .+\n'
    r'语言: python\n'
    r'"""\n\n'
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def test_templates_root_layout() -> None:
    root = _repo_root() / "templates"
    names = sorted(path.name for path in root.iterdir())
    assert names == ["README.md", "core"]


def test_core_has_exact_16_categories() -> None:
    core = _repo_root() / "templates" / "core"
    dirs = sorted(path.name for path in core.iterdir() if path.is_dir())
    assert dirs == _EXPECTED_CATEGORY_DIRS


def test_each_category_has_template_files() -> None:
    core = _repo_root() / "templates" / "core"
    for category in _EXPECTED_CATEGORY_DIRS:
        files = sorted((core / category).glob("*.py"))
        assert files, f"分类 {category} 下没有模板文件"


def test_each_category_has_navigation_readme() -> None:
    core = _repo_root() / "templates" / "core"
    for category in _EXPECTED_CATEGORY_DIRS:
        readme = core / category / "README.md"
        assert readme.exists(), f"分类 {category} 缺少导航 README.md"
        content = readme.read_text(encoding="utf-8")
        assert "模板导航" in content
        assert "模板清单" in content


def test_template_headers_are_chinese_meta_v1() -> None:
    core = _repo_root() / "templates" / "core"
    for file in sorted(core.rglob("*.py")):
        content = file.read_text(encoding="utf-8")
        assert _HEADER_PATTERN.match(content), f"模板头注释不符合规范: {file}"


def test_template_library_python_files_compile() -> None:
    core = _repo_root() / "templates" / "core"
    for file in sorted(core.rglob("*.py")):
        source = file.read_text(encoding="utf-8")
        compile(source, str(file), "exec")
