"""
[模板元信息 v1]
模板ID: 16_python_competitive_impl_pyrival_pyrival_misc_memoize
模板名: pyrival__pyrival_misc_memoize
所属类别: 16_python_competitive_impl
来源: pyrival
来源相对路径: vendor/pyrival/misc/memoize.py
语言: python
"""

def memodict(f):
    """ Memoization decorator for a function taking a single argument. """
    class memodict(dict):
        def __missing__(self, key):
            ret = self[key] = f(key)
            return ret

    return memodict().__getitem__


def memoize(f):
    """ Memoization decorator for a function taking one or more arguments. """
    class memodict(dict):
        def __getitem__(self, *key):
            return dict.__getitem__(self, key)

        def __missing__(self, key):
            ret = self[key] = f(*key)
            return ret

    return memodict().__getitem__
