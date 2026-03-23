"""
[模板元信息 v1]
模板名: data_structures_bitarray
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `data_structures_bitarray` 模板实现。
语言: python
"""

class BitArray:
    """implements bitarray using bytearray"""
    def __init__(self, size):
        self.bytes = bytearray((size >> 3) + 1)

    def __getitem__(self, index):
        return (self.bytes[index >> 3] >> (index & 7)) & 1

    def __setitem__(self, index, value):
        if value:
            self.bytes[index >> 3] |= 1 << (index & 7)
        else:
            self.bytes[index >> 3] &= ~(1 << (index & 7))
