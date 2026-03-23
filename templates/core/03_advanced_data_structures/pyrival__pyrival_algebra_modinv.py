"""
[模板元信息 v1]
模板ID: 03_advanced_data_structures_pyrival_pyrival_algebra_modinv
模板名: pyrival__pyrival_algebra_modinv
所属类别: 03_advanced_data_structures
来源: pyrival
来源相对路径: vendor/pyrival/algebra/modinv.py
语言: python
"""

def extended_gcd(a, b):
    """returns gcd(a, b), s, r s.t. a * s + b * r == gcd(a, b)"""
    s, old_s = 0, 1
    r, old_r = b, a
    while r:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
    return old_r, old_s, (old_r - old_s * a) // b if b else 0


def modinv(a, m):
    """returns the modular inverse of a w.r.t. to m, works when a and m are coprime"""
    g, x, _ = extended_gcd(a % m, m)
    return x % m if g == 1 else None
