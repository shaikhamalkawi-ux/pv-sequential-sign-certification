"""Independent exact validation of the first-wrong verifier.

The oracle in this file uses only fractions.Fraction, itertools, and Python.
It does not import Z3, SciPy, SymPy, or the implementation under test.  For
tiny fixed-weight problems it enumerates all earlier blocking-pair choices,
then all vertices of a bounded rational polytope with a strict-stop margin.
This intentionally expensive implementation is a correctness oracle, not a
competitive solver.  The main solver is imported only by the CLI runner.
"""

from __future__ import annotations

import argparse
from fractions import Fraction as Q
from itertools import combinations, product
import json
from pathlib import Path
import random
import time
from typing import Any, Callable


def fraction(value: Any) -> Q:
    if isinstance(value, float):
        raise TypeError("Floating-point inputs are deliberately unsupported")
    return Q(value)


def interpolate(endpoints: list[Any], weight: Q) -> Q:
    left, right = map(fraction, endpoints)
    return (1 - weight) * left + weight * right


def _linear_solve(matrix: list[list[Q]], rhs: list[Q]) -> list[Q] | None:
    """Small exact Gauss-Jordan solve; None denotes a singular basis."""
    dim = len(rhs)
    aug = [list(row) + [b] for row, b in zip(matrix, rhs)]
    for col in range(dim):
        pivot = next((r for r in range(col, dim) if aug[r][col]), None)
        if pivot is None:
            return None
        aug[col], aug[pivot] = aug[pivot], aug[col]
        factor = aug[col][col]
        aug[col] = [v / factor for v in aug[col]]
        for row in range(dim):
            if row == col or not aug[row][col]:
                continue
            factor = aug[row][col]
            aug[row] = [v - factor * p for v, p in zip(aug[row], aug[col])]
    return [row[-1] for row in aug]


def independent_replay(problem: dict[str, Any], weight: Q, x: Q,
                       q: list[Q], tie_policy: str = "strict_opposite") -> dict:
    """Replay every stage directly with exact rational max/min arithmetic."""
    u, delta = fraction(problem["u"]), fraction(problem["delta"])
    if not Q(1, 1) / u <= x <= u:
        raise AssertionError("Common gain outside its domain")
    if any(not 1 - delta <= val <= 1 + delta for val in q):
        raise AssertionError("Differential gain outside its domain")
    lo, hi = map(fraction, problem["lambda_bounds"])
    if not lo <= weight <= hi:
        raise AssertionError("Weight outside its domain")
    F = interpolate(problem["F"], weight)
    history = []
    for h, d_endpoints in enumerate(problem["D"]):
        d = interpolate(d_endpoints, weight)
        residuals = [interpolate(a, weight) * x + interpolate(b, weight) * qc
                     for a, b, qc in zip(problem["A"][h], problem["B"][h], q)]
        spread = max(residuals) - min(residuals)
        margin = x * abs(d) - spread
        accepted = margin > 0
        wrong = d * F < 0 or (tie_policy == "tie_invalid" and F == 0 and d != 0)
        history.append({"index": h, "accepted": accepted, "wrong": wrong,
                        "margin": str(margin), "D": str(d), "spread": str(spread)})
        if accepted:
            return {"first_index": h, "wrong": wrong, "history": history,
                    "F": str(F)}
    return {"first_index": None, "wrong": False, "history": history, "F": str(F)}


