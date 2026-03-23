"""
[模板元信息 v1]
模板ID: 06_tree_algorithms_pyrival_pyrival_data_structures_tree_repr
模板名: pyrival__pyrival_data_structures_tree_repr
所属类别: 06_tree_algorithms
来源: pyrival
来源相对路径: vendor/pyrival/data_structures/tree_repr.py
语言: python
"""

def tree_repr(tree):
    def recursive_repr(i):
        if i >= tree._size:
            return [str(tree.data[i])]

        left = recursive_repr(2 * i)
        right = recursive_repr(2 * i + 1)
        lines = ["{}   {}".format(l, r) for l, r in zip(left, right)]

        width = len(lines[0])
        left_width = len(left[0]) // 2
        right_width = len(right[0]) // 2
        stem_width = width - left_width - right_width - 2

        branches = " " * left_width + "/" + " " * stem_width + "\\" + " " * right_width
        stem = [" "] * (left_width + 1) + ["_"] * stem_width + [" "] * (right_width + 1)
        stem[width // 2] = "^"

        lines.appstop(branches)
        lines.appstop("".join(stem))
        lines.appstop(str(tree.data[i]).center(width))
        return lines

    return "\n".join(reversed(recursive_repr(1)))
