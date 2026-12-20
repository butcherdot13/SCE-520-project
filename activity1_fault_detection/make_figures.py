"""
Activity 1 - figures for the report.
Usage:  python make_figures.py [datadir] [resultsdir]
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA = sys.argv[1] if len(sys.argv) > 1 else "data"
RES = sys.argv[2] if len(sys.argv) > 2 else "results"
VARS = [f"XMEAS{i+1}" for i in range(41)] + [f"XMV{i+1}" for i in range(11)]
COL = {"PCA": "#9AA5B1", "DPCA": "#4C78A8", "DPCA-EWMA": "#D1495B"}
MRK = {"PCA": "s", "DPCA": "o", "DPCA-EWMA": "D"}
plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9,
                     "legend.fontsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 400, "savefig.bbox": "tight", "legend.frameon": False})


def fig_signatures():
    """standardised mean shift of each variable, 2-25 h after fault onset (training runs)"""
    N = pd.concat([pd.read_csv(os.path.join(DATA, f"normal_train_s{s}.csv")) for s in range(11, 17)])
    N = N[N.time_h >= 2.0]
    mu, sd = N[VARS].mean(), N[VARS].std().replace(0, 1)
    S = []
    for f in range(1, 21):
        d = pd.read_csv(os.path.join(DATA, "fault_train", f"d{f:02d}.csv"))
        d = d[d.time_h >= 3.0]
        S.append(((d[VARS].mean() - mu) / sd).to_numpy())
    S = np.array(S)
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    lim = 5
    im = ax.imshow(np.clip(S, -lim, lim), aspect="auto", cmap="RdBu_r", vmin=-lim, vmax=lim)
    ax.set_yticks(range(20), [f"IDV({f})" for f in range(1, 21)])
    ax.set_xticks(range(0, 52, 3), [VARS[i].replace("XMEAS", "M").replace("XMV", "V")
                                    for i in range(0, 52, 3)], rotation=90)
    ax.set_xlabel("Variable (M = XMEAS, V = XMV)")
    ax.set_title("Fault signatures: mean shift after onset, in normal-operation standard deviations",
                 loc="left")
    cb = fig.colorbar(im, ax=ax, pad=0.01, ticks=[-5, -2.5, 0, 2.5, 5])
    cb.set_label("Mean shift (SD; clipped at ±5)")
    fig.savefig(os.path.join(RES, "fig_a1_fault_signatures.png"))
    plt.close(fig)
    return S


def fig_rates():
    R = pd.read_csv(os.path.join(RES, "detection_results_long.csv"))
    fig, axs = plt.subplots(2, 1, figsize=(7.2, 4.6), sharex=True)
    x = np.arange(1, 21)
    off = {"PCA": -0.22, "DPCA": 0.0, "DPCA-EWMA": 0.22}
    for name in ("PCA", "DPCA", "DPCA-EWMA"):
        r = R[R.detector == name].sort_values("fault")
        axs[0].plot(x + off[name], 100 * r.FDR, MRK[name], color=COL[name], ms=4.5, label=name)
        d = r.delay_min.to_numpy(float)
        nd = np.isnan(d)
        axs[1].plot(x[~nd] + off[name], d[~nd], MRK[name], color=COL[name], ms=4.5)
        axs[1].plot(x[nd] + off[name], np.full(nd.sum(), 2000), MRK[name], mfc="none",
                    color=COL[name], ms=4.5)
    axs[0].set_ylabel("Detection rate (%)")
    axs[0].set_ylim(-3, 103)
    axs[0].legend(loc="lower left", ncol=3, bbox_to_anchor=(0, 1.0))
    axs[0].set_title("Detection rate and confirmation delay per fault (one test run per fault, onset at 8 h)",
                     loc="left", pad=18)
    axs[1].set_yscale("log")
    axs[1].set_yticks([20, 30, 100, 300, 1000, 2000],
                      ["20", "30", "100", "300", "1000", "n.d."])
    axs[1].set_ylabel("Confirmation delay (min)")
    axs[1].set_xticks(x, [str(i) for i in x])
    axs[1].set_xlabel("Fault IDV(n)")
    for ax in axs:
        ax.set_xlim(0.4, 20.6)
    fig.savefig(os.path.join(RES, "fig_a1_detection_rate_delay.png"))
    plt.close(fig)


def fig_charts(faults=(1, 5, 11, 15)):
    Z = np.load(os.path.join(RES, "statistics_traces.npz"))
    lim = Z["lim_DPCA"]
    fig, axs = plt.subplots(2, len(faults), figsize=(7.2, 3.6), sharex=True)
    for j, f in enumerate(faults):
        t, T2, Q = Z[f"f{f:02d}_DPCA"]
        for i, (s, L, nm) in enumerate(((T2, lim[0], "T²"), (Q, lim[1], "Q (SPE)"))):
            ax = axs[i, j]
            ax.semilogy(t, s, lw=0.6, color="#4C78A8")
            ax.axhline(L, color="#D1495B", lw=0.8, ls="--")
            ax.axvline(8.0, color="#6B6B6B", lw=0.6, ls=":")
            if j == 0:
                ax.set_ylabel(f"DPCA {nm}")
            if i == 0:
                ax.set_title(f"IDV({f})", loc="left")
            if i == 1:
                ax.set_xlabel("Time (h)")
    fig.suptitle("DPCA monitoring charts (dashed: 99 % limit; dotted: fault onset)",
                 x=0.01, ha="left", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(RES, "fig_a1_dpca_charts.png"))
    plt.close(fig)


if __name__ == "__main__":
    S = fig_signatures()
    pd.DataFrame(S, columns=VARS, index=[f"IDV{f}" for f in range(1, 21)]).to_csv(
        os.path.join(RES, "fault_signatures_meanshift_sd.csv"))
    fig_rates()
    fig_charts()
