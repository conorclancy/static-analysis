"""libclang extraction of B1 class facts for the CK script (REQ-009, REQ-010).

The parse uses the snapshot's own Geant4 headers. Because the project lives on a slow
network-style filesystem (/mnt/c), passing ~150 `-I source/**/include` directories makes
clang probe every directory for every header (about 160 s per file). Instead a clang
*header map* is generated in a temporary directory: it maps each header name found under
`snapshot/.../source/**/include/` to that exact file, in sorted directory order, i.e. the
same file the first matching `-I` would find. The two CMake-configured headers that do not
exist in a source tree (G4GlobalConfig.hh, G4GeomConfig.hh) are generated from their `.in`
templates with Geant4's default build options. The pip libclang wheel has no clang builtin
headers (stddef.h, ...), so the system GCC builtin include directory is added with -isystem.

Only pure data (dataclasses) leaves this module; computing the metrics is in sa.ck_metrics.
"""

from __future__ import annotations

import glob
import struct
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

B1_NAMESPACE = "B1"

# Geant4 CMake defaults (GEANT4_BUILD_MULTITHREADED=ON, GEANT4_BUILD_VERBOSE_CODE=ON,
# GEANT4_BUILD_STORE_TRAJECTORY=ON, GEANT4_USE_TBB=OFF, GEANT4_USE_USOLIDS=OFF).
CMAKE_DEFINES = {"G4MULTITHREADED", "G4VERBOSE", "G4_STORE_TRAJECTORY"}
CONFIG_TEMPLATES = [
    "source/global/management/include/G4GlobalConfig.hh.in",
    "source/geometry/management/include/G4GeomConfig.hh.in",
]


# --- data -----------------------------------------------------------------------------------


@dataclass
class Method:
    name: str  # e.g. "EndOfRunAction(const G4Run *)"
    kind: str  # method | constructor | destructor
    location: str  # file:line (relative to B1) of the declaration in the class
    defaulted: bool = False  # declared "= default" (no body written in B1)
    body_location: str = ""  # file:line of the definition with a body ("" if none)
    calls: list[str] = field(default_factory=list)  # distinct callees (qualified)
    fields: list[str] = field(default_factory=list)  # distinct own fields used

    @property
    def has_body(self) -> bool:
        return bool(self.body_location)


@dataclass
class ClassFacts:
    name: str
    location: str
    bases: list[list[str]] = field(default_factory=list)  # each base chain, nearest first
    fields: list[str] = field(default_factory=list)
    methods: list[Method] = field(default_factory=list)
    used_classes: dict[str, str] = field(default_factory=dict)  # qualified -> first use


# --- header map -----------------------------------------------------------------------------


def _hmap_hash(key: str) -> int:
    return sum(ord(c.lower()) * 13 for c in key)


def write_header_map(entries: dict[str, tuple[str, str]], path: Path) -> None:
    """Write a clang header map (format of llvm/clang/Lex/HeaderMapTypes.h).

    `entries` maps the include name ("G4Run.hh") to (prefix, suffix); clang opens
    prefix + suffix. Keys are matched case-insensitively with linear probing.
    """
    nbuckets = 8
    while nbuckets < 2 * max(len(entries), 1):
        nbuckets *= 2
    strings = bytearray(b"\0")  # offset 0 means "empty bucket"
    offsets: dict[str, int] = {}

    def intern(s: str) -> int:
        if s not in offsets:
            offsets[s] = len(strings)
            strings.extend(s.encode() + b"\0")
        return offsets[s]

    buckets = [(0, 0, 0)] * nbuckets
    max_len = 0
    for key, (prefix, suffix) in entries.items():
        b = _hmap_hash(key) & (nbuckets - 1)
        while buckets[b][0]:
            b = (b + 1) & (nbuckets - 1)
        buckets[b] = (intern(key), intern(prefix), intern(suffix))
        max_len = max(max_len, len(prefix) + len(suffix))
    strings_offset = 24 + 12 * nbuckets
    data = struct.pack("<4sHHIIII", b"pamh", 1, 0, strings_offset, len(entries), nbuckets, max_len)
    data += b"".join(struct.pack("<III", *bk) for bk in buckets)
    path.write_bytes(data + bytes(strings))


