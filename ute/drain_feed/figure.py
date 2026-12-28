"""Four lines like Sean's drawing: time runs left to right, the line weaves across it."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from run import AX, path

HERE = Path(__file__).parent
one = json.loads((HERE/"followup.json").read_text())["the_one"]
M, D, F, S = (np.array(one[k]) for k in ("M", "drain", "feed", "start"))
g = .12
turn = lambda x: np.cross(AX, x)
def back(z, t):
    x, R = z[:3], z[3]; y = x - x.mean()
    return np.append(turn(x) - g*y + .06*R*y, 2*(g - .06*R)*(y@y))
x0 = np.array([1.6, 0, -1.6])
runs = [
    ("Drain, no feed: fades to flat", path(lambda x, t: turn(x) - g*x, x0, 60)[:, 0], 0),
    ("Drain and a steady drip: also goes flat, just higher up",
     path(lambda x, t: turn(x) - g*x + np.array([.9, .2, .2]), x0, 60)[:, 0], 0),
    ("What is given comes back: keeps swinging, same every time", path(back, np.append(x0/3, 4.), 60)[:, 0], 0),
    ("Drip, uneven drain, parts steering each other: never repeats (1 setting in 400)",
     path(lambda x, t: np.cross(AX + M@x, x) - D*x + F, S, 360)[-12001:, 0], 300)]
fig, axs = plt.subplots(4, 1, figsize=(9, 9), sharex=True, layout="constrained")
for ax, (title, y, _) in zip(axs, runs):
    t = np.linspace(0, 60, len(y)); m = max(abs(y).max()*1.15, .1)
    ax.axhline(0, color="#999", lw=1); ax.plot(t, y, color="#1b4fb0", lw=1.8)
    ax.set_title(title, loc="left", fontsize=12); ax.set_ylim(-m, m); ax.set_yticks([])
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
axs[-1].set_xlabel("time")
fig.savefig(HERE/"figure.png", dpi=150)
