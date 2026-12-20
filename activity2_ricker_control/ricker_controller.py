"""
Activity 2 - Ricker (1996)-style plantwide decentralized control of the TEP.

Implemented as a controller plugin for the jkitchin TEP simulator
(controller.calculate(xmeas, xmv, step) is called every 1 s of simulated time).

Structure (see README / report for the pairing table and the differences from Ricker):
  * Production index Fp (% of base) sets all feed / outflow setpoints by ratio
    (Ricker's "ratio" structure); Fp is trimmed by a slow production-rate loop
    and cut back by a high-reactor-pressure override.
  * Inner flow loops:  A, D, E, C feeds, purge, separator underflow, stripper underflow.
  * Outer loops:
      stripper level  -> stripper-underflow / Fp ratio
      separator level -> separator-underflow / Fp ratio
      reactor pressure-> purge / Fp ratio
      reactor level   -> separator-temperature setpoint (cascade)
      separator temp  -> condenser cooling-water valve
      reactor temp    -> reactor cooling-water valve
      %G in product   -> Eadj (D/E feed split)
      %A in reactor feed (yA)      -> A-feed ratio
      %A+C in reactor feed (yAC)   -> (A + C)-feed ratio
  * Fixed: compressor recycle valve (XMV5), stripper steam valve (XMV9), agitator (XMV12).

All indices below are 0-based (XMEAS(n) -> xmeas[n-1]).
"""
import numpy as np

DT_H = 1.0 / 3600.0  # simulator step (h)


class PI:
    """Velocity-form PI: u_k = u_{k-1} + Kc*[(e_k - e_{k-1}) + Ts/Ti*e_k], e = sp - y."""

    def __init__(self, kc, ti, ts, lo=-np.inf, hi=np.inf):
        self.kc, self.ti, self.ts, self.lo, self.hi = kc, ti, ts, lo, hi
        self.e_old = None

    def __call__(self, u, sp, y):
        e = sp - y
        if self.e_old is None:
            self.e_old = e
        du = self.kc * ((e - self.e_old) + (self.ts / self.ti * e if self.ti > 0 else 0.0))
        self.e_old = e
        return float(np.clip(u + du, self.lo, self.hi))


