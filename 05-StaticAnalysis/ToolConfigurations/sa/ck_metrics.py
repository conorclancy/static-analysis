"""CK metrics for the 6 Geant4 B1 classes: RFC and LCOM from libclang, merged table.

Parses each B1 class's source file with libclang (snapshot Geant4 headers from
source/**/include), lists every method of the class with the distinct functions it calls and
the class's own fields it uses, and derives RFC, LCOM, CBO, DIT and NOC from those lists.
Writes one hand-checkable working file per class, the parse diagnostics, and the merged
CK table (WMC from lizard).

Definitions:
  M     every method declared in the class: constructors, destructors, `= default` and
        inline methods included.
  RFC   Response For a Class = |M| + |R|, where R is the set of distinct functions and
        methods (B1, Geant4, CLHEP or std) called directly in the bodies of the methods in
        M and not themselves in M. Only calls written in the B1 source count: calls the
        compiler inserts (implicit conversions/copies, defaulted bodies) are left out.
  LCOM  LCOM4 (Hitz & Montazeri): the number of connected components of the graph whose
        nodes are the class's methods with a body written in B1, excluding constructors and
        destructors, and whose edges join two methods that use a common field of the class
        or where one calls the other. 1 = cohesive; >1 = the class could be split.
        LCOM1 (Chidamber & Kemerer 1991: number of method pairs sharing no field) over the
        same method set is shown in the working files only.
  CBO   distinct other classes this class is coupled to: classes named as types (bases,
        fields, parameters, locals, new-expressions) or whose members are called/used in its
        declaration and method bodies. CBO_internal counts B1 classes in either direction
        (A uses B or B uses A); CBO_external counts non-B1 classes used (Geant4, CLHEP, std).
  DIT   depth of the inheritance tree: DIT_B1_only counts only B1 base classes,
        DIT_incl_Geant4 the full base chain in the Geant4 headers.
  NOC   number of B1 classes deriving directly from the class.
  WMC   sum of lizard cyclomatic complexity of the class's functions in
        RawResults/lizard_functions.csv (constructors/destructors with a body included;
        DecisionLog D4).

Outputs (paths relative to the project root):
  05-StaticAnalysis/CKMetrics/working/<Class>.md    method-by-method working
  05-StaticAnalysis/RawResults/ck_parse_diagnostics.txt
  05-StaticAnalysis/CKMetrics/ck_metrics.csv
"""

from __future__ import annotations

import argparse
import csv
import io
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from sa.revision import PINNED_COMMIT, TAG

TC_REL = Path("05-StaticAnalysis") / "ToolConfigurations"
RAW_REL = Path("05-StaticAnalysis") / "RawResults"
CK_REL = Path("05-StaticAnalysis") / "CKMetrics"
SNAPSHOT_REL = Path("snapshot") / f"geant4-{TAG}"
B1_REL = SNAPSHOT_REL / "examples" / "basic" / "B1"
B1_NS = "B1"
B1_CLASSES = [
    "ActionInitialization",
    "DetectorConstruction",
    "EventAction",
    "PrimaryGeneratorAction",
    "RunAction",
    "SteppingAction",
]
CSV_HEADER = [
    "class",
    "WMC",
    "DIT_B1_only",
    "DIT_incl_Geant4",
    "NOC",
    "CBO_internal",
    "CBO_external",
    "RFC",
    "LCOM",
    "LCOM_variant",
    "tool_method",
]
LCOM_VARIANT = "LCOM4"
COMMAND = (
    "05-StaticAnalysis/.venv/bin/python 05-StaticAnalysis/ToolConfigurations/ck_metrics.py --root ."
)
PROVENANCE = f"Geant4 {TAG} (commit {PINNED_COMMIT})"


# --- pure metric computation (unit-tested) ---------------------------------------------------


@dataclass
class MethodView:
    """What the metrics need to know about one method."""

    name: str
    kind: str  # method | constructor | destructor
    has_body: bool
    calls: list[str]
    fields: list[str]

    @property
    def in_lcom_set(self) -> bool:
        return self.has_body and self.kind == "method"


def own_call_target(callee: str, cls: str, methods: list[MethodView]) -> str | None:
    """The method of `cls` a callee string refers to (None if it is another function)."""
    prefix = f"{B1_NS}::{cls}::"
    if not callee.startswith(prefix):
        return None
    rest = callee[len(prefix) :]
    for m in methods:
        if rest == m.name:
            return m.name
    return None