def vertex_oracle(problem: dict[str, Any], tie_policy: str = "strict_opposite") -> dict:
    """Exact exhaustive decision oracle for small, fixed rational weights.

    For every dangerous target h, choose an ordered pair for every earlier
    nonzero prefix.  The chosen pair's residual difference must be >= x|D|.
    All target directed differences must be <= x|D_h| - eta, 0 <= eta <= 1.
    The box and eta bounds form a compact polyhedron.  A positive eta is
    feasible iff a vertex has positive eta.  Fixed box coordinates are
    eliminated before exact basis enumeration.
    """
    n = len(problem["refs"])
    if n < 2:
        raise ValueError("At least two eligible references are required")
    if n > 3:
        raise ValueError("Independent oracle is deliberately limited to n <= 3")
    lo, hi = map(fraction, problem["lambda_bounds"])
    if lo != hi:
        raise ValueError("Vertex oracle only supports fixed-weight queries")
    if tie_policy not in ("strict_opposite", "tie_invalid"):
        raise ValueError("Unknown tie policy")
    u, delta = fraction(problem["u"]), fraction(problem["delta"])
    if u < 1 or not 0 <= delta < 1:
        raise ValueError("Invalid uncertainty domain")
    F = interpolate(problem["F"], lo)
    D = [interpolate(v, lo) for v in problem["D"]]
    A = [[interpolate(v, lo) for v in row] for row in problem["A"]]
    B = [[interpolate(v, lo) for v in row] for row in problem["B"]]
    ordered_pairs = [(c, e) for c in range(n) for e in range(n) if c != e]
    variables = (["x"] if u != 1 else []) + ([f"q{c}" for c in range(n)] if delta else []) + ["eta"]
    indices = {name: idx for idx, name in enumerate(variables)}
    dim = len(variables)
    eta_index = indices["eta"]
    stats = {"polyhedra": 0, "bases": 0, "nonsingular_bases": 0, "vertices": 0}

    def linear_term(name: str, coefficient: Q, row: list[Q]) -> Q:
        if name in indices:
            row[indices[name]] += coefficient
            return Q(0)
        # All eliminated coordinates x or q have exact fixed value one.
        return coefficient

    def difference_row(h: int, c: int, e: int, threshold: Q,
                       orientation: int, margin: bool) -> tuple[tuple[Q, ...], Q]:
        # orientation=1: s_c-s_e-x*threshold+eta <= 0 (target).
        # orientation=-1: -(s_c-s_e-x*threshold) <= 0 (continuation).
        row = [Q(0)] * dim
        constant = linear_term("x", orientation * (A[h][c] - A[h][e] - threshold), row)
        constant += linear_term(f"q{c}", orientation * B[h][c], row)
        constant += linear_term(f"q{e}", -orientation * B[h][e], row)
        if margin:
            row[eta_index] = 1
        return tuple(row), -constant

    bounds = []
    for name, idx in indices.items():
        lower, upper = ((Q(1) / u, u) if name == "x" else
                        (Q(0), Q(1)) if name == "eta" else
                        (1 - delta, 1 + delta))
        row = [Q(0)] * dim
        row[idx] = 1
        bounds.append((tuple(row), upper))
        row[idx] = -1
        bounds.append((tuple(row), -lower))

    for h, d in enumerate(D):
        if not d or not (d * F < 0 or (tie_policy == "tie_invalid" and F == 0)):
            continue
        earlier = [j for j in range(h) if D[j] != 0]
        target_rows = [difference_row(h, c, e, abs(d), 1, True) for c, e in ordered_pairs]
        for chosen in product(ordered_pairs, repeat=len(earlier)):
            stats["polyhedra"] += 1
            rows = list(dict.fromkeys(bounds + target_rows + [
                difference_row(j, c, e, abs(D[j]), -1, False)
                for j, (c, e) in zip(earlier, chosen)]))
            if any(all(v == 0 for v in row) and rhs < 0 for row, rhs in rows):
                continue
            rows = [(row, rhs) for row, rhs in rows if any(row)]
            for basis in combinations(range(len(rows)), dim):
                stats["bases"] += 1
                point = _linear_solve([list(rows[i][0]) for i in basis], [rows[i][1] for i in basis])
                if point is None:
                    continue
                stats["nonsingular_bases"] += 1
                if point[eta_index] <= 0:
                    continue
                if any(sum(a * x for a, x in zip(row, point)) > rhs for row, rhs in rows):
                    continue
                stats["vertices"] += 1
                x = point[indices["x"]] if "x" in indices else Q(1)
                gains = [point[indices[f"q{c}"]] if f"q{c}" in indices else Q(1) for c in range(n)]
                replay = independent_replay(problem, lo, x, gains, tie_policy)
                assert replay["first_index"] == h and replay["wrong"]
                return {"status": "UNSAFE", "target_index": h, "witness": {
                    "lambda": str(lo), "x": str(x), "q": list(map(str, gains)),
                    "eta": str(point[eta_index]), "replay": replay}, "stats": stats}
    return {"status": "SAFE", "witness": None, "stats": stats}


