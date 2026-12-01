"""The first test itself: expectations E-1 to E-8, end to end."""

import pytest

import first_test

KEYS = ["E-1", "E-2", "E-3", "E-4", "E-5", "E-6", "E-7", "E-8"]


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    return first_test.run(tmp_path_factory.mktemp("first_test"))


@pytest.mark.parametrize("key", KEYS)
def test_expectation(result, key):
    assert result[key]["pass"], result[key]


def test_same_fingerprint_three_ways(result):
    fps = result["E-1"]["fingerprints"]
    assert len(fps) == 3 and len(set(fps)) == 1
    assert result["E-4"]["v1_regrown_fingerprint"] == fps[0]


def test_main_store_sound(result):
    assert result["main_store_fsck"] == []
    assert result["all_pass"]
