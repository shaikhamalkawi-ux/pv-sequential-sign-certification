#!/usr/bin/env python3
"""Independent finite-panel certificates for the RD3/RD4 model contract.

Only Python's standard library is used. No optimization library, RD2/RD3 module,
SMT status, compiled scenario cut, or saved coefficient array is trusted.
Authorized original inputs must be supplied separately. This is not a generic
SMT UNSAT proof checker. See README.md for the exact scope and arithmetic model.
"""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import itertools
import json
import math
import posixpath
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path

FORMAT = "32d-finite-panel-certificate-v1"
STC = (1000, 25)
G1 = Q(771653895399023175285905395659154417617487338919,
       63767815594521615774489701285897514299855026214460)
FILES = {
    "gate05_replay.py": "498767190666cb2685dcdc82ded74a6a426bcd9f31ea2e8e652ecb2bd3af87ae",
    "ESTI24_MEASURED_CLIMATE_WEIGHTS.csv": "8efb12bd927ba19686b7d460efc41bae6e49e35fd3ce4cbf555024d2144956f8",
    "CharacterDataForPVModels 9-26-14.xlsx": "7bda8da9b8fe5cf0aa25c487b9f2df79ecc95a47f7bf98feeb54960a514d4e33",
    "Sandia_PV_Module_P-Matrix-and-TempCo-Data_2019.xlsx": "9083c1b90616b35e10fcf127e80d386f1bf37722f946476a090ed6ef35526bca",
}
EXPECTED_NAMES = {
    "ESTI": ("VQ61", "VQ62", "VQ63", "VQ64", "VQ65", "VQ66", "UM85", "VE89", "WT73", "UF609", "UF610", "WT74"),
    "CFV": tuple(f"19074-{i:03d}" for i in range(1, 10)),
    "CocoaEugene": ("xSi12922", "mSi460A8", "mSi0166", "mSi0188", "CdTe75638", "CIGS39017", "CIGS8-001", "HIT05667", "aSiTandem72-46", "aSiTriple28324"),
    "Golden": ("xSi11246", "mSi460BB", "mSi0247", "mSi0251", "CdTe75669", "CIGS39013", "CIGS1-001", "HIT05662", "aSiTandem90-31", "aSiTriple28325"),
}
PANELS = ("ESTI14", "ESTI24", "CFV14", "CFV24", "CocoaEugene14", "Golden14")
EXPECTED_NODES14 = {(100, 15), (100, 25), (200, 15), (200, 25), (400, 25),
                    (400, 50), (600, 25), (600, 50), (800, 25), (800, 50),
                    (1000, 25), (1000, 50), (1100, 25), (1100, 50)}
CONTRACT = {
    "u": "1", "weight_interval": ["0", "1"], "policy": "tie_invalid",
    "minimum_bank_size": 4, "candidate_order": ["cardinality", "integer_mask"],
    "held_pairs": "all unordered pairs from the original panel",
    "orders": ["Albuquerque_pos1_weight", "Switzerland_weight"],
    "positive_partitions": ["G<600", "T>25"],
    "nominal_partitions": ["G<600"],
    "unvisited_support": "all support nodes minus the observed prefix",
    "caps": {"nominal": "0", "G1": str(G1)},
    "power_number_convention": "AST decimal lexemes; XLSX numeric cells via Python int/float-to-str as in the frozen source convention",
}