def point_problem(name: str, F: Any, D: list[Any], A: list[list[Any]],
                  B: list[list[Any]] | None = None, *, u: Any = 1,
                  delta: Any = 0) -> dict:
    def ep(value: Any) -> list[str]:
        return [str(fraction(value)), str(fraction(value))]
    n = len(A[0])
    if B is None:
        B = [[0] * n for _ in D]
    return {"name": name, "refs": [f"r{c}" for c in range(n)],
            "u": str(fraction(u)), "delta": str(fraction(delta)),
            "lambda_bounds": ["0", "0"], "F": ep(F),
            "D": [ep(d) for d in D],
            "A": [[ep(v) for v in row] for row in A],
            "B": [[ep(v) for v in row] for row in B],
            "prefix_counts": list(range(2, len(D) + 2)),
            "metadata": {"origin": "synthetic exact adversarial validation fixture"}}


def adversarial_cases() -> list[tuple[dict, str, str]]:
    eps = Q(1, 10 ** 30)
    cases = []
    def add(problem, expected, tie="strict_opposite"):
        cases.append((problem, tie, expected))
    add(point_problem("strict_equality_is_continuation", 1, [-1, 1], [[0, 1], [0, 0]]), "SAFE")
    add(point_problem("strict_margin_1e_minus_30", 1, [-1, 1], [[0, 1 - eps], [0, 0]]), "UNSAFE")
    add(point_problem("outside_margin_1e_minus_30", 1, [-1, 1], [[0, 1 + eps], [0, 0]]), "SAFE")
    add(point_problem("zero_partial_never_accepts", 1, [0, 1], [[0, 0], [0, 0]]), "SAFE")
    tied = point_problem("full_reference_tie", 0, [1, 0], [[0, 0], [0, 0]])
    add(tied, "SAFE")
    add(tied, "UNSAFE", "tie_invalid")
    add(point_problem("earlier_correct_hides_dangerous_prefix", 1, [1, -1, 1],
                      [[0, 0], [0, 0], [0, 0]]), "SAFE")
    add(point_problem("separate_gains_would_be_false_positive", 1, [1, -1, 1],
                      [[0, 0], [0, 0], [0, 0]], [[1, 0], [1, 0], [0, 0]], delta="1/2"), "SAFE")
    add(point_problem("continuation_equality_allows_wrong_later", 1, [1, -1, 1],
                      [[1, 0], [0, 0], [0, 0]]), "UNSAFE")
    add(point_problem("earliest_wrong_precedes_another_wrong", 1, [-1, -2, 1],
                      [[0, 0], [0, 0], [0, 0]]), "UNSAFE")
    add(point_problem("nonvertex_common_gain_counterexample", 1, ["-1/10", 1],
                      [[2, 0], [0, 0]], [[0, 2], [0, 0]], u=2), "UNSAFE")
    add(point_problem("shared_path_feasible", 1, [1, -1, 1],
                      [[0, 0], [0, 0], [0, 0]], [[1, 0], ["1/2", 0], [0, 0]], delta="1/2"), "UNSAFE")
    add(point_problem("zero_differential_positive_common_cap_safe", 1, [-1, 1],
                      [[0, 3], [0, 0]], u=2), "SAFE")
    add(point_problem("both_caps_active", 1, ["-1/20", 1],
                      [[2, 0], [0, 0]], [[0, 2], [0, 0]], u=2, delta="1/3"), "UNSAFE")
    add(point_problem("three_reference_strict_equality", 1, [-1, 1],
                      [[0, "1/2", 1], [0, 0, 0]]), "SAFE")
    add(point_problem("three_reference_narrow_strict_margin", 1, [-1, 1],
                      [[0, "1/2", 1 - eps], [0, 0, 0]]), "UNSAFE")
    add(point_problem("three_reference_shared_path_impossible", 1, [1, -1, 1],
                      [[0, 0, 0], [0, 0, 0], [0, 0, 0]],
                      [[1, 1, 1], [1, 1, 1], [0, 0, 0]], delta="1/2"), "SAFE")
    add(point_problem("three_reference_shared_path_feasible", 1, [1, -1, 1],
                      [[0, 0, 0], [0, 0, 0], [0, 0, 0]],
                      [[2, 1, 3], [1, 1, 1], [0, 0, 0]], delta="1/2"), "UNSAFE")
    return cases


