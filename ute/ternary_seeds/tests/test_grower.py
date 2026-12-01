import copy
import json
from pathlib import Path

import pytest

import grower as G
import machine as M
import trits as T
from canon import HashRng, object_id

SEEDS = Path(__file__).resolve().parents[1] / "seeds"
V1 = json.loads((SEEDS / "triangle_v1.json").read_text())
V2 = json.loads((SEEDS / "triangle_v2.json").read_text())
BAD = json.loads((SEEDS / "triangle_offbyone.json").read_text())
PINNED = 20261201
# Recorded on the first run (results/first_test.json). If the grower's behaviour
# changes, GROWER's version must change too, and this value with it.
V1_PINNED_FINGERPRINT = "a8219b61b5ad531d587ce1a448f80b8fdc51cd13039e1a4e82eaa59627360954"


def test_pinned_fingerprint_is_stable():
    assert G.GROWER == "ute-t-stand-in-grower 0.1"
    assert G.program_id(G.grow(V1, PINNED)) == V1_PINNED_FINGERPRINT


def test_same_inputs_same_program():
    assert G.grow(V1, PINNED) == G.grow(copy.deepcopy(V1), PINNED)


def test_seed_id_is_content():
    assert G.seed_id(V1) == object_id("seed", V1)
    reordered = dict(reversed(list(V1.items())))
    assert G.seed_id(reordered) == G.seed_id(V1)  # key order does not matter
    changed = copy.deepcopy(V1)
    changed["intent"] += " "
    assert G.seed_id(changed) != G.seed_id(V1)


@pytest.mark.parametrize("seed", [V1, V2], ids=["v1", "v2"])
def test_every_variant_passes_its_tests(seed):
    fps = set()
    for rng in range(50):
        program = G.grow(seed, rng)
        assert all(case["ok"] for case in G.run_tests(seed, program)), rng
        fps.add(G.program_id(program))
    assert len(fps) > 25


def test_both_subtraction_forms_occur_and_agree():
    neg_counts = set()
    for rng in range(50):
        program = G.grow(V1, rng)
        ops = [M.decode(T.from_str(w))[0] for a, w in program if a >= 0]
        neg_counts.add(ops.count("NEG"))
    assert neg_counts == {0, 2}


def test_layout_code_from_zero_cells_negative():
    for rng in range(20):
        program = G.grow(V1, rng)
        code = [a for a, w in program if a >= 0]
        cells = [a for a, w in program if a < 0]
        assert code == list(range(len(code)))
        assert len(cells) == 1  # only 'one' is nonzero; zero cells are empty memory
        assert all(M.MEM_LO <= a < 0 for a in cells)


def test_bad_seed_fails_its_own_tests():
    report = G.run_tests(BAD, G.grow(BAD, PINNED))
    assert [c["ok"] for c in report] == [True, False, False]
    assert [c["got"] for c in report] == [[0], [0], [6]]


def _with(**changes):
    s = copy.deepcopy(V1)
    s.update(changes)
    return s


@pytest.mark.parametrize("seed", [
    {k: v for k, v in V1.items() if k != "tests"},
    _with(extra=1),
    _with(cedes="9.9"),
    _with(name=""),
    _with(tests=[]),
    _with(tests=[{"in": [1]}]),
    _with(cells={"bad name": 0}),
    _with(cells={"n": T.max_value() + 1}),
    _with(body=[]),
    _with(body=["FLY away"]),
    _with(body=["LOAD nowhere"]),
    _with(body=["JUMP nowhere"]),
    _with(body=["a: OUT", "a: OUT"]),
    _with(body=["OUT n"]),
    _with(body=["LOAD"]),
    _with(body=["LOAD n extra"]),
    _with(body=["OUT"] * 42),
], ids=lambda s: "case")
def test_bad_seeds_refused(seed):
    with pytest.raises(G.SeedError):
        G.grow(seed, PINNED)


def test_hash_rng():
    a, b = HashRng(7), HashRng(7)
    assert [a.below(10) for _ in range(30)] == [b.below(10) for _ in range(30)]
    s = HashRng(3).sample(range(-40, 0), 40)
    assert sorted(s) == list(range(-40, 0))
    with pytest.raises(TypeError):
        HashRng(1.5)
    with pytest.raises(ValueError):
        HashRng(1).sample([1, 2], 3)