def response_set(cls: str, methods: list[MethodView]) -> list[str]:
    """R: distinct callees of all methods that are not methods of the class (first-seen order)."""
    r: list[str] = []
    for m in methods:
        for c in m.calls:
            if own_call_target(c, cls, methods) is None and c not in r:
                r.append(c)
    return r


def rfc(cls: str, methods: list[MethodView]) -> int:
    return len(methods) + len(response_set(cls, methods))


def lcom_graph(cls: str, methods: list[MethodView]) -> tuple[list[str], list[tuple[str, str, str]]]:
    """Nodes (LCOM method set) and edges (a, b, reason) for LCOM4."""
    nodes = [m for m in methods if m.in_lcom_set]
    edges = []
    for a, b in combinations(nodes, 2):
        reasons = []
        shared = [f for f in a.fields if f in b.fields]
        if shared:
            reasons.append("shared field " + ", ".join(f"`{f}`" for f in shared))
        if own_call_target_any(a, b, cls, methods):
            reasons.append(f"`{a.name}` calls `{b.name}`")
        if own_call_target_any(b, a, cls, methods):
            reasons.append(f"`{b.name}` calls `{a.name}`")
        if reasons:
            edges.append((a.name, b.name, "; ".join(reasons)))
    return [m.name for m in nodes], edges


def own_call_target_any(a: MethodView, b: MethodView, cls: str, methods: list[MethodView]) -> bool:
    return any(own_call_target(c, cls, methods) == b.name for c in a.calls)


def components(nodes: list[str], edges: list[tuple[str, str, str]]) -> list[list[str]]:
    parent = {n: n for n in nodes}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b, _ in edges:
        parent[find(a)] = find(b)
    groups: dict[str, list[str]] = {}
    for n in nodes:
        groups.setdefault(find(n), []).append(n)
    return list(groups.values())


def lcom4(cls: str, methods: list[MethodView]) -> int:
    nodes, edges = lcom_graph(cls, methods)
    return len(components(nodes, edges))


def lcom1_pairs(methods: list[MethodView]) -> list[tuple[str, str, bool]]:
    """(a, b, shares_a_field) for every pair in the LCOM method set."""
    nodes = [m for m in methods if m.in_lcom_set]
    return [
        (a.name, b.name, bool(set(a.fields) & set(b.fields))) for a, b in combinations(nodes, 2)
    ]


def lcom1(methods: list[MethodView]) -> int:
    return sum(1 for _, _, shares in lcom1_pairs(methods) if not shares)


def is_internal(qualified: str) -> bool:
    return qualified.startswith(B1_NS + "::")


def cbo_sets(cls: str, uses: dict[str, set[str]]) -> tuple[list[str], list[str]]:
    """(internal, external) coupled classes for `cls`; `uses` maps B1 class -> classes it uses."""
    me = f"{B1_NS}::{cls}"
    internal = {u for u in uses.get(cls, set()) if is_internal(u) and u != me}
    for other, used in uses.items():
        if other != cls and me in used:
            internal.add(f"{B1_NS}::{other}")
    external = {u for u in uses.get(cls, set()) if not is_internal(u)}
    return sorted(internal), sorted(external)


def dit(chains: list[list[str]]) -> tuple[int, int]:
    """(DIT_B1_only, DIT_incl_Geant4) from base chains (nearest base first)."""
    full = max((len(c) for c in chains), default=0)
    b1_only = 0
    for c in chains:
        n = 0
        for base in c:
            if not is_internal(base):
                break
            n += 1
        b1_only = max(b1_only, n)
    return b1_only, full


def noc(cls: str, chains_by_class: dict[str, list[list[str]]]) -> int:
    me = f"{B1_NS}::{cls}"
    return sum(
        1
        for other, chains in chains_by_class.items()
        if other != cls and any(c and c[0] == me for c in chains)
    )


