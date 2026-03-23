"""
[模板元信息 v1]
模板名: strings_lcsubstr
所属类别: 07_string_algorithms
说明: 用于字符串算法相关题目的 `strings_lcsubstr` 模板实现。
语言: python
"""

from difflib import SequenceMatcher

LCSubstr = lambda a, b: SequenceMatcher(None, a, b).find_longest_match(0, len(a), 0, len(b))
