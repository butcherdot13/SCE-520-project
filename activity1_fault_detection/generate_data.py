"""
Activity 1 - Generate Tennessee Eastman Process (TEP) datasets.

Simulator: jkitchin/tennessee-eastman-profbraatz (commit 9a6c8e5), closed-loop
(decentralized PI control from temain_mod.f), Python backend.

Datasets (52 variables = XMEAS 1-41 + XMV 1-11, sampled every 3 min):
  normal_train_s{seed}.csv   48 h normal operation (8 runs, seeds 11-18) -> model fitting
  normal_val.csv             48 h normal operation           -> control-limit calibration
  normal_test.csv            48 h normal operation           -> false-alarm check
  fault_train/dXX.csv        25 h, fault IDV(XX) introduced at 1 h  (seed 1000+XX)
  fault_test/dXX_te.csv      48 h, fault IDV(XX) introduced at 8 h  (seed 2000+XX)
Every run uses its own random seed, so test data are independent of training data.

Usage:  python generate_data.py [outdir]
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd
from tep import TEPSimulator, MEASUREMENT_NAMES, MANIPULATED_VAR_NAMES
from tep.simulator import ControlMode

OUT = sys.argv[1] if len(sys.argv) > 1 else "data"
COLS = [f"XMEAS{i+1}" for i in range(41)] + [f"XMV{i+1}" for i in range(11)]
FAULTS = list(range(1, 21))


def run(job):
    name, seed, hours, fault, t_fault = job
    path = os.path.join(OUT, name)
    if os.path.exists(path):
        return name, "exists"
    sim = TEPSimulator(random_seed=seed, control_mode=ControlMode.CLOSED_LOOP)
    sim.initialize()
    dist = {fault: (t_fault, 1)} if fault else None
    res = sim.simulate(duration_hours=hours, disturbances=dist, record_interval=180)
    X = np.hstack([res.measurements, res.manipulated_vars[:, :11]])
    df = pd.DataFrame(X, columns=COLS)
    df.insert(0, "time_h", res.time)
    # the row stored at exactly t_fault is recorded before the simulator applies the disturbance,
    # so the label starts at the first affected sample (t > t_fault)
    df.insert(1, "fault", 0 if not fault else np.where(res.time > t_fault + 1e-9, fault, 0))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_csv(path, index=False, float_format="%.6g")
    return name, f"{len(df)} rows, shutdown={res.shutdown} at {res.shutdown_time}"


def jobs():
    J = [(f"normal_train_s{s}.csv", s, 48.0, 0, 0) for s in range(11, 19)]
    J += [("normal_val.csv", 21, 48.0, 0, 0), ("normal_test.csv", 31, 48.0, 0, 0)]
    J += [(f"fault_test/d{f:02d}_te.csv", 2000 + f, 48.0, f, 8.0) for f in FAULTS]
    J += [(f"fault_train/d{f:02d}.csv", 1000 + f, 25.0, f, 1.0) for f in FAULTS]
    return J


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with Pool(int(os.environ.get("NPROC", os.cpu_count()))) as p:
        for name, msg in p.imap_unordered(run, jobs()):
            print(name, msg, flush=True)
