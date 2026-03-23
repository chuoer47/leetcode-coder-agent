"""
[模板元信息 v1]
模板名: misc_bootstrap
所属类别: 16_python_competitive_impl
说明: 递归展开模板，用于规避 Python 递归深度限制。
语言: python
"""

from types import GeneratorType


def bootstrap(f, stack=[]):
    def wrappedfunc(*args, **kwargs):
        if stack:
            return f(*args, **kwargs)
        else:
            to = f(*args, **kwargs)
            while True:
                if type(to) is GeneratorType:
                    stack.append(to)
                    to = next(to)
                else:
                    stack.pop()
                    if not stack:
                        break
                    to = stack[-1].send(to)
            return to

    return wrappedfunc
