"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_misc_ostream
模板名: pyrival__pyrival_misc_ostream
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/misc/ostream.py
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
