# Ghassan Malkawi — PV sequential sign certification

**Ghassan_Malkawi** research companion for *Exact robust reference-bank selection for sequential comparisons of photovoltaic modules* (RD5–EP7; R26 author-review manuscript). Not submitted or accepted.

[Mathematical contributions](CONTRIBUTIONS.md) · [Existing browser application](https://shaikhamalkawi-ux.github.io/pv-sequential-sign-certification/) · [Source access](../SOURCE_ACCESS.md)

## V5 application

[**Open Ghassan_Malkawi Decision Studio**](https://shaikhamalkawi-ux.github.io/pv-sequential-sign-certification/Ghassan_Malkawi/). [Download HTML source](../docs/index.html) and [example workbook](../docs/Ghassan_Malkawi_PV_Example.xlsx). Open the HTML directly, load the prefilled synthetic example or upload your own template-compatible data. Save the analysis as JSON or CSV. See [app verification](APP_V5_QA.json).

## Public additions

- `algorithms/`: 15 selected original author-created code/protocol files from the RD1–RD5 research chain, unchanged in bytes. RD1 first-wrong verifier and independent small-instance test; RD2 exact scenario predicate and selection; RD4 exact finite certificate checker and direct-pair MILP; RD5 compact/grouped MILP and truth-table tests. RD3 panel drivers are source inspection only without their controlled dependencies.
- `examples/`: source-free portions of prior R7/R8/R16/R16A/R23 exact synthetic tests. No measured PV data, source-derived exact masks or endpoints.
- `figures/`: R25 layout-refined original conceptual information-regime and synthetic isolated-tie vector drawings, with drawing source.
- `run_checks.py`: portable exact synthetic direct-path and scenario-cut regression adapted from the prior code-only check. Requires only Python 3.11+; do not run with `-O`.

From repository root:

```sh
python Ghassan_Malkawi/run_checks.py
python Ghassan_Malkawi/examples/isolated_tie.py
python Ghassan_Malkawi/examples/proof_boundary_checks.py
python Ghassan_Malkawi/examples/boolean_chronology.py
python Ghassan_Malkawi/examples/scenario_semantics_audit.py --out synthetic_audit.json
python Ghassan_Malkawi/examples/local_window_algebra_checks.py --out synthetic_checks  # SymPy required
```

Optional: `z3-solver` for the RD1 solver (the independent oracle can run without it); system libz3 for the RD2 SMT transport; NumPy/SciPy for RD4/RD5 MILP; Matplotlib for figure regeneration. Use Python without `-O`. Create `Ghassan_Malkawi/algorithms/rd5/results/` before executing the original `validate_compact.py` and `validate_grouped.py` scripts. Those numerical MILP comparisons use the same fixtures and are not independent empirical experiments. The original scripts preserve their historical protocol labels; no old journal name or private label is a current publication claim.

## Scope and source rights

The V5 public HTML adds a bounded exact nominal single-pair analysis for user-supplied XLSX/CSV inputs and preserves the V4 recorded-panel planner unchanged inside the offline app. It is not the general gain-box optimizer or a physical STOP controller. The new selected code enables algorithm inspection and synthetic verification. It does not provide full EP7 reproduction or authorize distribution of controlled ESM2–7, third-party matrices, weather records, exact witness/certificate ledgers, source-derived transcriptions, unpublished manuscript PDFs or personal author records. Exact source-dependent replay requires lawfully supplied matching files. Repository-wide licensing remains an author decision; public availability alone is not a grant of a new licence. No DOI, author approval, independent human referee signoff, or actual prospective laboratory stopping claim is implied.
