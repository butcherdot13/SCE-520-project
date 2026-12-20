"""Write report_text.json (the report's content blocks) using numbers from report_data.json."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "report_data.json")))
ds = D["det_stats"]
spf = D["sp_final"]
nsd = D["n_shutdown"]

GITHUB = "https://github.com/<your-username>/SCE520-TEP-project"   # replace before submission

B = []
def add(t, x=None, **k):
    d = {"t": t}
    if x is not None:
        d["x"] = x
    d.update(k)
    B.append(d)

pct = lambda v: f"{100 * v:.1f} %"

# ------------------------------------------------------------------ title
add("title", "Fault Detection and Plantwide Decentralized Control of the Tennessee Eastman Process")
add("sub", "SCE 520 – Intelligent Process Control, Term 261")
add("sub", "Graded project report: Activity 1 (fault detection) and Activity 2 (Ricker's decentralized control)")
add("sub", "Student: ____________________     ID: ____________")
add("sub", f"Code, data and reproduction instructions: {GITHUB}")
add("pb")

# ------------------------------------------------------------------ 1 intro
add("h1", "1. Introduction")
add("p", "The Tennessee Eastman Process (TEP), published by Downs and Vogel (1993), is a simulation of a real "
    "chemical plant that has become the standard benchmark for plantwide control and process monitoring. "
    "Four gaseous reactants (A, C, D, E) and an inert (B) react in a two-phase reactor to form two liquid "
    "products G and H and a by-product F. The reactor effluent is cooled in a condenser, separated in a "
    "vapour–liquid separator, the vapour is recycled through a compressor, a purge removes inerts and "
    "by-product, and a stripper recovers the products. The plant has 41 measured variables (XMEAS), "
    "12 manipulated variables (XMV), 20 pre-programmed process disturbances IDV(1)–IDV(20), and it is "
    "open-loop unstable, so a regulatory control layer is required before anything else can be studied.")
add("p", "This report covers two activities that use the same simulator. Activity 1 develops and validates a "
    "fault-agnostic detector that must flag any of the 20 disturbances without being told which one occurred. "
    "Activity 2 studies, reproduces and evaluates the plantwide decentralized control structure of Ricker (1996). "
    "All simulations use the Python TEP simulator of Kitchin (github.com/jkitchin/tennessee-eastman-profbraatz, "
    "commit 9a6c8e5), which reimplements the Fortran code of Downs and Vogel with the modifications of Russell, "
    "Chiang and Braatz, including the closed-loop decentralized controller of temain_mod.f.")

# ------------------------------------------------------------------ 2 Activity 1
add("h1", "2. Activity 1 – Fault detection for the TEP")
add("h2", "2.1 Literature")
add("p", "Data-driven monitoring of the TEP is dominated by multivariate statistical process monitoring (MSPM). "
    "Principal component analysis (PCA) projects the standardised measurements onto a low-dimensional "
    "subspace and monitors Hotelling's T² in that subspace and the squared prediction error Q (SPE) in the "
    "residual space (Jackson and Mudholkar, 1979; Kresta, MacGregor and Marlin, 1991). Because TEP data are "
    "strongly autocorrelated, Ku, Storer and Georgakis (1995) proposed dynamic PCA (DPCA), which applies PCA "
    "to a matrix augmented with time-lagged copies of the variables. Russell, Chiang and Braatz (2000) compared "
    "PCA, DPCA and canonical variate analysis (CVA) on all 21 TEP faults and showed that (i) most step faults "
    "are detected by every method, (ii) faults IDV(3), IDV(9) and IDV(15) are practically undetectable by all of "
    "them, because their effect is buried in normal variability and compensated by the controllers, and "
    "(iii) dynamic methods give somewhat shorter detection delays. Later work introduced kernel PCA, independent "
    "component analysis, slow feature analysis, and supervised and unsupervised deep networks (autoencoders, "
    "LSTMs); Rieth et al. (2017) published a large simulated TEP dataset for such methods. Since the task here "
    "is *detection without fault identity*, only methods trained on normal data are admissible as the primary "
    "detector; supervised classifiers would use fault labels and are therefore not used.")

add("h2", "2.2 Data generation and analysis")
add("p", "All data were generated with the closed-loop simulator (1-s integration, measurements stored every "
    "3 min, as in the Braatz benchmark files). Each run uses its own random seed, so training, calibration and "
    "test data are statistically independent. The 52 monitored variables are XMEAS(1–41) and XMV(1–11) "
    "(the agitator speed XMV(12) is constant and was excluded, as in the benchmark).")
add("table", header=["Dataset", "Runs", "Length", "Fault onset", "Use"],
    widths=[2300, 1500, 1500, 1500, 2838], left=True,
    rows=[["normal_train_s11–s16", "6 (seeds 11–16)", "48 h each", "–", "Fit the PCA/DPCA models"],
          ["normal_train_s17, s18, normal_val", "3 (seeds 17, 18, 21)", "48 h each", "–", "Set the 99 % control limits"],
          ["normal_test", "1 (seed 31)", "48 h", "–", "Independent false-alarm check"],
          ["fault_train/dXX", "20 (seeds 1001–1020)", "25 h", "1 h", "Data analysis (fault signatures) only"],
          ["fault_test/dXX_te", "20 (seeds 2001–2020)", "48 h", "8 h", "Validation of the detectors"]])
add("cap", "Table 1. Datasets generated for Activity 1 (961 samples per 48-h run). The first 2 h of every run are the simulator's start-up transient and are excluded from fitting, limit setting and false-alarm counting. All files are CSV with columns "
    "time_h, fault label (used only for scoring), XMEAS1–41 and XMV1–11.")
add("p", "Figure 1 summarises how each fault shows up in the data: the mean shift of every variable after the "
    "fault, in units of its normal-operation standard deviation, from the fault training runs "
    "(fault_signatures_meanshift_sd.csv). Three groups appear. (i) Faults that move many variables: IDV(6) "
    "(26 variables shifted by more than 3 SD), IDV(2) (13), IDV(13) (8) and IDV(1) (7). (ii) Faults that the "
    "controllers absorb so that the shift appears almost only in one manipulated variable: IDV(4) and IDV(17) "
    "in the reactor cooling-water valve XMV(10) (7.0 and 5.7 SD; IDV(17) also lowers the reactor cooling-water "
    "outlet temperature XMEAS(21) by 29 SD), IDV(7) in the C-feed valve XMV(4) (12.2 SD), IDV(12) and IDV(13) in "
    "the steam valve XMV(9), IDV(20) in the recycle valve XMV(5) and IDV(18) in the separator cooling-water outlet "
    "temperature XMEAS(22). (iii) Faults with no mean shift above 2 SD: IDV(3), (5), (9), (10), (11), (14), (15), "
    "(16) and (19). Random-variation and sticking faults in group (iii), such as IDV(11) and IDV(14), change "
    "the variance and dynamics rather than the mean and are still detectable; IDV(3), (9) and (15) show neither. "
    "With the base controller the plant shuts down under IDV(6) (high reactor pressure) and IDV(18), "
    "so these runs are shorter.")
add("img", f="activity1_fault_detection/results/fig_a1_fault_signatures.png", w=6.5)
add("cap", "Figure 1. Fault signatures: mean shift of each monitored variable after fault onset (training runs, "
    "2–25 h after onset), in normal-operation standard deviations, clipped at ±5.")

add("h2", "2.3 Fault detection methodology")
add("p", "Three detectors of increasing complexity were built. All are fitted on the normal training data only.")
add("n", "**PCA.** The 52 variables are standardised with the training mean and standard deviation. The number "
    "of retained components a is chosen by parallel analysis (components whose eigenvalue exceeds that of "
    "independent Gaussian data of the same size). For a sample x, the scores are t = Pᵀx and")
add("eq", "T² = Σ_{i=1..a} t_{i}² / λ_{i}        Q = ‖x − P Pᵀx‖²")
add("n", "**DPCA.** The same model applied to the lagged vector [x(k), x(k−1), x(k−2)] (l = 2 lags, 156 columns), "
    "which captures the serial and cross-correlation of the closed-loop data (Ku et al., 1995; Russell et al., 2000).")
add("n", "**DPCA-EWMA.** The DPCA statistics are filtered with an exponentially weighted moving average, "
    "s̄(k) = λ s(k) + (1 − λ) s̄(k−1), λ = 0.1. Averaging reduces noise so that small but persistent changes "
    "accumulate above the limit; the price is a longer delay for large faults.")
add("p", "**Control limits.** Rather than the theoretical F and χ² limits, which assume independent Gaussian "
    "samples and give too many false alarms on autocorrelated data, each limit is the empirical 99th "
    "percentile of the statistic on three normal runs that were not used to fit the model. A sample is in alarm when T² or Q "
    "exceeds its limit. A fault is **confirmed** when six consecutive samples are in alarm (the persistence "
    "rule of Russell et al., 2000), which protects against declaring a detection on an isolated false alarm. "
    "The **confirmation delay** is the time from fault onset (8 h) to the sample that completes the first such "
    "six-sample streak, i.e. the moment an operator could confirm the fault; with 3-min sampling a streak that "
    "starts at the first affected sample is confirmed 15 min after it starts, so the shortest possible delay is "
    "18 min. The data row stored at exactly 8.00 h is recorded before the simulator applies the disturbance, so it "
    "is treated as fault-free and all post-onset statistics start at the first affected sample (8.05 h). "
    "**Detection rate (FDR)** is the fraction of samples from the first affected sample onward that are in alarm, and the **false-alarm rate (FAR)** is the fraction of alarm samples in fault-free data "
    "(2–8 h of each test run, before onset, and the independent normal test run from 2 h on). A run is also "
    "flagged if a six-sample alarm streak occurs before onset, which would have been a false confirmation.")
add("table", data="det_summary")
add("cap", "Table 2. Fitted detectors. Limits are 99th percentiles on three calibration runs; FAR is measured "
    "on the separate normal test run (t ≥ 2 h).")

add("h2", "2.4 Validation and performance evaluation")
add("p", f"Table 3 gives the per-fault results on the 20 independent test runs and Figure 2 plots them. "
    f"Averaged over all 20 faults, the detection rate is {pct(ds['PCA']['mean_FDR'])} for PCA, "
    f"{pct(ds['DPCA']['mean_FDR'])} for DPCA and {pct(ds['DPCA-EWMA']['mean_FDR'])} for DPCA-EWMA. "
    f"Under the six-consecutive-alarm rule, PCA confirms {ds['PCA']['n_detected']} and DPCA "
    f"{ds['DPCA']['n_detected']} of the 20 faults, and neither produces a six-alarm streak before onset in any "
    f"test run. DPCA-EWMA confirms an alarm after onset in all {ds['DPCA-EWMA']['n_detected']} runs, but it had "
    f"already produced a six-alarm streak before onset in {ds['DPCA-EWMA']['n_pre_streak']} of the 20 runs, and its "
    f"mean pre-fault false-alarm rate is {pct(ds['DPCA-EWMA']['mean_FAR_pre'])}. Its post-onset confirmations are "
    "therefore not on their own evidence of detection. All results come from one test run per fault, which "
    "limits how reliable any single detection rate or delay is.")
add("p", "The faults fall into four groups. **Step and sticking faults with large effects** (IDV 1, 2, 4, 6, 7, 12, "
    "14) are detected by all three detectors with detection rates of 98.4–100 % and confirmation delays of 18–57 min; "
    "IDV(6) and IDV(18) are confirmed (after 18 min and 3.3 h) before the plant shuts down. **Slow or drifting faults** "
    "(IDV 8, 13, 17, 18) reach 82–97 % with confirmation delays of 1.5–3.3 h, which reflects how slowly they develop rather than a "
    "weakness of the detector. **Random-variation and unknown faults** (IDV 10, 11, 16, 19, 20) are where the "
    "methods differ: DPCA improves on PCA (for example IDV 11: 73.8 → 90.6 %). EWMA filtering raises the detection "
    "rates much further (IDV 10: 29.0 → 80.0 %; IDV 16: 6.0 → 37.6 %; IDV 19: 20.5 → 99.1 %; IDV 20: 46.2 → 96.8 %), "
    "but because the same detector also alarms persistently before onset in 15 of 20 runs, these gains are "
    "indicative only and are not used as the main result. "
    "**Compensated or undetectable faults**: IDV(5) is confirmed within 18–24 min, but its alarms stop about 10 h after onset "
    "once the controllers have moved the condenser cooling water to compensate (Figure 3), so its detection rate is "
    "only 27–44 %; IDV(3), IDV(9) and IDV(15) stay at 2–6 %, which is the false-alarm level. PCA and DPCA do not "
    "confirm these three faults. DPCA-EWMA reports confirmations for them (after 243, 2127 and 768 min), but in the "
    "IDV(3) and IDV(9) runs it had already alarmed persistently before onset, so these three results are treated as "
    "inconclusive under EWMA, not as detections. These results agree with Russell et al. (2000).")
add("p", "**False alarms.** On the independent normal test run the false-alarm rates are 1.5 % (PCA), 2.5 % (DPCA) "
    "and 4.0 % (DPCA-EWMA), close to or above the 1 % design value per statistic (an alarm on either of two "
    "statistics roughly doubles it). In the fault-free hours of the 20 test runs, however, the rate varies from run "
    "to run, and DPCA-EWMA exceeds 30 % in three runs (those of IDV 3, 17 and 19). More importantly, DPCA-EWMA "
    "produces a six-sample alarm streak before onset in 15 of the 20 test runs, so it would have falsely confirmed "
    "a fault in most runs; PCA and DPCA do so in none. Different random seeds give slightly different normal "
    "operating points, and EWMA filtering turns such small persistent offsets into alarms. **DPCA is therefore the "
    "primary result of this activity.** DPCA-EWMA is reported only as an exploratory channel for slow and "
    "random-variation faults; it would need limits calibrated on many more normal runs before its detections could "
    "be trusted. Because each fault was tested with a single run, the per-fault rates and delays should be read as "
    "single realisations, not as estimates with known uncertainty.")
add("table", data="det_results", size=15)
add("cap", "Table 3. Detection rate FDR (%, from the first affected sample), confirmation delay (min from onset to the "
    "sixth consecutive alarm; n.d. = never confirmed), pre-fault false-alarm rate (%) and whether DPCA-EWMA produced a "
    "six-sample alarm streak before onset (one test run per fault). D-EWMA = DPCA-EWMA.")
add("img", f="activity1_fault_detection/results/fig_a1_detection_rate_delay.png", w=6.5)
add("cap", "Figure 2. Detection rate (top) and confirmation delay (bottom, log scale) for each fault and detector, one "
    "test run per fault. Open markers at 'n.d.': never confirmed under the six-consecutive-alarm rule. DPCA-EWMA "
    "values are exploratory (pre-onset alarm streaks in 15 of 20 runs).")
add("img", f="activity1_fault_detection/results/fig_a1_dpca_charts.png", w=6.5)
add("cap", "Figure 3. DPCA T² and Q charts for a step fault in feed composition (IDV 1), a condenser cooling-water "
    "step that the controllers compensate (IDV 5), a random reactor cooling-water fault (IDV 11) and a "
    "sticking condenser valve (IDV 15).")

add("h2", "2.5 Limitations and improvements")
add("b", "**Undetectable faults.** IDV(3), IDV(9) and IDV(15) remain essentially undetected, in agreement with the "
    "literature. Their effect on the measurements is smaller than normal variability, so no detector trained only "
    "on normal data can flag them without an unacceptable false-alarm rate. This should be reported as a "
    "property of the process and its control system, not hidden.")
add("b", "**Compensated faults.** For IDV(5) the controllers move the condenser cooling water to restore the "
    "process; the fault is visible as an MV change. Detection of such faults relies on including the XMVs in the "
    "monitored set, which was done here.")
add("b", "**One test run per fault.** Each fault was validated on a single 48-h run, so a detection rate or "
    "delay is one realisation. Several runs per fault with different seeds would give confidence intervals and "
    "would make the comparison between detectors statistically meaningful.")
add("b", "**Single operating mode.** The models are valid for the base case only; a setpoint or mode change "
    "would be flagged as a fault. Adaptive (recursive or moving-window) PCA or mode-specific models would be needed.")
add("b", "**Linearity.** PCA/DPCA are linear; kernel PCA, autoencoders or slow-feature analysis could capture "
    "nonlinear and dynamic structure better, particularly for random-variation faults.")
add("b", "**Delay versus sensitivity.** EWMA filtering raises sensitivity for slow faults but delays detection of "
    "large step faults; running unfiltered and filtered statistics in parallel combines both.")
add("b", "**Diagnosis (optional).** Contribution plots of T² and Q, or reconstruction-based contributions, would "
    "point to the variables responsible; Figure 1 shows that fault signatures are distinct enough for a "
    "supervised classifier to identify most step faults once a fault has been detected.")

# ------------------------------------------------------------------ 3 Activity 2
add("pb")
add("h1", "3. Activity 2 – Plantwide decentralized control of the TEP")
add("h2", "3.1 The control problem (Downs and Vogel, 1993)")
add("p", "Downs and Vogel defined the control objectives: maintain the process variables at desired values, "
    "keep operating conditions within equipment constraints, minimise variability of product rate and quality "
    "during disturbances, minimise valve movement, and recover quickly from disturbances and production or "
    "product-mix changes. The plant shuts down if the reactor pressure exceeds 3000 kPa, the reactor level "
    "leaves 2–24 m³ (approximately 0–100 % of the measured range), the reactor temperature exceeds 175 °C, or "
    "the separator or stripper levels leave their limits. Base case (mode 1): G/H = 50/50, production "
    "22.9 m³/h of stripper underflow, reactor pressure 2705 kPa, reactor level 75 %, reactor temperature 120.4 °C.")
add("h2", "3.2 Ricker's design approach")
add("p", "Ricker (1996) designed a decentralized (multi-loop PI) structure for the TEP and compared it with his "
    "nonlinear model predictive controller, concluding that a well-designed decentralized scheme performs "
    "about as well. The key ideas of the design, which this implementation follows, are:")
add("b", "**Throughput set at the feeds.** The production rate is set by a production index Fp that multiplies "
    "the setpoints of all feed flows and outflows (ratio control), rather than by the product valve. This keeps the "
    "material balance consistent when throughput changes.")
add("b", "**Inventory control in the direction of flow away from the throughput manipulator.** Separator and "
    "stripper levels are controlled by the ratios of their outflows to Fp, and reactor pressure (the gas "
    "inventory) by the purge-to-Fp ratio.")
add("b", "**Reactor level through the separator temperature.** Reactor liquid inventory is governed by how much "
    "condensable material is recycled; Ricker therefore controls reactor level by cascading to the separator "
    "temperature setpoint, which in turn is controlled with the condenser cooling water.")
add("b", "**Composition control with ratio trims.** %G in the product is controlled by adjusting the D/E feed "
    "split (Eadj); the A and A+C concentrations in the reactor feed (yA, yAC) are controlled by trimming the A and "
    "C feed ratios.")
add("b", "**Constraint handling by overrides.** An override reduces Fp when the reactor pressure approaches its "
    "shutdown limit, sacrificing throughput to keep the plant running.")
add("b", "**Variables at constraints fixed.** Variables that are at a constraint at the economic optimum, such as "
    "the compressor recycle and stripper steam valves, are not used for feedback (Larsson et al., 2001, "
    "summarise this choice).")

add("h2", "3.3 Controlled, manipulated and disturbance variables and loop pairings")
add("p", "Table 4 lists the loops as implemented. The CVs are the 7 flows of the inner layer, the three liquid "
    "inventories, reactor pressure, reactor and separator temperatures, production rate, %G in product and "
    "the two reactor-feed compositions. The MVs are XMV(1)–XMV(4), XMV(6)–XMV(8), XMV(10)–XMV(11) for the "
    "inner loops and the set-point quantities Fp, the five ratios, Eadj and T_sep,sp for the outer loops. "
    "XMV(5) (compressor recycle), XMV(9) (stripper steam) and XMV(12) (agitator) are held constant. The DVs "
    "are the 20 disturbances IDV(1)–IDV(20) described in Table 3, plus the measurement noise of all sensors.")
add("table", header=["Loop", "Controlled variable", "Manipulated variable", "Kc", "τI (h)", "Ts"],
    widths=[700, 3000, 3100, 1000, 900, 938], size=16, left=False,
    rows=[["1", "A feed flow, XMEAS(1) (kscmh)", "A feed valve XMV(3); SP = r_{A}·Fp", "49.2 %/kscmh", "0.003", "1 s"],
          ["2", "D feed flow, XMEAS(2) (kg/h)", "D feed valve XMV(1); SP = r_{D}·Fp·(1+Eadj)", "0.0086", "0.003", "1 s"],
          ["3", "E feed flow, XMEAS(3) (kg/h)", "E feed valve XMV(2); SP = r_{E}·Fp·(1−Eadj)", "0.0060", "0.003", "1 s"],
          ["4", "A+C feed flow, XMEAS(4) (kscmh)", "A+C feed valve XMV(4); SP = r_{C}·Fp", "3.28", "0.003", "1 s"],
          ["5", "Purge flow, XMEAS(10)", "Purge valve XMV(6); SP = r_{purge}·Fp", "59.4", "0.003", "1 s"],
          ["6", "Separator underflow, XMEAS(14)", "Separator liquid valve XMV(7); SP = r_{sep}·Fp", "0.76", "0.003", "1 s"],
          ["7", "Stripper underflow, XMEAS(17)", "Product valve XMV(8); SP = r_{str}·Fp", "1.01", "0.003", "1 s"],
          ["8", "Production rate, XMEAS(17)", "Production index Fp (ramped feed-forward + PI trim)", "2.0", "1.0", "6 min"],
          ["9", "Stripper level, XMEAS(15)", "Ratio r_{str}", "−0.002", "0.5", "1 s"],
          ["10", "Separator level, XMEAS(12)", "Ratio r_{sep}", "−0.002", "0.5", "1 s"],
          ["11", "Reactor level, XMEAS(8)", "Separator temperature setpoint T_{sep,sp}", "0.5", "1.0", "1 s"],
          ["12", "Reactor pressure, XMEAS(7)", "Ratio r_{purge}", "−2×10^{−5}", "0.3", "1 s"],
          ["13", "%G in product, XMEAS(40)", "D/E split Eadj", "0.01", "2.0", "15 min"],
          ["14", "A in reactor feed yA, XMEAS(23), raw mol % (Ricker: A/(A+C))", "Ratio r_{A}", "1×10^{−4}", "1.0", "6 min"],
          ["15", "%A+C in reactor feed yAC, XMEAS(23)+(25)", "Sum r_{A} + r_{C}", "0.002", "1.0", "6 min"],
          ["16", "Reactor temperature, XMEAS(9)", "Reactor cooling-water valve XMV(10)", "−8.0", "0.03", "1 s"],
          ["17", "Separator temperature, XMEAS(11)", "Condenser cooling-water valve XMV(11)", "−4.0", "0.05", "1 s"],
          ["18", "Reactor pressure > 2950 kPa (override)", "Reduce Fp at 0.5 %/h per kPa above limit", "–", "–", "1 s"]])
add("cap", "Table 4. Loop pairings and PI tuning of the implemented Ricker-style structure (velocity-form PI, "
    "error = SP − PV, gains in engineering units of MV per unit of CV). Set-points are the Downs–Vogel base-case values.")
add("p", "Figure 4 shows the structure on the flowsheet.")
add("img", f="activity2_ricker_control/results/fig_a2_control_structure.png", w=6.5)
add("cap", "Figure 4. Ricker-style plantwide control structure as implemented. Numbered bubbles are the loops of Table 4.")

add("h2", "3.4 Implementation")
add("p", "The structure is implemented as a controller class (ricker_controller.py) that the simulator calls every "
    "integration step (1 s) with the current measurements and valve positions and that returns new valve "
    "positions. Each loop is a velocity-form PI controller with output clamping (which also gives anti-windup). "
    "Analyser-based loops (yA, yAC every 6 min; %G every 15 min) execute only at their analyser sampling "
    "interval. The controller is initialised at the base-case steady state (Fp = 100 %, ratios = base flows / 100) "
    "so the plant starts bumplessly. A production-rate setpoint change is applied as a feed-forward change in Fp, "
    "ramped at 10 %/h, while the PI trim (loop 8) removes the remaining offset. The tuning in Table 4 was "
    "obtained by sequential closing of loops from fast to slow (flows, temperatures, inventories, compositions, "
    "production) and trial-and-error on normal operation and the setpoint changes.")
add("p", "Scenarios simulated (24 h each, seed 4242, run_scenarios.py): normal operation; four setpoint "
    "changes at t = 2 h (production −15 %, reactor pressure −60 kPa, %G −3 mol %, reactor level 75 → 65 %); "
    "and each disturbance IDV(1)–IDV(20) switched on at t = 1 h. For comparison, every disturbance case was also "
    "run with the simulator's built-in base decentralized structure (temain_mod.f, a Lyman–Georgakis-type "
    "scheme with cascaded PI loops). Performance measures, computed from t = 2 h to 24 h, are: whether the "
    "plant shut down, the standard deviation of production rate and of %G in product (product rate and "
    "quality variability are Downs and Vogel's main criteria), and the maximum reactor pressure "
    "(distance to the 3000 kPa shutdown limit).")

add("h2", "3.5 Differences from Ricker's original structure")
add("p", "The following differences should be kept in mind when comparing with Ricker (1996):")
add("b", "**Simulator.** Ricker used the original Fortran TE code in MATLAB/Simulink; here a Python "
    "reimplementation with explicit 1-s Euler integration is used. Noise realisations differ.")
add("b", "**Set-points.** The Downs–Vogel base-case set-points (reactor pressure 2705 kPa, reactor level 75 %) were "
    "kept instead of Ricker's optimised mode-1 set-points; the move to a lower reactor level is tested as a "
    "setpoint change.")
add("b", "**Fixed valves.** The compressor recycle and stripper steam valves are held at their base-case "
    "positions rather than at the values Ricker selected from his steady-state optimisation.")
add("b", "**Tuning.** Ricker's controller parameters were not available to me in full; the tuning in Table 4 is my own.")
add("b", "**Overrides.** Only the high-reactor-pressure override on Fp is implemented; Ricker's additional "
    "override logic for the loss of A feed (IDV 6) and other constraint handling is not.")
add("b", "**Production change.** A ramped feed-forward on Fp is added to the production loop to limit the "
    "pressure and level transients during throughput changes.")
add("b", "**Loop 14 (A composition).** This implementation controls the raw mole percent of A in the reactor feed, "
    "XMEAS(23). Ricker's loop uses A expressed relative to A + C, i.e. XMEAS(23)/(XMEAS(23) + XMEAS(25)), which "
    "decouples it from loop 15 (yAC). With the raw measurement the two composition loops interact more, which is one "
    "likely reason for the larger IDV(1) transient (Section 3.6).")
add("b", "**Loop list.** The loop list was reconstructed from Ricker's paper and secondary descriptions "
    "(e.g. Larsson et al., 2001); minor details of his structure may differ.")

add("h2", "3.6 Results")
add("h3", "Normal operation and setpoint changes")
add("p", "Under normal operation the Ricker-style structure keeps the plant at the base case with a reactor-pressure "
    "standard deviation of 6.1 kPa (base structure 7.9 kPa) and the same %G variability (0.53 mol % for both). "
    "The production-rate standard deviation is 0.15 m³/h against 0.60 m³/h for the base structure; part of this "
    "difference comes from the measurement itself, because in Ricker's structure the stripper underflow is a "
    "flow-controlled stream, whereas in the base structure it moves with the stripper-level controller.")
add("p", f"All four setpoint changes are reached without shutdown (Table 5, Figure 5). Averaged over the last 6 h of "
    f"each run, production settles at {spf['sp_prod_-15']['last6_mean']:.2f} m³/h (target 19.51), reactor pressure at "
    f"{spf['sp_P_-60']['last6_mean']:.0f} kPa (target 2645), %G at {spf['sp_G_-3']['last6_mean']:.2f} mol % "
    f"(target 50.83) and reactor level at {spf['sp_Lr_65']['last6_mean']:.1f} % (target 65). The pressure and level "
    "loops settle within about 5 h; the %G loop, limited by the 15-min analyser and the dead time of the "
    "recycle, needs roughly 12–16 h. The production change is the most disruptive: even with the ramped "
    "feed-forward, production undershoots to about 17 m³/h and reactor pressure swings between about 2600 and "
    "2800 kPa before settling, because changing all feeds at once upsets the gas inventory. The move to the "
    "lower reactor level (65 %) that Ricker recommends costs a temporary pressure rise to 2760 kPa.")
add("table", data="sp_results", size=15)
add("cap", "Table 5. Normal operation and setpoint-change scenarios (statistics from t = 2 h to 24 h; for the "
    "setpoint changes they therefore include the transition).")
add("img", f="activity2_ricker_control/results/fig_a2_setpoint_changes.png", w=6.5)
add("cap", "Figure 5. Response to setpoint changes at t = 2 h (top) and the interaction seen in reactor pressure "
    "or production (bottom).")
add("h3", "Disturbance rejection")
add("p", "Table 6 and Figure 6 compare the two structures on the 20 disturbances. The Ricker-style structure "
    "kept the plant running for all 20, while the base structure shut down twice: "
    "under IDV(6), loss of A feed, at 6.9 h on high reactor pressure, and under IDV(18) at 15.1 h. For most "
    "disturbances the Ricker-style structure gives lower production variability (0.15–0.48 m³/h against "
    "0.60–0.91 m³/h) and lower peak reactor pressure. The clearest gains are for IDV(7) (C header pressure loss; "
    "peak pressure 2720 against 2866 kPa), IDV(12) (2723 against 2907 kPa) and IDV(13) (2820 against 2981 kPa, "
    "only 19 kPa below the shutdown limit for the base structure). Its weak points are IDV(1), the A/C feed-ratio "
    "step, where reactor pressure swings up to 2893 kPa and %G variability doubles (1.07 against 0.55 mol %), "
    "and IDV(8), IDV(13) and IDV(20), where %G varies somewhat more than with the base structure. IDV(1) changes "
    "the A and C content of stream 4; in this structure the yA and yAC loops must re-balance the A and C ratios "
    "through the slow 6-min analysers, and the purge-based pressure loop sees the resulting inventory change. "
    "Under IDV(6) the A-feed valve saturates at 100 %, reactor pressure rises steadily, and the high-pressure "
    "override becomes active after about 20 h, holding pressure near 2950 kPa (maximum 2961 kPa) at full production "
    "(Figure 7). The plant survives the 24 h simulated, but the margin is small: a longer run would require the "
    "override to cut production further.")
add("table", data="dist_results", size=15)
add("cap", "Table 6. Disturbance rejection, Ricker-style versus base structure (24-h runs, IDV on at t = 1 h; "
    "statistics from t = 2 h until the end of the run or shutdown).")
add("img", f="activity2_ricker_control/results/fig_a2_disturbance_summary.png", w=6.5)
add("cap", "Figure 6. Variability of production and %G, and maximum reactor pressure for each disturbance.")
add("img", f="activity2_ricker_control/results/fig_a2_idv_examples.png", w=6.5)
add("cap", "Figure 7. Reactor pressure, production and %G under IDV(1), IDV(6) and IDV(8) for both structures.")
add("h3", "Comparison with Ricker's reported results")
add("p", "Ricker (1996) found that his decentralized structure handles the Downs–Vogel setpoint changes and "
    "disturbances without shutdown, with performance close to that of nonlinear MPC, and that overrides are "
    "needed for the most severe cases (constraints on reactor pressure and the loss of A feed). The results here "
    "agree with these conclusions qualitatively: the reconstructed structure survives every disturbance, beats "
    "the base structure on throughput variability and on the two disturbances that shut the base structure down, "
    "and relies on its pressure override under IDV(6).")
add("p", "**Direct comparison with Ricker's archived run (IDV 1).** Ricker's TE archive "
    "(depts.washington.edu/control/LARRY/TE) holds the closed-loop response of his decentralized strategy to each "
    "Downs–Vogel disturbance: a 50-h run with the disturbance starting at 1 h, sampled every 10 min, with the "
    "measurements, valve positions and the controller set-points and ratios stored in separate files. Table 7 "
    "compares the IDV(1) run over the common window of 2–24 h. Ricker's controller holds the peak reactor pressure "
    "at 2747 kPa; this implementation reaches 2893 kPa, 146 kPa higher and 107 kPa from the 3000 kPa shutdown "
    "limit, and also higher than the base structure (2835 kPa). Sampling does not explain the gap: re-running the "
    "case and reading the pressure only every 10 min, as in the archive, gives 2891 kPa. The difference therefore "
    "comes from the controllers: (i) Ricker's own set-points and tuning (stored in the archive's r.dat) against the "
    "base-case set-points and my trial-and-error tuning (Table 4); (ii) loop 14 here uses the raw A mole percent "
    "instead of Ricker's A/(A+C), so the A and A+C loops interact when IDV(1) changes the A/C ratio of stream 4; "
    "(iii) Ricker's additional override logic, which is not implemented; and (iv) a different simulator "
    "implementation and noise sequence. IDV(1) is therefore the case where this reconstruction falls clearly short "
    "of Ricker's original, and loop 14 is the first thing to change.")
add("table", header=["Quantity (IDV 1, 2–24 h)", "This work, 3-min log", "This work, 10-min samples",
                     "Base structure", "Ricker archive"],
    widths=[3000, 1700, 1700, 1500, 1738], left=False, size=16,
    rows=[["Peak reactor pressure (kPa)", "2893", "2891", "2835", "2747"],
          ["Sampling interval", "3 min", "10 min", "3 min", "10 min"],
          ["Run length / disturbance start", "24 h / 1 h", "24 h / 1 h", "24 h / 1 h", "50 h / 1 h"],
          ["Set-points", "Downs–Vogel base case", "Downs–Vogel base case", "temain_mod defaults", "Ricker's own (r.dat)"],
          ["A-composition loop (14)", "raw A mol %", "raw A mol %", "–", "A / (A + C)"]])
add("cap", "Table 7. IDV(1): this implementation against Ricker's archived run. The archive value is the maximum of "
    "XMEAS(7) in the archive's measurement file over 2–24 h; the other values come from the runs in this report.")

add("h2", "3.7 Limitations and possible improvements with advanced or intelligent control")
add("b", "**Interaction and slow composition loops.** The product-quality and production loops are slow and "
    "interact through the recycle; model predictive control (MPC) on top of the regulatory layer, as studied by "
    "Ricker and Lee (1995) and Ricker (1996), handles the interactions and constraints explicitly.")
add("b", "**Constraint handling.** Overrides are hand-designed and only cover the cases foreseen. An MPC or a "
    "real-time optimiser would push the plant to its economic optimum (minimum operating cost) while respecting "
    "pressure and level limits.")
add("b", "**Tuning.** Tuning was by trial and error. Systematic methods (relay auto-tuning, IMC/SIMC rules on "
    "identified models) or optimisation-based tuning, e.g. with genetic algorithms or Bayesian optimisation "
    "against an ISE/variability cost over the disturbance set, would improve performance.")
add("b", "**Intelligent control.** Fuzzy gain scheduling of the reactor-level and pressure loops, neural-network "
    "soft sensors to replace the slow, delayed analysers (yA, yAC, %G), and reinforcement-learning agents that "
    "adjust supervisory set-points are natural extensions. The fault detector of Activity 1 could also be "
    "coupled to the control layer (fault-tolerant control), e.g. to trigger the A-feed-loss override.")
add("b", "**Validation.** Only one noise seed per scenario was run; repeated runs would give confidence intervals "
    "on the performance measures.")

# ------------------------------------------------------------------ 4 conclusion
add("h1", "4. Conclusions")
add("p", f"**Activity 1.** A fault-agnostic detector trained only on normal data was built and validated on 20 "
    f"independent fault runs (one per fault). DPCA with T² and Q, the primary detector, confirms 17 of the 20 faults "
    f"under a six-consecutive-alarm rule, with 98.6–100 % detection rates and confirmation delays of 18–51 min for "
    f"the large step and sticking faults, a 2.5 % false-alarm rate on independent normal data and no false "
    f"confirmation before onset in any run. EWMA filtering raises the average detection rate from "
    f"{pct(ds['DPCA']['mean_FDR'])} to {pct(ds['DPCA-EWMA']['mean_FDR'])}, but it also confirms false faults before "
    f"onset in {ds['DPCA-EWMA']['n_pre_streak']} of 20 runs, so it is not reliable as calibrated here. IDV(3), "
    "IDV(9) and IDV(15) are not detected by PCA or DPCA and are inconclusive under EWMA, "
    "consistent with the literature, and IDV(5) is detected only until the controllers compensate it.")
add("p", "**Activity 2.** Ricker's plantwide decentralized structure was reconstructed, with throughput set by a "
    "production index acting on ratio-controlled feeds and outflows, inventories controlled away from the throughput "
    "manipulator, reactor level controlled through separator temperature, composition trims and a high-pressure "
    "override. Implemented on the Python TEP simulator, it tracks production, pressure, %G and level setpoint "
    "changes and kept the plant running under all 20 disturbances, where the simulator's base structure shut down "
    "under IDV(6) and IDV(18). Its weaknesses are the large transients after throughput changes and under IDV(1), "
    "and the slow %G loop; model predictive control, systematic or optimisation-based tuning, soft sensors for the "
    "analysers and coupling with the fault detector of Activity 1 are the natural next steps.")

add("h1", "5. Repository and reproduction")
add("p", f"All programs, generated datasets, result tables and figures are in the GitHub repository ({GITHUB}). "
    "The README gives the exact simulator version and the commands that regenerate every dataset, table and "
    "figure in this report; all runs are seeded.")

add("h1", "References")
for r in [
    "Downs, J.J. and Vogel, E.F. (1993). A plant-wide industrial process control problem. Computers & Chemical Engineering, 17(3), 245–255.",
    "Ricker, N.L. (1996). Decentralized control of the Tennessee Eastman Challenge Process. Journal of Process Control, 6(4), 205–221.",
    "Ricker, N.L. (1995). Optimal steady-state operation of the Tennessee Eastman challenge process. Computers & Chemical Engineering, 19(9), 949–959.",
    "Ricker, N.L. and Lee, J.H. (1995). Nonlinear model predictive control of the Tennessee Eastman challenge process. Computers & Chemical Engineering, 19(9), 961–981.",
    "Russell, E.L., Chiang, L.H. and Braatz, R.D. (2000). Fault detection in industrial processes using canonical variate analysis and dynamic principal component analysis. Chemometrics and Intelligent Laboratory Systems, 51(1), 81–93.",
    "Ku, W., Storer, R.H. and Georgakis, C. (1995). Disturbance detection and isolation by dynamic principal component analysis. Chemometrics and Intelligent Laboratory Systems, 30(1), 179–196.",
    "Kresta, J.V., MacGregor, J.F. and Marlin, T.E. (1991). Multivariate statistical monitoring of process operating performance. Canadian Journal of Chemical Engineering, 69(1), 35–47.",
    "Jackson, J.E. and Mudholkar, G.S. (1979). Control procedures for residuals associated with principal component analysis. Technometrics, 21(3), 341–349.",
    "Lyman, P.R. and Georgakis, C. (1995). Plant-wide control of the Tennessee Eastman problem. Computers & Chemical Engineering, 19(3), 321–331.",
    "Larsson, T., Hestetun, K., Hovland, E. and Skogestad, S. (2001). Self-optimizing control of a large-scale plant: the Tennessee Eastman process. Industrial & Engineering Chemistry Research, 40(22), 4889–4901.",
    "Rieth, C.A., Amsel, B.D., Tran, R. and Cook, M.B. (2017). Additional Tennessee Eastman process simulation data for anomaly detection evaluation. Harvard Dataverse.",
    "Kitchin, J. Tennessee Eastman process simulator (Python), github.com/jkitchin/tennessee-eastman-profbraatz, commit 9a6c8e5.",
]:
    add("p", r)

json.dump(B, open(os.path.join(HERE, "report_text.json"), "w"), indent=0, ensure_ascii=False)
print(len(B), "blocks")
