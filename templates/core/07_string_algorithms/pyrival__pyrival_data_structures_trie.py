"""
[模板元信息 v1]
模板ID: 07_string_algorithms_pyrival_pyrival_data_structures_trie
模板名: pyrival__pyrival_data_structures_trie
所属类别: 07_string_algorithms
来源: pyrival
来源相对路径: vendor/pyrival/data_structures/Trie.py
语言: python
"""

class Trie:
    def __init__(self, *words):
        self.root = dict()
        for word in words:
            self.add(word)

    def add(self, word):
        current_dict = self.root
        for letter in word:
            current_dict = current_dict.setdefault(letter, dict())
        current_dict["_end_"] = True

    def __contains__(self, word):
        current_dict = self.root
        for letter in word:
            if letter not in current_dict:
                return False
            current_dict = current_dict[letter]
        return "_end_" in current_dict

    def __delitem__(self, word):
        current_dict = self.root
        nodes = [current_dict]
        for letter in word:
            current_dict = current_dict[letter]
            nodes.append(current_dict)
        del current_dict["_end_"]
