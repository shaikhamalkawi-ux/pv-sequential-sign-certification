# Ghassan Malkawi — PV sequential sign certification

Research companion for **Exact robust reference-bank selection for sequential comparisons of photovoltaic modules** (RD5-EP7 / R26 author-review revision; Elsevier *Operations Research Perspectives* author-review candidate). The research article is not submitted or accepted. The V5 application adds exact nominal, single-pair analysis for template-compatible user data and preserves the frozen ESTI14 planner. It is not the general robust gain-box optimizer or a physical laboratory STOP controller. Earlier EC10 research results underpin the historical lookups, but the latest paper and supplementary proofs are maintained separately.

**Start here:** [Reader-first research and supplement navigation](docs/READING_GUIDE.md). The full scientific reproduction requires lawfully accessed, hash-matching third-party inputs and controlled evidence; this public snapshot is intentionally incomplete.

## Latest mathematical code and evidence

[**Ghassan_Malkawi — selected algorithms, verification examples and contribution map**](Ghassan_Malkawi/README.md). Includes the original RD1–RD5 selected code, shared Boolean scenario cuts, compact and grouped MILP formulations, source-free exact proof-boundary and window checks, and two R25 illustrative figure sources. See the [verification record](Ghassan_Malkawi/VERIFICATION.md). These are selected public resources, not complete EP7 reproduction or an authorized full ESM2–7 release.

