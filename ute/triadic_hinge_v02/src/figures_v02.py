"""Figures for v0.2, from results/*.json plus a few cheap recomputations.

    python3 src/figures_v02.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import carrier as CR  # noqa: E402
import models as M  # noqa: E402
import novelty as NV  # noqa: E402
from rotations import E_AB, E_H, SQRT3, random_states  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "results" / "figures"
SEED = 20261129
# validated categorical slots, fixed order (light mode)
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
CLASS_COLOR = {"GENERATED": BLUE, "IMPORTED": ORANGE, "RHYME": AQUA, "REPEAT": YELLOW}
plt.rcParams.update({
    "figure.dpi": 150, "savefig.dpi": 150, "font.size": 9, "axes.titlesize": 10,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 2.0, "lines.markersize": 6,
    "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white", "text.color": INK,
})


def load(name):
    return json.loads((RES / f"{name}.json").read_text())


def fig_carrier():
    c = load("carrier")
    x0 = random_states(1, SEED + 7)[0]
    bits = np.array(c["fm"]["bits"])
    t, X, Xm = CR.fm_transmit(x0, bits)
    ph = CR.phase_about_carrier(X, x0)
    dev = ph - SQRT3 * 1.0 * t
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw={"width_ratios": [1.6, 1]})
    a = ax[0]
    a.plot(t, dev, color=BLUE)
    a.plot([0, t[-1]], [0, 0], color=ORANGE)
    a.text(t[-1] * 0.99, dev[-1], "externally timed record:\nthe 64-bit message", color=INK, ha="right",
           va="bottom" if dev[-1] > 0 else "top", fontsize=8)
    a.text(t[-1] * 0.99, 0.12, "carrier-timed record: the same for every message", color=INK, fontsize=8,
           va="bottom", ha="right")
    a.set_xlabel("τ (external clock)")
    a.set_ylabel("phase ahead of the plain carrier (rad)")
    a.set_title("A message rides on the carrier; every state stays on v0.1's circle")
    b = ax[1]
    names = ["v0.1 carrier", "O2s rate depends on state", "O3k kicked observer"]
    vals = [c["v01"]["rms_residual_rel"], c["O2s"]["rms_residual_rel"], c["O3k_ab"]["rms_residual_rel"]]
    y = np.arange(len(names))[::-1]
    b.barh(y, vals, color=BLUE, height=0.5)
    b.set_xscale("log")
    b.set_yticks(y, names)
    for yi, v in zip(y, vals):
        b.text(v * 1.4, yi, f"{v:.1e}", va="center", fontsize=8, color=INK)
    b.set_xlim(1e-14, 30)
    b.set_xlabel("one-step residual after removing the fitted carrier")
    b.set_title("Modulation is not information")
    b.text(2e-12, y[1] - 0.42, "O2s: large residual, still periodic", fontsize=7.5, color=INK2)
    fig.tight_layout()
    fig.savefig(FIG / "v02_carrier_information.png")
    plt.close(fig)


def fig_classes():
    mp, fl, me = load("maps"), load("flows"), load("memory")
    best = max(me["pairs"], key=lambda r: max(r["lyap_twin_per_tau"]))
    rows = [
        ("O0 v0.1 control", mp["O0_v01"]["lyap_tangent"], mp["O0_v01"]["lz_rate"], mp["O0_v01"]["class"]),
        ("O1 recorder, 2π/5", mp["O1_rational"]["lyap_tangent"], mp["O1_rational"]["lz_rate"], mp["O1_rational"]["class"]),
        ("O1 recorder, golden", mp["O1_golden"]["lyap_tangent"], mp["O1_golden"]["lz_rate"], mp["O1_golden"]["class"]),
        ("O2s rate feedback (flow)", fl["O2s_rate"]["lyap_twin_per_tau"], fl["O2s_rate"]["lz_rate"], fl["O2s_rate"]["class"]),
        ("O2c tilt feedback (flow)", fl["O2c_tilt"]["lyap_twin_per_tau"], fl["O2c_tilt"]["lz_rate"], fl["O2c_tilt"]["class"]),
        ("O5m memory (flow, max)", best["lyap_twin_per_tau"], None, "RHYME"),
        ("O3k aligned with carrier", mp["O3k_aligned"]["lyap_tangent"], mp["O3k_aligned"]["lz_rate"], mp["O3k_aligned"]["class"]),
        ("O3q reads coarse record", mp["O3q_ab"]["lyap_tangent"], mp["O3q_ab"]["lz_rate"], mp["O3q_ab"]["class"]),
        ("O4v verifier (rigid)", None, mp["O4v_verifier"]["lz_rate"], mp["O4v_verifier"]["class"]),
        ("O6r outside coins", mp["O6r_random"]["lyap_tangent"], mp["O6r_random"]["lz_rate"], mp["O6r_random"]["class"]),
        ("O3k kicked, axis h", mp["O3k_h"]["lyap_tangent"], mp["O3k_h"]["lz_rate"], mp["O3k_h"]["class"]),
        ("O3k kicked, axis a−b", mp["O3k_ab"]["lyap_tangent"], mp["O3k_ab"]["lz_rate"], mp["O3k_ab"]["class"]),
    ]
    fig, ax = plt.subplots(1, 2, figsize=(10, 5.0), sharey=True)
    y = np.arange(len(rows))
    for yi, (nm, lam, lz, cl) in zip(y, rows):
        col = CLASS_COLOR.get(cl, INK2)
        if lam is not None:
            lam = np.asarray(lam, float)
            jit = (np.random.default_rng(int(yi)).random(len(lam)) - 0.5) * 0.35
            ax[0].scatter(lam, yi + jit, s=9, color=col, alpha=0.8, linewidths=0)
        if lz is not None:
            ax[1].barh(yi, lz, color=col, height=0.55)
            ax[1].text(lz + 0.03, yi, f"{lz:.3f}", va="center", fontsize=7.5, color=INK)
        ax[1].text(2.35, yi, cl if nm != "O5m memory (flow, max)" else "still point", va="center", fontsize=7.5, color=INK)
    ax[0].set_xscale("symlog", linthresh=1e-3)
    ax[0].axvline(0.02, color=INK2, lw=1, ls="--")
    ax[0].text(0.022, len(rows) - 0.4, "chaotic above 0.02", fontsize=7.5, color=INK2)
    ax[0].set_yticks(y, [r[0] for r in rows])
    ax[0].set_xlabel("largest Lyapunov exponent (per observation; flows per unit τ)")
    ax[0].set_title("Do nearby states separate? (each dot one start)")
    ax[1].set_xlim(0, 2.9)
    ax[1].set_xlabel("new information in the record (LZ rate, bits per observation)")
    ax[1].set_title("Does the record keep gaining information?")
    handles = [plt.Line2D([], [], marker="s", ls="", color=c, label=k) for k, c in CLASS_COLOR.items()]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=8, bbox_to_anchor=(0.62, 0.0))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(FIG / "v02_novelty_classes.png")
    plt.close(fig)


def _proj(X, e):
    """Equal-area view of the sphere around axis e: height u = x.e, angle around e."""
    e = e / np.linalg.norm(e)
    p = np.cross(e, [0.31, 0.47, 0.83])
    p /= np.linalg.norm(p)
    q = np.cross(e, p)
    return np.arctan2(X @ q, X @ p), X @ e


def fig_portraits():
    X0 = random_states(48, SEED + 9)
    th = math.pi / 2
    panels = []
    for nm, mdl in (("O3k kicked observer: shear twist", M.Kicked(th, 6.0, axis=E_AB)),
                    ("O3q same, but acts on its coarse record", M.Kicked(th, 6.0, axis=E_AB, levels=8))):
        X, pts = X0.copy(), []
        for _ in range(250):
            X = mdl.step(X)
            pts.append(X.copy())
        panels.append((nm, np.concatenate(pts), E_AB))
    tc = M.TiltCoupled(1.0, 6.0)
    dts = th / SQRT3
    X, pts = X0.copy(), []
    for _ in range(250):
        for _ in range(20):
            X = tc.step(X, dts / 20)
        pts.append(X.copy())
    panels.append(("O2c continuous tilt feedback: closed orbits", np.concatenate(pts), E_H))
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.6), sharey=True)
    for a, (nm, P, e) in zip(ax, panels):
        ang, u = _proj(P, e)
        a.scatter(ang, u, s=0.6, color=BLUE, linewidths=0, alpha=0.6)
        a.set_title(nm, fontsize=9)
        a.set_xlabel("angle around the observer's axis (rad)")
        a.set_xlim(-math.pi, math.pi)
        a.set_ylim(-1, 1)
    ax[0].set_ylabel("reading u = x·e")
    fig.tight_layout()
    fig.savefig(FIG / "v02_portraits.png")
    plt.close(fig)


def fig_clocks():
    ck = load("clocks")
    pick = [("constant", {}, "constant (no descent)", BLUE), ("floored", {"f": 0.25, "q": 0.99}, "floored at 1/4", ORANGE),
            ("ascending", {"q": 1.001}, "ascending (rate descends)", AQUA),
            ("stretched", {"lam": 0.1, "beta": 0.5}, "stretched exp", YELLOW),
            ("geometric", {"q": 0.99}, "geometric q = 0.99", MAGENTA), ("power", {"p": 0.5}, "power p = 1/2", GREEN)]
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.9))
    a = ax[0]
    ends = []
    for law, p, lab, col in pick:
        r = next(r for r in ck["laws"] if r["law"] == law and r["params"] == p)
        y = np.array(r["fixed"]["cumulative_bits_mean"])
        x = np.arange(len(y)) * 20 + 1
        a.plot(x, y, color=col, label=lab)
        ends.append([y[-1], f"{r['fixed']['generated_bits_mean']:.0f} bits", x[-1]])
    ends.sort(key=lambda e: e[0])
    for i in range(1, len(ends)):                    # keep end labels apart
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 110)
    for yl, txt, xe in ends:
        a.text(xe * 1.02, yl, txt, fontsize=7.5, va="center", color=INK)
    a.set_xlim(0, 2400)
    a.set_xlabel("tick (observation)")
    a.set_ylabel("information generated so far (bits, mean of 64 starts)")
    a.set_title("Free carrier, fixed kicks: descent without a floor starves novelty")
    a.legend(loc="upper left", fontsize=7.5)
    b = ax[1]
    fc = np.array(ck["frozen_curve_kappa6"])
    b.plot(fc[:, 0], fc[:, 1], color=BLUE, marker="o", markersize=4)
    b.set_xscale("log")
    b.axvline(math.pi / 2, color=INK2, lw=1, ls="--")
    b.text(math.pi / 2 * 0.95, 0.08, "θ0 = π/2", fontsize=7.5, color=INK2, ha="right")
    b.axvline(math.pi / 8, color=INK2, lw=1, ls=":")
    b.text(math.pi / 8 * 0.95, 0.85, "floor angle π/8", fontsize=7.5, color=INK2, ha="right")
    b.set_xlabel("carrier angle per observation θ (rad)")
    b.set_ylabel("largest Lyapunov exponent per kick")
    b.set_title("Frozen map at κ = 6: no carrier motion, no novelty")
    fig.tight_layout()
    fig.savefig(FIG / "v02_clocks.png")
    plt.close(fig)


def fig_accumulation():
    import lzma
    x0 = random_states(64, SEED)[0]
    Ns = [1024, 2048, 4096, 8192, 16384, 32768]
    _, hist = M.passive_record(x0, 2 * math.pi / 5, Ns[-1])
    sym = hist.symbols()
    stamps = [str(int(t)).encode() for t in hist.times()]
    k = M.Kicked(math.pi / 2, 6.0, axis=E_AB)
    x, ks = x0.copy(), []
    for _ in range(Ns[-1]):
        x = k.step(x)
        ks.append(int(M.octant(x)))
    ks = np.array(ks)
    series = [("passive recorder: state record (REPEAT)", [NV.compressed_bits(sym[:n]) for n in Ns], YELLOW),
              ("passive recorder: raw timestamp text", [8 * len(lzma.compress(b"\n".join(stamps[:n]), preset=9)) for n in Ns], ORANGE),
              ("kicked observer: state record (GENERATED)", [NV.compressed_bits(ks[:n]) for n in Ns], BLUE)]
    fig, a = plt.subplots(figsize=(6.6, 3.8))
    for lab, ys, col in series:
        a.plot(Ns, ys, color=col, marker="o", markersize=4)
        a.text(Ns[-1] * 1.08, ys[-1], lab, fontsize=7.5, va="center", color=INK)
    a.set_xscale("log", base=2)
    a.set_yscale("log")
    a.set_xlim(Ns[0] * 0.8, Ns[-1] * 9)
    a.set_xticks(Ns, [f"{n:,}" for n in Ns])
    a.minorticks_off()
    a.spines["bottom"].set_bounds(Ns[0], Ns[-1])
    a.set_xlabel("records in the history")
    a.set_ylabel("compressed size (bits, lzma)")
    a.set_title("History grows; information does not (unless it is generated)")
    fig.tight_layout()
    fig.savefig(FIG / "v02_accumulation.png")
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    for f in (fig_carrier, fig_classes, fig_portraits, fig_clocks, fig_accumulation):
        f()
        print("wrote", f.__name__)