def continuum_cases() -> list[tuple[dict, str, str]]:
    p = point_problem("wrong_only_interior_lambda", 1, [-1, 1], [[0, 0], [0, 0]])
    p["lambda_bounds"] = ["0", "1"]
    p["F"] = ["-1/4", "3/4"]
    p["D"] = [["-3/4", "1/4"], p["F"]]
    tied = point_problem("closed_endpoint_tie", 1, [1, 1], [[0, 0], [0, 0]])
    tied["lambda_bounds"] = ["1/2", "1"]
    tied["F"] = ["-1", "1"]
    tied["D"][1] = tied["F"]
    narrow = point_problem("narrow_interior_lambda", 1, [-1, 1], [[0, 0], [0, 0]])
    narrow["lambda_bounds"] = ["0", "1"]
    narrow["F"] = ["-1/2", "1/2"]
    eps = Q(1, 10 ** 18)
    narrow["D"] = [[str(-Q(1, 2) - eps), str(Q(1, 2) - eps)], narrow["F"]]
    return [(p, "strict_opposite", "UNSAFE"),
            (tied, "strict_opposite", "SAFE"),
            (tied, "tie_invalid", "UNSAFE"),
            (narrow, "strict_opposite", "UNSAFE")]


def seeded_cases(count: int = 40, seed: int = 20261207) -> list[dict]:
    """Monotone nonnegative suffix coefficients, independent exact seed."""
    rng = random.Random(seed)
    cases = []
    for index in range(count):
        n = 2
        length = rng.choice([2, 3, 4])
        F = rng.choice([-1, 1]) * Q(rng.randint(1, 5), 3)
        D = [Q(rng.randint(-5, 5), 3) for _ in range(length - 1)] + [F]
        if not any(d * F < 0 for d in D[:-1]):
            D[rng.randrange(length - 1)] = -F
        A = [[Q(0) for _ in range(n)] for _ in range(length)]
        B = [[Q(0) for _ in range(n)] for _ in range(length)]
        for h in reversed(range(length - 1)):
            for c in range(n):
                A[h][c] = A[h + 1][c] + Q(rng.randint(0, 3), 4)
                B[h][c] = B[h + 1][c] + Q(rng.randint(0, 3), 4)
        problem = point_problem(f"independent_seed_{seed}_{index:03d}", F, D, A, B,
                                delta=rng.choice([Q(0), Q(1, 4), Q(1, 2)]))
        # Different exact weight values should be harmless for constant endpoints.
        weight = rng.choice(["0", "1/3", "2/3", "1"])
        problem["lambda_bounds"] = [weight, weight]
        problem["metadata"] = {"origin": "independent rational random suffix generator",
                               "seed": seed, "case_index": index}
        cases.append(problem)
    return cases


