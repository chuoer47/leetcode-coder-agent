"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_misc_split
模板名: pyrival__pyrival_misc_split
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/misc/split.py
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
