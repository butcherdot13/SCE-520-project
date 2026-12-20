# SCE 520 – Intelligent Process Control (Term 261): TEP project, Activities 1 and 2

This repository holds the programs, datasets, results and reproduction instructions for

* **Activity 1** – generalised fault detection for the Tennessee Eastman Process (TEP)
* **Activity 2** – Ricker (1996)-style plantwide decentralized control of the TEP

The combined report is `SCE520_TEP_Report.docx`.

## Layout

```
activity1_fault_detection/
    generate_data.py        10 normal + 2x20 fault datasets (CSV, 52 variables, 3-min sampling)
    fault_detection.py      PCA, DPCA and DPCA-EWMA detectors; FDR, FAR, delay per fault
    make_figures.py         figures for the report
    data/                   generated datasets (see generate_data.py docstring)
    results/                detection_results_by_fault.csv, detector_summary.csv, figures
activity2_ricker_control/
    ricker_controller.py    Ricker-style decentralized controller (simulator plugin)
    run_scenarios.py        normal, 4 setpoint changes, IDV(1)-IDV(20) for Ricker and base structure
    make_figures.py         figures for the report
    results/                scenario_metrics.csv, timeseries/*.csv, figures
report/
    make_report_data.py, make_report_text.py, build_report.js   rebuild SCE520_TEP_Report.docx
```

## Reproduction

Requires Python ≥ 3.9 with numpy, pandas, matplotlib (`pip install -r requirements.txt`).

```bash
# 1. TEP simulator (pure-Python backend) at the commit used here
pip install "git+https://github.com/jkitchin/tennessee-eastman-profbraatz.git@9a6c8e5fcef4a2850778704e7793c87b0a187005"

# 2. Activity 1  (~20 min on 2 cores)
cd activity1_fault_detection
python generate_data.py data
python fault_detection.py data results
python make_figures.py data results

# 3. Activity 2  (~20 min on 2 cores)
cd ../activity2_ricker_control
python run_scenarios.py results
python make_figures.py results

# 4. Report (needs Node.js and `npm install docx`)
cd ../report
python make_report_data.py && python make_report_text.py && node build_report.js
```

All runs are seeded (seeds are listed in each script), so the CSV files and figures are reproduced exactly
on the same simulator version. Set `NPROC` to change the number of worker processes.

## Notes

* Fault labels are never given to the detectors: they are fitted on normal data only.
* The Activity 2 controller is a reconstruction of Ricker's structure on a different simulator
  implementation; all differences from the original are listed in the report (Section 3.5).
