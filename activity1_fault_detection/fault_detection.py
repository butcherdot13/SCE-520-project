"""
Activity 1 - Generalised (fault-agnostic) fault detection for the TEP.

Detectors (all trained on NORMAL data only (6 runs x 48 h, first 2 h discarded); no fault labels are ever given to them):
  PCA       static PCA,   T^2 + Q (SPE) statistics
  DPCA      dynamic PCA   (lagged matrix, l = 2 lags), T^2 + Q
  DPCA-EWMA DPCA statistics passed through an EWMA filter (lambda = 0.1) to
            raise sensitivity to small, persistent faults

Number of retained PCs: parallel analysis (eigenvalues above those of
independent Gaussian data of the same size).
Control limits: empirical 99th percentile of each statistic on THREE INDEPENDENT
normal runs not used for fitting (normal_train_s17, s18, normal_val.csv), i.e. design false-alarm rate 1 % per
statistic.  An alarm is raised when T^2 OR Q exceeds its limit.

Metrics (per fault, on the independent test runs, fault introduced at 8 h):
  FAR   fraction of alarms in the fault-free part (2 h <= t < 8 h) and on normal_test.csv (t >= 2 h)
  FDR   detection rate = fraction of samples after onset that are in alarm
  Samples after onset start at the FIRST AFFECTED SAMPLE: the row stored at exactly
        t = 8 h is recorded before the simulator applies the disturbance and is excluded.
  delay CONFIRMATION delay = time from fault onset (8 h) to the sample that completes the
        first run of 6 consecutive alarms (Russell et al. 2000 persistence rule), i.e. when
        an operator could confirm the fault.  With 3-min sampling the shortest possible
        value is 18 min (first affected sample at 8.05 h + 5 further samples).
        "not detected" if no such run occurs.  streak_start_min gives the start of that run.
  pre_streak  True if a run of 6 consecutive alarms already occurs in 2 h <= t < 8 h,
        i.e. the detector would have declared a fault before it happened.

Usage:  python fault_detection.py [datadir] [outdir]
"""
import os
import sys

import numpy as np
import pandas as pd

DATA = sys.argv[1] if len(sys.argv) > 1 else "data"
OUT = sys.argv[2] if len(sys.argv) > 2 else "results"
VARS = [f"XMEAS{i+1}" for i in range(41)] + [f"XMV{i+1}" for i in range(11)]
T_FAULT = 8.0
DT_H = 0.05            # 3-min sampling
LAGS = 2
ALPHA = 0.99
EWMA_LAMBDA = 0.1
N_CONSEC = 6
FIT_SEEDS = range(11, 17)      # 6 normal runs to fit the models
LIMIT_SEEDS = (17, 18)        # + normal_val.csv: 3 runs to set the control limits
BURN_IN = 2.0          # h, start-up transient excluded from training, limits and FAR


def load(path):
    df = pd.read_csv(path)
    return df["time_h"].to_numpy(), df[VARS].to_numpy(float)


def burn(t, X):
    return X[t >= BURN_IN]


def lagged(X, l):
    if l == 0:
        return X
    n = X.shape[0]
    return np.hstack([X[l - j: n - j] for j in range(l + 1)])


def parallel_analysis(n, m, eig, seed=0, reps=20):
    rng = np.random.default_rng(seed)
    ref = np.zeros(m)
    for _ in range(reps):
        Z = rng.standard_normal((n, m))
        ref += np.sort(np.linalg.eigvalsh(np.cov(Z, rowvar=False)))[::-1]
    ref /= reps
    return int(max(1, np.sum(eig > ref)))


class PCADetector:
    def __init__(self, lags=0, ewma=None):
        self.lags, self.ewma = lags, ewma

    def fit(self, Xtr_list, Xval):
        Xl = np.vstack([lagged(X, self.lags) for X in Xtr_list])
        self.mu, self.sd = Xl.mean(0), Xl.std(0, ddof=1)
        self.sd[self.sd < 1e-8] = 1.0
        Z = (Xl - self.mu) / self.sd
        eig, vec = np.linalg.eigh(np.cov(Z, rowvar=False))
        order = np.argsort(eig)[::-1]
        self.eig, self.vec = eig[order], vec[:, order]
        self.a = parallel_analysis(*Z.shape, self.eig)
        self.P, self.lam = self.vec[:, :self.a], self.eig[:self.a]
        self.var_expl = self.eig[:self.a].sum() / self.eig.sum()
        st = [self.stats(X) for X in Xval]          # each calibration run separately
        T2, Q = np.concatenate([x[0] for x in st]), np.concatenate([x[1] for x in st])
        self.lim_T2, self.lim_Q = np.nanquantile(T2, ALPHA), np.nanquantile(Q, ALPHA)
        return self

    def stats(self, X):
        Z = (lagged(X, self.lags) - self.mu) / self.sd
        t = Z @ self.P
        T2 = np.sum(t ** 2 / self.lam, axis=1)
        Q = np.sum((Z - t @ self.P.T) ** 2, axis=1)
        if self.ewma:
            T2, Q = ewma(T2, self.ewma), ewma(Q, self.ewma)
        pad = np.full(self.lags, np.nan)      # first `lags` samples have no statistic
        return np.r_[pad, T2], np.r_[pad, Q]

    def alarms(self, X):
        T2, Q = self.stats(X)
        a_T2, a_Q = T2 > self.lim_T2, Q > self.lim_Q
        return a_T2, a_Q, a_T2 | a_Q, T2, Q