class CertificateError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise CertificateError(message)


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rational(value, field):
    # Require explicit rational strings; never silently accept a JSON float.
    require(isinstance(value, str), f"{field}: rational string required")
    try:
        return Q(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise CertificateError(f"{field}: invalid rational") from exc


def exact_literal(n, text):
    if isinstance(n, ast.Constant):
        if isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return Q(ast.get_source_segment(text, n).replace("_", ""))
        if isinstance(n.value, str):
            return n.value
        if n.value is None:
            return None
    if isinstance(n, (ast.List, ast.Tuple)):
        return [exact_literal(x, text) for x in n.elts]
    if isinstance(n, ast.Dict):
        return {exact_literal(k, text): exact_literal(v, text) for k, v in zip(n.keys, n.values)}
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
        q = exact_literal(n.operand, text)
        return -q if isinstance(n.op, ast.USub) else q
    raise CertificateError("Unrecognized power-table literal")


def workbook_rows(path):
    """Read cached cells independently from ZIP/XML, without openpyxl.

    To preserve the admitted scientific inputs, numeric cells have exactly the
    frozen int/float-to-decimal-string convention. Raw XML lexemes that would
    denote a different rational are not substituted for the historical values.
    """
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    relns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    with zipfile.ZipFile(path) as z:
        strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            strings = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in root]
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        targets = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        book = ET.fromstring(z.read("xl/workbook.xml"))
        for sheet in book.find(ns + "sheets"):
            target = targets[sheet.attrib[relns + "id"]]
            member = target.lstrip("/") if target.startswith("/") else posixpath.normpath("xl/" + target)
            data = ET.fromstring(z.read(member)).find(ns + "sheetData")
            rows = []
            for row in data:
                rowid = int(row.attrib["r"])
                while len(rows) < rowid:
                    rows.append([])
                dest = rows[rowid - 1]
                for cell in row:
                    letters = "".join(c for c in cell.attrib["r"] if c.isalpha())
                    column = 0
                    for letter in letters:
                        column = 26 * column + ord(letter) - ord("A") + 1
                    while len(dest) < column:
                        dest.append(None)
                    typ = cell.attrib.get("t", "n")
                    v = cell.find(ns + "v")
                    if typ == "inlineStr":
                        val = "".join(x.text or "" for x in cell.iter(ns + "t"))
                    elif v is None or v.text is None:
                        val = None
                    elif typ == "s":
                        val = strings[int(v.text)]
                    elif typ in ("str", "e"):
                        val = v.text
                    elif typ == "b":
                        val = bool(int(v.text))
                    else:
                        val = float(v.text) if any(c in v.text for c in ".eE") else int(v.text)
                        require(not isinstance(val, float) or math.isfinite(val), "Nonfinite XLSX value")
                    dest[column - 1] = val
            yield sheet.attrib["name"], rows


@dataclass
class Panel:
    name: str
    names: tuple
    nodes: tuple
    z: dict
    weights: tuple
    orders: tuple


def load_sources(inputs):
    inputs = Path(inputs)
    for name, expected in FILES.items():
        require((inputs / name).is_file(), f"Missing authorized input: {name}")
        require(digest(inputs / name) == expected, f"Input SHA-256 mismatch: {name}")
    with (inputs / "ESTI24_MEASURED_CLIMATE_WEIGHTS.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    ws = {(int(r["node_G_Wm2"]), int(r["node_T_C"])): r for r in rows}
    require(len(ws) == len(rows) == 24 and STC in ws, "Unexpected weight support")
    text = (inputs / "gate05_replay.py").read_text()
    vals = {}
    for node in ast.parse(text).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in {"DATA", "Gs", "Ts"}):
            vals[node.targets[0].id] = exact_literal(node.value, text)
    require(set(vals) == {"DATA", "Gs", "Ts"}, "Missing power-table assignments")
    esti = {name: {(int(g), int(t)): matrix[i][j] for i, g in enumerate(vals["Gs"])
                   for j, t in enumerate(vals["Ts"]) if (int(g), int(t)) in ws}
            for name, matrix in vals["DATA"].items()}
    cfv = {}
    for title, rows in workbook_rows(inputs / "Sandia_PV_Module_P-Matrix-and-TempCo-Data_2019.xlsx"):
        require(rows[3][1] == "Performance Matrix" and rows[4][7] == "Pmp [W]", "Sandia schema")
        cells = rows[5:32]
        name = title.split()[0]
        require(all(r[0] == name for r in cells), "Sandia identities")
        mat = {(int(r[2]), int(r[1])): Q(str(r[7])) for r in cells}
        require(len(mat) == 27 and set(ws) <= set(mat), "Sandia support")
        cfv[name] = mat
    nrel = {"Golden": {}, "CocoaEugene": {}}
    missing = []
    supports = []
    for title, rows in workbook_rows(inputs / "CharacterDataForPVModels 9-26-14.xlsx"):
        heads = [i for i, r in enumerate(rows) if len(r) > 8 and r[8] == "Pm Corrected (W)"]
        if not heads:
            missing.append(title)
            continue
        require(len(heads) == 1, "NREL header ambiguity")
        cells = [r for r in rows[heads[0] + 1:] if len(r) > 8 and all(
            isinstance(r[k], (int, float)) and not isinstance(r[k], bool) and r[k] > 0 for k in (2, 3, 8))]
        require(all(int(r[2]) == r[2] and int(r[3]) == r[3] for r in cells), "NREL nodes")
        mat = {(int(r[3]), int(r[2])): Q(str(r[8])) for r in cells}
        require(len(cells) == len(mat) == 18 and STC in mat, "NREL support")
        description = str(rows[3][0])
        group = "Golden" if "Golden" in description else "CocoaEugene" if all(x in description for x in ("Cocoa", "Eugene")) else None
        require(group is not None, "NREL deployment label")
        nrel[group][title] = mat
        supports.append(set(mat))
    require(set(missing) == {"aSiMicro03036", "aSiMicro03038"}, "Unexpected absent NREL matrices")
    require(len(supports) == 20 and all(s == supports[0] for s in supports), "NREL support consistency")
    n14 = set(ws) & supports[0]
    require(n14 == EXPECTED_NODES14, "Common support changed")
    raw = {"ESTI": esti, "CFV": cfv, **nrel}
    for label, mat in raw.items():
        require(tuple(mat) == EXPECTED_NAMES[label], f"Original identity order changed: {label}")
        require(all(min(v.values()) > 0 for v in mat.values()), "Nonpositive source power")
    panels = {}
    for label in PANELS:
        family = label[:-2]
        nodes = tuple(sorted(set(ws) if label.endswith("24") else n14))
        data = raw[family]
        z = {m: {j: data[m][j] / data[m][STC] for j in nodes} for m in data}
        weights, orders = [], []
        for col in CONTRACT["orders"]:
            a = {j: Q(ws[j][col]) for j in nodes}
            mass = sum(a.values(), Q(0))
            require(min(a.values()) >= 0 and mass > 0, "Invalid raw weight mass")
            weights.append({j: v / mass for j, v in a.items()})
            orders.append((STC, *sorted((j for j in nodes if j != STC and a[j] > Q("1e-14")), key=lambda j: (-a[j], j))))
        panels[label] = Panel(label, tuple(data), nodes, z, tuple(weights), tuple(orders))
    return panels


