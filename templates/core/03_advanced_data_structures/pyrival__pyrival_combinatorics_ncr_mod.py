"""
[模板元信息 v1]
模板ID: 03_advanced_data_structures_pyrival_pyrival_combinatorics_ncr_mod
模板名: pyrival__pyrival_combinatorics_ncr_mod
所属类别: 03_advanced_data_structures
来源: pyrival
来源相对路径: vendor/pyrival/combinatorics/nCr_mod.py
语言: python
"""

def make_nCr_mod(max_n=2 * 10**5, mod=10**9 + 7):
    fact, inv_fact = [0] * (max_n + 1), [0] * (max_n + 1)
    fact[0] = 1
    for i in range(max_n):
        fact[i + 1] = fact[i] * (i + 1) % mod

    inv_fact[-1] = pow(fact[-1], mod - 2, mod)
    for i in reversed(range(max_n)):
        inv_fact[i] = inv_fact[i + 1] * (i + 1) % mod

    def nCr_mod(n, r):
        res = 1
        while n or r:
            a, b = n % mod, r % mod
            if a < b:
                return 0
            res = res * fact[a] % mod * inv_fact[b] % mod * inv_fact[a - b] % mod
            n //= mod
            r //= mod
        return res

    return nCr_mod
