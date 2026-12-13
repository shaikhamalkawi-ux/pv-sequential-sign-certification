# Reader-first guide to the PV sequential-sign research

**Author-review documentation only.** This guide accompanies the one-paper RD5–EP7 / R26 author-review revision of *Exact robust reference-bank selection for sequential comparisons of photovoltaic modules* (Elsevier *Operations Research Perspectives* candidate). The work has not been submitted or accepted. The V5 app adds exact nominal single-pair analysis with Excel/CSV inputs, while retaining the original-contract V4 planner. It is not a general robust optimizer or laboratory controller. [Open Ghassan_Malkawi PV Decision Studio](https://shaikhamalkawi-ux.github.io/pv-sequential-sign-certification/Ghassan_Malkawi/).

[Current contribution-to-code map and exact teaching examples](../Ghassan_Malkawi/CONTRIBUTIONS.md).

## Read the paper in this order

1. **Decision and information:** Section 2 defines the prescribed strict first-acceptance rule and the fixed-held-response information contract. The reference-bank spread need not bound the target pair's missing difference.
2. **Central mathematical contribution:** Proposition 8 gives the compact shared Boolean scenario cut; Theorem 9 gives finite global minimum-cardinality selection when exact master and separation queries resolve. First-stop safety is not monotone in bank inclusion.
3. **Computational evidence:** Tables 1–2 give the certified recorded-panel outcomes. Two ESTI14 comparisons reduce verifier calls from 383 to 76 and 1,014 to 101. This is not a universal runtime claim.
4. **When a reference bank is safe:** Theorems 10, 12 and 15 give the ESTI14 frontiers, closed-window rule and joint minimum of three four-reference plans using five identities, under the declared historical response and gain contract.
5. **One concrete counterexample:** The worked Golden figure shows a correct four-reference first acceptance after 4 conditions versus an incorrect larger-bank acceptance after 13 conditions on the same pair, weight and order.
6. **Measurement-access interpretation:** The nominal certified-bank mean decreases from 14 to 6.5761 conditions; charged recorded campaign cells fall by 14.98% after counting references. These are retrospective counts, not measured laboratory time or money.

## What belongs where?

| Reader need | Source |
|---|---|
| Problem, rule, scenario cut, global-selection theorem, principal results and limitations | Main author-review manuscript |
| Full mathematical proofs and exact recorded-instance gain/window certificates | Journal Supplement S1–S3, S7–S8, S31, S36, S39 |
| Alternative sparse-cell model and complete Golden nominal/window census | Journal Supplement S4–S6, S9–S10 |
| Deadline/campaign objective verification and shared-vector technical cases | Journal Supplement S11–S21, S32 |
| Recorded method, calibration-cell, simulation and MATLAB diagnostics | Journal Supplement S22–S27 |
| Verifier/MILP/cut comparisons, source-aware replay and alternative-policy checks | Journal Supplement S28–S38 |
| Public, nonrestricted code and rounded derived lookups | [Repository README](../README.md), [code](../code), [data](../data), [tests](../tests) |
| Simple scope-limited interactive reading/decision examples | [Live HTML companion](https://shaikhamalkawi-ux.github.io/pv-sequential-sign-certification/) or [offline HTML](index.html) |

Detailed proofs stay in the journal supplement rather than being replaced with web pages. Raw producer measurement files, access-controlled witness archives, private MATLAB model execution records, and author approvals are **not** moved into the public repository.

## Try the HTML example

Open the [standalone application](https://shaikhamalkawi-ux.github.io/pv-sequential-sign-certification/) and choose **Load 8-condition example**. On the already archived ESTI14 setting, differential cap G(1), inventory five and an eight-condition deadline, the reported guaranteed-completion *coordinate measure* is 67.435320%. This is a mathematical measure across the declared weight coordinate and groups, **not** a future-panel success probability or an all-pair deadline guarantee. At the same positive cap, inventory four has **no certified bank**.

## Verify the public companion

From the repository root, run:

```bash
python -m unittest discover -s tests -v
python code/check_public_lookup.py
python code/build_public_app.py
```

These checks exercise the public, derived-only companion. They **do not** reproduce the entire original-source mathematical proof chain. Full source-exact verification requires the lawful, hash-matching ESTI/NREL/CFV and weather inputs and controlled resources identified in the journal supplement. Do not redistribute third-party original inputs without permissions.

**Safety boundary:** The reference-bank rule is not certified for genuinely unseen target pairs with unrestricted missing responses. No result here authorizes physical early stopping, estimates joint instrument calibration covariance, or demonstrates monetary savings.