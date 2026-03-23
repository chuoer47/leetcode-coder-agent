"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_misc_readnumbers
模板名: pyrival__pyrival_misc_readnumbers
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/misc/readnumbers.py
语言: python
"""

import sys


def readnumbers(zero=0):
    _ord = ord if round(0.5) else lambda x: x

    nums = []
    num, neg = zero, False
    i, s = 0, sys.stdin.buffer.read()
    try:
        while True:
            if s[i] >= b"0"[0]:
                num = 10 * num + _ord(s[i]) - 48
            elif s[i] == b"-"[0]:
                neg = True
            elif s[i] != b"\r"[0]:
                nums.append(-num if neg else num)
                num, neg = zero, False
            i += 1
    except IndexError:
        pass

    if s and s[-1] >= b"0"[0]:
        nums.append(-num if neg else num)
    return nums
