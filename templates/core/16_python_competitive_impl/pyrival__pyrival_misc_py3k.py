"""
[模板元信息 v1]
模板ID: 16_python_competitive_impl_pyrival_pyrival_misc_py3k
模板名: pyrival__pyrival_misc_py3k
所属类别: 16_python_competitive_impl
来源: pyrival
来源相对路径: vendor/pyrival/misc/py3k.py
语言: python
"""

from __future__ import division, print_function

import sys

if sys.version_info[0] < 3:
    from __builtin__ import xrange as range
    from future_builtins import ascii, filter, hex, map, oct, zip
