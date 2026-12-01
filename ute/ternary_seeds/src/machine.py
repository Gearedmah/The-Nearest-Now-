"""A small Setun-inspired balanced-ternary machine, simulated in software.

Taken from Setun: balanced ternary, words of 18 trits, 81 words of memory.
Not taken from Setun: the instruction set, its encoding and the registers,
which are ours (Setun's real instruction set was not checked).

Memory addresses run from -40 to +40 (4 balanced trits). Programs load from
address 0 upward; data lives at negative addresses. One accumulator (ACC),
one program counter (PC), an input queue and an output list.

Instruction word (least significant trit first):
    trits 0-3   address, -40 .. +40
    trits 4-6   opcode, -13 .. +13
    trits 7-17  reserved, must be 0
An all-zero word is HALT, so running into empty memory stops the machine.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import trits as T

MEM_LO, MEM_HI = -40, 40
ADDR_TRITS, OP_TRITS = 4, 3
STEP_LIMIT = 10_000

OPS = {
    "HALT": 0,
    "LOAD": 1,    # ACC <- M[a]
    "STORE": -1,  # M[a] <- ACC
    "ADD": 2,     # ACC <- ACC + M[a]
    "SUB": -2,    # ACC <- ACC - M[a]
    "MUL": 3,     # ACC <- ACC * M[a]
    "NEG": -3,    # ACC <- -ACC
    "JUMP": 4,    # PC <- a
    "OUT": -4,    # append ACC to the output
    "JP": 5,      # PC <- a if ACC > 0
    "JN": -5,     # PC <- a if ACC < 0
    "JZ": 6,      # PC <- a if ACC = 0
    "IN": -6,     # ACC <- next input
}
OP_NAMES = {v: k for k, v in OPS.items()}
NO_ADDRESS = {"HALT", "NEG", "OUT", "IN"}
MEMORY_OPS = {"LOAD", "STORE", "ADD", "SUB", "MUL"}
JUMP_OPS = {"JUMP", "JP", "JN", "JZ"}


class Fault(Exception):
    def __init__(self, kind: str, detail: str = ""):
        super().__init__(f"{kind}: {detail}" if detail else kind)
        self.kind = kind


def encode(op: str, addr: int = 0) -> tuple:
    if op not in OPS:
        raise ValueError(f"unknown instruction {op!r}")
    if op in NO_ADDRESS and addr != 0:
        raise ValueError(f"{op} takes no address")
    if not MEM_LO <= addr <= MEM_HI:
        raise ValueError(f"address {addr} outside {MEM_LO}..{MEM_HI}")
    word = T.to_trits(addr, ADDR_TRITS) + T.to_trits(OPS[op], OP_TRITS)
    return word + T.zero(T.WIDTH - len(word))


def decode(word) -> tuple[str, int]:
    T.check_word(word, T.WIDTH)
    if any(word[ADDR_TRITS + OP_TRITS:]):
        raise Fault("malformed", "reserved trits are not zero")
    addr = T.from_trits(word[:ADDR_TRITS])
    code = T.from_trits(word[ADDR_TRITS:ADDR_TRITS + OP_TRITS])
    if code not in OP_NAMES:
        raise Fault("unknown-op", f"opcode {code}")
    op = OP_NAMES[code]
    if op in NO_ADDRESS and addr != 0:
        raise Fault("malformed", f"{op} with address {addr}")
    return op, addr


@dataclass
class Result:
    status: str                      # "halted" or a fault kind
    outputs: list = field(default_factory=list)
    steps: int = 0
    acc: int = 0

    @property
    def ok(self) -> bool:
        return self.status == "halted"


class Machine:
    def __init__(self, image: dict, inputs=(), step_limit: int = STEP_LIMIT):
        self.mem = {a: T.zero() for a in range(MEM_LO, MEM_HI + 1)}
        for addr, word in image.items():
            if not MEM_LO <= addr <= MEM_HI:
                raise ValueError(f"image address {addr} outside memory")
            T.check_word(word, T.WIDTH)
            self.mem[addr] = word
        self.acc = T.zero()
        self.pc = 0
        self.inputs = list(inputs)
        self.outputs: list[int] = []
        self.steps = 0
        self.step_limit = step_limit
        self.halted = False

    def step(self) -> None:
        if self.steps >= self.step_limit:
            raise Fault("step-limit", f"{self.step_limit} steps")
        if not MEM_LO <= self.pc <= MEM_HI:
            raise Fault("pc-range", f"PC {self.pc}")
        op, a = decode(self.mem[self.pc])
        self.steps += 1
        nxt = self.pc + 1
        if op == "HALT":
            self.halted = True
            return
        if op == "LOAD":
            self.acc = self.mem[a]
        elif op == "STORE":
            self.mem[a] = self.acc
        elif op in ("ADD", "SUB"):
            other = self.mem[a] if op == "ADD" else T.neg(self.mem[a])
            word, carry = T.add(self.acc, other)
            if carry:
                raise Fault("overflow", op)
            self.acc = word
        elif op == "MUL":
            low, high = T.mul(self.acc, self.mem[a])
            if any(high):
                raise Fault("overflow", op)
            self.acc = low
        elif op == "NEG":
            self.acc = T.neg(self.acc)
        elif op == "OUT":
            self.outputs.append(T.from_trits(self.acc))
        elif op == "IN":
            if not self.inputs:
                raise Fault("input-empty")
            value = self.inputs.pop(0)
            try:
                self.acc = T.to_trits(value)
            except OverflowError:
                raise Fault("overflow", "input") from None
        elif op == "JUMP":
            nxt = a
        elif op == "JP":
            nxt = a if T.sign(self.acc) > 0 else nxt
        elif op == "JN":
            nxt = a if T.sign(self.acc) < 0 else nxt
        elif op == "JZ":
            nxt = a if T.sign(self.acc) == 0 else nxt
        self.pc = nxt

    def run(self) -> Result:
        try:
            while not self.halted:
                self.step()
            status = "halted"
        except Fault as f:
            status = f.kind
        return Result(status, list(self.outputs), self.steps, T.from_trits(self.acc))


def run_image(image: dict, inputs=(), step_limit: int = STEP_LIMIT) -> Result:
    return Machine(image, inputs, step_limit).run()