[**Ghassan_Malkawi — PV Decision Studio V5**](https://shaikhamalkawi-ux.github.io/pv-sequential-sign-certification/Ghassan_Malkawi/) · [Standalone HTML source](docs/Ghassan_Malkawi/index.html) · [Excel example](docs/Ghassan_Malkawi_PV_Example.xlsx) · [CSV example](docs/Ghassan_Malkawi_PV_Example.csv) · [V5 guide](Ghassan_Malkawi/APP_V5_GUIDE.md).

## V5 — analyze your own data

The English-only interface opens with a synthetic worked example. Download the Excel or CSV example, replace literal input values and upload locally. Exact rational event checks cover the declared closed weight window at nominal gains for one held pair and a fixed order. The original V4 planner is embedded unchanged and available at [legacy.html](docs/legacy.html). The general robust verifier and MILP implementations remain separate Python research resources. See the [V5 QA](Ghassan_Malkawi/APP_V5_QA.json) and [V4 regression QA](Ghassan_Malkawi/APP_V4_REPLAY_QA.json).

## Try the interactive companion

**Primary interface: standalone HTML/JavaScript (`docs/index.html`).** No Python, Colab, installation, login or server is required to use the downloaded application. Python is retained only for scientific verification, reproducibility and rebuilding the static application.

- **Live HTML application:** https://shaikhamalkawi-ux.github.io/pv-sequential-sign-certification/Ghassan_Malkawi/
- Select **Recorded-panel planner** for the following archived controls.
- [Browser application source](docs/index.html): download the HTML file and open it locally. It works offline without a server, account, installation or external data transfers.
- Use **Load recorded example**, then compare the reference-bank choices for four distinct objectives. Try the five-reference G(1) shared-vector mean to see a bounded recommendation rather than an exact optimum. Lower the inventory to four to see infeasibility.
- Use **Load 8-condition example** to explore the 252 deadline/mean choices with independently adverse pair-conditioned gains. For G(1), inventory five and deadline eight, the archived optimal completion coordinate measure is 67.435320%; not an every-pair guarantee.
- The separate editable teaching example illustrates why a strict first crossing need not give the correct full-response sign. It uses synthetic numbers, not measurements.

### V4 — separate engineering simulation evidence

Open **Simulation**, then select a scenario and response contract, or load the nominal missed-failure example. The panel displays 39 rounded group summaries from the exact 5,148-path post-run continuous-weight audit (41 wrong-first paths for the prespecified four-reference bank, 11 detected by the five-anchor grid; 30 missed). The two larger prespecified banks had no wrong-first or tie-invalid path in the frozen scenarios. These are not independent specimens, probabilities, general bank guarantees, or measured savings. The electrical model is CEC using pvlib 0.13.1 ([Anderson et al. 2023](https://doi.org/10.21105/joss.05994), [Dobos 2012](https://doi.org/10.1115/1.4005759)). The original Colab solver comparison and a separate diode-voltage numerical cross-check solve the same physical equation. `code/verify_electrical.py` checks the exact controlled P1 archive if lawfully supplied; that archive, selected CEC parameter table, original weight vector and exact private ledgers are not redistributed here. Only rounded summaries and a rounded illustration are added. The original planner still operates on its original contract, not the RC4 additional-margin contract or the simulated cohort. Physical STOP remains HOLD.

### V3 — measurement decision studio

The standalone HTML interface now provides a clearer three-step workflow, three one-click worked configurations (bounded, exact, infeasible), a scope-confirmation progress indicator, a deadline envelope chart with all thirteen separate optimal choices, an inventory sensitivity table, a combined JSON decision report, CSV comparison export, and browser print/save-PDF. The S22/S23 evidence panel reads the existing rounded summary files directly at build time. The 168-cell comparison uses the distinct campaign-cell optimum, includes reference cells, and excludes offline certificate construction; it is not measured cost or time. The deadline curve is an envelope of independently selected banks, not a fixed-bank curve or a probability. No Python is required at runtime; retain Python for scientific verification, reproducibility and building the static HTML. The scientific inputs, lookup ledgers and original verifiers remain byte-identical to V2.

Use **Start with a worked example**, then inspect **Decision report** and **Deadline**. The bounded case deliberately demonstrates unresolved optimality. The exact and infeasible examples explain how the original safe-bank family responds to a four-reference inventory limit. All four scope declarations remain required; invalid scope or an infeasible case suppresses decision reports and exports. The editable teaching lab still uses exact integer arithmetic on synthetic numbers only. Physical STOP remains HOLD.

## What this public release contains

- `data/decision_lookup.csv`: all 72 requests from the archived four-objective EC10 planner, with selected reference IDs, proof status and rounded objective values (outward-rounded interval/regret bounds). These are derived decision records, not producer measurements. 51 exact-objective selections, 16 proved selections with bounded objective values, one unresolved optimum with bounded regret, four infeasible requests.
- `data/deadline_lookup_rounded.csv`: 252 archived deadline/mean requests, 238 feasible and 14 infeasible. `data/s22_record_compatibility_summary.csv` and `data/s23_measured_curve_summary.csv`: aggregate diagnostic summaries only; S23 counts repeated anchor cases on three modules, not independent specimens.
- `docs/legacy.html`: self-contained interactive display of the 72 campaign and 252 deadline decisions plus an exact-decimal synthetic first-acceptance exercise. No external requests are needed. It does not recompute the complete empirical optimization or authenticate user inputs.
- `code/certification.py`: small, independently runnable exact-rational implementations of local range compression (Proposition 1) and the prescribed fixed-path strict first-acceptance rule. `tests/test_core.py` tests these on explicitly synthetic examples.
- `source_snapshot/`: selected original EC10 verification scripts and input-hash register, unchanged from the private companion. These are supplied for inspection; full replay additionally requires the exact lawful source files and archived certificate ledgers described there. They are not a self-contained reproduction of the historical scientific chain.

Run the public exact-arithmetic examples and data checks with Python 3.11 or later (standard library only):

```sh
python -m unittest discover -s tests -v
python code/check_public_lookup.py
python code/build_public_app.py  # deterministic HTML rebuild
```

## Scientific scope

The recorded lookup is restricted to ESTI14 (12 identities, 14 common conditions), the original full Albuquerque–Swiss weight segment, two frozen orders, two separate partitions, fixed held responses, x=1, and the two stipulated differential caps R(1) and G(1). Inventory is an upper limit on reference identities. Counts include STC; full-charge campaign cells charge each reference's 14 cells. The offline certificate construction cost is excluded. The role-conditioned shared gain vector is not a physically perturbed whole panel. Interval lengths are not climate probabilities. Shared-vector mean bounds do not establish exact objective attainment, and the G(1), five-reference shared-mean optimum remains unresolved. All results are conditional mathematical/retrospective findings. **Physical STOP remains HOLD.**

## Data, access and reuse

Original producer matrices, I–V curves, weather records, historical transcriptions, detailed source-dependent witness ledgers and private working archives are deliberately not redistributed. See [SOURCE_ACCESS.md](SOURCE_ACCESS.md). Public availability of this limited companion was requested by the repository owner; source-owner rights and coauthor approval of the manuscript remain separate. Public visibility is not a grant of a new open-source or data licence. No third-party licence is inferred or changed; repository-wide reuse licence remains an author decision.

To cite this development release, use the research title above, the exact Git commit, and the repository URL. No DOI or publication status is implied. Preserve source citations and the stated limitations.
