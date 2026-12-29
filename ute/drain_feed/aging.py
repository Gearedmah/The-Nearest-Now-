#!/usr/bin/env python3
"""A lock that wears together with its key, and three ways to trick it. See AGING_PREDICTIONS.md.

    python3 aging.py       # a few minutes on 4 cores, needs gcc; writes aging.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import key as K
from held_note import HERE
from quiet import DOOR, LONG, answer, questions

ASK, TRIES = 20, 3


def swing(v): return answer(v, questions(300, 1), LONG).std()


def visit(lock, copy, size, seed):
    """Up to three sets of 20 new questions. Returns whether it opened, and that set with the copy's answers."""
    for t in range(TRIES):
        q = questions(ASK, [*np.atleast_1d(seed), t]); a = answer(copy, q, LONG)
        if (np.abs(a - answer(lock, q, LONG)) < DOOR*size).all(): return True, q, a
    return False, q, a


def mold(v, q, a, size, steps=2):
    """Reshape numbers v to fit the answers a: keep the best of the start and two straight-line corrections."""
    best, err, th = v, np.inf, np.log(v)
    for _ in range(steps + 1):
        rep = np.repeat(th[None], 7, 0); rep[np.arange(1, 7), np.arange(6)] += 1e-7
        o = answer(np.repeat(np.exp(rep), len(q), 0), np.tile(q, (7, 1)), LONG).reshape(7, -1)/size; e = o[0] - a/size; now = np.sqrt((e**2).mean())
        if now < err: best, err = np.exp(th), now
        th = th - np.clip(np.linalg.lstsq((o[1:] - o[0]).T/1e-7, e, rcond=1e-9)[0], -.01, .01)
    return best


def life(v, wear, visits, seed, every=3):
    """One key and its lock over many visits. The key loses or gains a little at each, always the same way."""
    r = np.random.default_rng(seed); way = r.choice([-1, 1], 6); size = swing(v); key, lock, stolen, thief = v.copy(), v.copy(), v.copy(), v.copy(); log = []
    for i in range(visits):
        key = key*(1 + way*r.uniform(0, 2*wear, 6)); ok, q, a = visit(lock, key, size, [seed, i])
        if ok:
            lock = mold(lock, q, a, size)
            if i % every == every - 1: thief = mold(thief, q, a, size)
        log.append(ok)
    end = lambda lk, c, n: visit(lk, c, size, [seed, visits + n])[0]
    return dict(opened=int(sum(log)), molding=end(lock, key, 1), rigid=end(v, key, 2), stolen=end(lock, stolen, 3), listening_thief=end(lock, thief, 4), key_moved=float(np.abs(key/v - 1).max()), lock_off=float(np.abs(lock/key - 1).max()))


def drag(v, target, visits, seed):
    """Someone who holds a copy walks the lock to another key, as fast as the door lets them."""
    size = swing(v); lock, here, step, far = v.copy(), 0., 1e-3, np.log(target/v); owner_out = None
    for i in range(visits):
        goal = min(1., here + step); copy = v*np.exp(goal*far); ok, q, a = visit(lock, copy, size, [seed, i])
        if ok: lock, here, step = mold(lock, q, a, size), goal, step*1.5
        else: step /= 3
        if owner_out is None and not visit(lock, v, size, [seed, i, 7])[0]: owner_out = i + 1
        if here >= 1: break
    return dict(got=here, visits=i + 1, target_opens=visit(lock, target, size, [seed, 10**6])[0], owner_out=owner_out)


def job(a):
    how, j, v = a
    if how == "life": return life(v, 3e-6, 100, 500 + j)
    return drag(v, v*(1 + .01*np.random.default_rng(700 + j).choice([-1, 1], 6)), 120, 900 + j)


def main():
    S = K.B.settings()
    with ProcessPoolExecutor(4) as ex:
        moves, new = (np.concatenate(v) for v in zip(*ex.map(K.moves_and_new, np.array_split(np.arange(K.B.N), 4)))); keys = np.where(moves & new)[0][:24]
        V = [np.array([*S["g"][:, i], S["T"][i], S["n"][i], S["E"][i]]) for i in keys]; got = list(ex.map(job, [(h, j, V[j]) for h in ("life", "drag") for j in range(24)]))
    L, D = got[:24], got[24:]; alive = [r for r in L if r["molding"]]; A = len(alive); c = lambda k, R: sum(r[k] for r in R)
    quick = sum(r["owner_out"] is not None and r["owner_out"] <= 20 for r in D)
    out = dict(rigid_opens=c("rigid", L), molding_opens=A, opened_every_visit=sum(r["opened"] == 100 for r in L), never_got_going=sum(r["opened"] <= 5 for r in L),
               stolen_copy_opens_of_those=c("stolen", alive), listening_thief_opens_of_those=c("listening_thief", alive), key_moved_middle=float(np.median([r["key_moved"] for r in L])),
               drag_owner_out_within_20=quick, drag_owner_out_visits=[r["owner_out"] for r in D], drag_reached_other_key=sum(r["target_opens"] for r in D), drag_how_far=[round(r["got"], 3) for r in D], opened=[r["opened"] for r in L])
    out["verdict"] = {"1_rigid_fails": out["rigid_opens"] <= 10, "2_molding_works": A >= 16, "3_stolen_goes_stale": c("stolen", alive) <= A/4, "4_thief_keeps_up": c("listening_thief", alive) >= .75*max(A, 1), "5_drag_shuts_owner_out": quick >= 20}
    (HERE/"aging.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out.items(): print(k, json.dumps(v))


if __name__ == "__main__":
    main()
