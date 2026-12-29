import numpy as np

import aging as A
from quiet import LONG, answer, questions

V = np.array([.2, .3, .15, 7.3, 6., 15.]); size = A.swing(V)


def test_molding_finds_the_worn_numbers():
    worn = V*(1 + 1e-5*np.array([1, -1, 1, 1, -1, 1])); q = questions(20, 4); lock = A.mold(V, q, answer(worn, q, LONG), size)
    assert np.abs(lock/worn - 1).max() < 1e-8


def test_a_shut_lock_never_molds():
    assert not A.visit(V, V*1.05, size, 3)[0] and A.visit(V, V, size, 3)[0]


def test_molding_never_makes_it_worse():
    q = questions(20, 6); a = answer(V*1.3, q, LONG); e = lambda v: ((answer(v, q, LONG) - a)**2).sum(); assert e(A.mold(V, q, a, size)) <= e(V)
