#!/usr/bin/env python3
"""Key and lock notch each other, half each, only when it opens. See NOTCH_PREDICTIONS.md.

    python3 notch.py       # about two minutes on 4 cores, needs gcc; writes notch.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import key as K
from aging import ASK, swing
from held_note import HERE
from quiet import DOOR, LONG, answer, forge, questions

WIDE = .1


def numbers(born, turn): return born*(1 + WIDE*(2*turn - 1))


def notch(turn, half_a, half_b): return (turn + half_a + half_b) % 1


def fits(lock, copy, seed):
    q = questions(ASK, seed); return bool((np.abs(answer(copy, q, LONG) - answer(lock, q, LONG)) < DOOR*swing(lock)).all())


def job(a):
    j, born = a; r = np.random.default_rng(300 + j); lock = key = np.full(6, .5); new = swing(born); dull = opened = 0
    for i in range(100):
        if fits(numbers(born, lock), numbers(born, key), [j, i]):
            opened += 1; a, b = r.uniform(size=(2, 6)); lock, key = notch(lock, a, b), notch(key, a, b)
        dull += swing(numbers(born, lock)) < new/5
    old = numbers(born, lock); lock = notch(lock, *r.uniform(size=(2, 6))); now = numbers(born, lock)   # the one use the thief misses
    q = questions(ASK, [j, 1000]); start = np.log(np.vstack([old[None], numbers(born, r.uniform(size=(23, 6)))])); back = forge(q, answer(now, q, LONG), LONG, start)
    return dict(owner=opened == 100 and fits(numbers(born, lock), now, [j, 1001]), stale_copy=fits(now, old, [j, 1002]), thief=fits(now, back, [j, 1003]), dull=int(dull))


def main():
    S = K.B.settings()
    with ProcessPoolExecutor(4) as ex:
        moves, new = (np.concatenate(v) for v in zip(*ex.map(K.moves_and_new, np.array_split(np.arange(K.B.N), 4)))); keys = np.where(moves & new)[0][:24]
        got = list(ex.map(job, [(j, np.array([*S["g"][:, i], S["T"][i], S["n"][i], S["E"][i]])) for j, i in enumerate(keys)]))
    out = dict(owner_opens=sum(r["owner"] for r in got), stale_copy_opens=sum(r["stale_copy"] for r in got), thief_opens=sum(r["thief"] for r in got),
               dull_of_2400=sum(r["dull"] for r in got), dull_by_key=[r["dull"] for r in got])
    out["verdict"] = {"1_owner_in_step": out["owner_opens"] == 24, "2_one_use_ends_a_copy": out["stale_copy_opens"] <= 2, "3_thief_falls_behind": out["thief_opens"] <= 6, "4_stays_sharp": out["dull_of_2400"] <= 120}
    (HERE/"notch.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out))


if __name__ == "__main__":
    main()