class RickerController:
    name = "ricker1996"

    # base-case (Downs & Vogel mode 1) values used for initialisation
    BASE = dict(FA=0.25052, FD=3664.0, FE=4509.3, FC=9.3477, Fpurge=0.33712,
                Fsep=25.16, Fstr=22.949)

    def __init__(self, sp=None, tuning_scale=1.0, xmv0=None, use_overrides=True):
        b = self.BASE
        self.Fp = 100.0
        self.r = dict(A=b["FA"] / 100, D=b["FD"] / 100, E=b["FE"] / 100, C=b["FC"] / 100,
                      purge=b["Fpurge"] / 100, sep=b["Fsep"] / 100, str=b["Fstr"] / 100)
        self.Eadj = 0.0
        # Setpoints of the supervisory CVs (defaults = base-case steady state)
        self.sp = dict(prod=22.949, P=2705.0, Lr=75.0, Tr=120.40, Lsep=50.0, Lstr=50.0,
                       G=53.83, yA=32.188, yAC=32.188 + 26.383, Pmax=2950.0)
        if sp:
            self.sp.update(sp)
        self.Tsep_sp = 80.109
        self.xmv0 = xmv0
        self.use_overrides = use_overrides
        k = tuning_scale
        s = DT_H
        # inner flow loops (valve % per engineering unit)
        self.fA = PI(0.5 * 100 / 1.017, 0.003, s, 0, 100)
        self.fD = PI(0.5 * 100 / 5811., 0.003, s, 0, 100)
        self.fE = PI(0.5 * 100 / 8354., 0.003, s, 0, 100)
        self.fC = PI(0.5 * 100 / 15.25, 0.003, s, 0, 100)
        self.fpurge = PI(0.5 * 40.06 / 0.33712, 0.003, s, 0, 100)
        self.fsep = PI(0.5 * 38.10 / 25.16, 0.003, s, 0, 100)
        self.fstr = PI(0.5 * 46.53 / 22.949, 0.003, s, 0, 100)
        # temperature loops
        self.Tr = PI(-8.0 * k, 0.03, s, 0, 100)      # reactor T -> reactor CW valve
        self.Tsep = PI(-4.0 * k, 0.05, s, 0, 100)    # separator T -> condenser CW valve
        # level / pressure loops acting on ratios (ratio units = flow per % Fp)
        self.Lstr = PI(-0.002 * k, 0.5, s, 0.05, 0.5)    # stripper level -> r_str
        self.Lsep = PI(-0.002 * k, 0.5, s, 0.05, 0.5)    # separator level -> r_sep
        self.P = PI(-2.0e-5 * k, 0.3, s, 0.0, 0.02)      # reactor pressure -> r_purge
        self.Lr = PI(0.5 * k, 1.0, s, 60.0, 100.0)       # reactor level -> T_sep setpoint
        # composition / production loops (sampled)
        self.yA = PI(1.0e-4 * k, 1.0, 0.1, 0.0, 0.02)    # yA -> r_A      (6-min analyser)
        self.yAC = PI(2.0e-3 * k, 1.0, 0.1, 0.02, 0.3)   # yAC -> r_A + r_C
        self.G = PI(0.01 * k, 2.0, 0.25, -0.3, 0.3)      # %G -> Eadj    (15-min analyser)
        self.prod = PI(2.0 * k, 1.0, 0.1, 50.0, 130.0)   # production -> Fp
        self.override_active = False
        self.Fp_pending = 0.0
        self.FP_RAMP = 10.0   # % of base production per hour
        self.log = []

    def calculate(self, xmeas, xmv, step):
        u = np.array(xmv, dtype=float).copy()
        if self.xmv0 is not None and step == 0:
            u[:] = self.xmv0
        sp, r = self.sp, self.r
        # ---- sampled supervisory loops --------------------------------------
        if step % 360 == 0:              # every 0.1 h (analyser cycle for yA, yAC)
            rAC = r["A"] + r["C"]
            r["A"] = self.yA(r["A"], sp["yA"], xmeas[22])
            rAC = self.yAC(rAC, sp["yAC"], xmeas[22] + xmeas[24])
            r["C"] = max(rAC - r["A"], 0.0)
            self.Fp = self.prod(self.Fp, sp["prod"], xmeas[16])
        if step % 900 == 0:              # every 0.25 h (product analyser)
            self.Eadj = self.G(self.Eadj, sp["G"], xmeas[39])
        if self.Fp_pending != 0.0:       # rate-limited feedforward for production changes
            d = float(np.clip(self.Fp_pending, -self.FP_RAMP * DT_H, self.FP_RAMP * DT_H))
            self.Fp += d
            self.Fp_pending -= d
        # high reactor-pressure override on Fp (Ricker loop 18)
        if self.use_overrides and xmeas[6] > sp["Pmax"]:
            self.Fp = max(self.Fp - 0.5 * (xmeas[6] - sp["Pmax"]) * DT_H, 50.0)
            self.override_active = True
        else:
            self.override_active = False
        # ---- continuous outer loops ----------------------------------------
        r["str"] = self.Lstr(r["str"], sp["Lstr"], xmeas[14])
        r["sep"] = self.Lsep(r["sep"], sp["Lsep"], xmeas[11])
        r["purge"] = self.P(r["purge"], sp["P"], xmeas[6])
        self.Tsep_sp = self.Lr(self.Tsep_sp, sp["Lr"], xmeas[7])
        # ---- inner loops -----------------------------------------------------
        Fp = self.Fp
        u[2] = self.fA(u[2], r["A"] * Fp, xmeas[0])
        u[0] = self.fD(u[0], r["D"] * Fp * (1 + self.Eadj), xmeas[1])
        u[1] = self.fE(u[1], r["E"] * Fp * (1 - self.Eadj), xmeas[2])
        u[3] = self.fC(u[3], r["C"] * Fp, xmeas[3])
        u[5] = self.fpurge(u[5], r["purge"] * Fp, xmeas[9])
        u[6] = self.fsep(u[6], r["sep"] * Fp, xmeas[13])
        u[7] = self.fstr(u[7], r["str"] * Fp, xmeas[16])
        u[9] = self.Tr(u[9], sp["Tr"], xmeas[8])
        u[10] = self.Tsep(u[10], self.Tsep_sp, xmeas[10])
        # XMV5 (recycle), XMV9 (steam), XMV12 (agitator) held at their current values
        if step % 180 == 0:
            self.log.append((step * DT_H, Fp, self.Eadj, r["A"], r["C"], r["purge"],
                             r["sep"], r["str"], self.Tsep_sp, int(self.override_active)))
        return u

    def set_setpoint(self, key, value):
        # production-rate change: feedforward step in the production index Fp
        # (Ricker sets throughput through Fp; the feedback loop only trims it)
        # applied as a ramp of at most FP_RAMP % per hour to avoid upsetting
        # reactor pressure and level
        if key == "prod":
            self.Fp_pending += self.Fp * (value / self.sp["prod"] - 1.0)
        self.sp[key] = value
