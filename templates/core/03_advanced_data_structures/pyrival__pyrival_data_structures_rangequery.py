"""
[模板元信息 v1]
模板ID: 03_advanced_data_structures_pyrival_pyrival_data_structures_rangequery
模板名: pyrival__pyrival_data_structures_rangequery
所属类别: 03_advanced_data_structures
来源: pyrival
来源相对路径: vendor/pyrival/data_structures/RangeQuery.py
语言: python
"""

class RangeQuery:
    def __init__(self, data, func=min):
        self.func = func
        self._data = _data = [list(data)]
        i, n = 1, len(_data[0])
        while 2 * i <= n:
            prev = _data[-1]
            _data.append([func(prev[j], prev[j + i]) for j in range(n - 2 * i + 1)])
            i <<= 1

    def query(self, start, stop):
        """func of data[start, stop)"""
        depth = (stop - start).bit_length() - 1
        return self.func(self._data[depth][start], self._data[depth][stop - (1 << depth)])
