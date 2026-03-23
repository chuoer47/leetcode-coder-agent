"""
[模板元信息 v1]
模板名: misc_ostream
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `misc_ostream` 模板实现。
语言: python
"""

import sys


class ostream:
    def __lshift__(self, a):
        if a == endl:
            sys.stdout.write("\n")
            sys.stdout.flush()
        else:
            sys.stdout.write(str(a))
        return self


cout, endl = ostream(), object()
