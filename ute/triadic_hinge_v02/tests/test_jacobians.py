"""Exact tangent maps against finite differences, and two Lyapunov methods against each other."""
import numpy as np
import pytest

import models as M
import novelty as NV
from rotations import E_AB, E_H, random_states

X = random_states(6, 21)


@pytest.mark.parametrize("axis", [E_AB, E_H, np.array([0.2, -0.5, 0.9])])
@pytest.mark.parametrize("theta,kappa", [(np.pi / 2, 6.0), (0.3, 2.0), (2.5, 11.0)])
def test_kicked_tangent_vs_fd(axis, theta, kappa):
    k = M.Kicked(theta, kappa, axis=axis)
    for x in X:
        J = k.jacobian(x)
        Jf = M.matrix_of_step(lambda y: k.step(y), x)
        assert np.abs(J - Jf).max() < 1e-7


def test_kicked_shear_keeps_volume_and_quantized_is_rigid():
    k = M.Kicked(np.pi / 2, 6.0, axis=E_AB)
    q = M.Kicked(np.pi / 2, 6.0, axis=E_AB, levels=8)
    for x in X:
        assert abs(np.linalg.det(k.jacobian(x)) - 1) < 1e-12
        Jq = q.jacobian(x)
        assert np.abs(Jq.T @ Jq - np.eye(3)).max() < 1e-13


@pytest.mark.parametrize("make,dim", [(lambda: M.TiltCoupled(1.0, 6.0), 3),
                                      (lambda: M.RateModulated(1.0, 0.5), 3),
                                      (lambda: M.Memory(1.0, 1.5, 2.0), 6)])
def test_flow_jacobians(make, dim):
    m = make()
    rng = np.random.default_rng(3)
    for x in X:
        z = x if dim == 3 else np.r_[x, 0.4 * rng.normal(size=3)]
        J = m.jac(z)
        assert np.abs(J - M.matrix_of_step(m.rhs, z)).max() < 1e-7
        V = rng.normal(size=(2, dim))
        JV = m.jvp_batch(np.array([z, z]), V)
        assert np.abs(JV - V @ J.T).max() < 1e-12


def test_two_lyapunov_methods_agree_on_kicked_observer():
    k = M.Kicked(np.pi / 2, 6.0, axis=E_AB)
    lam_t, _ = NV.lyap_tangent(k.tangent, X[:3], 6000, transient=300, seed=5)
    lam_w = [NV.lyap_twin(k.step, x, 6000, transient=300, seed=6) for x in X[:3]]
    assert np.all(lam_t > 0.5)
    assert np.allclose(lam_t, lam_w, rtol=0.1)


def test_rigid_maps_have_zero_exponent():
    q = M.Kicked(np.pi / 2, 6.0, axis=E_AB, levels=8)
    lam, _ = NV.lyap_tangent(q.tangent, X, 3000, transient=100, seed=7)
    assert np.abs(lam).max() < 1e-12
