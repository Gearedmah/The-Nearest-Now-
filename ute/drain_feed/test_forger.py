import numpy as np

import forger as F
import key as K

some = {k: K.B.settings()[k][..., :20] for k in K.MADE_OF}
moving = np.where(F.sing(some, 100).std(0) > .1)[0][:5]  # a key that sits still says nothing
s = {k: v[..., moving] for k, v in some.items()}


def test_a_copy_with_the_right_numbers_hears_what_it_expects():
    H = F.sing(s, 900); assert F.listen(s, H).max() < 1e-3 and F.listen(K.off(s, .05), H).min() > 3e-3


def test_forging_never_sees_the_numbers():
    """From a start 3% off every number, listening alone brings it back."""
    H = F.sing(s, 650); true = np.log(np.array([*s["g"], np.round(s["T"]/F.DT)*F.DT, s["n"], s["E"]]))
    th, e = F.improve(true + .03*np.random.default_rng(0).choice([-1, 1], true.shape), np.arange(5), H, 400, 200, 12)
    assert (np.abs(th - true).max(0) < 1e-3).sum() >= 3
