"""One setting, with and without I at the center. Drawn after the run, as an example."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from triangle import HERE, MAIN, SPOKE, rule, settings


def path(version, k, end=1500, dt=.02):
    s = {q: v[k:k+1] for q, v in settings().items()}; f = rule(version, s["g"], s["n"], s["r"])
    la, lb = round(s["T"][0]/dt), round(SPOKE*s["T"][0]/dt); M = round(end/dt); z = np.zeros((4, 1))
    X = np.zeros((la + M + 1, 4, 1)); X[:la+1] = np.array([[.6], [.3], [0], [0]])
    for i in range(la, la + M):
        a = f(X[i], X[i-la], X[i-lb], z, z, z)[0]
        X[i+1] = X[i] + dt/2*(a + f(X[i] + dt*a, X[i+1-la], X[i+1-lb], z, z, z)[0])
    return np.arange(M + 1)*dt, X[la:, :, 0]


s = settings(); k = int(np.flatnonzero((s["T"] > 21) & (s["g"] > .15) & (s["g"] < .3) & (s["n"] > 6))[0])
fig, axs = plt.subplots(2, 1, figsize=(9, 6), layout="constrained")
for ax, ver, title in ((axs[0], "ring_no_center", "Triangle without I: three separate lines"),
                       (axs[1], MAIN, "Triangle with I at the center: the three are pulled together")):
    t, X = path(ver, k); w = t <= 400
    for j, (name, c) in enumerate((("WAS", "#b5541c"), ("IS", "#1b4fb0"), ("WILL BE", "#2a8a57"))):
        ax.plot(t[w], X[w, j], color=c, lw=1.6, label=name, alpha=.9)
    late = X[t > 1200, :3]; print(k, ver, "late spread/size", np.ptp(late, axis=1).mean()/abs(late).max(1).mean())
    ax.set_title(title, loc="left", fontsize=12); ax.set_yticks([])
    for q in ("top", "right", "left"): ax.spines[q].set_visible(False)
axs[0].legend(ncols=3, frameon=False, loc="upper right"); axs[1].set_xlabel("time")
fig.savefig(HERE/"triangle.png", dpi=150)
