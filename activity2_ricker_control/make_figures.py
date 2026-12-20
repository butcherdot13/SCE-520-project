"""
Activity 2 - figures for the report.
Usage:  python make_figures.py [resultsdir]
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle
import numpy as np
import pandas as pd

RES = sys.argv[1] if len(sys.argv) > 1 else "results"
TS = os.path.join(RES, "timeseries")
C_R, C_B = "#D1495B", "#4C78A8"     # Ricker structure, base structure
plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9,
                     "legend.fontsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 400, "savefig.bbox": "tight", "legend.frameon": False})


def ts(name, ctl):
    return pd.read_csv(os.path.join(TS, f"{name}_{ctl}.csv"))


# --------------------------------------------------------------------------- structure
def fig_structure():
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 66)
    ax.axis("off")

    def unit(x, y, w, h, label):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4", fc="#F2F2F2",
                                    ec="#333333", lw=1))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=8)

    def arrow(p, q, **kw):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=8,
                                     color=kw.get("c", "#333333"), lw=kw.get("lw", 1),
                                     ls=kw.get("ls", "-"), connectionstyle=kw.get("cs", "arc3")))

    def loop(x, y, tag, txt, dx=0, dy=3.2, ha="center"):
        ax.add_patch(Circle((x, y), 2.1, fc="white", ec=C_R, lw=1))
        ax.text(x, y, tag, ha="center", va="center", fontsize=7, color=C_R, weight="bold")
        ax.text(x + dx, y + dy, txt, ha=ha, va="bottom", fontsize=6.5)

    unit(22, 22, 14, 14, "Reactor")
    unit(44, 36, 12, 7, "Condenser")
    unit(44, 20, 12, 9, "Separator")
    unit(62, 44, 12, 7, "Compressor")
    unit(70, 10, 12, 16, "Stripper")
    # feeds
    for i, (lab, y) in enumerate((("A feed (1)", 33), ("D feed (2)", 29), ("E feed (3)", 25))):
        arrow((3, y), (22, y))
        ax.text(3, y + 0.6, lab, fontsize=6.5, va="bottom")
    arrow((60, 4), (70, 14))
    ax.text(52, 2.5, "A+C feed (4)", fontsize=6.5)
    arrow((36, 32), (44, 39.5))       # reactor -> condenser
    arrow((50, 36), (50, 29.5))       # condenser -> separator
    arrow((56, 27), (68, 47.5), cs="arc3,rad=0.2")    # separator vapour -> compressor
    arrow((62, 49), (29, 36.5), cs="arc3,rad=0.25")   # recycle -> reactor
    arrow((74, 47.5), (96, 47.5))
    ax.text(84, 44.5, "Purge (9)", fontsize=6.5)
    arrow((53, 20), (70, 18))         # separator underflow -> stripper
    arrow((70, 24), (40, 30), cs="arc3,rad=-0.3")     # stripper overhead -> reactor
    arrow((82, 12), (97, 12))
    ax.text(85, 13, "Product (11)", fontsize=6.5)
    # loops
    loop(12, 37, "1", "FC A ← r_A·Fp", dy=1.5)
    loop(12, 17, "2/3", "FC D, E ← r_D,E·Fp ±Eadj", dy=-5)
    loop(88, 5, "7", "FC product ← r_str·Fp", dy=1.6)
    loop(62, 12, "6", "FC sep. liquid\n← r_sep·Fp", dx=-3, dy=-1, ha="right")
    loop(88, 53, "5", "FC purge ← r_purge·Fp", dy=2.6)
    loop(15, 49, "12", "Reactor P → r_purge", dy=1.8)
    loop(29, 11, "16", "Reactor T → reactor CW", dy=-5)
    loop(40, 49, "11", "Reactor level → T_sep SP", dy=1.8)
    loop(58, 33, "17", "T_sep → condenser CW", dx=3, dy=-1, ha="left")
    loop(40, 15, "10", "Sep. level → r_sep", dy=-5)
    loop(95, 24, "9", "Strip. level\n→ r_str", dy=1.8)
    ax.text(1, 64, "Supervisory loops:  8  production (stream 11) → Fp     13  %G in product → Eadj"
            "     14  yA → r_A     15  yAC → r_A + r_C     18  high reactor P → cut Fp",
            fontsize=6.5)
    ax.text(1, 60.5, "Fixed: compressor recycle valve, stripper steam valve, agitator speed."
            "   FC = flow controller;  r = flow/Fp ratio;  Fp = production index",
            fontsize=6.5, color="#6B6B6B")
    fig.savefig(os.path.join(RES, "fig_a2_control_structure.png"))
    plt.close(fig)


# --------------------------------------------------------------------------- setpoints
def fig_setpoints():
    cases = [("sp_prod_-15", "prod", "Production (m³/h)", 22.949 * 0.85),
             ("sp_P_-60", "P", "Reactor pressure (kPa)", 2705 - 60),
             ("sp_G_-3", "G", "G in product (mol %)", 53.83 - 3),
             ("sp_Lr_65", "Lr", "Reactor level (%)", 65.0)]
    fig, axs = plt.subplots(2, 4, figsize=(7.2, 3.6), sharex=True)
    for j, (sc, var, lab, new) in enumerate(cases):
        d = ts(sc, "ricker")
        ax = axs[0, j]
        ax.plot(d.time_h, d[var], color=C_R, lw=0.8)
        old = d[var].iloc[0] if var != "G" else 53.83
        ax.step([0, 2, 24], [old, new, new], where="post", color="#333333", lw=0.8, ls="--")
        ax.set_title(lab, loc="left", fontsize=8)
        other = "P" if var != "P" else "prod"
        ax2 = axs[1, j]
        ax2.plot(d.time_h, d[other], color="#6B6B6B", lw=0.7)
        ax2.set_ylabel("Reactor P (kPa)" if other == "P" else "Production (m³/h)", fontsize=7)
        ax2.set_xlabel("Time (h)")
    fig.suptitle("Setpoint changes at t = 2 h (dashed: setpoint); bottom row: interaction",
                 x=0.01, ha="left", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(RES, "fig_a2_setpoint_changes.png"))
    plt.close(fig)


# --------------------------------------------------------------------------- disturbances
def fig_disturbance_summary():
    M = pd.read_csv(os.path.join(RES, "scenario_metrics.csv"))
    M = M[M.scenario.str.startswith("idv")]
    fig, axs = plt.subplots(3, 1, figsize=(7.2, 5.4), sharex=True)
    x = np.arange(1, 21)
    for ctl, c, off, mk in (("ricker", C_R, -0.15, "o"), ("base", C_B, 0.15, "s")):
        m = M[M.controller == ctl].sort_values("scenario")
        sd = m.shutdown.to_numpy(bool)
        lab = "Ricker-style structure" if ctl == "ricker" else "Base structure (temain_mod)"
        for ax, col in zip(axs, ("prod_sd", "P_max", "G_sd")):
            y = m[col].to_numpy(float)
            ax.plot(x[~sd] + off, y[~sd], mk, color=c, ms=4, label=lab)
            ax.plot(x[sd] + off, y[sd], mk, mfc="none", color=c, ms=6)
    axs[0].set_ylabel("SD of production\n(m³/h)")
    axs[1].set_ylabel("Max reactor P\n(kPa)")
    axs[1].axhline(3000, color="#6B6B6B", lw=0.7, ls=":")
    axs[1].text(20.4, 3005, "3000 kPa shutdown limit", ha="right", va="bottom", fontsize=6.5,
                color="#6B6B6B")
    axs[2].set_ylabel("SD of %G\n(mol %)")
    axs[2].set_xticks(x, [str(i) for i in x])
    axs[2].set_xlabel("Disturbance IDV(n), on from t = 1 h (open marker: plant shut down)")
    axs[0].legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    axs[0].set_title("Disturbance rejection over 24 h, statistics from t = 2 h onward",
                     loc="left", pad=16)
    fig.savefig(os.path.join(RES, "fig_a2_disturbance_summary.png"))
    plt.close(fig)


def fig_idv_examples(idvs=(1, 6, 8)):
    fig, axs = plt.subplots(3, len(idvs), figsize=(7.2, 4.6), sharex=True)
    for j, f in enumerate(idvs):
        for ctl, c in (("ricker", C_R), ("base", C_B)):
            d = ts(f"idv{f:02d}", ctl)
            for i, (v, lab) in enumerate((("P", "Reactor P (kPa)"), ("prod", "Production (m³/h)"),
                                          ("G", "G in product (mol %)"))):
                axs[i, j].plot(d.time_h, d[v], color=c, lw=0.7,
                               label="Ricker-style" if ctl == "ricker" else "Base")
                if j == 0:
                    axs[i, j].set_ylabel(lab, fontsize=7)
        axs[0, j].set_title(f"IDV({f})", loc="left")
        axs[2, j].set_xlabel("Time (h)")
    axs[0, 0].legend(loc="best")
    fig.tight_layout()
    fig.savefig(os.path.join(RES, "fig_a2_idv_examples.png"))
    plt.close(fig)


if __name__ == "__main__":
    fig_structure()
    fig_setpoints()
    fig_disturbance_summary()
    fig_idv_examples()