def candidate_masks(panel):
    # For all held pairs from this same universe, size >=4 is equivalent to
    # retaining at least two eligible bank identities after any held exclusion.
    return sorted((m for m in range(1 << len(panel.names)) if m.bit_count() >= 4),
                  key=lambda m: (m.bit_count(), m))


def valid_mask(mask, panel, label="mask"):
    require(type(mask) is int and 0 <= mask < (1 << len(panel.names)) and mask.bit_count() >= 4,
            f"Invalid {label}")


def parse_group(panel, group, cap):
    require(isinstance(group, str), "Missing scenario group")
    fields = group.split("|")
    require(len(fields) == 5 and fields[0] == panel.name, "Scenario panel mismatch")
    a, b = fields[1:3]
    require(a in panel.names and b in panel.names and panel.names.index(a) < panel.names.index(b), "Held-pair identity/order")
    require(fields[3] in ("0", "1") and fields[4] in ("0", "1"), "Order/partition index")
    order, partition = int(fields[3]), int(fields[4])
    require(cap == "G1" or partition == 0, "Nominal redundant partition not in fixed contract")
    return a, b, order, partition


@dataclass
class Scenario:
    eligible: tuple
    rows: tuple
    full: Q

    def first(self, mask):
        inds = tuple(i for i, identity in enumerate(self.eligible) if mask >> identity & 1)
        require(len(inds) >= 2, "Ineligible scenario replay")
        for h, (d, residuals) in enumerate(self.rows):
            values = tuple(residuals[i] for i in inds)
            if max(values) - min(values) < abs(d):
                return h, d != 0 and d * self.full <= 0
        return None, False


def raw_scenario(panel, record, cap):
    a, b, oi, partition = parse_group(panel, record.get("group"), cap)
    lam = rational(record.get("lambda"), "lambda")
    x = rational(record.get("x"), "x")
    delta = Q(0) if cap == "nominal" else G1
    require(Q(0) <= lam <= Q(1) and x == 1, "Scenario lambda/x outside contract")
    eligible = tuple(i for i, m in enumerate(panel.names) if m not in (a, b))
    require(isinstance(record.get("q"), list) and len(record["q"]) == len(eligible), "Scenario q dimensions")
    q = tuple(rational(v, "q") for v in record["q"])
    require(all(1 - delta <= v <= 1 + delta for v in q), "Scenario q outside cap")
    weights = {j: (1 - lam) * panel.weights[0][j] + lam * panel.weights[1][j] for j in panel.nodes}
    f = sum((weights[j] * (panel.z[a][j] - panel.z[b][j]) for j in panel.nodes), Q(0))
    order = panel.orders[oi]
    rows = []
    for h in range(1, len(order)):
        seen = order[:h + 1]
        unvisited = set(panel.nodes) - set(seen)
        d = sum((weights[j] * (panel.z[a][j] - panel.z[b][j]) for j in seen), Q(0))
        rs = []
        for index, gain in zip(eligible, q):
            is_perturbed = (lambda j: j[0] < 600) if partition == 0 else (lambda j: j[1] > 25)
            rs.append(sum((weights[j] * panel.z[panel.names[index]][j] * (gain if is_perturbed(j) else 1)
                           for j in unvisited), Q(0)))
        rows.append((d, tuple(rs)))
    return Scenario(eligible, tuple(rows), f)


