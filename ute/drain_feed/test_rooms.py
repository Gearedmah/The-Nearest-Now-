import numpy as np

import rooms as R

S = R.pick(R.settings(), np.arange(6)); short = dict(settle=20, span=30)


def test_the_total_is_kept_every_way():
    for kw in (dict(door="open"), dict(door="pressure", hall=True), dict(door="pressure", cheat="in_kind"), dict(door="random", share=np.full(6, .5))):
        assert R.run(S, **kw, **short)["worst"] < 1e-9


def test_a_shut_door_lets_nothing_through():
    assert (R.run(S, "shut", **short)["even"] > .4).all()


def test_answering_in_kind_gives_back_what_was_taken():
    s = dict(S, cheat=np.full(6, .2)); assert abs(R.run(s, "shut", cheat="in_kind", **short)["lead"].mean()) < abs(R.run(s, "shut", cheat="none", **short)["lead"].mean())
