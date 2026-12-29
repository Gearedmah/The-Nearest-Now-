import numpy as np

import swap as W


def stepped(c, tug, share, at, swap, passed, hits, dt=2e-5):
    """The same story in tiny steps: p is the push left (sign = direction), u the energy stored by the tug."""
    e = [share, 1 - share]; p = [e[i] - 2*e[i]*at[i] for i in (0, 1)]; u = [e[i] - abs(p[i]) for i in (0, 1)]; side = [0, 1]; order = []
    while len(order) < hits:
        for i in (0, 1): p[i] -= tug[side[i]]*dt
        for i in (0, 1):
            if p[i] <= -e[i]:
                pay = c*e[i]; j = 1 - i; e[i] -= pay; p[i] = e[i]; order.append(i)
                if passed: e[j] += pay; p[j] += pay if p[j] > 0 else -pay
                if swap: side = [1 - side[0], 1 - side[1]]
    return order[:hits], e


def test_exact_and_stepped_agree():
    for s in W.settings()[:4]:
        for swap in (True, False):
            for passed in (True, False):
                n, order, _, _ = W.life(**s, swap=swap, passed=passed, cap=12)
                assert stepped(**s, swap=swap, passed=passed, hits=n)[0] == order


def test_alike_sides_make_a_trade_look_like_a_reflection():
    s = W.settings()[0] | dict(tug=(1., 1.)); assert W.life(**s, swap=True)[:2] == W.life(**s, swap=False)[:2]


def test_repeat_finder():
    assert W.repeats([0, 1, 1]*500) == 3 and W.repeats(np.random.default_rng(0).integers(0, 2, 5000)) == 0
    assert W.repeats([int((k + 1)*.618034 % 1 < .618034) for k in range(5000)]) == 0