def ewma(x, lam):
    y = np.empty_like(x)
    y[0] = x[0]
    for k in range(1, len(x)):
        y[k] = lam * x[k] + (1 - lam) * y[k - 1]
    return y


def first_run(a, n):
    """index of the first element of the first run of n consecutive True values"""
    c = 0
    for i, v in enumerate(a):
        c = c + 1 if v else 0
        if c == n:
            return i - n + 1
    return None


def evaluate(det, t, X):
    a_T2, a_Q, a, T2, Q = det.alarms(X)
    pre = (t >= BURN_IN) & (t < T_FAULT) & ~np.isnan(T2)
    post = t > T_FAULT + 1e-9                       # first affected sample onward
    tp = t[post]
    i = first_run(a[post], N_CONSEC)
    return dict(FAR=a[pre].mean(), FDR_T2=a_T2[post].mean(), FDR_Q=a_Q[post].mean(),
                FDR=a[post].mean(),
                delay_min=None if i is None else (tp[i + N_CONSEC - 1] - T_FAULT) * 60,
                streak_start_min=None if i is None else (tp[i] - T_FAULT) * 60,
                pre_streak=first_run(a[pre], N_CONSEC) is not None,
                n_post=int(post.sum())), (T2, Q)


def main():
    os.makedirs(OUT, exist_ok=True)
    # first BURN_IN hours of every run are the simulator's start-up transient: not used
    Xtr = [burn(*load(os.path.join(DATA, f"normal_train_s{s}.csv"))) for s in FIT_SEEDS]
    Xval = [burn(*load(os.path.join(DATA, f"normal_train_s{s}.csv"))) for s in LIMIT_SEEDS]
    Xval.append(burn(*load(os.path.join(DATA, "normal_val.csv"))))
    tN, XN = load(os.path.join(DATA, "normal_test.csv"))
    XN = XN[tN >= BURN_IN]
    dets = {"PCA": PCADetector(0).fit(Xtr, Xval),
            "DPCA": PCADetector(LAGS).fit(Xtr, Xval),
            "DPCA-EWMA": PCADetector(LAGS, EWMA_LAMBDA).fit(Xtr, Xval)}
    info = []
    for name, d in dets.items():
        _, _, aN, _, _ = d.alarms(XN)
        info.append(dict(detector=name, n_PC=d.a, var_explained=round(d.var_expl, 3),
                         lim_T2=d.lim_T2, lim_Q=d.lim_Q, FAR_normal_test=np.nanmean(aN[d.lags:])))
    pd.DataFrame(info).to_csv(os.path.join(OUT, "detector_summary.csv"), index=False)
    rows, traces = [], {}
    for f in range(1, 21):
        p = os.path.join(DATA, "fault_test", f"d{f:02d}_te.csv")
        t, X = load(p)
        for name, d in dets.items():
            m, tr = evaluate(d, t, X)
            rows.append(dict(fault=f, detector=name, **m))
            traces[(f, name)] = (t, *tr)
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(OUT, "detection_results_long.csv"), index=False)
    wide = res.pivot(index="fault", columns="detector",
                     values=["FDR", "delay_min", "streak_start_min", "FAR", "pre_streak"])
    wide.columns = [f"{a}_{b}" for a, b in wide.columns]
    wide.to_csv(os.path.join(OUT, "detection_results_by_fault.csv"))
    np.savez_compressed(os.path.join(OUT, "statistics_traces.npz"),
                        **{f"f{f:02d}_{n}": np.vstack(v) for (f, n), v in traces.items()},
                        **{f"lim_{n}": np.array([d.lim_T2, d.lim_Q]) for n, d in dets.items()})
    print(pd.DataFrame(info).to_string(index=False))
    print(wide.round(3).to_string())


if __name__ == "__main__":
    main()
