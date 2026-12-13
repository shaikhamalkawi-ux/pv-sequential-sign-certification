"""Exact first-wrong-acceptance verification for a shared two-block gain path.

All inputs are integer/rational strings. A, B, D, and F are specified by their
values at lambda=0 and lambda=1. Both rational point and closed interval queries
are supported. SAFE means no wrong first acceptance for THIS query only.

The decision engines are existing Z3 QF_LRA/QF_NRA procedures. The contribution
implemented here is the compact domain encoding and lazy path refinement, not
a new arithmetic decision procedure. See THEORY.md for proof and limitations.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path
import time
from typing import Any

import z3

METHODS = ("lazy", "eager", "pair_eager", "enumerate", "circuit")
POLICIES = ("strict_opposite", "tie_invalid")


def rational(v: Any) -> Q:
    if isinstance(v, float) or isinstance(v, bool):
        raise ValueError("Use rational/decimal strings, not floating-point inputs")
    return Q(v)


def rat(v: Q) -> str:
    return str(v.numerator) if v.denominator == 1 else str(v)


def zq(v: Q):
    return z3.RealVal(rat(v))


@dataclass(frozen=True)
class Problem:
    name: str
    refs: tuple[str, ...]
    u: Q
    delta: Q
    bounds: tuple[Q, Q]
    F: tuple[Q, Q]
    D: tuple[tuple[Q, Q], ...]
    A: tuple[tuple[tuple[Q, Q], ...], ...]
    B: tuple[tuple[tuple[Q, Q], ...], ...]
    counts: tuple[int, ...]

    @classmethod
    def from_dict(cls, v: dict) -> "Problem":
        pair = lambda a: tuple(rational(x) for x in a)
        p = cls(str(v.get("name", "query")), tuple(map(str, v["refs"])),
                rational(v["u"]), rational(v["delta"]), pair(v["lambda_bounds"]),
                pair(v["F"]), tuple(pair(a) for a in v["D"]),
                tuple(tuple(pair(a) for a in row) for row in v["A"]),
                tuple(tuple(pair(a) for a in row) for row in v["B"]),
                tuple(v.get("prefix_counts", range(1, len(v["D"]) + 1))))
        p.validate()
        return p

    def validate(self):
        if len(self.refs) < 2 or len(set(self.refs)) != len(self.refs):
            raise ValueError("At least two distinct eligible reference identities required")
        if self.u < 1 or not (0 <= self.delta < 1):
            raise ValueError("Require u>=1 and 0<=delta<1")
        if len(self.bounds) != 2 or not (0 <= self.bounds[0] <= self.bounds[1] <= 1):
            raise ValueError("Require closed lambda_bounds within [0,1]")
        if len(self.F) != 2 or not self.D or len(self.counts) != len(self.D):
            raise ValueError("Invalid full contrast/prefix list")
        if len(self.A) != len(self.D) or len(self.B) != len(self.D):
            raise ValueError("A/B prefix dimension mismatch")
        if any(len(d) != 2 for d in self.D):
            raise ValueError("D must use two endpoint values")
        for block in (self.A, self.B):
            if any(len(row) != len(self.refs) for row in block):
                raise ValueError("Reference dimension mismatch")
            if any(len(a) != 2 or min(a) < 0 for row in block for a in row):
                raise ValueError("A/B must have nonnegative rational endpoint values")
        if any(not isinstance(c, int) or isinstance(c, bool) for c in self.counts):
            raise ValueError("prefix_counts must be integers")
        if any(a >= b for a, b in zip(self.counts, self.counts[1:])):
            raise ValueError("prefix_counts must be increasing")

    @property
    def point(self) -> bool:
        return self.bounds[0] == self.bounds[1]

    def to_dict(self) -> dict:
        def conv(a):
            if isinstance(a, Q):
                return rat(a)
            if isinstance(a, (list, tuple)):
                return [conv(x) for x in a]
            return a
        return dict(name=self.name, refs=list(self.refs), u=rat(self.u),
                    delta=rat(self.delta), lambda_bounds=conv(self.bounds),
                    F=conv(self.F), D=conv(self.D), A=conv(self.A), B=conv(self.B),
                    prefix_counts=list(self.counts))


def affine(a, lam):
    return a[0] + (a[1] - a[0]) * lam


def is_wrong(d, f, policy):
    return d != 0 and (d * f < 0 if policy == "strict_opposite" else d * f <= 0)


def replay(problem: dict | Problem, witness: dict, tie_policy="strict_opposite") -> dict:
    """Independent-of-Z3 rational evaluation of a returned gain assignment."""
    p = problem if isinstance(problem, Problem) else Problem.from_dict(problem)
    lam, x = rational(witness["lambda"]), rational(witness["x"])
    qs = tuple(rational(q) for q in witness["q"])
    if len(qs) != len(p.refs):
        raise ValueError("Witness reference dimension mismatch")
    within = (p.bounds[0] <= lam <= p.bounds[1] and 1 / p.u <= x <= p.u
              and all(1 - p.delta <= q <= 1 + p.delta for q in qs))
    f = affine(p.F, lam)
    rows, first = [], None
    for h, ds in enumerate(p.D):
        d = affine(ds, lam)
        ss = [affine(a, lam) * x + affine(b, lam) * q
              for a, b, q in zip(p.A[h], p.B[h], qs)]
        spread = max(ss) - min(ss)
        gap = x * abs(d) - spread
        accepted = gap > 0
        row = dict(prefix_index=h, condition_count=p.counts[h], D=rat(d),
                   scaled_spread=rat(spread), scaled_gap=rat(gap),
                   accepted=accepted, wrong=is_wrong(d, f, tie_policy))
        rows.append(row)
        if accepted and first is None:
            first = h
    return dict(valid_gain_assignment=bool(within), F=rat(f), first_prefix_index=first,
                first_condition_count=None if first is None else p.counts[first],
                first_is_wrong=first is not None and rows[first]["wrong"], prefixes=rows,
                arithmetic="Python fractions.Fraction")


def candidate_orientations(p: Problem, policy: str):
    """Exact 1-D sign-feasibility filter; no sampled gain or lambda decisions."""
    for h, d in enumerate(p.D):
        points = set(p.bounds)
        for a in (p.F, d):
            if a[0] != a[1]:
                r = -a[0] / (a[1] - a[0])
                if p.bounds[0] <= r <= p.bounds[1]:
                    points.add(r)
        ordered = sorted(points)
        samples = ordered + [(a + b) / 2 for a, b in zip(ordered, ordered[1:])]
        for orient in (1, -1):
            if any(orient * affine(d, l) > 0 and
                   (orient * affine(p.F, l) < 0 if policy == "strict_opposite"
                    else orient * affine(p.F, l) <= 0) for l in samples):
                yield h, orient


class BudgetExpired(Exception):
    pass


class Engine:
    def __init__(self, p, policy, timeout_ms, started, smt_dir):
        self.p, self.policy = p, policy
        self.started, self.timeout_ms = started, timeout_ms
        self.smt_dir = Path(smt_dir) if smt_dir else None
        self.lam = zq(p.bounds[0]) if p.point else z3.Real("lambda")
        self.x = zq(Q(1)) if p.u == 1 else z3.Real("x")
        self.qs = [zq(Q(1)) if p.delta == 0 else z3.Real(f"q_{i}")
                   for i in range(len(p.refs))]
        self.base = []
        if not p.point:
            self.base += [self.lam >= zq(p.bounds[0]), self.lam <= zq(p.bounds[1])]
        if p.u != 1:
            self.base += [self.x >= zq(1 / p.u), self.x <= zq(p.u)]
        if p.delta != 0:
            for q in self.qs:
                self.base += [q >= zq(1 - p.delta), q <= zq(1 + p.delta)]
        self.F = self.aff(p.F)
        self.D = [self.aff(d) for d in p.D]
        self.S = [[z3.simplify(self.aff(a) * self.x + self.aff(b) * q)
                   for a, b, q in zip(row_a, row_b, self.qs)]
                  for row_a, row_b in zip(p.A, p.B)]
        self.stats = dict(solver_calls=0, solver_seconds=0.0, refinement_clauses=0,
                          candidates=0, branches=0, compact_atoms=0,
                          exhaustive_upper_bound="0", smt_files=[])

    def aff(self, a):
        return z3.simplify(zq(a[0]) + zq(a[1] - a[0]) * self.lam)

    def remaining(self):
        ms = self.timeout_ms - (time.perf_counter() - self.started) * 1000
        if ms <= 0:
            raise BudgetExpired
        return max(1, int(ms))

    def new_solver(self):
        self.remaining()
        s = z3.SolverFor("QF_LRA" if self.p.point else "QF_NRA")
        s.set(random_seed=0)
        s.add(*self.base)
        return s

    def check(self, solver, tag):
        solver.set(timeout=self.remaining())
        begin = time.perf_counter()
        status = solver.check()
        self.stats["solver_seconds"] += time.perf_counter() - begin
        self.stats["solver_calls"] += 1
        if self.smt_dir:
            self.smt_dir.mkdir(parents=True, exist_ok=True)
            path = self.smt_dir / f"{self.stats['solver_calls']:06d}_{tag}_{status}.smt2"
            path.write_text(solver.to_smt2(), encoding="utf-8")
            self.stats["smt_files"].append(str(path))
        return status

    def target(self, h, sign):
        """A positive existential band encodes strict range < x*|D_h|."""
        band = z3.Real(f"target_band_{h}_{sign}")
        g = sign * self.D[h]
        cond = [g > 0, sign * self.F < 0 if self.policy == "strict_opposite"
                else sign * self.F <= 0]
        cond += [s >= band for s in self.S[h]]
        cond += [s < band + self.x * g for s in self.S[h]]
        self.stats["compact_atoms"] += 2 * len(self.p.refs) + 2
        return cond

    def zero_prefix(self, j):
        return z3.is_true(z3.simplify(self.D[j] == 0))

    def continuation(self, j, pairwise=False):
        if self.zero_prefix(j):
            return z3.BoolVal(True)
        d, ss, x = self.D[j], self.S[j], self.x
        if pairwise:
            return z3.Or(*[z3.And(a - b >= x * d, a - b >= -x * d)
                           for c, a in enumerate(ss) for e, b in enumerate(ss) if c != e])
        sep = z3.Real(f"continue_separator_{j}")
        # The same selected upper response exceeds BOTH signed thresholds.
        above = z3.Or(*[z3.And(s >= sep + x * d, s >= sep - x * d) for s in ss])
        below = z3.Or(*[s <= sep for s in ss])
        self.stats["compact_atoms"] += 3 * len(ss)
        return z3.And(above, below)

    def fixed_pair_continuation(self, j, c, e):
        diff = self.S[j][c] - self.S[j][e]
        return z3.And(diff >= self.x * self.D[j], diff >= -self.x * self.D[j])

    def model_replay(self, model):
        vals = [z3.simplify(model.eval(v, model_completion=True))
                for v in [self.lam, self.x, *self.qs]]
        rational_values = all(z3.is_rational_value(v) for v in vals)
        if rational_values:
            v = [rat(Q(a.numerator_as_long(), a.denominator_as_long())) for a in vals]
            wit = dict(lambda_=v[0], x=v[1], q=v[2:])
            wit["lambda"] = wit.pop("lambda_")
            trace = replay(self.p, wit, self.policy)
            if not trace["valid_gain_assignment"]:
                raise AssertionError("Solver returned out-of-domain rational model")
            wit["replay"] = trace
            wit["validation"] = "independent_exact_rational_replay"
            return wit, trace["first_prefix_index"], trace["first_is_wrong"]
        # Nonlinear real arithmetic may return exact algebraic numbers. Store
        # the defining root expression, never a rounded surrogate certificate.
        def algebraic(v):
            if z3.is_rational_value(v):
                return rat(Q(v.numerator_as_long(), v.denominator_as_long()))
            return dict(kind="algebraic", exact_s_expression=v.sexpr(),
                        decimal_display=v.as_decimal(25))
        first, wrong = None, False
        rows = []
        for h, (d, ss) in enumerate(zip(self.D, self.S)):
            evaluated = [z3.simplify(model.eval(s, model_completion=True)) for s in ss]
            hi, lo = evaluated[0], evaluated[0]
            for a in evaluated[1:]:
                if z3.is_true(z3.simplify(a > hi)):
                    hi = a
                if z3.is_true(z3.simplify(a < lo)):
                    lo = a
            dv = z3.simplify(model.eval(d, model_completion=True))
            xv, fv = vals[1], z3.simplify(model.eval(self.F, model_completion=True))
            accept = z3.is_true(z3.simplify(z3.Or(xv * dv > hi - lo,
                                                   -xv * dv > hi - lo)))
            bad = z3.is_true(z3.simplify(z3.And(dv != 0, dv * fv < 0
                                 if self.policy == "strict_opposite" else dv * fv <= 0)))
            rows.append(dict(prefix_index=h, accepted=accept, wrong=bad))
            if accept and first is None:
                first, wrong = h, bad
        wit = dict(x=algebraic(vals[1]), q=[algebraic(v) for v in vals[2:]],
                   validation="exact_algebraic_Z3_evaluation_not_independent",
                   replay=dict(first_prefix_index=first, first_is_wrong=wrong,
                               first_condition_count=None if first is None else self.p.counts[first],
                               prefixes=rows))
        wit["lambda"] = algebraic(vals[0])
        return wit, first, wrong


def solve(problem: dict | Problem, method="lazy", timeout_ms=10000,
          max_branches=100000, tie_policy="strict_opposite", save_smt_dir=None):
    """Decide existential wrong-first acceptance, with explicit UNKNOWN budgets.

    enumeration uses every ordered pair per earlier nonzero prefix, and stops
    at the first feasible branch. A branch cap or timeout never returns SAFE.
    Timing includes validation, expression construction, solving and replay.
    """
    started = time.perf_counter()
    if method not in METHODS or tie_policy not in POLICIES:
        raise ValueError("Unknown method or tie policy")
    if timeout_ms <= 0 or max_branches < 1:
        raise ValueError("Positive timeout and branch budget required")
    p = problem if isinstance(problem, Problem) else Problem.from_dict(problem)
    engine = Engine(p, tie_policy, timeout_ms, started, save_smt_dir)
    candidates = list(candidate_orientations(p, tie_policy))
    payload = json.dumps(p.to_dict(), sort_keys=True, separators=(",", ":")).encode()
    base_result = dict(name=p.name, method=method, tie_policy=tie_policy,
                       query_sha256=hashlib.sha256(payload).hexdigest(),
                       query_type="point" if p.point else "closed_interval",
                       eligible_references=len(p.refs), tested_prefixes=len(p.D),
                       backend="Z3 " + z3.get_version_string(),
                       logic="QF_LRA" if p.point else "QF_NRA", timeout_ms=timeout_ms,
                       max_branches=max_branches)

    def finish(status, reason, witness=None):
        result = dict(base_result, status=status, reason=reason,
                      elapsed_seconds=time.perf_counter() - started,
                      stats=dict(engine.stats))
        result["stats"]["nond_solver_seconds"] = max(0.0, result["elapsed_seconds"]
                                                 - engine.stats["solver_seconds"])
        if witness is not None:
            result["witness"] = witness
        return result

    def accepted_model(solver, target=None):
        wit, first, bad = engine.model_replay(solver.model())
        if target is not None:
            wit["proposed_target_prefix_index"] = target
        return wit, first, bad

    try:
        if not candidates:
            return finish("SAFE", "No dangerous orientation exists in the declared weight domain")
        if method == "circuit":
            solver = engine.new_solver()
            reach = z3.BoolVal(True)
            errors = []
            for h, ss in enumerate(engine.S):
                engine.remaining()
                lo, hi = z3.Reals(f"minimum_{h} maximum_{h}")
                solver.add(*[lo <= s for s in ss], z3.Or(*[lo == s for s in ss]))
                solver.add(*[hi >= s for s in ss], z3.Or(*[hi == s for s in ss]))
                d = engine.D[h]
                accepted = z3.Or(engine.x * d > hi - lo, -engine.x * d > hi - lo)
                wrong = z3.Or(z3.And(d > 0, engine.F < 0 if tie_policy == "strict_opposite" else engine.F <= 0),
                              z3.And(d < 0, engine.F > 0 if tie_policy == "strict_opposite" else engine.F >= 0))
                errors.append(z3.And(reach, accepted, wrong))
                reach = z3.And(reach, z3.Not(accepted))
                engine.stats["compact_atoms"] += 4 * len(ss)
            solver.add(z3.Or(*errors))
            status = engine.check(solver, "circuit")
            if status == z3.sat:
                wit, _, bad = accepted_model(solver)
                if not bad:
                    raise AssertionError("Circuit model failed exact first-wrong replay")
                return finish("UNSAFE", "Exact common-path witness", wit)
            if status == z3.unsat:
                return finish("SAFE", "Exact first-acceptance circuit is unsatisfiable")
            return finish("UNKNOWN", solver.reason_unknown())

        pair_choices = tuple((c, e) for c in range(len(p.refs))
                             for e in range(len(p.refs)) if c != e)
        upper = sum(len(pair_choices) ** sum(not engine.zero_prefix(j) for j in range(h))
                    for h, _ in candidates)
        engine.stats["exhaustive_upper_bound"] = str(upper)
        for h, sign in candidates:
            engine.remaining()
            engine.stats["candidates"] += 1
            earlier = [j for j in range(h) if not engine.zero_prefix(j)]
            solver = engine.new_solver()
            solver.add(*engine.target(h, sign))

            if method == "enumerate":
                # Fair shared target-feasibility check before expanding paths.
                status = engine.check(solver, f"target_{h}_{sign}")
                if status == z3.unsat:
                    continue
                if status == z3.unknown:
                    return finish("UNKNOWN", solver.reason_unknown())
                for chosen in itertools.product(pair_choices, repeat=len(earlier)):
                    engine.remaining()
                    if engine.stats["branches"] >= max_branches:
                        return finish("UNKNOWN", "Exhaustive branch budget reached")
                    engine.stats["branches"] += 1
                    solver.push()
                    solver.add(*[engine.fixed_pair_continuation(j, c, e)
                                 for j, (c, e) in zip(earlier, chosen)])
                    status = engine.check(solver, f"branch_{h}_{sign}")
                    if status == z3.sat:
                        wit, first, bad = accepted_model(solver, h)
                        if first != h or not bad:
                            raise AssertionError("Exhaustive path failed rational replay")
                        return finish("UNSAFE", "Exact exhaustive-path witness", wit)
                    if status == z3.unknown:
                        return finish("UNKNOWN", solver.reason_unknown())
                    solver.pop()
                continue

            if method in ("eager", "pair_eager"):
                solver.add(*[engine.continuation(j, method == "pair_eager") for j in earlier])
                status = engine.check(solver, f"eager_{h}_{sign}")
                if status == z3.sat:
                    wit, first, bad = accepted_model(solver, h)
                    if first != h or not bad:
                        raise AssertionError("Eager path failed exact replay")
                    return finish("UNSAFE", "Exact eager-path witness", wit)
                if status == z3.unknown:
                    return finish("UNKNOWN", solver.reason_unknown())
                continue

            learned = set()
            while True:
                status = engine.check(solver, f"lazy_{h}_{sign}")
                if status == z3.unsat:
                    break
                if status == z3.unknown:
                    return finish("UNKNOWN", solver.reason_unknown())
                wit, first, bad = accepted_model(solver, h)
                if bad:
                    return finish("UNSAFE", "Exact replay of lazy candidate found a wrong first acceptance", wit)
                if first is None or first >= h or first in learned:
                    raise AssertionError("Invalid lazy refinement state")
                solver.add(engine.continuation(first))
                learned.add(first)
                engine.stats["refinement_clauses"] += 1
        return finish("SAFE", "All dangerous target first-acceptance events are exactly infeasible")
    except BudgetExpired:
        return finish("UNKNOWN", "Wall-clock budget reached")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--method", choices=METHODS, default="lazy")
    parser.add_argument("--tie-policy", choices=POLICIES, default="strict_opposite")
    parser.add_argument("--timeout-ms", type=int, default=10000)
    parser.add_argument("--max-branches", type=int, default=100000)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--save-smt-dir", type=Path)
    args = parser.parse_args()
    data = json.loads(args.input.read_text())
    data = data.get("queries", data) if isinstance(data, dict) and "queries" in data else data
    rows = data if isinstance(data, list) else [data]
    result = []
    for index, row in enumerate(rows):
        smt_directory = None
        if args.save_smt_dir:
            # Distinct cases must never silently replace each other's evidence.
            identity = hashlib.sha256(json.dumps(Problem.from_dict(row).to_dict(),
                                                sort_keys=True).encode()).hexdigest()[:16]
            smt_directory = (args.save_smt_dir / args.method / args.tie_policy
                             / f"{index:06d}_{identity}")
            smt_directory.mkdir(parents=True, exist_ok=False)
        result.append(solve(row, args.method, args.timeout_ms, args.max_branches,
                            args.tie_policy, smt_directory))
    text = json.dumps(result if isinstance(data, list) else result[0], indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n")
    else:
        print(text)


if __name__ == "__main__":
    main()
