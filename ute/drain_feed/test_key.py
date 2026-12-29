import numpy as np

import beats as B
import key as K

s = {k: B.settings()[k][..., :6] for k in K.MADE_OF}


def test_only_the_heard_corner_reaches_the_lock():
    """Same numbers, different starts: the lock's error shrinks; and it is not zero at first."""
    early, late = K.meet(s, s, warm=0, span=20)[0], K.meet(s, s, warm=600, span=100)[0]; assert (early > 1e-3).all() and (late < early).all()


def test_a_fake_is_exactly_as_wrong_as_it_says():
    assert np.allclose(np.abs(K.off(s, .01)["g"]/s["g"] - 1), .01)


def test_no_nudge_a_recording_is_the_key():
    assert np.array_equal(K.meet(s, s, 0., True, warm=50, span=20)[0], K.meet(s, s, 0., False, warm=50, span=20)[0])
