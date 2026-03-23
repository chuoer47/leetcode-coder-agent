from leetcode_core.sync import extract_leetcode_slug, normalize_leetcode_cn_question


def test_extract_leetcode_slug() -> None:
    assert extract_leetcode_slug("https://leetcode.cn/problems/string-to-integer-atoi/description/") == "string-to-integer-atoi"
    assert extract_leetcode_slug("string-to-integer-atoi") == "string-to-integer-atoi"


def test_normalize_question_examples() -> None:
    question = {
        "questionId": "8",
        "questionFrontendId": "8",
        "title": "String to Integer (atoi)",
        "translatedTitle": "字符串转换整数 (atoi)",
        "titleSlug": "string-to-integer-atoi",
        "translatedContent": (
            "<p><strong>示例 1：</strong></p>"
            "<p><strong>输入：</strong>s = \"42\"<br><strong>输出：</strong>42</p>"
            "<p><strong>示例 2：</strong></p>"
            "<p><strong>输入：</strong>s = \"-042\"<br><strong>输出：</strong>-42</p>"
            "<p><strong>提示：</strong></p>"
            "<ul><li>-2^31 &lt;= x &lt;= 2^31 - 1</li></ul>"
        ),
        "difficulty": "Medium",
        "isPaidOnly": False,
        "topicTags": [{"name": "String", "translatedName": "字符串"}],
        "codeSnippets": [
            {
                "lang": "Python3",
                "langSlug": "python3",
                "code": "class Solution:\n    def myAtoi(self, s: str) -> int:\n        pass\n",
            }
        ],
        "sampleTestCase": "\"42\"",
        "metaData": (
            '{"name":"myAtoi","params":[{"name":"s","type":"string"}],'
            '"return":{"type":"integer"}}'
        ),
        "hints": [],
    }

    normalized = normalize_leetcode_cn_question(question)
    assert normalized["slug"] == "string-to-integer-atoi"
    assert normalized["function_name"] == "myAtoi"
    assert normalized["signature"] == "def myAtoi(s: str) -> int:"
    assert len(normalized["tests"]) == 2
    assert normalized["tests"][0]["input"] == {"s": "42"}
    assert normalized["tests"][0]["expected"] == 42


def test_normalize_question_constraints_supports_superscript_html() -> None:
    question = {
        "questionId": "9999",
        "questionFrontendId": "9999",
        "title": "Sup Constraint",
        "translatedTitle": "上标约束解析",
        "titleSlug": "sup-constraint",
        "translatedContent": (
            "<p><strong>示例 1：</strong></p>"
            "<p><strong>输入：</strong>n = 1<br><strong>输出：</strong>1</p>"
            "<p><strong>提示：</strong></p>"
            "<ul>"
            "<li>1 &lt;= n &lt;= 10<sup>9</sup></li>"
            "<li>1 &lt;= m &lt;= 10<sup>5<sup></li>"
            "<li>1 &lt;= k &lt;= 10⁶</li>"
            "</ul>"
        ),
        "difficulty": "Easy",
        "isPaidOnly": False,
        "topicTags": [{"name": "Math", "translatedName": "数学"}],
        "codeSnippets": [
            {
                "lang": "Python3",
                "langSlug": "python3",
                "code": "class Solution:\n    def solve(self, n: int) -> int:\n        pass\n",
            }
        ],
        "sampleTestCase": "1",
        "metaData": (
            '{"name":"solve","params":[{"name":"n","type":"integer"}],'
            '"return":{"type":"integer"}}'
        ),
        "hints": [],
    }

    normalized = normalize_leetcode_cn_question(question)
    assert normalized["constraints"] == [
        "1 <= n <= 10^9",
        "1 <= m <= 10^5",
        "1 <= k <= 10^6",
    ]
