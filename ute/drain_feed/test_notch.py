import numpy as np

import notch as N


def test_both_stay_alike_and_inside_the_circle():
    r = np.random.default_rng(0); a = b = np.full(6, .5)
    for _ in range(50): h, k = r.uniform(size=(2, 6)); a, b = N.notch(a, h, k), N.notch(b, h, k)
    assert np.array_equal(a, b) and (np.abs(N.numbers(np.ones(6), a) - 1) <= .1).all()


def test_one_half_alone_says_nothing():
    """Whatever half one side picks, the result is spread evenly by the other's."""
    other = np.random.default_rng(1).uniform(size=100000)
    for mine in (0, .25, .9): assert np.abs(np.histogram(N.notch(.5, mine, other), 10, (0, 1))[0]/1e4 - 1).max() < .05