def value(line, lam):
    return line[0] + (line[1] - line[0]) * lam


def add_roots(roots, line):
    if line[0] != line[1]:
        t = line[0] / (line[0] - line[1])
        if 0 <= t <= 1:
            roots.add(t)


def probes(roots):
    r = sorted(roots)
    return sorted(roots | {(a + b) / 2 for a, b in zip(r, r[1:])})


def raw_affine_path(panel, a, b, oi, partition, mask):
    names = [m for i, m in enumerate(panel.names) if mask >> i & 1 and m not in (a, b)]
    full = tuple(sum((w[j] * (panel.z[a][j] - panel.z[b][j]) for j in panel.nodes), Q(0)) for w in panel.weights)
    path = []
    is_b = (lambda j: j[0] < 600) if partition == 0 else (lambda j: j[1] > 25)
    for h in range(1, len(panel.orders[oi])):
        seen = panel.orders[oi][:h + 1]
        unvisited = set(panel.nodes) - set(seen)
        d = tuple(sum((w[j] * (panel.z[a][j] - panel.z[b][j]) for j in seen), Q(0)) for w in panel.weights)
        lo, hi = [], []
        for name in names:
            aa = tuple(sum((w[j] * panel.z[name][j] for j in unvisited if not is_b(j)), Q(0)) for w in panel.weights)
            bb = tuple(sum((w[j] * panel.z[name][j] for j in unvisited if is_b(j)), Q(0)) for w in panel.weights)
            lo.append(tuple(aa[k] + (1 - G1) * bb[k] for k in (0, 1)))
            hi.append(tuple(aa[k] + (1 + G1) * bb[k] for k in (0, 1)))
        nominal = [tuple((l[k] + u[k]) / 2 for k in (0, 1)) for l, u in zip(lo, hi)]
        path.append((d, tuple(nominal), tuple(lo), tuple(hi)))
    return full, path


def verify_attainment(panel, cap, mask):
    """Exact interval coverage; not a floating grid or a solver SAFE assertion.

    Nominal: all roots of every acceptance predicate plus full/prefix signs
    partition [0,1]; direct first-accept replay at roots and cell interiors.
    Positive: sufficient all-prefix safety, using exact minimum possible range
    max(0,max L-min U), tested on the complete affine sign partition.
    """
    counts = {"held_order_partition_paths": 0, "dangerous_prefix_records": 0, "exact_event_probes": 0}
    for a, b in itertools.combinations(panel.names, 2):
        for oi in (0, 1):
            for partition in ((0,) if cap == "nominal" else (0, 1)):
                full, path = raw_affine_path(panel, a, b, oi, partition, mask)
                counts["held_order_partition_paths"] += 1
                if cap == "nominal":
                    roots = {Q(0), Q(1)}
                    add_roots(roots, full)
                    for d, ss, _, _ in path:
                        add_roots(roots, d)
                        for s, t in itertools.combinations(ss, 2):
                            for sign in (-1, 1):
                                add_roots(roots, tuple(d[k] + sign * (s[k] - t[k]) for k in (0, 1)))
                    for lam in probes(roots):
                        counts["exact_event_probes"] += 1
                        f = value(full, lam)
                        for d, ss, _, _ in path:
                            dd = value(d, lam)
                            residuals = [value(s, lam) for s in ss]
                            if max(residuals) - min(residuals) < abs(dd):
                                require(dd * f > 0, f"Attaining bank has a nominal wrong first decision: {panel.name}, {a}, {b}, {oi}, {lam}")
                                break
                else:
                    for d, _, lower, upper in path:
                        sign_roots = {Q(0), Q(1)}
                        add_roots(sign_roots, full)
                        add_roots(sign_roots, d)
                        if not any(value(d, t) != 0 and value(d, t) * value(full, t) <= 0 for t in probes(sign_roots)):
                            continue
                        counts["dangerous_prefix_records"] += 1
                        roots = set(sign_roots)
                        for l in lower:
                            for u in upper:
                                for sign in (-1, 1):
                                    add_roots(roots, tuple(l[k] - u[k] - sign * d[k] for k in (0, 1)))
                        for lam in probes(roots):
                            counts["exact_event_probes"] += 1
                            dd, ff = value(d, lam), value(full, lam)
                            if dd == 0 or dd * ff > 0:
                                continue
                            minimum_range = max(Q(0), max(value(l, lam) for l in lower) - min(value(u, lam) for u in upper))
                            require(minimum_range >= abs(dd), f"Positive attainment all-prefix certificate failed: {panel.name}, {a}, {b}, {oi}, {partition}, {lam}")
    counts["method"] = "nominal exact first-stop event partition" if cap == "nominal" else "positive exact all-prefix interval-range lower bound"
    return counts


