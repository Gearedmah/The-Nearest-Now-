import numpy as np

import quiet as Q

V = np.array([.2, .3, .15, 7.3, 6., 15.])


def slow(v, x, time, h=.1):
    X = [np.array(x, float)]; L = v[3]/h
    def ago(i): a = i - int(L); r = L - int(L); return (1 - r)*X[max(a, 0)] + r*X[max(a - 1, 0)]
    f = lambda x, o: (1 - x.sum()/v[5])*o[[2, 0, 1]]/(1 + o[[2, 0, 1]]**v[4]) - v[:3]*x
    for i in range(round(time/h)): k = f(X[i], ago(i)); X.append(X[i] + h*k); X[-1] = X[i] + h/2*(k + f(X[i + 1], ago(i + 1)))
    return X[-1][0]


def test_fast_and_slow_agree():
    q = Q.questions(3, 0); assert np.allclose(Q.answer(V, q, 30), [slow(V, x, 30) for x in q], atol=1e-9)


def test_forger_finishes_a_close_start_on_a_short_run():
    q = Q.questions(16, 5); copy = Q.forge(q, Q.answer(V, q, 50), 50, np.log(V)[None] + .01); assert np.allclose(copy, V, rtol=1e-3) and Q.opens(copy, V, 50, 9)


def test_a_wrong_key_stays_out(): assert Q.opens(V, V, 50, 3) and not Q.opens(V*1.1, V, 50, 3)
