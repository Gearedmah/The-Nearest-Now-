import numpy as np
import pytest

import run


@pytest.fixture(scope="module")
def r():
    return run.simple_cases()


def test_drain_only_dies_at_the_predicted_rate(r):
    assert r["2_drain_only_swing_end"] == pytest.approx(r["2_expected"], rel=1e-6)


def test_steady_feed_goes_still_but_not_to_zero(r):
    assert r["3_steady_feed_speed_end"] < 1e-6 < 1 < r["3_rest_point_size"]


def test_answering_feed_and_closed_cycle_keep_swinging(r):
    a, b = r["4_loop_sizes_two_starts"]
    assert a == pytest.approx(b) and a > 1 and r["5_swing_end"] > 1
    assert r["5_total_drift"] < 1e-6 and max(r["4_repeat_error"], r["5_repeat_error"]) < 1e-6


def test_outside_beat_wins(r):
    assert r["6_repeats_with_beat_error"] < 1e-6 and r["6_two_starts_apart_at_end"] < 1e-6


def test_steering_does_no_work():
    """Only drain and feed may change the size; turning must not."""
    q = np.random.default_rng(0)
    A = q.normal(size=(3, 3)); M = A + A.T; x = q.normal(size=3)
    assert abs(x @ np.cross(run.AX + M @ x, x)) < 1e-12
