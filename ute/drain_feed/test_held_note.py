import numpy as np

import held_note as h


def test_carried_difference_matches_a_real_one():
    """The linear part in echo() and late_return() against a direct difference."""
    q = np.random.default_rng(1); e = 1e-6
    for f, x, y, u, w in [
        (h.echo(.2, 1., 6.), *(q.normal(size=(1, 5)) + 1j*q.normal(size=(1, 5)) for _ in range(4))),
        (h.late_return(.2, .1), *(q.normal(size=(2, 5)) for _ in range(4)))]:
        d = (f(x + e*u, y + e*w, u, w)[0] - f(x - e*u, y - e*w, u, w)[0])/(2*e)
        assert np.allclose(d, f(x, y, u, w)[1], rtol=1e-5, atol=1e-6)


def test_late_return_loses_nothing():
    """Swing + store + what is still travelling stays constant."""
    g, k, T, dt = np.array([.2]), np.array([.1]), np.array([3.]), .01
    x = h.run(h.late_return(g, k), np.array([[0.], [4.]]), T, dt, 0, 60, keep=60)[-1].real
    E, R = np.exp(x[:, 0, 0]), x[:, 1, 0]; lag = 300
    moving = np.array([2*.2*np.trapezoid(E[i-lag:i+1], dx=dt) for i in range(lag, len(E), 50)])
    total = E[lag::50] + R[lag::50] + moving
    assert np.ptp(total) < 1e-3*total.mean()


def test_on_time_or_gentle_feed_is_a_steady_loop():
    for n, T in ((8., 0.), (1., 7.5)):
        r = h.run(h.echo(np.array([.45]), np.array([.95]), np.array([n])), np.full((1, 1), .6 + 0j),
                  np.array([T]), .02, 400, 400)
        assert r[4][0] > .1 and r[4][0] - r[3][0] < .01*r[4][0] and r[0][0] < h.CUT
