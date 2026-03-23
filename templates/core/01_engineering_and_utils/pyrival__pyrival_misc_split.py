"""
[模板元信息 v1]
模板名: misc_split
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `misc_split` 模板实现。
语言: python
"""

def split(b):
    words, i = [], 0
    while i < len(b):
        j = i
        while i < len(b) and not b[i].isspace():
            i += 1
        words.append(b[j:i])
        while i < len(b) and b[i].isspace():
            i += 1
    return words
