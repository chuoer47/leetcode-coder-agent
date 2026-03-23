"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_data_structures_node
模板名: pyrival__pyrival_data_structures_node
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/data_structures/Node.py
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