def wmc_from_lizard(lizard_csv: str, cls: str) -> tuple[int, list[tuple[str, int]]]:
    """WMC and the (function, CC) terms for `cls` from lizard_functions.csv (no header)."""
    terms = []
    for row in csv.reader(io.StringIO(lizard_csv)):
        if len(row) < 8:
            continue
        name = row[7]
        parts = name.split("::")
        if len(parts) >= 3 and parts[0] == B1_NS and parts[1] == cls:
            terms.append((row[8] if len(row) > 8 else name, int(row[1])))
    return sum(cc for _, cc in terms), terms


def cccc_values(xml_text: str) -> dict[str, dict[str, int]]:
    tags = {
        "WMC": "weighted_methods_per_class_unity",
        "DIT": "depth_of_inheritance_tree",
        "NOC": "number_of_children",
        "CBO": "coupling_between_objects",
    }
    out: dict[str, dict[str, int]] = {}
    for mod in ET.fromstring(xml_text).iterfind("./oo_design/module"):
        vals = {}
        for k, t in tags.items():
            el = mod.find(t)
            if el is not None and el.get("value", "").lstrip("-").isdigit():
                vals[k] = int(el.get("value"))
        out[(mod.findtext("name") or "").strip()] = vals
    return out


def tool_method(dit_full: int, noc_v: int, cccc: dict[str, int] | None) -> str:
    """Name the source of every metric in the row."""
    if cccc and cccc.get("DIT") == dit_full and cccc.get("NOC") == noc_v:
        ditnoc = "DIT/NOC:ck_metrics.py(libclang)=cccc"
    elif cccc:
        ditnoc = (
            f"DIT/NOC:ck_metrics.py(libclang) (cccc DIT={cccc.get('DIT', 'n/a')} "
            f"NOC={cccc.get('NOC', 'n/a')})"
        )
    else:
        ditnoc = "DIT/NOC:ck_metrics.py(libclang) (cccc: not reported)"
    cbo_note = f" (cccc CBO={cccc['CBO']})" if cccc and "CBO" in cccc else ""
    return (
        f"WMC:lizard; {ditnoc}; CBO:ck_metrics.py(libclang){cbo_note}; "
        f"RFC/LCOM:ck_metrics.py(libclang)"
    )


# --- working files ---------------------------------------------------------------------------


def code(s: str) -> str:
    return f"`{s}`"


