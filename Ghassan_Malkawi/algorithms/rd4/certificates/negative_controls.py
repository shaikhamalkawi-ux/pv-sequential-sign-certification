#!/usr/bin/env python3
"""Targeted malformed-certificate and strict-stop semantic controls."""
import argparse
import copy
import json
from fractions import Fraction as Q
from pathlib import Path

from verify_certificate import CertificateError, G1, Scenario, load_sources, verify_bundle, verify_case


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--inputs", type=Path, required=True)
    ap.add_argument("--certificate", type=Path, default=Path(__file__).with_name("finite_panel_certificate.json"))
    ap.add_argument("--output", type=Path, default=Path(__file__).with_name("negative_controls_result.json"))
    args = ap.parse_args()
    panels = load_sources(args.inputs)
    bundle = json.loads(args.certificate.read_text())
    base = bundle["cases"][1]  # ESTI14, positive cap, 100 recorded witnesses.
    results = []

    def reject(name, edit, *, full=False, attainment=False):
        thing = copy.deepcopy(bundle if full else base)
        edit(thing)
        try:
            (verify_bundle(thing, panels, attainment=attainment) if full else verify_case(thing, panels, attainment=attainment))
        except CertificateError as exc:
            results.append({"name": name, "expected": "REJECT", "result": "REJECT", "reason": str(exc)})
        else:
            raise RuntimeError(f"Malformed certificate accepted: {name}")

    reject("q outside the stipulated cap", lambda r: r["scenarios"][0]["q"].__setitem__(0, str(1 + 2 * G1)))
    def admissible_but_not_wrong(r):
        r["scenarios"][0]["lambda"] = "0"
        r["scenarios"][0]["q"] = ["1"] * len(r["scenarios"][0]["q"])
    reject("admissible scenario that does not give a wrong first decision", admissible_but_not_wrong)
    reject("wrong first-accept prefix", lambda r: r["scenarios"][0].__setitem__("first_prefix_row", 1000))
    reject("missing lower-priority bank", lambda r: r["coverage"].pop())
    reject("invalid coverage scenario", lambda r: r["coverage"][0].__setitem__(1, len(r["scenarios"])))
    reject("valid scenario index that fails to refute its assigned bank", lambda r: r["coverage"][0].__setitem__(1, 1))
    reject("seed bank outside universe", lambda r: r["scenarios"][0].__setitem__("seed_bank", 1 << 30))
    reject("changed declared cap", lambda r: r.__setitem__("delta", "0"))
    reject("changed source hash", lambda r: r["source_sha256"].__setitem__(next(iter(r["source_sha256"])), "0" * 64), full=True)
    reject("changed model contract", lambda r: r["contract"].__setitem__("minimum_bank_size", 3), full=True)

    def unsafe_attainment(r):
        r["attaining_bank"] = 15
        r["coverage"] = []
    reject("unsafe claimed attaining bank", unsafe_attainment, attainment=True)

    # Literal semantic fixtures exercise boundary cases that could invalidate
    # every coverage statement if a replay used <= or ignored earlier stops.
    fixtures = [
        ("equality continues to later wrong stop", Scenario((0, 1), ((Q(1), (Q(0), Q(1))), (Q(-2), (Q(0), Q(1)))), Q(1)), (1, True)),
        ("earlier correct stop blocks later wrong stop", Scenario((0, 1), ((Q(2), (Q(0), Q(1))), (Q(-2), (Q(0), Q(1)))), Q(1)), (0, False)),
        ("nonzero acceptance at full tie is invalid", Scenario((0, 1), ((Q(2), (Q(0), Q(1))),), Q(0)), (0, True)),
        ("zero prefix cannot strictly accept", Scenario((0, 1), ((Q(0), (Q(0), Q(0))),), Q(1)), (None, False)),
        ("nonacceptance is safe under the declared policy", Scenario((0, 1), ((Q(-1), (Q(0), Q(2))),), Q(1)), (None, False)),
    ]
    for name, sc, expected in fixtures:
        actual = sc.first(3)
        if actual != expected:
            raise RuntimeError(f"Semantic control failed: {name}: {actual} != {expected}")
        results.append({"name": name, "expected": list(expected), "result": list(actual)})
    report = {"status": "PASS", "malformed_certificates_rejected": 11, "strict_stop_semantic_controls": 5, "controls": results}
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
