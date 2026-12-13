# Mathematical contribution map — RD5–EP7

Research companion by Ghassan Malkawi. Current private manuscript title: *Exact robust reference-bank selection for sequential comparisons of photovoltaic modules*. The R25 editorial revision preserves the scientific RD5–EP7 baseline. The public materials are a selected code and teaching companion, not the full manuscript or Online Resource 2.

| Manuscript contribution | Public material | Scope |
|---|---|---|
| Propositions 1–2, Theorem 3 | Existing `../code/certification.py`; `../source_snapshot/validators/interval_engine.py` | Exact local range and all-prefix coverage; `examples/local_window_algebra_checks.py` checks synthetic local/window geometry and degree accounting. Helly theory is established. |
| Theorem 4, Lemma 5, Propositions 6–7 | `algorithms/rd1/research/firstwrong.py`, `tests_independent.py`, `examples/isolated_tie.py` | Exact event/refinement encoding with existing Z3 arithmetic engines. The synthetic singleton illustrates the event theorem; the solver is not a full algebraic atlas enumerator. |
| Proposition 8, Theorem 9 | `algorithms/rd2/selector.py`, `run_checks.py` | Shared suffix scenario predicate and conditional finite master/separation. `examples/scenario_semantics_audit.py` and `examples/boolean_chronology.py` provide independent synthetic checks. Full gain extension requires the product domain, not arbitrary correlated gains. UNKNOWN is not safety. |
| RD4 finite certificates (S33–S34) | `algorithms/rd4/certificates/` | Independent checker source; controlled inputs and certificates must be obtained lawfully. Not a public self-contained reproduction. |
| RD5 compact/grouped masters (S35) | `algorithms/rd4/benchmarks/milp_master.py`, `algorithms/rd5/` | Direct pair, compact gate and grouped gate formulations; numerical solver status requires exact checks and does not establish universal speed. |
| Propositions 16, S4 | `examples/proof_boundary_checks.py`, `figures/` | Positive STC-edit attainment and two-world unseen-target limitation; synthetic tests, not new observations. |
| Recorded-panel frontiers, library, additional radius (Theorems 10–12, 15, 17; S5/S39) | Existing rounded lookup, reader guide and public source snapshot | Scope-limited results; full exact source-dependent window and witness ledgers remain controlled. No new physical validation. |
| Engineering diagnostics (S22–S27) | Existing public aggregates, electrical checker and HTML | Same-model electrical check and CEC simulation; not independent experimental validation. Original measured I–V, weather and source-dependent detailed outputs remain controlled. |

Established ingredients include Helly intersection, parametric linear programming, Benders/constraint generation, SAT/SMT and MILP gate linearization. The specific contribution is the shared fixed-gain chronological first-acceptance predicate and exact conditional bank selection under the declared contract, together with the associated event/window and finite-panel certificates. No priority or universal performance claim is made.
