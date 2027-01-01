from decimal import Decimal
from fractions import Fraction

def measurement(value):
    if type(value) is int:
        return Fraction(value)
    if type(value) is not Decimal or not value.is_finite():
        raise ValueError
    if value.as_tuple().exponent < -30 or abs(value) > 511:
        raise ValueError
    return Fraction(value)

def judge(answer, gt):
    if type(answer) is not list or len(answer) != len(gt):
        return False
    seen = set()
    for row, (photo, cx, cy, flip, theta) in zip(answer, gt):
        if type(row) is not list or len(row) != 5 or row[0] != photo:
            return False
        if type(row[3]) is not int or row[3] != flip:
            return False
        x, y, a = map(measurement, (row[1], row[2], row[4]))
        if not (0 <= x <= 511 and 0 <= y <= 511 and 0 <= a < 360):
            return False
        if (photo, x, y) in seen:
            return False
        seen.add((photo, x, y))
        delta = abs(a - theta)
        if (x - cx)**2 + (y - cy)**2 > 121 or min(delta, 360 - delta) > 22:
            return False
    return True
