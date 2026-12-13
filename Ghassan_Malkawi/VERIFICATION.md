# Public companion verification

Executed locally on the selected release files before publication (13 December 2026):

| Check | Result |
|---|---|
| R11-adapted direct path vs bit-parallel cut | 3,747 synthetic mask-path comparisons, zero mismatch |
| R7 independent rational scenario semantics | 153,428 comparisons and 58,202 extended-witness checks, zero mismatch |
| R8 local range and Helly obstructions | 7,000 synthetic cases; 22 triple-only obstructions |
| R8 window containment | 61,206 synthetic checks and 606 fallback-length checks |
| R8 symbolic determinant-degree accounting | 80 nonsingular n=2 and 36 nonsingular n=3 bases |
| R16 abstract logic | 2,970 blocker checks; 87,380 Boolean chronology checks |
| R16A isolated tie | 7 exact rational probes, synthetic correlated-gain counterexample |
| R23 proof hypotheses | 1,248 sparse STC edit attainments and 27 unseen-target completions |
| RD5 Compact / Grouped | 695 + 110 small truth/edge checks **each, on the same fixtures** |
| RD1 independent rational oracle only | 28 point cases; Z3 Python solver not executed in this environment |

All are source-free software/mathematical regression checks. They overlap earlier fixtures and are not additional independent observations, physical validation, proof of the continuous theorem, a complete historical scientific replay, or human peer review. RD3 controlled-data drivers and the RD4 source-exact certificate mode require additional lawful dependencies and were not executed in this public update. NumPy 2.3.5, SciPy 1.17.0; system libz3 present, Python `z3-solver` unavailable locally. No original producer files or exact source-dependent certificates are redistributed.
