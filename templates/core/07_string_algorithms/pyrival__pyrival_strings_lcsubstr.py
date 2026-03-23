"""
[模板元信息 v1]
模板ID: 07_string_algorithms_pyrival_pyrival_strings_lcsubstr
模板名: pyrival__pyrival_strings_lcsubstr
所属类别: 07_string_algorithms
来源: pyrival
来源相对路径: vendor/pyrival/strings/LCSubstr.py
语言: python
"""

from difflib import SequenceMatcher

LCSubstr = lambda a, b: SequenceMatcher(None, a, b).find_longest_match(0, len(a), 0, len(b))
