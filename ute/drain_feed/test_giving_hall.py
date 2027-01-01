import numpy as np

import giving_hall as H
import rooms as R


def test_the_total_is_kept():
    assert H.run(R.pick(R.settings(), np.arange(6)), settle=20, span=30)["worst"] < 1e-9


def test_tilt_keeps_the_total_and_zero_tilt_changes_nothing():
    s = R.pick(R.settings(), np.arange(6)); a, b = H.run(s, settle=20, span=30), H.run(s, tilt=0., settle=20, span=30)
    assert H.run(s, tilt=.05, settle=20, span=30)["worst"] < 1e-9 and np.array_equal(a["tail"], b["tail"])


def test_bursts_keep_the_total_and_zero_changes_nothing():
    s = R.pick(R.settings(), np.arange(6)); a, b = H.run(s, settle=20, span=30), H.run(s, burst=0., settle=20, span=30)
    assert H.run(s, burst=.3, settle=20, span=30)["worst"] < 1e-9 and np.array_equal(a["tail"], b["tail"])


def test_a_beat_keeps_the_total():
    assert H.run(R.pick(R.settings(), np.arange(6)), burst=.3, beat=True, settle=20, span=30)["worst"] < 1e-9


def test_a_beat_really_takes():
    """The first beat run never took anything: the taking line sat inside the random branch."""
    s = R.pick(R.settings(), np.arange(6)); a, b = H.run(s, settle=20, span=30), H.run(s, burst=.3, beat=True, settle=20, span=30)
    assert not np.array_equal(a["tail"], b["tail"])


def test_self_timed_kicks_keep_the_total_and_happen():
    s = R.pick(R.settings(), np.arange(6)); s["E"] = s["E"].copy(); r = H.run(s, kick=.001, settle=0, span=50)
    assert r["worst"] < 1e-9 and r["kicked"].max() > 0


def test_kick_length_is_used():
    s = R.pick(R.settings(), np.arange(6)); a, b = H.run(s, kick=.001, kick_len=5., settle=0, span=50), H.run(s, kick=.001, kick_len=2., settle=0, span=50)
    assert not np.array_equal(a["kicked"], b["kicked"])


def test_an_overshooting_kick_stops_by_itself_and_keeps_the_total():
    s = R.pick(R.settings(), np.arange(6)); r = H.run(s, kick=.001, over=.5, settle=0, span=50)
    assert r["worst"] < 1e-9 and 0 < r["kicked"].max() < 1
