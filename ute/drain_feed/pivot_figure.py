"""One setting seen along the line the dot sits on. Drawn after the run, picked because it
turns with the quark dot and not without it: an example of the gain, not a typical case."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import pivot as P

s = P.settings(); ks = np.flatnonzero((s["T"] > 12) & (s["T"] < 25) & (s["k"] > .25))[:24]; got = {}
for kind in ("ring", "quark"):
    keep = []; f = P.rule(kind, *(s[q][ks] for q in ("g", "n", "r", "k", "w")))
    P.t.run(P.recorded(f, keep), np.repeat(np.array([[.6], [.3], [0], [0]]), len(ks), 1), s["T"][ks], P.DT, P.SETTLE, 1000); got[kind] = np.array(keep)
j = next(j for j in range(len(ks)) if (a := P.look(got["quark"][:, :, j]))["turns"] and a["still"] and not P.look(got["ring"][:, :, j])["turns"])
fig, axs = plt.subplots(1, 2, figsize=(9, 4.8), layout="constrained")
for ax, kind, title in zip(axs, ("ring", "quark"), ("No dot: it wanders", "Quark dot: it goes round the dot")):
    z = got[kind][:, :3, j]@P.ROUND; z = z[-1200:]
    ax.plot(z.real, z.imag, color="#1b4fb0", lw=.9, alpha=.8); ax.plot(0, 0, "o", color="#b5541c", ms=9)
    ax.set_title(title, fontsize=13); ax.set_aspect("equal"); ax.axis("off")
print("setting", ks[j]); fig.savefig(P.t.HERE/"pivot.png", dpi=150)
