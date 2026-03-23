"""
[模板元信息 v1]
模板ID: 09_math_number_theory_pyrival_pyrival_linear_algebra_max_xor
模板名: pyrival__pyrival_linear_algebra_max_xor
所属类别: 09_math_number_theory
来源: pyrival
来源相对路径: vendor/pyrival/linear_algebra/max_xor.py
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