def snapshot_include_dirs(snapshot: Path) -> tuple[list[str], list[str]]:
    """Sorted `source/**/include` dirs (relative to snapshot) and every file inside them."""
    # `find` is much faster than Python stat over /mnt/c.
    out = subprocess.run(
        ["find", "source", "-path", "*/include/*", "-type", "f"],
        cwd=snapshot,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    dirs = sorted({p[: p.index("/include/") + len("/include")] for p in out})
    return dirs, sorted(out)


def header_map_entries(
    snapshot: Path, dirs: list[str], files: list[str]
) -> dict[str, tuple[str, str]]:
    """Include name -> (snapshot include dir + "/", name); first directory in order wins."""
    by_dir: dict[str, list[str]] = {d: [] for d in dirs}
    for f in files:
        d = f[: f.index("/include/") + len("/include")]
        by_dir[d].append(f[len(d) + 1 :])
    entries: dict[str, tuple[str, str]] = {}
    for d in dirs:
        prefix = str((snapshot / d).resolve()) + "/"
        for name in by_dir[d]:
            entries.setdefault(name, (prefix, name))
    return entries


def configure_header(template: str) -> str:
    """CMake configure_file for `#cmakedefine X` lines using CMAKE_DEFINES."""
    out = []
    for line in template.splitlines():
        s = line.strip()
        if s.startswith("#cmakedefine "):
            name = s.split()[1]
            out.append(f"#define {name}" if name in CMAKE_DEFINES else f"/* #undef {name} */")
        else:
            out.append(line)
    return "\n".join(out) + "\n"


def gcc_builtin_include() -> str | None:
    """GCC's builtin header dir (stddef.h etc.); the libclang wheel ships none."""
    cands = sorted(glob.glob("/usr/lib/gcc/x86_64-linux-gnu/*/include"), key=_version_key)
    return cands[-1] if cands else None


def _version_key(path: str) -> tuple[int, ...]:
    v = Path(path).parent.name
    return tuple(int(x) for x in v.split(".") if x.isdigit())


# --- AST walking ----------------------------------------------------------------------------


def qualified_name(cursor) -> str:
    parts = []
    c = cursor
    from clang.cindex import CursorKind

    while c is not None and c.kind != CursorKind.TRANSLATION_UNIT:
        if c.kind == CursorKind.LINKAGE_SPEC:
            c = c.semantic_parent
            continue
        parts.append(c.spelling or "(anonymous)")
        c = c.semantic_parent
    return "::".join(reversed(parts))


def callee_name(cursor) -> str:
    """Qualified name with parameter list, e.g. `G4Run::GetNumberOfEvent() const`."""
    parent = cursor.semantic_parent
    from clang.cindex import CursorKind

    prefix = ""
    if parent is not None and parent.kind != CursorKind.TRANSLATION_UNIT:
        q = qualified_name(parent)
        prefix = q + "::" if q else ""
    name = prefix + cursor.displayname
    if cursor.kind in (CursorKind.CXX_METHOD,) and cursor.is_const_method():
        name += " const"
    return name


def owning_record(cursor):
    """The class/struct/class-template declaring a member cursor (None if not a member)."""
    from clang.cindex import CursorKind

    record_kinds = {
        CursorKind.CLASS_DECL,
        CursorKind.STRUCT_DECL,
        CursorKind.CLASS_TEMPLATE,
        CursorKind.CLASS_TEMPLATE_PARTIAL_SPECIALIZATION,
        CursorKind.UNION_DECL,
    }
    p = cursor.semantic_parent
    if p is not None and p.kind in record_kinds:
        return p
    return None


def record_of_type_ref(cursor):
    """Class/struct (or class template) a TYPE_REF/TEMPLATE_REF names, through typedefs."""
    from clang.cindex import CursorKind, TypeKind

    ref = cursor.referenced
    if ref is None:
        return None
    if ref.kind in (CursorKind.TYPEDEF_DECL, CursorKind.TYPE_ALIAS_DECL):
        t = ref.underlying_typedef_type.get_canonical()
        while t.kind in (TypeKind.POINTER, TypeKind.LVALUEREFERENCE):
            t = t.get_pointee().get_canonical()
        if t.kind != TypeKind.RECORD:
            return None
        ref = t.get_declaration()
        tmpl = ref.specialized_template if hasattr(ref, "specialized_template") else None
        if tmpl is not None:
            ref = tmpl
    if ref.kind in (
        CursorKind.CLASS_DECL,
        CursorKind.STRUCT_DECL,
        CursorKind.CLASS_TEMPLATE,
        CursorKind.UNION_DECL,
    ):
        return ref
    return None


class Extractor:
    """Parses B1 translation units and collects ClassFacts for the B1 classes."""

    def __init__(self, root: Path, snapshot: Path, b1: Path, base_args: list[str], work: Path):
        from clang import cindex

        self.cindex = cindex
        self.root = root
        self.snapshot = snapshot
        self.b1 = b1.resolve()
        self.work = work
        self.index = cindex.Index.create()
        self.include_dirs, files = snapshot_include_dirs(snapshot)
        cfg = work / "config"
        cfg.mkdir(parents=True, exist_ok=True)
        self.config_headers: dict[str, str] = {}
        for rel in CONFIG_TEMPLATES:
            text = configure_header((snapshot / rel).read_text())
            name = Path(rel).name.removesuffix(".in")
            (cfg / name).write_text(text)
            self.config_headers[name] = text
        hmap = work / "geant4_source_include.hmap"
        self.hmap_entries = len(header_map_entries(snapshot, self.include_dirs, files))
        write_header_map(header_map_entries(snapshot, self.include_dirs, files), hmap)
        self.gcc_include = gcc_builtin_include()
        self.args = [
            *base_args,
            f"-I{self.b1 / 'include'}",
            f"-I{hmap}",
            f"-I{cfg}",
        ]
        if self.gcc_include:
            self.args += ["-isystem", self.gcc_include]
        self.diagnostics: list[str] = []
        self._in_b1_cache: dict[str, bool] = {}

    # -- helpers --
    def rel(self, path: str | None) -> str:
        if not path:
            return "?"
        p = Path(path).resolve()
        try:
            return p.relative_to(self.b1).as_posix()
        except ValueError:
            pass
        try:
            return p.relative_to(self.snapshot.resolve()).as_posix()
        except ValueError:
            return str(p)

    def in_b1(self, cursor) -> bool:
        f = cursor.location.file
        if f is None:
            return False
        name = f.name
        hit = self._in_b1_cache.get(name)
        if hit is None:
            hit = self._in_b1_cache[name] = Path(name).resolve().is_relative_to(self.b1)
        return hit

    def loc(self, cursor) -> str:
        f = cursor.location.file
        return f"{self.rel(f.name if f else None)}:{cursor.location.line}"

    # -- parse --
    def parse(self, source: Path):
        tu = self.index.parse(str(source), args=self.args)
        sev = {0: "ignored", 1: "note", 2: "warning", 3: "error", 4: "fatal"}
        src = self.rel(str(source))
        if not tu.diagnostics:
            self.diagnostics.append(f"{src}: no diagnostics")
        for d in tu.diagnostics:
            f = d.location.file
            self.diagnostics.append(
                f"{src}: {sev.get(d.severity, d.severity)}: "
                f"{self.rel(f.name if f else None)}:{d.location.line}: {d.spelling}"
            )
        return tu

    def extract(self, cls: str, source: Path) -> ClassFacts:
        ck = self.cindex.CursorKind
        tu = self.parse(source)
        qname = f"{B1_NAMESPACE}::{cls}"
        decl = None
        defs = []  # method definitions (with bodies) whose semantic parent is the class
        # Only descend into top-level declarations located in B1 files: walking the whole
        # translation unit (all Geant4 headers) from Python takes minutes.
        b1_nodes = (
            c for top in tu.cursor.get_children() if self.in_b1(top) for c in top.walk_preorder()
        )
        for c in b1_nodes:
            if c.kind == ck.CLASS_DECL and c.is_definition() and qualified_name(c) == qname:
                decl = c
            elif (
                c.kind in (ck.CXX_METHOD, ck.CONSTRUCTOR, ck.DESTRUCTOR)
                and c.is_definition()
                and c.semantic_parent is not None
                and qualified_name(c.semantic_parent) == qname
            ):
                defs.append(c)
        if decl is None:
            raise SystemExit(f"class {qname} not found when parsing {self.rel(str(source))}")
        facts = ClassFacts(name=cls, location=self.loc(decl))
        kinds = {
            ck.CXX_METHOD: "method",
            ck.CONSTRUCTOR: "constructor",
            ck.DESTRUCTOR: "destructor",
        }
        by_usr: dict[str, Method] = {}
        for c in decl.get_children():
            if c.kind == ck.FIELD_DECL:
                facts.fields.append(c.spelling)
            elif c.kind in kinds:
                m = Method(
                    name=c.displayname
                    + (" const" if c.kind == ck.CXX_METHOD and c.is_const_method() else ""),
                    kind=kinds[c.kind],
                    location=self.loc(c),
                    defaulted=c.is_default_method(),
                )
                facts.methods.append(m)
                by_usr[c.get_usr()] = m
            elif c.kind == ck.CXX_BASE_SPECIFIER:
                facts.bases.append(self.base_chain(c))
        for d in defs:
            m = by_usr.get(d.get_usr())
            if m is None:
                continue
            if m.defaulted:
                continue  # "= default": no body written in B1
            m.body_location = self.loc(d)
            self.scan_body(d, decl, m, facts)
        self.scan_uses(decl, decl, facts)
        return facts

    def base_chain(self, spec) -> list[str]:
        """Qualified names along the first-base chain starting at a base specifier."""
        ck = self.cindex.CursorKind
        chain = []
        ref = spec.referenced
        while ref is not None:
            d = ref.get_definition() or ref
            chain.append(qualified_name(d))
            nxt = [c for c in d.get_children() if c.kind == ck.CXX_BASE_SPECIFIER]
            ref = nxt[0].referenced if nxt else None
        return chain

    def scan_body(self, fn, decl, method: Method, facts: ClassFacts) -> None:
        ck = self.cindex.CursorKind
        own_fields = set(facts.fields)
        calls: list[str] = []
        used: list[str] = []
        for c in fn.walk_preorder():
            if c.kind == ck.CALL_EXPR:
                ref = c.referenced
                if ref is None or self.is_implicit_call(c):
                    continue  # unresolved, or inserted by the compiler (not written in B1)
                name = callee_name(ref)
                if name not in calls:
                    calls.append(name)
            elif c.kind in (ck.MEMBER_REF_EXPR, ck.MEMBER_REF):  # MEMBER_REF: init list
                ref = c.referenced
                if (
                    ref is not None
                    and ref.kind == ck.FIELD_DECL
                    and ref.semantic_parent is not None
                    and ref.semantic_parent == decl
                    and ref.spelling in own_fields
                    and ref.spelling not in used
                ):
                    used.append(ref.spelling)
        method.calls = calls
        method.fields = used
        self.scan_uses(fn, decl, facts)

    @staticmethod
    def is_implicit_call(call) -> bool:
        """True for calls the compiler inserts but the source does not spell out.

        Implicit conversions/copies (e.g. a string literal converted to G4String, a
        G4ThreeVector copied into a by-value parameter) span exactly the one expression they
        convert; implicit default constructions have no tokens at all. Written calls always
        have a callee child (name, member access, operator) plus their arguments.
        """
        toks = list(call.get_tokens())
        if not toks:
            return True
        # Default arguments appear as children with an empty extent; they are not written.
        kids = [k for k in call.get_children() if k.extent.end.offset > k.extent.start.offset]
        if len(kids) == 1:
            a, b = call.extent, kids[0].extent
            if (a.start.offset, a.end.offset) == (b.start.offset, b.end.offset):
                return True
        return False

    def scan_uses(self, node, decl, facts: ClassFacts) -> None:
        """Record classes used (named types, called members, used fields) for CBO."""
        ck = self.cindex.CursorKind
        own = qualified_name(decl)
        for c in node.walk_preorder():
            rec = None
            if c.kind in (ck.TYPE_REF, ck.TEMPLATE_REF):
                rec = record_of_type_ref(c)
            elif c.kind in (ck.CALL_EXPR, ck.MEMBER_REF_EXPR, ck.DECL_REF_EXPR):
                ref = c.referenced
                if ref is not None and not (c.kind == ck.CALL_EXPR and self.is_implicit_call(c)):
                    rec = owning_record(ref)
            if rec is None:
                continue
            q = qualified_name(rec)
            if q != own and q not in facts.used_classes and self.in_b1(c):
                facts.used_classes[q] = self.loc(c)


def is_internal(qualified: str) -> bool:
    return qualified.startswith(B1_NAMESPACE + "::")
