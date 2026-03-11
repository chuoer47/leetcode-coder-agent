from __future__ import annotations

import json
from pathlib import Path

from ..models import GeneratedTestBundle, Problem, ReviewResult, SolutionDraft, TestCase, TestGenerationRequest
from ..prompts import TEST_AGENT_SYSTEM_PROMPT, build_test_agent_user_prompt
from ..tools import run_test_generator_script, write_tests_jsonl
from .base import BaseAgent


class TestAgent(BaseAgent):
    def generate_tests(
        self,
        problem: Problem,
        draft: SolutionDraft,
        request: TestGenerationRequest,
        review: ReviewResult,
        workdir: Path,
    ) -> GeneratedTestBundle:
        if not request.should_generate:
            return GeneratedTestBundle(
                schema_version="v1",
                test_plan={"enabled": False, "reason": request.reason},
                generator_script="",
                tests=[],
                warnings=["本轮未触发扩展测试生成"],
            )

        if self.is_stub:
            plan, script = self._generate_stub_plan_and_script(problem, request)
        else:
            response = self.backend.chat_json(
                system_prompt=TEST_AGENT_SYSTEM_PROMPT,
                user_prompt=build_test_agent_user_prompt(problem, draft, request, review),
                temperature=self.temperature,
                metadata={
                    "agent": "test_agent",
                    "operation": "generate_tests",
                    "problem_slug": problem.slug,
                    "priority": request.priority,
                },
            )
            plan = response.get("test_plan", {})
            if not isinstance(plan, dict):
                plan = {"note": "模型返回的 test_plan 非字典，已降级"}
            script = str(response.get("generator_script", "")).strip()
            if not script:
                plan, script = self._generate_stub_plan_and_script(problem, request)

        workdir.mkdir(parents=True, exist_ok=True)
        script_path = workdir / "gen_tests.py"
        dataset_path = workdir / "generated_tests.jsonl"
        script_path.write_text(script, encoding="utf-8")

        raw_tests, script_error = run_test_generator_script(
            script_path=script_path,
            timeout_seconds=request.max_generation_seconds,
        )

        warnings: list[str] = []
        if script_error:
            warnings.append(script_error)

        if not raw_tests:
            # 兜底：至少使用原始样例，确保闭环不会中断。
            raw_tests = [item.to_dict() for item in problem.tests]
            warnings.append("扩展测试生成为空，已回退为题目原始样例")

        max_cases = max(1, request.max_cases)
        raw_tests = raw_tests[:max_cases]
        write_tests_jsonl(raw_tests, dataset_path)

        tests = [TestCase.from_dict(item) for item in raw_tests]
        return GeneratedTestBundle(
            schema_version="v1",
            test_plan=plan,
            generator_script=script,
            tests=tests,
            script_path=str(script_path),
            dataset_path=str(dataset_path),
            warnings=warnings,
        )

    def _generate_stub_plan_and_script(self, problem: Problem, request: TestGenerationRequest) -> tuple[dict, str]:
        categories = request.focus_categories or ["edge", "large", "random", "adversarial"]
        plan = {
            "categories": categories,
            "seed": request.seed,
            "max_cases": request.max_cases,
            "reason": request.reason,
            "problem_slug": problem.slug,
        }

        if problem.slug == "two-sum":
            return plan, self._two_sum_script(request)
        if problem.slug == "valid-parentheses":
            return plan, self._valid_parentheses_script(request)
        if problem.slug == "binary-search":
            return plan, self._binary_search_script(request)
        return plan, self._fallback_script(problem)

    @staticmethod
    def _two_sum_script(request: TestGenerationRequest) -> str:
        seed = int(request.seed)
        max_cases = int(max(10, request.max_cases))
        return f'''import json\nimport random\n\nrandom.seed({seed})\n\ndef oracle(nums, target):\n    mapping = {{}}\n    for i, v in enumerate(nums):\n        need = target - v\n        if need in mapping:\n            return [mapping[need], i]\n        mapping[v] = i\n    return []\n\ntests = []\n# 边界样例\ntests.append({{"input": {{"nums": [0, 0], "target": 0}}, "expected": [0, 1]}})\ntests.append({{"input": {{"nums": [-1, -2, -3, -4, -5], "target": -8}}, "expected": [2, 4]}})\n\n# 大规模样例（保证唯一解）\nfor n in [200, 800, 2000]:\n    nums = list(range(n))\n    i = random.randint(0, n // 2)\n    j = random.randint(n // 2, n - 1)\n    target = nums[i] + nums[j]\n    tests.append({{"input": {{"nums": nums, "target": target}}, "expected": [i, j]}})\n\n# 随机样例\nfor _ in range(max(0, {max_cases} - len(tests))):\n    n = random.randint(2, 120)\n    nums = [random.randint(-1000, 1000) for _ in range(n)]\n    i = random.randint(0, n - 2)\n    j = random.randint(i + 1, n - 1)\n    target = nums[i] + nums[j]\n    tests.append({{"input": {{"nums": nums, "target": target}}, "expected": oracle(nums, target)}})\n\nprint(json.dumps(tests, ensure_ascii=False))\n'''

    @staticmethod
    def _valid_parentheses_script(request: TestGenerationRequest) -> str:
        seed = int(request.seed)
        max_cases = int(max(10, request.max_cases))
        return f'''import json\nimport random\n\nrandom.seed({seed})\n\ndef oracle(s):\n    pair = {{')': '(', ']': '[', '}}': '{{'}}\n    stack = []\n    for ch in s:\n        if ch in '([{{':\n            stack.append(ch)\n        elif ch in pair:\n            if not stack or stack[-1] != pair[ch]:\n                return False\n            stack.pop()\n        else:\n            return False\n    return len(stack) == 0\n\nchars = ['(', ')', '[', ']', '{{', '}}']\ntests = []\n# 边界和极端\nfor s in ['', '()', '(]', '([)]', '{{[]}}', '(((((((((())))))))))']:\n    tests.append({{"input": {{"s": s}}, "expected": oracle(s)}})\n\n# 大数据样例\nlarge_good = '(' * 2500 + ')' * 2500\nlarge_bad = '(' * 2500 + ')' * 2499 + ']'\ntests.append({{"input": {{"s": large_good}}, "expected": oracle(large_good)}})\ntests.append({{"input": {{"s": large_bad}}, "expected": oracle(large_bad)}})\n\n# 随机样例\nfor _ in range(max(0, {max_cases} - len(tests))):\n    n = random.randint(1, 500)\n    s = ''.join(random.choice(chars) for _ in range(n))\n    tests.append({{"input": {{"s": s}}, "expected": oracle(s)}})\n\nprint(json.dumps(tests, ensure_ascii=False))\n'''

    @staticmethod
    def _binary_search_script(request: TestGenerationRequest) -> str:
        seed = int(request.seed)
        max_cases = int(max(10, request.max_cases))
        return f'''import json\nimport random\n\nrandom.seed({seed})\n\ndef oracle(nums, target):\n    left, right = 0, len(nums) - 1\n    while left <= right:\n        mid = left + (right - left) // 2\n        if nums[mid] == target:\n            return mid\n        if nums[mid] < target:\n            left = mid + 1\n        else:\n            right = mid - 1\n    return -1\n\ntests = []\n# 边界样例\ntests.append({{"input": {{"nums": [1], "target": 1}}, "expected": 0}})\ntests.append({{"input": {{"nums": [1], "target": 2}}, "expected": -1}})\n\n# 大规模有序样例\nnums_large = list(range(-5000, 5000))\nfor target in [-5000, 0, 4999, 7000]:\n    tests.append({{"input": {{"nums": nums_large, "target": target}}, "expected": oracle(nums_large, target)}})\n\n# 随机样例\nfor _ in range(max(0, {max_cases} - len(tests))):\n    n = random.randint(1, 3000)\n    base = sorted(set(random.randint(-100000, 100000) for _ in range(n)))\n    if random.random() < 0.7:\n        target = random.choice(base)\n    else:\n        target = random.randint(-100000, 100000)\n    tests.append({{"input": {{"nums": base, "target": target}}, "expected": oracle(base, target)}})\n\nprint(json.dumps(tests, ensure_ascii=False))\n'''

    @staticmethod
    def _fallback_script(problem: Problem) -> str:
        # 通用降级脚本：直接回放原始样例。
        payload = [item.to_dict() for item in problem.tests]
        return (
            "import json\n"
            f"tests = {json.dumps(payload, ensure_ascii=False)}\n"
            "print(json.dumps(tests, ensure_ascii=False))\n"
        )
