"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_combinatorics_partitions
模板名: pyrival__pyrival_combinatorics_partitions
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/combinatorics/partitions.py
语言: python
"""

def memoize(f):
    """memoization decorator for a function taking one or more arguments"""
    class memodict(dict):
        def __getitem__(self, *key):
            return dict.__getitem__(self, key)

        def __missing__(self, key):
            ret = self[key] = f(*key)
            return ret

    return memodict().__getitem__


@memoize
def partition(n, k):
    if n < 0:
        return 0
    if n == 0:
        return 1
    if k < 1:
        return 0
    if n == 1:
        return 1
    return partition(n, k - 1) + partition(n - k, k)
