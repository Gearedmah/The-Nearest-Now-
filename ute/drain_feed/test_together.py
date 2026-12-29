import numpy as np
import pytest

import together as G

q = np.random.default_rng(5); s = G.settings()


@pytest.mark.parametrize("out", ["", "hump", "gate", "passing"])
def test_carried_difference_matches_a_real_one(out):
    x, y, u, v = (q.uniform(.1, 3, (4, G.N)) for _ in range(4)); e = 1e-6; f = G.rule(s, out); z = 0*x
    d = (f(x + e*u, y + e*v, z, z, z, z)[0] - f(x - e*u, y - e*v, z, z, z, z)[0])/(2*e)
    assert np.allclose(d, f(x, y, z, u, v, z)[1], rtol=1e-4, atol=1e-5)


def test_what_leaves_one_place_arrives_in_another():
    x, y = q.uniform(.1, 3, (2, 4, G.N)); z = 0*x
    assert np.abs(G.rule(s)(x, y, z, z, z, z)[0].sum(0)).max() < 1e-12
    assert (G.rule(s, "passing")(x, y, z, z, z, z)[0].sum(0) < 0).all()