def run_validation(solve: Callable | None = None, *, random_count: int = 40,
                   methods: tuple[str, ...] = ("lazy", "eager", "enumerate", "circuit"),
                   timeout_ms: int = 30000) -> dict:
    started = time.perf_counter()
    rows = []
    mismatches = []
    witness_replays = {"rational_pass": 0, "algebraic_not_independently_replayed": 0}

    def validate_returned_witness(problem: dict, tie: str, result: dict) -> None:
        if result["status"] != "UNSAFE":
            return
        witness = result["witness"]
        raw = [witness["lambda"], witness["x"], *witness["q"]]
        if any(isinstance(v, dict) for v in raw):
            witness_replays["algebraic_not_independently_replayed"] += 1
            return
        weight, x, *gains = map(fraction, raw)
        trace = independent_replay(problem, weight, x, gains, tie)
        if trace["first_index"] is None or not trace["wrong"]:
            raise AssertionError(f"Invalid independently replayed solver witness: {problem['name']}")
        stored = witness.get("replay", {})
        if "first_prefix_index" in stored and stored["first_prefix_index"] != trace["first_index"]:
            raise AssertionError("Reported earliest prefix disagrees with independent replay")
        witness_replays["rational_pass"] += 1
    fixtures = adversarial_cases()
    for problem, tie, expected in fixtures + [(p, "strict_opposite", None) for p in seeded_cases(random_count)]:
        oracle = vertex_oracle(problem, tie)
        if expected is not None and oracle["status"] != expected:
            raise AssertionError(f"Independent fixture failed: {problem['name']}: {oracle['status']} != {expected}")
        row = {"name": problem["name"], "tie_policy": tie, "oracle_status": oracle["status"],
               "oracle_stats": oracle["stats"], "oracle_witness": oracle["witness"], "solver": {}}
        if solve is not None:
            for method in methods:
                result = solve(problem, method=method, timeout_ms=timeout_ms,
                               max_branches=100000, tie_policy=tie)
                validate_returned_witness(problem, tie, result)
                row["solver"][method] = result
                if result["status"] != oracle["status"]:
                    mismatches.append({"name": problem["name"], "tie": tie, "method": method,
                                       "oracle": oracle["status"], "actual": result["status"]})
        rows.append(row)
    analytic = []
    if solve is not None:
        for problem, tie, expected in continuum_cases():
            row = {"name": problem["name"], "tie_policy": tie, "analytic_expected": expected, "solver": {}}
            for method in methods:
                result = solve(problem, method=method, timeout_ms=timeout_ms,
                               max_branches=100000, tie_policy=tie)
                validate_returned_witness(problem, tie, result)
                row["solver"][method] = result
                if result["status"] != expected:
                    mismatches.append({"name": problem["name"], "tie": tie, "method": method,
                                       "oracle": expected, "actual": result["status"]})
            analytic.append(row)
    invalid_rows = []
    budget_rows = []
    if solve is not None:
        import copy
        valid = adversarial_cases()[0][0]
        invalid = []
        for size in (0, 1):
            p = copy.deepcopy(valid)
            p["name"] = f"reject_{size}_eligible_references"
            p["refs"] = p["refs"][:size]
            p["A"] = [row[:size] for row in p["A"]]
            p["B"] = [row[:size] for row in p["B"]]
            invalid.append(p)
        for label, key, value in [("u_below_one", "u", "1/2"),
                                   ("negative_delta", "delta", "-1/100"),
                                   ("unit_delta", "delta", "1"),
                                   ("reversed_weight_bounds", "lambda_bounds", ["1", "0"]),
                                   ("floating_point_gain", "delta", 0.01)]:
            p = copy.deepcopy(valid)
            p["name"], p[key] = "reject_" + label, value
            invalid.append(p)
        for p in invalid:
            try:
                result = solve(p, method="lazy", timeout_ms=timeout_ms)
            except (ValueError, TypeError) as exc:
                invalid_rows.append({"name": p["name"], "rejected": True,
                                     "exception_type": type(exc).__name__, "reason": str(exc)})
            else:
                invalid_rows.append({"name": p["name"], "rejected": False, "result": result})
                mismatches.append({"name": p["name"], "expected": "input rejection", "actual": result})
        trap = next(p for p, _, _ in fixtures if p["name"] == "separate_gains_would_be_false_positive")
        exhausted = solve(trap, method="enumerate", timeout_ms=timeout_ms, max_branches=1)
        budget_rows.append({"name": "exhausted_branch_budget_is_unknown", "expected": "UNKNOWN",
                            "result": exhausted})
        if exhausted["status"] != "UNKNOWN":
            mismatches.append({"name": "exhausted_branch_budget_is_unknown", "expected": "UNKNOWN",
                               "actual": exhausted["status"]})
    return {"validation_kind": "independent Fraction vertex enumeration plus analytic continuum fixtures",
            "random_seed": 20261207, "random_case_count": random_count,
            "adversarial_point_count": len(fixtures), "point_rows": rows,
            "analytic_continuum_rows": analytic, "mismatches": mismatches,
            "independent_witness_replays": witness_replays,
            "invalid_input_rows": invalid_rows,
            "budget_rows": budget_rows, "methods": list(methods),
            "elapsed_seconds": time.perf_counter() - started,
            "pass": not mismatches,
            "scope": "Tiny exact cases validate implementation semantics; they do not prove arbitrary software correctness or runtime scalability."}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--oracle-only", action="store_true")
    parser.add_argument("--random-count", type=int, default=40)
    parser.add_argument("--output", type=Path, default=Path("independent_validation.json"))
    parser.add_argument("--methods", default="lazy,eager,enumerate,circuit")
    args = parser.parse_args()
    solve = None
    if not args.oracle_only:
        from firstwrong import solve
    report = run_validation(solve, random_count=args.random_count, methods=tuple(args.methods.split(",")))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"pass": report["pass"], "point_cases": len(report["point_rows"]),
                      "analytic_continuum_cases": len(report["analytic_continuum_rows"]),
                      "mismatches": report["mismatches"], "elapsed_seconds": report["elapsed_seconds"]}, indent=2))
    if not report["pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
