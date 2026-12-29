import numpy as np

import fourth as F

q = np.random.default_rng(0)


def smooth(k, n=4000):
    return np.array([np.convolve(q.normal(size=n + 40), np.ones(20)/4, "same")[20:-20] for _ in range(k)]).T


def test_left_over_knows_known_from_unknown():
    x = smooth(3)
    assert F.left_over(x, (x[:, :1]*x[:, 1:2] + x[:, 2:])) < .02
    assert F.left_over(x, smooth(1)) > .8


def test_shared_motion_is_found_and_not_invented():
    apart = smooth(4); one = smooth(1); together = np.column_stack([one + .3*smooth(1) for _ in range(4)])
    assert not F.test1(apart, 10)["m1"] and F.test1(together, 10)["m1"]


def test_a_memory_passes_and_a_summary_does_not():
    c = smooth(3); summary = c.mean(1, keepdims=True); memory = np.roll(summary, 30, 0)
    assert not F.test2(np.column_stack([c, summary]), 10)["m1"]
    assert F.test2(np.column_stack([c, memory]), 10)["m1"]


def test_recorder_keeps_the_true_line():
    f = F.t.rule(F.t.MAIN, np.full((3, 1), .2), np.full(1, 6.), np.full(1, .3)); keep = []
    g = F.recorded(f, keep); x = np.zeros((4, 1))
    for i in range(25100): g(x + i, x, x, x, x, x); g(x - 1, x, x, x, x, x)
    assert [k[0, 0] for k in keep] == [25000, 25025, 25050, 25075]
