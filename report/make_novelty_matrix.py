"""Draws the novelty matrix (Table 2.1) as an image."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = Path(__file__).resolve().parent / "figures" / "novelty_matrix.png"
COL = {"New": "#b5e3d3", "Partly": "#f6dcaa", "Known": "#e2e2e2"}
K, P, N, R, D = "Known", "Partly", "New", "Ref.", "-"
rows = [("0", "Median (ruler)", "None", [R, R, R, R, R, R]),
        ("1", "Ridge", "RDKit fingerprint (Huang)", [K, K, P, N, N, N]),
        ("2(i)", "Ridge", "12 generic descriptors", [D, K, P, N, N, N]),
        ("2(ii)", "Ridge", "Morgan fingerprint", [D, K, P, N, N, N]),
        ("3(i)", "Ridge", "20 physics descriptors", [D, K, P, N, N, N]),
        ("3(ii)", "Ridge", "All RDKit descriptors", [D, K, P, N, N, N]),
        ("4(i)", "Random forest", "12 generic descriptors", [D, K, P, N, N, N]),
        ("4(ii)", "Random forest", "Morgan fingerprint", [D, K, P, N, N, N]),
        ("4(iii)", "Random forest", "20 physics descriptors", [D, K, P, N, N, N]),
        ("5", "Ridge + Morgan", "Conformal intervals", [D, D, D, D, D, N]),
        ("6", "Ridge + Morgan", "Prediction explanation", [D, D, D, D, D, K])]
heads = [("H", "Huang"), ("A", "Random"), ("B", "Scaffold"), ("C", "Similar."), ("D", "Paper"), ("E", "Paper+sim.")]
X0, DX, CW = 8.7, 1.5, 1.38
fig, ax = plt.subplots(figsize=(13, 7.2))
ax.set_xlim(0, 17.2); ax.set_ylim(-2.6, len(rows) + 1.6); ax.axis("off"); ax.invert_yaxis()
for x, t in [(0.1, "Exp."), (1.2, "Model"), (4.0, "Features")]:
    ax.text(x, -1.0, t, fontsize=13, weight="bold", va="center")
for j, (a, b) in enumerate(heads):
    ax.text(X0 + j * DX, -1.25, a, fontsize=13, weight="bold", ha="center", va="center")
    ax.text(X0 + j * DX, -0.7, b, fontsize=11.5, ha="center", va="center")
ax.plot([0, 17.0], [-0.35, -0.35], color="black", lw=1.8)
for i, (e, m, f, cells) in enumerate(rows):
    y = i + 0.25
    ax.text(0.1, y, e, fontsize=12, va="center"); ax.text(1.2, y, m, fontsize=12, va="center")
    ax.text(4.0, y, f, fontsize=12, va="center")
    for j, c in enumerate(cells):
        x = X0 + j * DX
        if c in COL:
            ax.add_patch(Rectangle((x - CW / 2, y - 0.42), CW, 0.84, color=COL[c]))
        ax.text(x, y, c, fontsize=12, ha="center", va="center", weight="bold" if c == N else "normal")
    if i in (1, 5, 8):
        ax.plot([0, 17.0], [y + 0.5, y + 0.5], color="0.6", lw=1)
ax.plot([0, 17.0], [len(rows) - 0.25, len(rows) - 0.25], color="black", lw=1.8)
ly = len(rows) + 0.4
for (lab, txt, x, dy) in [(N, "no prior report found in our literature search", 0.0, 0),
                          (K, "standard practice or reported before", 0.0, 0.75),
                          (P, "reported for non-TADF dyes (scaffold split only)", 8.6, 0),
                          (R, "reference baseline;  - = not run", 8.6, 0.75)]:
    ax.add_patch(Rectangle((x + 0.05, ly + dy - 0.3), 1.0, 0.6, facecolor=COL.get(lab, "white"),
                           edgecolor="0.4" if lab == R else "none"))
    ax.text(x + 0.55, ly + dy, lab, fontsize=12, ha="center", va="center", weight="bold" if lab == N else "normal")
    ax.text(x + 1.25, ly + dy, txt, fontsize=11.5, va="center")
fig.savefig(OUT, dpi=250, bbox_inches="tight", facecolor="white")
print(OUT)