def verify_case(case, panels, *, attainment=True):
    require(isinstance(case, dict) and case.get("panel") in PANELS and case.get("cap") in ("nominal", "G1"), "Unknown certificate case")
    panel, cap = panels[case["panel"]], case["cap"]
    require(case.get("names") == list(panel.names), "Certificate bank identity mapping mismatch")
    require(case.get("delta") == CONTRACT["caps"][cap], "Certificate delta mismatch")
    target = case.get("attaining_bank")
    if target is not None:
        valid_mask(target, panel, "attaining bank")
    masks = candidate_masks(panel)
    required = masks if target is None else masks[:masks.index(target)]
    require(isinstance(case.get("scenarios"), list) and isinstance(case.get("coverage"), list), "Missing scenarios/coverage")
    compiled = []
    for record in case["scenarios"]:
        valid_mask(record.get("seed_bank"), panel, "seed bank")
        sc = raw_scenario(panel, record, cap)
        h, wrong = sc.first(record["seed_bank"])
        require(wrong, "Invalid rational first-wrong witness")
        require(type(record.get("first_prefix_row")) is int and h == record["first_prefix_row"], "Incorrect recorded first prefix")
        compiled.append(sc)
    coverage = case["coverage"]
    require(all(isinstance(r, list) and len(r) == 2 for r in coverage), "Coverage record format")
    require([r[0] for r in coverage] == required, "Coverage masks missing, duplicated, out of order, or outside required domain")
    for mask, idx in coverage:
        require(type(idx) is int and 0 <= idx < len(compiled), "Coverage scenario index")
        require(compiled[idx].first(mask)[1], f"Coverage does not refute bank {mask}")
    output = {
        "panel": panel.name, "cap": cap, "status": "OPTIMAL" if target is not None else "INFEASIBLE",
        "attaining_bank": target, "minimum_cardinality": None if target is None else target.bit_count(),
        "candidate_banks": len(masks), "valid_rational_scenarios": len(compiled),
        "covered_required_banks": len(required), "coverage_replays": len(coverage),
        "claim": "complete finite-domain infeasibility" if target is None else "safe attainment and exclusion of all lower-priority banks",
    }
    if target is not None and attainment:
        output["attainment"] = verify_attainment(panel, cap, target)
    elif target is not None:
        output["claim"] = "lower-priority exclusion only; attainment deliberately skipped"
    return output


def verify_bundle(bundle, panels, *, attainment=True):
    require(bundle.get("format") == FORMAT, "Certificate format mismatch")
    require(bundle.get("contract") == CONTRACT, "Certificate model contract mismatch")
    require(bundle.get("source_sha256") == FILES, "Certificate source hash declaration mismatch")
    cases = bundle.get("cases")
    require(isinstance(cases, list), "Missing cases")
    require([(r.get("panel"), r.get("cap")) for r in cases] == [(p, c) for p in PANELS for c in ("nominal", "G1")], "Case list/order mismatch")
    rows = []
    for case in cases:
        result = verify_case(case, panels, attainment=attainment)
        rows.append(result)
        print(json.dumps(result, sort_keys=True), flush=True)
    return {"status": "PASS", "format": FORMAT, "arithmetic": "fractions.Fraction after frozen source parsing", "optimization_solver_used": False,
            "cases": rows, "total_rational_scenarios": sum(r["valid_rational_scenarios"] for r in rows),
            "total_covered_required_banks": sum(r["covered_required_banks"] for r in rows),
            "scope": "Twelve fixed finite panels/caps; original bank universe, held-pair contract, orders and shared uncertainty. Not general SMT proof checking.",
            "full_attainment_checked": attainment}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--certificate", type=Path, default=Path(__file__).with_name("finite_panel_certificate.json"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    start = time.perf_counter()
    try:
        panels = load_sources(args.inputs)
        bundle = json.loads(args.certificate.read_text())
        result = verify_bundle(bundle, panels)
        result["elapsed_seconds"] = time.perf_counter() - start
        result["certificate_sha256"] = digest(args.certificate)
        result["checker_sha256"] = digest(__file__)
        result["python_version"] = sys.version
        if args.output:
            args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        print(json.dumps({k: v for k, v in result.items() if k != "cases"}, sort_keys=True))
    except (CertificateError, OSError, KeyError, TypeError, ValueError) as exc:
        print(f"CERTIFICATE REJECTED: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