def render_working(
    facts,
    methods: list[MethodView],
    internal: list[str],
    external: list[str],
    used_at: dict[str, str],
    used_by: list[str],
    dit_pair: tuple[int, int],
    noc_v: int,
) -> str:
    cls = facts.name
    r = response_set(cls, methods)
    nodes, edges = lcom_graph(cls, methods)
    comps = components(nodes, edges)
    pairs = lcom1_pairs(methods)
    l1 = lcom1(methods)
    n_m, n_r = len(methods), len(r)
    L = [
        f"# CK working: {cls}",
        "",
        f"Generated by `run_all.sh` step `ck` (`{COMMAND}`) from {PROVENANCE}.",
        (
            f"Class `B1::{cls}` declared at `{facts.location}` (paths relative to "
            f"`{B1_REL.as_posix()}/`). Parse diagnostics: "
            "`05-StaticAnalysis/RawResults/ck_parse_diagnostics.txt`."
        ),
        "",
        (
            "Definitions (see `ck_metrics.py --help`): M = every method declared in the class; "
            "RFC = |M| + |R| with R = distinct functions called in M's bodies that are not in M "
            "(only calls written in the source); LCOM4 = connected components of the methods "
            "with a body (constructors/destructors excluded) linked by a shared field or a call; "
            "LCOM1 = pairs of those methods sharing no field."
        ),
        "",
        "## Fields",
        "",
    ]
    L += [f"- {code(f)}" for f in facts.fields] or ["- (none)"]
    L += [
        "",
        f"## Methods (|M| = {n_m})",
        "",
        "| # | Method | Kind | Declared | Body | In LCOM set |",
        "|---|--------|------|----------|------|-------------|",
    ]
    for i, (m, fm) in enumerate(zip(methods, facts.methods, strict=True), 1):
        body = fm.body_location or ("`= default` (no body)" if fm.defaulted else "(none)")
        L.append(
            f"| {i} | {code(m.name)} | {m.kind} | {fm.location} | {body} | "
            f"{'yes' if m.in_lcom_set else 'no'} |"
        )
    L += ["", "## Calls and fields used, per method", ""]
    for i, m in enumerate(methods, 1):
        L += [f"### M{i}: {code(m.name)}", ""]
        L.append(f"- Calls ({len(m.calls)}):")
        L += [f"  - {code(c)}" for c in m.calls] or ["  - (none)"]
        fields = ", ".join(code(f) for f in m.fields) or "(none)"
        L += [f"- Fields used ({len(m.fields)}): {fields}", ""]
    L += [
        "## RFC",
        "",
        f"R = distinct callees above that are not methods of `{cls}` ({n_r}):",
        "",
    ]
    L += [f"{i}. {code(c)}" for i, c in enumerate(r, 1)] or ["(none)"]
    own = sorted({own_call_target(c, cls, methods) for m in methods for c in m.calls} - {None})
    if own:
        L += ["", "Calls to the class's own methods (already in M): " + ", ".join(map(code, own))]
    L += ["", f"RFC = |M| + |R| = {n_m} + {n_r} = {n_m + n_r}", ""]
    L += [
        "## LCOM",
        "",
        f"LCOM method set ({len(nodes)}): " + (", ".join(map(code, nodes)) or "(none)"),
        "",
        "Edges (shared field or call):",
        "",
    ]
    L += [f"- {code(a)} -- {code(b)}: {why}" for a, b, why in edges] or ["- (none)"]
    L += ["", "Connected components:", ""]
    L += [f"{i}. " + ", ".join(map(code, c)) for i, c in enumerate(comps, 1)] or ["(none)"]
    L += ["", f"LCOM4 = {len(comps)}", "", "LCOM1 pairs (pair: shares a field?):", ""]
    L += [f"- {code(a)} / {code(b)}: {'yes' if s else 'no'}" for a, b, s in pairs] or ["- (none)"]
    L += ["", f"LCOM1 = pairs sharing no field = {l1}", ""]
    if len(nodes) <= 1:
        L += [
            (
                "Note: with at most one method in the LCOM set, LCOM4 is "
                f"{len(comps)} by construction."
            ),
            "",
        ]
    L += ["## CBO", "", f"Internal (B1) classes coupled in either direction ({len(internal)}):", ""]
    for q in internal:
        how = []
        if q in used_at:
            how.append(f"used at `{used_at[q]}`")
        if q.removeprefix(B1_NS + "::") in used_by:
            how.append(f"uses `B1::{cls}`")
        L.append(f"- {code(q)}: " + "; ".join(how))
    if not internal:
        L.append("- (none)")
    L += ["", f"External classes used ({len(external)}):", ""]
    L += [f"- {code(q)}: first use `{used_at[q]}`" for q in external] or ["- (none)"]
    L += [
        "",
        f"CBO_internal = {len(internal)}, CBO_external = {len(external)}",
        "",
        "## DIT and NOC",
        "",
    ]
    for chain in facts.bases:
        L.append(f"- Base chain: `B1::{cls}` -> " + " -> ".join(map(code, chain)))
    if not facts.bases:
        L.append("- No base classes.")
    L += [
        "",
        f"DIT_B1_only = {dit_pair[0]}, DIT_incl_Geant4 = {dit_pair[1]}, NOC = {noc_v}",
        "",
        "## Result",
        "",
        f"- RFC: {n_m + n_r}",
        f"- LCOM4: {len(comps)}",
        f"- LCOM1: {l1}",
        f"- CBO_internal: {len(internal)}",
        f"- CBO_external: {len(external)}",
        "",
    ]
    return "\n".join(L)


# --- main ------------------------------------------------------------------------------------


def view(m) -> MethodView:
    return MethodView(m.name, m.kind, m.has_body, list(m.calls), list(m.fields))


