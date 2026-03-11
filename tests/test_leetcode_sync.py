from leetcode_multi_agent.leetcode_sync import extract_leetcode_slug, normalize_leetcode_cn_question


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
