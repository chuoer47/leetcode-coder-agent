"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_data_structures_bitarray
模板名: pyrival__pyrival_data_structures_bitarray
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/data_structures/BitArray.py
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
