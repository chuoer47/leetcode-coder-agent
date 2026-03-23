"""
[模板元信息 v1]
模板ID: 16_python_competitive_impl_pyrival_pyrival_misc_bootstrap
模板名: pyrival__pyrival_misc_bootstrap
所属类别: 16_python_competitive_impl
来源: pyrival
来源相对路径: vendor/pyrival/misc/bootstrap.py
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
