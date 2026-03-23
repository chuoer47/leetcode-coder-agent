"""
[模板元信息 v1]
模板名: linear_algebra_max_xor
所属类别: 09_math_number_theory
说明: 用于数学与数论相关题目的 `linear_algebra_max_xor` 模板实现。
语言: python
"""

def max_xor(A):
    """
    Input:
    List A of non-negative integers
    Output:
    I such that xor(A[i] for i in I) is maximized
    """
    base = []
    how = {}
    reduced_base = {}
     
    for i in range(len(A)):
        a = A[i]
        tmp = 0
        while a:
            b = a.bit_length() - 1
            if b in reduced_base:
                a ^= reduced_base[b]
                tmp ^= how[b]
            else:
                reduced_base[b] = a
                how[b] = tmp | (1 << len(base))
                base.append(i)
                break
    x = 0
    tmp = 0
    for j in sorted(reduced_base, reverse = True):
        if not x & (1 << j):
            x ^= reduced_base[j]
            tmp ^= how[j]
    I = [base[j] for j in range(len(base)) if tmp & (1 << j)]
    return I
