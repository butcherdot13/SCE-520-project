"""
Activity 2 - Simulate the Ricker-style decentralized control structure.

Scenarios (all 24 h, 1-s integration, logged every 3 min):
  normal                 no disturbance
  sp_prod_-15            production-rate setpoint -15 % at t = 2 h
  sp_P_-60               reactor-pressure setpoint -60 kPa at t = 2 h
  sp_G_-3                %G in product setpoint -3 mol% at t = 2 h  (product-mix change)
  sp_Lr_65               reactor-level setpoint 75 -> 65 % at t = 2 h (Ricker's preferred level)
  idv01 ... idv20        disturbance IDV(n) switched on at t = 1 h
Every disturbance scenario is also run with the simulator's built-in base
decentralized controller (temain_mod.f, "base") for comparison.

Usage:  python run_scenarios.py [outdir]
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd
from tep import TEPSimulator
from tep.simulator import ControlMode

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ricker_controller import RickerController  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "results"
HOURS = 24.0
SEED = 4242
CV = {"P": 6, "Lr": 7, "Tr": 8, "Tsep": 10, "Lsep": 11, "Lstr": 14, "prod": 16,
      "G": 39, "H": 40, "yA": 22, "yAC": None, "purge": 9}
BASE_SP = RickerController().sp


class Scheduled:
    def __init__(self, ctl, events):
        self.ctl, self.ev = ctl, sorted(events)

    def calculate(self, xmeas, xmv, step):
        t = step / 3600.0
        while self.ev and t >= self.ev[0][0]:
            _, k, v = self.ev.pop(0)
            self.ctl.set_setpoint(k, v)
        return self.ctl.calculate(xmeas, xmv, step)


def scenarios():
    S = [("normal", "ricker", None, [])]
    b = BASE_SP
    S += [("sp_prod_-15", "ricker", None, [(2.0, "prod", b["prod"] * 0.85)]),
          ("sp_P_-60", "ricker", None, [(2.0, "P", b["P"] - 60.0)]),
          ("sp_G_-3", "ricker", None, [(2.0, "G", b["G"] - 3.0)]),
          ("sp_Lr_65", "ricker", None, [(2.0, "Lr", 65.0)])]
    for f in range(1, 21):
        for c in ("ricker", "base"):
            S.append((f"idv{f:02d}", c, {f: (1.0, 1)}, []))
    S.append(("normal", "base", None, []))
    return S


def run(sc):
    name, ctl_name, dist, events = sc
    path = os.path.join(OUT, "timeseries", f"{name}_{ctl_name}.csv")
    sim = TEPSimulator(random_seed=SEED, control_mode=ControlMode.CLOSED_LOOP)
    sim.initialize()
    if ctl_name == "ricker":
        ctl = RickerController()
        res = sim.simulate_with_controller(HOURS, Scheduled(ctl, events),
                                           disturbances=dist, record_interval=180)
        sp_log = ctl.log
    else:
        res = sim.simulate(HOURS, disturbances=dist, record_interval=180)
        sp_log = None
    m = res.measurements
    df = pd.DataFrame({k: m[:, i] for k, i in CV.items() if i is not None})
    df["yAC"] = m[:, 22] + m[:, 24]
    df.insert(0, "time_h", res.time)
    for j in range(12):
        df[f"XMV{j+1}"] = res.manipulated_vars[:, j]
    if sp_log:
        lg = pd.DataFrame(sp_log, columns=["time_h", "Fp", "Eadj", "rA", "rC", "rpurge",
                                           "rsep", "rstr", "Tsep_sp", "override"])
        df = pd.merge_asof(df, lg, on="time_h", direction="backward")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_csv(path, index=False, float_format="%.6g")
    # metrics over the period after the event (t >= 2 h)
    w = df[df.time_h >= 2.0]
    met = dict(scenario=name, controller=ctl_name, shutdown=bool(res.shutdown),
               shutdown_time_h=res.shutdown_time, t_end_h=float(res.time[-1]),
               P_max=w.P.max(), P_sd=w.P.std(), Tr_sd=w.Tr.std(), Lr_sd=w.Lr.std(),
               prod_mean=w["prod"].mean(), prod_sd=w["prod"].std(),
               G_mean=w.G.mean(), G_sd=w.G.std(), Lsep_sd=w.Lsep.std(), Lstr_sd=w.Lstr.std())
    return met


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with Pool(int(os.environ.get("NPROC", os.cpu_count()))) as p:
        rows = []
        for met in p.imap_unordered(run, scenarios()):
            rows.append(met)
            print(met["scenario"], met["controller"], "shutdown" if met["shutdown"] else "ok",
                  flush=True)
    pd.DataFrame(rows).sort_values(["scenario", "controller"]).to_csv(
        os.path.join(OUT, "scenario_metrics.csv"), index=False)
