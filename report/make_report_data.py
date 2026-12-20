"""Collect the numbers used in the report into report_data.json (tables), from the result CSVs."""
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A1 = os.path.join(ROOT, "activity1_fault_detection", "results")
A2 = os.path.join(ROOT, "activity2_ricker_control", "results")
NAMES = ["A/C feed ratio, B comp. constant (step)", "B composition, A/C ratio constant (step)",
         "D feed temperature (step)", "Reactor CW inlet temperature (step)",
         "Condenser CW inlet temperature (step)", "A feed loss (step)",
         "C header pressure loss (step)", "A, B, C feed composition (random)",
         "D feed temperature (random)", "C feed temperature (random)",
         "Reactor CW inlet temperature (random)", "Condenser CW inlet temperature (random)",
         "Reaction kinetics (slow drift)", "Reactor CW valve (sticking)",
         "Condenser CW valve (sticking)", "Unknown", "Unknown", "Unknown", "Unknown", "Unknown"]


def f1(x):
    return "–" if pd.isna(x) else f"{100 * x:.1f}"


def fd(x):
    return "n.d." if pd.isna(x) else f"{x:.0f}"


def main():
    out = {}
    S = pd.read_csv(os.path.join(A1, "detector_summary.csv"))
    out["det_summary"] = dict(
        header=["Detector", "Retained PCs", "Variance explained (%)", "T² limit", "Q limit",
                "FAR on normal test run (%)"],
        widths=[1900, 1300, 1600, 1500, 1500, 1838],
        rows=[[r.detector, int(r.n_PC), f"{100 * r.var_explained:.1f}", f"{r.lim_T2:.1f}",
               f"{r.lim_Q:.1f}", f"{100 * r.FAR_normal_test:.2f}"] for r in S.itertuples()])
    R = pd.read_csv(os.path.join(A1, "detection_results_long.csv"))
    rows = []
    for f in range(1, 21):
        r = R[R.fault == f].set_index("detector")
        rows.append([f"IDV({f})", NAMES[f - 1]] +
                    [f1(r.loc[d, "FDR"]) for d in ("PCA", "DPCA", "DPCA-EWMA")] +
                    [fd(r.loc[d, "delay_min"]) for d in ("PCA", "DPCA", "DPCA-EWMA")] +
                    [f1(r.loc["DPCA-EWMA", "FAR"]),
                     "yes" if str(r.loc["DPCA-EWMA", "pre_streak"]) == "True" else "no"])
    mean = R.groupby("detector").FDR.mean()
    rows.append(["Mean", ""] + [f1(mean[d]) for d in ("PCA", "DPCA", "DPCA-EWMA")] + ["", "", "", "", ""])
    out["det_results"] = dict(
        header=["Fault", "Description", "FDR PCA", "FDR DPCA", "FDR D-EWMA", "Delay PCA",
                "Delay DPCA", "Delay D-EWMA", "FAR D-EWMA (pre-fault)", "D-EWMA streak before onset"],
        widths=[700, 2380, 720, 720, 760, 740, 740, 780, 1000, 1098], rows=rows)
    stats = {}
    for d in ("PCA", "DPCA", "DPCA-EWMA"):
        r = R[R.detector == d]
        stats[d] = dict(mean_FDR=float(r.FDR.mean()), n_detected=int(r.delay_min.notna().sum()),
                        n_FDR_gt_90=int((r.FDR > 0.9).sum()), mean_FAR_pre=float(r.FAR.mean()),
                        n_pre_streak=int(r.pre_streak.astype(str).eq("True").sum()),
                        median_delay=float(r.delay_min.median()))
    out["det_stats"] = stats

    M = pd.read_csv(os.path.join(A2, "scenario_metrics.csv"))
    rows = []
    for f in range(1, 21):
        sc = f"idv{f:02d}"
        rr = M[M.scenario == sc].set_index("controller")
        def cell(c, col, fmt):
            r = rr.loc[c]
            if col == "status":
                return f"shutdown {r.shutdown_time_h:.1f} h" if r.shutdown else "ok"
            return fmt.format(r[col])
        rows.append([f"IDV({f})"] + [cell(c, col, fmt) for col, fmt in
                    (("status", ""), ("prod_sd", "{:.2f}"), ("P_max", "{:.0f}"), ("G_sd", "{:.2f}"))
                    for c in ("ricker", "base")])
    out["dist_results"] = dict(
        header=["Disturbance", "Status Ricker", "Status base", "SD prod. Ricker", "SD prod. base",
                "Max P Ricker", "Max P base", "SD %G Ricker", "SD %G base"],
        widths=[1050, 1250, 1250, 1010, 1010, 1010, 1010, 1024, 1024], rows=rows)
    sp = M[M.scenario.str.startswith("sp_") | (M.scenario == "normal")]
    out["sp_results"] = dict(
        header=["Scenario", "Controller", "Mean prod. (m³/h)", "SD prod.", "Max P (kPa)",
                "SD P (kPa)", "Mean %G", "SD %G", "SD reactor level (%)"],
        widths=[1400, 1000, 1150, 950, 1000, 1000, 1000, 900, 1238],
        rows=[[r.scenario, r.controller, f"{r.prod_mean:.2f}", f"{r.prod_sd:.2f}", f"{r.P_max:.0f}",
               f"{r.P_sd:.1f}", f"{r.G_mean:.2f}", f"{r.G_sd:.2f}", f"{r.Lr_sd:.2f}"]
              for r in sp.sort_values(["scenario", "controller"]).itertuples()])
    # final values after setpoint changes (mean of last 6 h)
    fin = {}
    for sc, v in (("sp_prod_-15", "prod"), ("sp_P_-60", "P"), ("sp_G_-3", "G"), ("sp_Lr_65", "Lr")):
        d = pd.read_csv(os.path.join(A2, "timeseries", f"{sc}_ricker.csv"))
        fin[sc] = dict(var=v, last6_mean=float(d[d.time_h >= 18][v].mean()),
                       last6_sd=float(d[d.time_h >= 18][v].std()))
    out["sp_final"] = fin
    out["n_shutdown"] = {c: int(M[(M.controller == c) & M.scenario.str.startswith("idv")].shutdown.sum())
                         for c in ("ricker", "base")}
    json.dump(out, open(os.path.join(os.path.dirname(__file__), "report_data.json"), "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("det_stats", "sp_final", "n_shutdown")}, indent=1))


if __name__ == "__main__":
    main()