def run(root: Path) -> int:
    from sa.ckparse import Extractor
    from sa.tools import read_options

    snapshot = root / SNAPSHOT_REL
    b1 = root / B1_REL
    if not b1.is_dir():
        print(f"ERROR: B1 not found: {B1_REL}")
        return 1
    lizard_path = root / RAW_REL / "lizard_functions.csv"
    if not lizard_path.exists():
        print("ERROR: RawResults/lizard_functions.csv missing; run the complexity step first")
        return 1
    cccc_xml = root / RAW_REL / "cccc" / "cccc.xml"
    cccc = cccc_values(cccc_xml.read_text(errors="replace")) if cccc_xml.exists() else {}

    base_args = read_options("libclang.options", root / TC_REL)
    with tempfile.TemporaryDirectory(prefix="ck_parse_") as work:
        ex = Extractor(root, snapshot, b1, base_args, Path(work))
        # Show paths relative to the project root so the file does not depend on the machine.
        root_prefix = str(root.resolve()) + "/"
        args_shown = [a.replace(work, "<tmp>").replace(root_prefix, "") for a in ex.args]
        facts = {}
        for cls in B1_CLASSES:
            src = b1 / "src" / f"{cls}.cc"
            print(f"parsing {src.relative_to(root).as_posix()}", flush=True)
            facts[cls] = ex.extract(cls, src)
        diagnostics = list(ex.diagnostics)
        include_dirs = list(ex.include_dirs)
        hmap_entries = ex.hmap_entries
        config_headers = dict(ex.config_headers)
        gcc_include = ex.gcc_include

    diag = [
        f"# libclang parse diagnostics for the CK script, {PROVENANCE}",
        f"# Command: {COMMAND}",
        f"# Compiler arguments: {' '.join(args_shown)}",
        (
            "# <tmp>/geant4_source_include.hmap is a clang header map generated for this run: it "
            f"maps each of the {hmap_entries} header names found in the {len(include_dirs)} "
            f"snapshot directories below to {SNAPSHOT_REL.as_posix()}/<dir>/<header> (first "
            "directory in sorted order wins, as with -I in that order). It replaces ~150 -I "
            "options, which make clang probe every directory on /mnt/c (about 160 s per file)."
        ),
        "# <tmp>/config holds the CMake-generated headers (from their .in templates, Geant4 "
        "default options): " + ", ".join(config_headers),
        f"# -isystem {gcc_include}: GCC builtin headers (the libclang wheel ships none).",
        "#",
        f"# Snapshot include directories ({len(include_dirs)}), in -I order:",
    ]
    diag += [f"#   {SNAPSHOT_REL.as_posix()}/{d}" for d in include_dirs]
    for name, text in config_headers.items():
        diag += [f"# --- generated {name} ---"] + [f"#   {ln}" for ln in text.splitlines()]
    diag += ["#", "# Diagnostics (one line each; 'no diagnostics' if the file parsed cleanly):"]
    diag += diagnostics
    out_diag = root / RAW_REL / "ck_parse_diagnostics.txt"
    out_diag.write_text("\n".join(diag) + "\n")
    print(f"wrote {out_diag.relative_to(root).as_posix()} ({len(diagnostics)} lines)")

    views = {c: [view(m) for m in f.methods] for c, f in facts.items()}
    uses = {c: set(f.used_classes) for c, f in facts.items()}
    chains = {c: f.bases for c, f in facts.items()}
    lizard_text = lizard_path.read_text()

    work_dir = root / CK_REL / "working"
    work_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for cls in B1_CLASSES:
        f = facts[cls]
        internal, external = cbo_sets(cls, uses)
        used_by = [o for o, u in uses.items() if o != cls and f"{B1_NS}::{cls}" in u]
        d = dit(f.bases)
        n = noc(cls, chains)
        text = render_working(f, views[cls], internal, external, f.used_classes, used_by, d, n)
        (work_dir / f"{cls}.md").write_text(text)
        wmc, _ = wmc_from_lizard(lizard_text, cls)
        rows.append(
            [
                cls,
                wmc,
                d[0],
                d[1],
                n,
                len(internal),
                len(external),
                rfc(cls, views[cls]),
                lcom4(cls, views[cls]),
                LCOM_VARIANT,
                tool_method(d[1], n, cccc.get(cls)),
            ]
        )
        print(
            f"{cls}: "
            + ", ".join(f"{h}={v}" for h, v in zip(CSV_HEADER[1:9], rows[-1][1:9], strict=True))
        )
    out_csv = root / CK_REL / "ck_metrics.csv"
    with out_csv.open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(CSV_HEADER)
        w.writerows(rows)
    print(f"wrote {out_csv.relative_to(root).as_posix()} and {len(rows)} working files")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="ck_metrics.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="project root (default: cwd)")
    args = ap.parse_args(argv)
    return run(args.root.resolve())


if __name__ == "__main__":
    sys.exit(main())
