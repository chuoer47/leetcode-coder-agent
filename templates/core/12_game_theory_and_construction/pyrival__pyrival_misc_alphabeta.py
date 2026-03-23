"""
[模板元信息 v1]
模板ID: 12_game_theory_and_construction_pyrival_pyrival_misc_alphabeta
模板名: pyrival__pyrival_misc_alphabeta
所属类别: 12_game_theory_and_construction
来源: pyrival
来源相对路径: vendor/pyrival/misc/alphabeta.py
语言: python
"""

class AlphaBetaNode:
    def __init__(self, value=None, children=None):
        self.value = value
        self.children = children


def alphabeta(node, depth, alpha=float("-inf"), beta=float("+inf"), maximizingPlayer=True):
    if (depth == 0) or (node.children is None):
        return node.value
    if maximizingPlayer:
        value = float("-inf")
        for child in node.children:
            value = max(value, alphabeta(child, depth - 1, alpha, beta, False))
            alpha = max(alpha, value)
            if alpha >= beta:
                break
        return value
    else:
        value = float("+inf")
        for child in node.children:
            value = min(value, alphabeta(child, depth - 1, alpha, beta, True))
            beta = min(beta, value)
            if alpha >= beta:
                break
        return value
