"""
[模板元信息 v1]
模板ID: 07_string_algorithms_pyrival_pyrival_strings_min_rotation
模板名: pyrival__pyrival_strings_min_rotation
所属类别: 07_string_algorithms
来源: pyrival
来源相对路径: vendor/pyrival/strings/min_rotation.py
语言: python
"""

def least_rotation(s):
    a, n = 0, len(s)
    s += s

    for b in range(n):
        for i in range(n):
            if (a + i == b) or (s[a + i] < s[b + i]):
                b += max(0, i - 1)
                break
            if s[a + i] > s[b + i]:
                a = b
                break

    return s[a:a + n]
