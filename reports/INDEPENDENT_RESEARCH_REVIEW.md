# Research Review (Stage 10)

**Independence statement.** Same-agent self-review (see `INDEPENDENT_TECHNICAL_REVIEW.md`); **not independent**. It challenges the manuscript's claims, experimental validity and literature coverage.

| # | Item | Challenge | Resolution |
|---|---|---|---|
| R1 | Novelty | No component is novel; literature search was not systematic and excluded IEEE/ACM databases | `NOVELTY_ASSESSMENT.md` narrows the claim to an evaluated engineering case study; manuscript uses "experience report" framing; novelty claims removed |
| R2 | Comparator validity | The baseline is the same product before the change, not another system | Stated in protocol, results and manuscript; no superiority claim |
| R3 | Fault realism | p=0.2 injected faults are stress settings; rates are not real-world estimates | Labelled synthetic everywhere; abstract gives counts, not "reduction of X% in practice" |
| R4 | Zero-event claims | "0 duplicates" is not "impossible" | Upper bounds reported (0.16% of rows; about 3.3% per kill) |
| R5 | Statistics | n=3 repeats in G; no significance testing | Ranges only; "no measurable penalty" is descriptive |
| R6 | Environment | 1 vCPU shared client/server; Linux only | Stated as threats to validity |
| R7 | Experiment A has no comparator | Cannot claim improvement | Reported as continuity evidence only |
| R8 | Frontend-timestamp experiment ran in Node | Chromium behaviour not measured | Stated |
| R9 | Clinical claims | None may be implied | Manuscript has explicit non-claims; no outcome language |
| R10 | Citation integrity | Some references have incomplete metadata | Partially verified items are in a separate list; manuscript cites only fully verified ones [1]-[10]; authors must re-verify before submission |
| R11 | Selective reporting | Harness bugs and discarded runs could bias | Discarded runs listed in the evaluation report; final scripts and raw files shipped |
| R12 | Ethics | Synthetic data only; any human-subject work needs approval | Stated in manuscript |
| R13 | Overreach in abstract | Draft abstract is written only from completed, recorded results | Checked: each number in the manuscript traces to `EXPERIMENT_RESULTS.md` |
| R14 | Reproducibility | Baseline source/dep sets needed | Bundled `experiments/baseline_root` and `requirements.baseline.txt` |
