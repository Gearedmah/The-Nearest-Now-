import pytest

import machine as M
import trits as T


def prog(lines, data=None):
    """lines: list of (op, addr); data: {addr: value}."""
    image = {i: M.encode(op, a) for i, (op, a) in enumerate(lines)}
    for addr, value in (data or {}).items():
        image[addr] = T.to_trits(value)
    return image


def test_encode_decode_every_instruction_and_address():
    for op in M.OPS:
        addrs = [0] if op in M.NO_ADDRESS else range(M.MEM_LO, M.MEM_HI + 1)
        for a in addrs:
            assert M.decode(M.encode(op, a)) == (op, a)


def test_halt_is_the_zero_word():
    assert M.encode("HALT") == T.zero()
    assert M.run_image({}).status == "halted"


def test_encode_refuses_bad_input():
    with pytest.raises(ValueError):
        M.encode("NOPE")
    with pytest.raises(ValueError):
        M.encode("OUT", 3)
    with pytest.raises(ValueError):
        M.encode("LOAD", 41)


def test_load_add_out():
    r = M.run_image(prog([("LOAD", -1), ("ADD", -2), ("OUT", 0)], {-1: 7, -2: -12}))
    assert r.ok and r.outputs == [-5]


def test_sub_mul_neg_store():
    lines = [("LOAD", -1), ("SUB", -2), ("STORE", -3), ("MUL", -3), ("NEG", 0), ("OUT", 0), ("LOAD", -3), ("OUT", 0)]
    r = M.run_image(prog(lines, {-1: 10, -2: 3}))
    assert r.outputs == [-49, 7]


def test_in_reads_queue_in_order():
    r = M.run_image(prog([("IN", 0), ("OUT", 0), ("IN", 0), ("OUT", 0)]), [5, -6])
    assert r.outputs == [5, -6]


@pytest.mark.parametrize("value,taken", [(-2, "JN"), (0, "JZ"), (3, "JP")])
def test_three_way_branches(value, taken):
    # at 1..3 the three conditional jumps; each jumps to its own OUT block
    lines = [("LOAD", -1), ("JN", 10), ("JZ", 20), ("JP", 30)]
    image = prog(lines, {-1: value, -2: -100, -3: 0, -4: 100})
    for start, cell in ((10, -2), (20, -3), (30, -4)):
        image[start] = M.encode("LOAD", cell)
        image[start + 1] = M.encode("OUT")
    r = M.run_image(image)
    expected = {"JN": -100, "JZ": 0, "JP": 100}[taken]
    assert r.ok and r.outputs == [expected]


def test_jump():
    image = prog([("JUMP", 5)])
    image[5] = M.encode("LOAD", -1)
    image[6] = M.encode("OUT")
    image[-1] = T.to_trits(9)
    assert M.run_image(image).outputs == [9]


def test_fault_unknown_op():
    word = T.to_trits(0, 4) + T.to_trits(13, 3) + T.zero(11)
    assert M.run_image({0: word}).status == "unknown-op"


def test_fault_malformed_reserved_trits():
    word = M.encode("OUT")[:17] + (1,)
    assert M.run_image({0: word}).status == "malformed"


def test_fault_malformed_address_on_no_address_op():
    word = T.to_trits(5, 4) + T.to_trits(M.OPS["NEG"], 3) + T.zero(11)
    assert M.run_image({0: word}).status == "malformed"


@pytest.mark.parametrize("op,a,b", [("ADD", T.max_value(), 1), ("SUB", -T.max_value(), 1), ("MUL", 20000, 20000)])
def test_fault_overflow(op, a, b):
    r = M.run_image(prog([("LOAD", -1), (op, -2), ("OUT", 0)], {-1: a, -2: b}))
    assert r.status == "overflow" and r.outputs == [] and r.acc == a


def test_fault_overflow_on_input():
    assert M.run_image(prog([("IN", 0)]), [T.max_value() + 1]).status == "overflow"


def test_fault_input_empty():
    assert M.run_image(prog([("IN", 0)])).status == "input-empty"


def test_fault_step_limit():
    r = M.run_image(prog([("JUMP", 0)]), step_limit=50)
    assert r.status == "step-limit" and r.steps == 50


def test_fault_pc_runs_off_memory():
    image = {a: M.encode("NEG") for a in range(0, M.MEM_HI + 1)}
    r = M.run_image(image)
    assert r.status == "pc-range" and r.steps == M.MEM_HI + 1


def test_image_outside_memory_refused():
    with pytest.raises(ValueError):
        M.Machine({41: T.zero()})
