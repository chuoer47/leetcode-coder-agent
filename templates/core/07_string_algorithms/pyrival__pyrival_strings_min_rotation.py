"""
[模板元信息 v1]
模板名: strings_min_rotation
所属类别: 07_string_algorithms
说明: 用于字符串算法相关题目的 `strings_min_rotation` 模板实现。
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
