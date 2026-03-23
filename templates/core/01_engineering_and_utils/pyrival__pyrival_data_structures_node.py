"""
[模板元信息 v1]
模板名: data_structures_node
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `data_structures_node` 模板实现。
语言: python
"""

class Node:
    def __init__(self, value):
        self.value = value
        self.next = None
        self.prev = None

    def __repr__(self):
        if not self:
            return "{}()".format(self.__class__.__name__)
        return "{}({})".format(self.__class__.__name__, self.value)
