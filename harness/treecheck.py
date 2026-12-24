#!/usr/bin/env python3
"""The tree checks -- `TESTING.md` §8, `0.0.3.md` §4.

WHAT A TREE CHECK IS, AND WHY IT IS NOT A TEST. A test runs the library. A tree
check DIFFS THE LIBRARY AGAINST A DOCUMENT THAT DESCRIBES IT, and fails when
they disagree. Every one here has a specification rule as its authority and
cites it by RULE NAME rather than by line number -- a line number is a property
of one checkout and this repository has moved them under a sweep already.

RULE P-16: THEY RUN ON EVERY FULL INVOCATION, INCLUDING THE ONES WITH NOTHING
TO CHECK. `check_error_budget` over a library with one `error:` and
`check_layering` over a tree with one `use` edge are the right answers today,
and running them today is what makes them exist on the day the second one is
written. A check introduced at the moment it would first fail is a check
nobody has ever seen pass.

AND THE CONVERSE, WHICH IS THE HALF THAT BITES. A check that finds nothing
because it LOOKED nowhere is indistinguishable in the output from one that
found nothing because there was nothing to find. So every check here reports
how many things it examined, not merely its verdict.
*(2026-10-10, cycle 0.2.2 -- the documents audit's RA-2: this said `check_layering` names, in as many words,
the `src/` files no suite reaches -- six of eight, then. It prints no such note; the `parse` stage (RX-124)
sweeps every `.npk` in the tree.)*

THE ONE THAT ONLY REPORTS. `check_specs_current` never fails the run
(`0.0.3.md` §4). It reads every `meta/specs/*.md` citation in the tree and says
which no longer resolve. It reports rather than fails because a citation can go
stale for a good reason mid-cycle, and a check that blocks a commit for that
would be routinely bypassed -- which is worse than one that is read.

EVERY CHECK HERE READS SOURCE THROUGH `lexical.py` -- RX-157. Code is what is
left when every comment, string, character literal and template text has been
blanked, and an import is what the compiler's parser would read. Until the
fourth cycle-0.0 audit this file had its own blanker, which knew `//` and `"`
and nothing else -- so a `'"'` character literal hid the rest of its line from
three checks (N-18's M12) -- and its own import pattern, one of three in the
harness that disagreed.

AND EVERY `.npk` FILE HERE IS OPENED BY `lexical.read`, AS BYTES -- RX-165. Each
check opened its files in Python's text mode, which made a lone carriage return a
line end: after `// note<CR>/*` the reader saw a block comment the compiler never
saw, and blanked the rest of the file from every check. The fifth cycle-0.0
audit (BL-9) hid an owning `string` field of a `src/` `Vec` element that way --
`check_vec_elements_own_nothing` cleared it and the run was `210/210` GREEN --
and an escaped import path hid a `core` -> `engine` edge from `check_layering`.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lexical                                                # noqa: E402

# `BUILD.md` §6, rule B-16 -- the layering, and the direction of every arrow.
# A module may not import a module to its LEFT in this list; `core` is
# rightmost and depends on nothing.
#
# Held as a rank rather than as a diagram, because "may not import to its left"
# is the whole rule and a rank is the smallest thing that says it. The names
# are the DIRECTORY names under `src/`.
LAYERS = ["api", "engine", "compile", "hir", "syntax", "unicode", "core"]
RANK = {name: i for i, name in enumerate(LAYERS)}

# Rule B-16a -- `src/lib.npk` is ABOVE the diagram, not in it. It imports
# whichever layers export a public name and nothing in `src/` imports it. The
# exception is read from the rule, not special-cased on the filename: a file
# directly under `src/` is not a layer, because a layer is a DIRECTORY.
#
# Rule B-17 -- `tests/oracle/` may import `core` and `hir` and nothing else,
# so that a shared bug cannot make the oracle and the engine it judges agree.
ORACLE_MAY_IMPORT = {"core", "hir"}

# `SAFETY.md` §5, rule S-12 -- every bound is a named constant in
# `src/core/limits.npk`. Nine of them, and the table there is the authority.
# *(2026-10-20, cycle 0.2.6 -- RX-247: eleven, `HIR.md` §5's two rows of the table since, the literal extraction's.)*
LIMITS_FILE = os.path.join("src", "core", "limits.npk")
LIMIT_NAMES = [
    "NREGEX_PATTERN_BYTES", "NREGEX_NEST_DEPTH", "NREGEX_PROGRAM_INSTRUCTIONS",
    "NREGEX_REPEAT_MAX", "NREGEX_REPEAT_PRODUCT", "NREGEX_CAPTURE_GROUPS",
    "NREGEX_CLASS_RANGES", "NREGEX_DFA_CACHE_BYTES", "NREGEX_DFA_MIN_STATES",
    "NREGEX_LITERAL_LIMIT", "NREGEX_LITERAL_BYTES",
]

# `SAFETY.md` §4, rule S-8 (RX-060) -- exactly ONE `error:` identity, public, and
# the compiler names an identity by the MODULE that declares it, so the budget is a
# (module, name) pair (RX-179). The name and the module are checked as well as the
# count: "exactly one" that silently became a different one would be the same
# major-version break as two.
ERROR_BUDGET = [("api", "ERegexPattern")]

# A declaration wherever it starts and however it is spaced -- `pub` and `error`
# may stand on two lines, and a second declaration may follow the first on one --
# matched over the whole blanked text, `nitpick-time`'s TM-200 shape (RX-179).
_ERROR_DECL = re.compile(r"(?<![A-Za-z0-9_.])(pub\s+)?error\s*:\s*([A-Za-z_][A-Za-z0-9_]*)")


class Result:
    """One check's verdict AND its denominator. The denominator is not
    decoration: `0 findings over 0 things examined` and `0 findings over 34`
    are different states and only one of them is evidence."""

    def __init__(self, name, rule, examined, failures, notes=()):
        self.name = name
        self.rule = rule
        self.examined = examined
        self.failures = list(failures)
        self.notes = list(notes)

    @property
    def ok(self):
        return not self.failures


def npk_files(root, under):
    out = []
    base = os.path.join(root, under)
    for dirpath, dirnames, names in os.walk(base):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for n in sorted(names):
            if n.endswith(".npk"):
                out.append(os.path.join(dirpath, n))
    return sorted(out)


def _read(path):
    """A `.npk` file as the compiler reads it -- `lexical.read`, RX-165."""
    try:
        return lexical.read(path)
    except (OSError, ValueError):
        return ""


def _uses(path):
    """Every `use`/`pub use` target in one file, as a path relative to it --
    read the way the compiler reads it (`lexical.imports`, RX-157)."""
    return [(n, target) for n, target, _ in lexical.imports(_read(path))]


def _layer_of(root, path):
    """The layer a file belongs to, or None when it is above the diagram.

    A LAYER IS A DIRECTORY (B-16), so `src/lib.npk` -- directly under `src/`
    with no layer directory between -- has no layer, and that is B-16a's
    exception read out of the rule instead of matched on the filename."""
    rel = os.path.relpath(path, os.path.join(root, "src"))
    parts = rel.split(os.sep)
    if len(parts) < 2:
        return None
    return parts[0] if parts[0] in RANK else None


# --- check_layering -------------------------------------------------------------------

def check_layering(root):
    """Every `use` edge against `BUILD.md` §6 (B-16, B-16a, B-17) and B-15a.

    FOUR RULES, ONE WALK:
      B-16   a module may not import a module to its LEFT.
      B-16a  `src/lib.npk` is above the diagram and nothing in `src/` imports it.
      B-17   `tests/oracle/` may import `core` and `hir` and NOTHING else.
      B-15a  the umbrella is all `pub use` (rule 1): a plain `use` re-exports
             nothing, and the failure surfaces in the consumer, not here. Rule 2
             -- no plain `use` of a path also `pub use`d -- is retired (RX-171):
             the cancellation it guarded against was the compiler's DEF-7,
             fixed at `94874ce`.
    """
    fl, notes = [], []
    files = npk_files(root, "src")
    lib = os.path.join(root, "src", "lib.npk")
    edges = 0

    for p in files:
        rel = os.path.relpath(p, root)
        mine = _layer_of(root, p)
        for ln, target in _uses(p):
            edges += 1
            tgt = os.path.normpath(os.path.join(os.path.dirname(p), target))
            if os.path.normpath(tgt) == os.path.normpath(lib) and p != lib:
                fl.append(f"{rel}:{ln}: imports `src/lib.npk`. NOTHING IN src/ MAY: "
                          f"the umbrella is above the layering diagram, not in it "
                          f"(BUILD.md B-16a), and an import of it from inside is the "
                          f"cycle that rule exists to prevent.")
                continue
            theirs = _layer_of(root, tgt)
            if mine is None or theirs is None:
                continue
            if RANK[theirs] < RANK[mine]:
                fl.append(f"{rel}:{ln}: `{mine}` imports `{theirs}`, which is to its "
                          f"LEFT in BUILD.md §6's diagram "
                          f"({' -> '.join(LAYERS)}). A module may not import a module "
                          f"to its left (B-16); a layering violation arrives as a "
                          f"cycle six months after somebody moved one function.")

    fl += _check_umbrella(root, lib)

    # B-17. Nothing is here yet -- the oracle lands at 0.5 -- and running the
    # check over an empty directory today is P-16's whole point.
    oracle = npk_files(root, os.path.join("tests", "oracle"))
    for p in oracle:
        rel = os.path.relpath(p, root)
        for ln, target in _uses(p):
            edges += 1
            tgt = os.path.normpath(os.path.join(os.path.dirname(p), target))
            theirs = _layer_of(root, tgt)
            if theirs is None:
                continue
            if theirs not in ORACLE_MAY_IMPORT:
                fl.append(f"{rel}:{ln}: the oracle imports `{theirs}`. It may import "
                          f"{' and '.join(sorted(ORACLE_MAY_IMPORT))} and nothing else "
                          f"(BUILD.md B-17, TESTING.md V-4): the naive reference "
                          f"matcher must not share code with the engines it judges, "
                          f"because a shared bug would make them AGREE.")
    notes.append(f"{len(oracle)} file(s) under tests/oracle/ -- B-17's restriction has "
                 f"nothing to check until cycle 0.5, which is the right answer and is "
                 f"why the check runs now (P-16).")
    return Result("check_layering", "BUILD.md B-15a, B-16, B-16a, B-17",
                  f"{len(files) + len(oracle)} file(s), {edges} use edge(s)", fl, notes)


def _check_umbrella(root, lib):
    """RULE B-15a RULE 1: EVERY LINE OF THE UMBRELLA IS `pub use`.

    A plain `use` re-exports nothing, for any kind of symbol, and the failure
    lands in the CONSUMER -- at `c970483` its `(ERegexPattern)` arm is
    NITPICK-RESOLVE-002 -- with nothing wrong at the line that caused it. So a
    plain `use` here fails the run.

    RULE 2 IS RETIRED (RX-171), AND THIS CHECK NO LONGER TESTS IT. It said no
    file plain-`use`s a path it also `pub use`s, because a plain `use` above the
    `pub use` silently cancelled the re-export -- the compiler's DEF-7 (the
    workbench registry's O-N13), fixed at `94874ce`. Measured at `c970483`, the
    shape leaves the re-export intact. Its branch here never fired alone: in the
    one file this check reads, rule 1's branch already fails every plain `use`."""
    if not os.path.exists(lib):
        return [f"src/lib.npk is missing -- it is the umbrella and the whole public "
                f"surface (BUILD.md B-15a)"]
    fl = []
    try:
        text = lexical.read(lib)
    except OSError as e:
        return [f"src/lib.npk: {e}"]
    for ln, target, is_pub in lexical.imports(text):
        if not is_pub:
            fl.append(f"src/lib.npk:{ln}: a plain `use` in the umbrella. EVERY LINE "
                      f"HERE IS `pub use` (B-15a rule 1): a plain `use` re-exports "
                      f"nothing, for any kind of symbol, and the failure appears in "
                      f"the consumer rather than here.")
    return fl


# --- check_error_budget ---------------------------------------------------------------

def check_error_budget(root):
    """Every `error:` declaration in `src/` against `SAFETY.md` §4 -- EXACTLY ONE
    identity, `api.ERegexPattern`, public.

    RULE P-19: this is the one a consumer depends on. "Importing `nregex` costs
    your `failsafe` exactly one arm" is a promise no compiler will check for us
    -- REACH-002 makes every identity a reachable `fail` raises a mandatory arm in
    every consuming program, so a second one is a compile-time break in code we
    do not own, and a MAJOR version (RX-060, S-8). This check is what keeps the
    promise true.

    AN IDENTITY IS THE COMPILER'S UNIT: A NAME QUALIFIED BY ITS MODULE, PUBLIC OR
    PRIVATE (RX-179). Until cycle 0.1.0b this matched one declaration per line,
    public ones only, from the line's start -- and the ecosystem audit of
    2026-09-26 (its EC4) passed three planted extra identities through it: a
    PRIVATE `error:` with a raise site, which charges every importer all the same
    (its EC3, measured at `c970483`); two public declarations on one line; and
    `pub` and `error:` on two lines. It reads the whole blanked text now, counts
    every declaration, and keys each by its file's module. A private declaration
    that nothing raises costs a consumer nothing, but this check cannot see a
    raise site's reach, so it refuses every one: default-deny, as RX-158 is."""
    fl, found = [], []
    files = npk_files(root, "src")
    for p in files:
        rel = os.path.relpath(p, root)
        code = lexical.blank(_read(p))
        mod = os.path.basename(p)[:-len(".npk")]
        for m in _ERROR_DECL.finditer(code):
            found.append((mod, m.group(2), bool(m.group(1)), rel,
                          code.count("\n", 0, m.start()) + 1))
    for mod, name, public, rel, ln in found:
        if public and (mod, name) in ERROR_BUDGET:
            continue
        fl.append(f"{rel}:{ln}: `{mod}.{name}` is a {'public' if public else 'PRIVATE'} "
                  f"`error:` identity, and SAFETY.md §4 (rule S-8, RX-060) budgets exactly "
                  f"one, `api.ERegexPattern`, public. REACH-002 makes every identity a "
                  f"reachable `fail` raises -- public or private, named by its module -- a "
                  f"mandatory `pick` arm in every consuming program's `failsafe`, so this is "
                  f"a compile-time break in code this repository does not own and a MAJOR "
                  f"version (RX-179). If the change is intended, SAFETY.md §4 is amended by "
                  f"a numbered decision in the same commit -- never this list on its own.")
    public = [(mod, name) for mod, name, pub, _, _ in found if pub]
    for mod, name in ERROR_BUDGET:
        if public.count((mod, name)) != 1:
            fl.append(f"`{mod}.{name}` is declared public {public.count((mod, name))} "
                      f"time(s) in `src/{mod}/`, and SAFETY.md §4 (rule S-8) says exactly "
                      f"once: it is the library's one identity.")
    private = sum(1 for f in found if not f[2])
    notes = [f"{len(found) - private} public and {private} private `error:` declaration(s) "
             f"over {len(files)} file(s) in src/, each keyed by its module (RX-179)."]
    return Result("check_error_budget", "SAFETY.md S-8 (RX-060, RX-179), P-19",
                  f"{len(files)} file(s)", fl, notes)


# --- check_constants_named ------------------------------------------------------------

# A literal that is a BOUND rather than an ordinary number. The rule (S-12) is
# about the nine named limits, so what this looks for is a bare integer used
# where a bound belongs -- a comparison against a magic number outside
# `limits.npk`. Deliberately narrow: 0, 1, 2 and the small powers are arithmetic,
# not policy, and a check that flagged them would be turned off within a week.
# *(2026-10-20, cycle 0.2.6 -- RX-247: eleven named limits since, and 64 is not small: it is `NREGEX_LITERAL_LIMIT`'s
# value, so a bare `64i64` compared where that bound belongs passed this until then, and no comparison under `src/`
# wrote one.)*
_SMALL = {0, 1, 2, 3, 4, 7, 8, 15, 16, 24, 31, 32, 63, 100, 127, 128, 255, 256}
# A SHIFT IS NOT A COMPARISON, and the first version of this pattern could not
# tell them apart: on `x >> 6i64` the SECOND `>` matched `[<>]` and the `6` was
# reported as a bound. Found 2026-09-06 when `byteset.npk` replaced `/ 64` with
# `>> 6` for SAFETY.md S-25's reason, and the check failed the file three times
# for an operator it was never about. `(?<![<>])` and `(?![<>])` exclude `<<`
# and `>>` from both ends.
_CMP_LITERAL = re.compile(
    r'(?<![<>])[<>]=?(?![<>])\s*(\d+)(?:i8|i16|i32|i64|u8|u16|u32|u64)?\b')
# *(2026-10-01, cycle 0.1.4 -- RX-202: that pattern read a literal only as decimal digits and one of
# eight width suffixes, after the operator -- so `> 1_000_000i64`, `> 10FFFFhexi64`, `> 777oct`,
# `> 1000i128` and `65_536i64 < n` all passed, every one a spelling the pinned compiler accepts,
# measured at `5fbaf4a`. It is kept above as it was written, and read by nothing; the three below
# replace it, and self-check case 32 plants each spelling.)*
#
# AN INTEGER LITERAL AS THE COMPILER'S LEXER READS ONE (`LEXICAL_REFERENCE.md` §6.2, read at
# `5fbaf4a`; `BUILD.md` B-4e re-reads it at every adoption). It begins with a decimal digit, which
# no identifier does (the compiler's D-147), and runs on through letters, digits and `_`; the
# underscores are ignored; its base is a SUFFIX -- `hex`, `bin`, `oct`, or the balanced `t`, `ter`,
# `tri` (digits 0, 1 and `T` for -1) and `n`, `non` (digits 0 … 4 and `a` … `d` for -1 … -4) --
# and a width suffix may follow it. A C prefix, `0x`, is a lexer error there (`NITPICK-LEX-003`),
# so it is no literal here.
# *(2026-10-09, cycle 0.2.1a -- RX-231: re-read at `7e91730`. An integer literal is scanned as it
# was -- `num_scan` and `num_width_of` byte for byte -- and §6.2's new note is a FLOAT's production,
# whose whole part is decimal digits, so `0FFhex.5` is the integer `0FFhex`, a dot and `5`, as this
# reader reads it.)*
# *(2026-10-16, cycle 0.2.5a -- RX-245: re-read at `c9baa9e`. `num_scan` and `num_width_of` are byte for
# byte as they were; `numeric.npk` renames the float scan's end field alone, and `LEXICAL_REFERENCE.md`
# moves only in §4. An integer literal is read as this reader reads it.)*
# *(2026-12-16, cycle 0.3.0a -- RX-257: re-read at `84f79d41`. The compiler's DEF-190 refuses a numeral whose digit run ends
# in `_`; `num_scan` and `num_width_of` are read as before, the refusal is not mirrored, and no source here has such a numeral.)*
# *(2026-12-19, the re-pin to `934cb5c2`: the compiler's `numeric.npk` and `LEXICAL_REFERENCE.md` are unchanged between `84f79d41` and `934cb5c2`; `git -C <compiler> diff --stat 84f79d41 934cb5c2 -- src/frontend/numeric.npk meta/specs/LEXICAL_REFERENCE.md` prints nothing.)*
# *(2026-12-24, the re-pin to `f3143f65`: the compiler's `numeric.npk` and `LEXICAL_REFERENCE.md` are unchanged between `934cb5c2` and `f3143f65`; `git -C <compiler> diff --stat 934cb5c2 f3143f65 -- src/frontend/numeric.npk meta/specs/LEXICAL_REFERENCE.md` prints nothing.)*
_NUM = r"[0-9][0-9A-Za-z_]*"
_WIDTH = re.compile(r"(?:[iu](?:8|16|32|64|128|256|512|1024|2048|4096)|tbb(?:8|16|32|64|128|256)"
                    r"|f(?:32|64|128)|tfp(?:32|64|128|256)|dim256|char(?:8|16|32))$")
_BASES = (("hex", 16), ("bin", 2), ("oct", 8), ("ter", 3), ("tri", 3), ("non", 9), ("t", 3), ("n", 9))
# A comparison, `<`, `>`, `<=` or `>=` -- never a shift (`<<`, `>>`), an arrow (`->`, `=>`) or an
# `==` -- with the literal on EITHER side of it: a bound is spent whichever side it is written on.
_CMP_RIGHT = re.compile(r"(?<![<>=-])[<>]=?(?![<>=])\s*-?\s*(" + _NUM + ")")
_CMP_LEFT = re.compile(r"(?<![0-9A-Za-z_.])(" + _NUM + r")\s*(?<![<>=-])[<>]=?(?![<>=])")
# *(2026-10-08, cycle 0.1.6b -- RX-220: and a CHARACTER literal, read by its code point -- `'\u{10000}' => int64` is
# 65 536 at `5fbaf4a` -- and a literal behind a WIDENING, `(65536i32 => int64)`, on either side of the comparison. A
# character literal meets an integer only so, widened, and `n > ('\u{10000}' => int64)` passed this check while
# `n > 65536i64` failed it -- the cycle audit's C5. A generic's `>(` holds no `=>` after its literal, so it is not read
# as one. `_char_value` is `nitpick-time`'s TM-231 reader, ported.)*
_CMP_RIGHT_CAST = re.compile(r"(?<![<>=-])[<>]=?(?![<>=])\s*\(\s*-?\s*(" + _NUM + r")\s*=>")
_CMP_LEFT_CAST = re.compile(r"\(\s*(" + _NUM + r")\s*=>\s*[A-Za-z_]\w*\s*\)\s*(?<![<>=-])[<>]=?(?![<>=])")


def _char_value(text):
    """A character literal's code point, as the compiler's lexer reads it -- `'x'`, one code point in UTF-8, or one
    escape -- or None."""
    body = text[1:-1] if len(text) >= 3 and text.endswith("'") else ""
    if body.startswith("\\"):
        r = lexical._escape(body, 0)
        return r[0] if r and r[1] == len(body) else None
    try:
        cp = body.encode("latin-1").decode("utf-8")
    except UnicodeDecodeError:
        return None
    return ord(cp) if len(cp) == 1 else None


def _valued(text):
    """`lexical.blank`'s text, but each character literal the reader can read written as its code point in decimal,
    so a comparison reads it as a number; and `{offset: the literal's text}` for each, so a finding names it as
    written."""
    sp = lexical.spans(text)
    code = lexical.blank(text, sp)
    out, orig, last, at = [], {}, 0, 0
    for kind, s, e in sorted(sp, key=lambda x: x[1]):
        if kind != "char":
            continue
        v = _char_value(text[s:e])
        if v is None:
            continue
        out.append(code[last:s])
        at += s - last
        orig[at] = text[s:e]
        out.append(str(v))
        at += len(str(v))
        last = e
    out.append(code[last:])
    return "".join(out), orig


def _int_value(tok):
    """The value of the integer literal `tok`, or None when it is no literal this reader can
    read -- which the check reports by its text rather than passing: a spelling it cannot read
    is a spelling it cannot clear."""
    t = _WIDTH.sub("", tok)
    base, body = 10, t
    for suffix, b in _BASES:
        if t.endswith(suffix) and len(t) > len(suffix):
            base, body = b, t[:-len(suffix)]
            break
    body = body.replace("_", "")
    if not body:
        return None
    if base in (3, 9):
        neg = {"t": -1, "T": -1} if base == 3 else {"a": -1, "b": -2, "c": -3, "d": -4,
                                                      "A": -1, "B": -2, "C": -3, "D": -4}
        top = "1" if base == 3 else "4"
        v = 0
        for c in body:
            if c in neg:
                d = neg[c]
            elif "0" <= c <= top:
                d = int(c)
            else:
                return None
            v = v * base + d
        return v
    try:
        return int(body, base)
    except ValueError:
        return None


def check_constants_named(root):
    """No bound outside `src/core/limits.npk` -- `SAFETY.md` S-12 (RX-062).

    WHY A COMPARISON AND NOT EVERY LITERAL. The rule is that a BOUND is a named
    constant; it is not that arithmetic may not contain numbers. A bound is
    spent at a comparison -- `if (n > 65536)` -- so that is what is looked for,
    and the small values that are structure rather than policy (a bit width, a
    byte, an alignment) are excluded by value. A narrow check that runs is worth
    more than a broad one that gets switched off.

    *(2026-10-08, cycle 0.1.6b -- RX-220: a character literal is a number here too,
    read by its code point, and a literal behind a widening is read on either
    side -- `n > ('\\u{10000}' => int64)` passed this check, the cycle audit's C5;
    a finding names the character literal as written.)*"""
    fl = []
    files = [p for p in npk_files(root, "src")
             if os.path.relpath(p, root) != LIMITS_FILE]
    for p in files:
        rel = os.path.relpath(p, root)
        try:
            text = lexical.read(p)
        except OSError:
            continue
        valued, orig = _valued(text)
        at = 0
        for ln, code in enumerate(valued.split("\n"), 1):
            seen = set()
            for m in (list(_CMP_RIGHT.finditer(code)) + list(_CMP_LEFT.finditer(code))
                      + list(_CMP_RIGHT_CAST.finditer(code)) + list(_CMP_LEFT_CAST.finditer(code))):
                if m.start(1) in seen:
                    continue
                seen.add(m.start(1))
                tok = m.group(1)
                v = _int_value(tok)
                if v in _SMALL:
                    continue
                tok = orig.get(at + m.start(1), tok)
                said = f"`{tok}`" if v is None or tok == str(v) else f"`{tok}` ({v})"
                fl.append(f"{rel}:{ln}: the literal {said} is compared against outside "
                          f"`{LIMITS_FILE}`. EVERY BOUND IS A NAMED CONSTANT THERE "
                          f"(SAFETY.md S-12, RX-062), with the specification rule that "
                          f"set it beside it -- a bound written inline is a bound "
                          f"nobody can find when the specification changes.")
            at += len(code) + 1

    # The limits file itself: present from 0.0.4, and its nine names are the
    # table SAFETY.md §5 declares. Absent today, which is stated rather than
    # silently skipped.
    notes = []
    lim = os.path.join(root, LIMITS_FILE)
    if not os.path.exists(lim):
        notes.append(f"{LIMITS_FILE} does not exist yet -- it lands at cycle 0.0.4 with "
                     f"all nine of SAFETY.md §5's bounds. Until then this check has "
                     f"only the negative half (no bound anywhere else), and it is "
                     f"running so that the day the file appears the check already did.")
    else:
        # FROM CODE, AS A WHOLE WORD (the fifth cycle-0.0 audit's triage): this
        # searched the raw text for each name, so a name surviving only in a
        # comment -- or as the head of a longer one -- counted as declared.
        # Measured on a copy whose ninth bound was renamed and mentioned in a
        # comment: "9/9 ... declared" before, 8/9 and a failure after.
        text = lexical.blank(lexical.read(lim))
        missing = [n for n in LIMIT_NAMES
                   if not re.search(r"(?<![A-Za-z0-9_])" + n + r"(?![A-Za-z0-9_])", text)]
        if missing:
            fl.append(f"{LIMITS_FILE} does not declare {', '.join(missing)}. "
                      f"SAFETY.md §5's table is the authority and it has {len(LIMIT_NAMES)} rows "
                      f"(S-12); a bound in the specification with no constant is a "
                      f"bound nothing enforces.")
        notes.append(f"{len(LIMIT_NAMES) - len(missing)}/{len(LIMIT_NAMES)} of "
                     f"SAFETY.md §5's named bounds are declared.")
    return Result("check_constants_named", "SAFETY.md S-12 (RX-062)",
                  f"{len(files)} file(s) outside {LIMITS_FILE}", fl, notes)


# --- check_no_division ----------------------------------------------------------------

_DIV_OP = re.compile(r'(?<![/*])[/%](?![/*=])')


def _blank_prose(text):
    """Comments and literals blanked, lines kept -- `lexical.blank`, RX-157.

    A CHECK OVER SOURCE MUST NOT READ PROSE, and the file most likely to break
    one is the file that DOCUMENTS the rule: `bytes.npk`'s header explains why
    there is no `/` in it, and says `/` while doing so. Blanking is therefore
    not tidiness -- without it this check fails the repository on the paragraph
    arguing for it, which is the most confusing failure available.

    THIS WAS A BLANKER OF ITS OWN UNTIL THE FOURTH CYCLE-0.0 AUDIT, and it knew
    `//` and `"` only. A `'"'` character literal opened a "string" that ran to
    the end of its line, so everything after it on that line was hidden from
    `check_no_division`, `check_accessor_confinement` and
    `check_vec_elements_own_nothing` alike (N-18's M12); a `/* */` block, a raw
    or block string and a template's text were read as code. It is now the
    harness's one reading of source, which mirrors the compiler's lexer."""
    return lexical.blank(text)


def check_no_division(root):
    """No `/` or `%` under `src/` -- `SAFETY.md` S-25 (RX-132).

    THIS IS AN ERROR-BUDGET CHECK AND NOT AN ARITHMETIC PREFERENCE. REACH-002
    arms `DivByZero` and `DivOverflow` the moment a `/` or `%` appears in a
    module, reachability is IMPORT-SCOPED, and `(*)` discharges neither. So a
    single division anywhere under `src/` charges EVERY consuming program two
    mandatory `failsafe` arms -- against S-8's promise of exactly one, and for
    an arm that in this library's actual code could never fire.

    Measured before the rule was written: two test programs calling only
    `bytes_init`, `bytes_push` and the accessor pair were refused
    `NITPICK-REACH-002` for both arms MERELY FOR IMPORTING a `bytes.npk` whose
    `bytes_put_uint` used `x / 10u64`. Rewritten by subtraction, the same two
    programs compile with the ordinary arm set. That is the whole case.

    The check is deliberately over `src/` alone. `tests/` may divide -- a test
    that needs a division declares its own arms and costs a consumer nothing,
    because nobody imports a test."""
    fl, notes = [], []
    files = npk_files(root, "src")
    for p in files:
        rel = os.path.relpath(p, root)
        try:
            text = lexical.read(p)
        except OSError:
            continue
        for ln, line in enumerate(_blank_prose(text).split("\n"), 1):
            for m in _DIV_OP.finditer(line):
                fl.append(f"{rel}:{ln}:{m.start() + 1}: `{m.group(0)}` under src/. "
                          f"A `/` or `%` ANYWHERE IN A MODULE arms `DivByZero` and "
                          f"`DivOverflow` in EVERY program that imports it, because "
                          f"reachability is import-scoped and `(*)` discharges "
                          f"neither -- two mandatory arms against SAFETY.md S-8's "
                          f"promise of exactly one. Use a shift and a mask on a "
                          f"power of two, or subtraction (S-25, RX-132).")
    notes.append("the rule is about the CONSUMER's failsafe, not about arithmetic: "
                 "tests/ may divide freely, because nobody imports a test.")
    return Result("check_no_division", "SAFETY.md S-25 (RX-132)",
                  f"{len(files)} file(s) under src/", fl, notes)


# --- check_accessor_confinement -------------------------------------------------------

# `.items[` and `.ptr[`, WITH WHITESPACE ALLOWED ON EITHER SIDE OF THE NAME, AND
# ACROSS A LINE BREAK (RX-179): `s.ptr [1i64]`, `v . items [0i64]` and `s.ptr` then
# `[2i64]` on the next line all compile, and until cycle 0.1.0b each passed this
# check (the ecosystem audit's EC5). Matched over the whole blanked text.
_ACCESSORS = (
    ("items", "src/core/vec.npk",   "vec_get / vec_set"),
    ("ptr",   "src/core/bytes.npk", "bytes_get / bytes_set"),
)
_ACCESSOR_RE = re.compile(r"\.\s*(items|ptr)\s*\[")


def check_accessor_confinement(root):
    """No `.items[` outside `vec.npk`, no `.ptr[` outside `bytes.npk` -- S-23.

    THIS IS THE ONLY BOUNDS CHECK THIS LIBRARY HAS, AND UNTIL CYCLE 0.0.5
    NOTHING ENFORCED IT. `SAFETY.md` §5.3 has said since 0.0.0 that "a tree
    check enforces that no `.items[` appears outside `src/core/vec.npk`", and
    RX-118 added the identical sentence for `.ptr[`. Both were true as
    intentions and false as descriptions: `treecheck.ALL` held four checks and
    neither of them. The specification asserted an enforcement, the reader had
    no way to tell, and the rule it guards is the one S-23 calls the only thing
    standing between a caller and a silently wrong answer.

    WHY THAT MATTERS MORE HERE THAN A MISSING CHECK USUALLY WOULD. D-070's
    bounds guard is emitted for a slice, a fixed array and a SIMD lane, and for
    nothing else. `Vec<T>.items` is a `wild T->` and a `buffer`'s bytes are
    reached through `.ptr`, a bare `uint8->`, so an out-of-range index in
    either READS AND RETURNS A HEAP WORD at exit 0 -- probe 08b measured 7 992
    bytes past the allocation. An accessor bypassed anywhere is not a crash to
    debug; it is a wrong answer with a green suite beside it.

    BOTH DIRECTIONS, because a confinement list decays the same way an
    exemption list does (`PLAYBOOK.md`). A use outside the owning file fails.
    AND AN OWNER THAT NO LONGER CONTAINS ITS OWN PATTERN FAILS TOO -- otherwise
    the day `vec.npk` is rewritten to reach its storage some other way, this
    check keeps passing over a rule that has quietly stopped being about
    anything. Membership is checked; so is the reason.

    Prose is blanked first. The files most likely to trip this are the four
    that DOCUMENT it -- `vec.npk`, `bytes.npk` and `core.npk` all name
    `.items[` or `.ptr[` in comments while explaining the prohibition -- so
    `core.npk` is the standing clean control: it contains the banned text, in a
    comment, and must not be reported."""
    fl, notes = [], []
    files = npk_files(root, "src")
    owners_seen = {pat: False for pat, _, _ in _ACCESSORS}

    for path in files:
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        try:
            text = lexical.read(path)
        except OSError:
            continue
        code = _blank_prose(text)
        for m in _ACCESSOR_RE.finditer(code):
            pat = m.group(1)
            owner, pair = [(o, p) for n, o, p in _ACCESSORS if n == pat][0]
            ln = code.count("\n", 0, m.start()) + 1
            col = m.start() - (code.rfind("\n", 0, m.start()) + 1)
            if rel == owner:
                owners_seen[pat] = True
            else:
                fl.append(
                    f"{rel}:{ln}:{col + 1}: `.{pat}[` outside `{owner}`. "
                    f"`Vec<T>.items` is a `wild T->` and a `buffer`'s "
                    f"bytes are reached through a bare `uint8->`, so "
                    f"D-070 emits NO bounds guard for either -- an "
                    f"out-of-range index READS AND RETURNS A HEAP WORD "
                    f"at exit 0. Go through `{pair}`, which is the only "
                    f"bounds check this library has "
                    f"(SAFETY.md S-23, RX-111, RX-118, RX-179).")

    for pat, owner, pair in _ACCESSORS:
        if not owners_seen[pat]:
            fl.append(
                f"{owner}: this file is the NAMED OWNER of `.{pat}[` and no "
                f"longer contains it. Either the accessor pair `{pair}` stopped "
                f"reaching its storage that way -- in which case this "
                f"confinement rule now guards nothing and S-23 needs rewriting "
                f"-- or the file moved. A confinement list checks MEMBERSHIP "
                f"and its REASON, because only the second one decays quietly.")

    notes.append("both directions: a use outside the owner fails, and an owner "
                 "that no longer uses its own accessor fails too.")
    notes.append("`src/core/core.npk` names both patterns in comments and is the "
                 "clean control -- prose is blanked, so the file documenting the "
                 "rule is not failed by it.")
    return Result("check_accessor_confinement", "SAFETY.md S-23 (RX-111, RX-118)",
                  f"{len(files)} file(s) under src/, 2 confined accessors", fl, notes)


# --- check_vec_elements_own_nothing --------------------------------------------------

# DEFAULT-DENY, SINCE RX-158 (the fourth cycle-0.0 audit's N-18). An element PASSES
# only if every type it names is one of the non-owning scalars below, or a struct or
# enum declared under `src/` whose fields and payloads pass the same way. ANYTHING
# ELSE FAILS: an owning builtin, a prelude type, a bare type parameter, a name this
# lexical check cannot resolve, a pointer, a slice, a `Vec` -- because what the check
# cannot see it cannot clear. The check this replaced was a DENYLIST of nine words
# matched in the element's text, and the audit walked twelve shapes past it, eleven
# of which compile and run and six of which showed BL-5's move-out: a lowercase
# struct name, two prelude types, an enum payload, an `arena`, a `wildx` pointer, a
# generic wrapper, a generic function, `Vec <string>` with a space, a non-generic
# struct appended to `vec.npk`, a POD namesake shadowing an owning one, and a `'"'`
# earlier on the line. The compiler's owning kinds at `c3bdae2` are twelve and the
# denylist named four of them; an allowlist cannot be one word short of the
# language, because the language's new kinds are not on it.
#
# THE SCALARS ARE THE COMPILER'S, read at `c3bdae2` with `git show`:
# `LEXICAL_REFERENCE.md` §4's `BuiltinType`, less every kind `type_drops_recorded`
# (`src/frontend/types.npk`) says owns, less every kind that holds or views a block
# (a pointer, a slice) or is not a plain value (`any`, `dyn`, `func`, `Handle`,
# `Channel`, `Future`, `atomic`, `Optional`, `Result`, `range`, `array`, `cstring`,
# `NIL`). What is left IS ITS BITS -- the integers, the balanced-ternary,
# fixed-point and floating families, `bool`, the characters, and the kernel ids and
# flag families that function's own comment lists as plain integers. Widening it is
# a decision, never an edit to make a red run green.
#
# `simd` AND `complex` ARE LEFT OUT ON PURPOSE, AND NOT BECAUSE THEY OWN: the same
# function says a `simd` value is "lanes of plain scalars" and a complex "two plain
# components", nothing to drop. They are not cleared because no element under
# `src/` is one, and clearing a kind is the widening a decision makes -- the
# conservatism is this check's, and the reason it gave until the fifth cycle-0.0
# audit ("not a plain value") was not the compiler's (N-24).
_POD_SCALARS = frozenset(
    [f"int{w}" for w in (8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096)]
    + [f"uint{w}" for w in (8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096)]
    + [f"tbb{w}" for w in (8, 16, 32, 64, 128, 256)]
    + [f"frac{w}" for w in (8, 16, 32, 64)]
    + [f"tfp{w}" for w in (32, 64, 128, 256)] + ["dim256"]
    + [f"flt{w}" for w in (32, 64, 128, 256, 512)]
    + ["bool", "char8", "char16", "char32", "trit", "tryte", "nit", "nyte",
       "fd", "pid", "tid", "uid", "gid", "oflags", "prot", "mflags", "fmode"])
# A field's qualifiers are not types: `sealed`, `hidden`, `fixed`, `nodrop` and
# `move` -- the parser's `p_qualifier_bit` at `c3bdae2` -- and `limit<Rules>`
# (D-313, D-314, D-308). Each is stripped and the TYPE after it is judged, so
# `fixed string` still fails on `string`. Until the fifth cycle-0.0 audit (N-24)
# only the first two and `limit` were stripped, and `fixed int32:lo` was refused as
# "holds `fixed`" -- a name this check could not resolve. The memory qualifiers
# ARE judged -- `wild`, `wildx` and `stack` qualify a pointer, and a pointer is a
# block.
_FIELD_QUALS = re.compile(r"\b(?:sealed|hidden|fixed|nodrop|move)\b|\blimit\s*<[^<>]*>")
_BLOCK_QUALS = frozenset(["wild", "wildx", "stack", "defer"])
_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_TYPE_DECL = re.compile(
    r"(?<![A-Za-z0-9_])(struct|enum)\s*:\s*([A-Za-z_]\w*)\s*(?:<([^=]*)>)?\s*=\s*\{(.*?)\};",
    re.S)
_GENERIC_PARAMS = re.compile(
    r"(?<![A-Za-z0-9_])(?:func|struct|enum)\s*:\s*[A-Za-z_]\w*\s*<([^=(]*?)>\s*=")
# `Vec<…>` with or without a space before the bracket (M9), and a generic call into
# `vec.npk` spelled with a turbofish, which instantiates `Vec<X>` without writing it.
_VEC_OPEN = re.compile(r"(?<![A-Za-z0-9_])Vec\s*<")
_VEC_TURBOFISH = re.compile(r"(?<![A-Za-z0-9_])vec_[A-Za-z0-9_]*\s*::\s*<")
_VEC_OWNER = os.path.join("src", "core", "vec.npk")


def _angle_args(code, j):
    """The text between the `<` at `j - 1` and its closing `>`, and the index past
    it. `->` is a pointer arrow and not a closing bracket, so it is stepped over;
    nesting is counted, so `Vec<Vec<int32>>` yields its outer element whole."""
    i, depth = j, 1
    while j < len(code) and depth:
        ch = code[j]
        if ch == "<":
            depth += 1
        elif ch == ">" and code[j - 1] != "-":
            depth -= 1
        j += 1
    return code[i:j - 1].strip(), j


def _vec_elements(code):
    """`(offset, element text, how)` for every `Vec` element this file names."""
    out = []
    for rx, how in ((_VEC_OPEN, "Vec"), (_VEC_TURBOFISH, "turbofish")):
        for m in rx.finditer(code):
            elem, _ = _angle_args(code, m.end())
            out.append((m.start(), elem, how))
    return sorted(out)


def _params_of(code):
    """Every generic parameter name a file declares, by name."""
    names = set()
    for m in _GENERIC_PARAMS.finditer(code):
        for p in m.group(1).split(","):
            p = p.strip().split(":")[0].strip()
            if _IDENT_RE.fullmatch(p):
                names.add(p)
    return names


_VARIANT = re.compile(r"\s*[A-Za-z_]\w*\s*")


def _members(kind, body):
    """The type texts a declaration's values are made of: a struct's field types,
    an enum's payload types. An enum variant with no payload is a tag, and owns
    nothing.

    A PAYLOAD IS `Name(...)` AND NOTHING ELSE (N-24). This read every parenthesis
    in an enum body as one, so `Lit = (1i32);` -- a discriminant -- was judged as a
    payload holding `i32`, and a POD enum was refused. What follows `=` is a value,
    not a type, and is not read. A member that holds a `#` -- a macro splice, or an
    attribute -- is returned WHOLE, and `_deny_reason` refuses it."""
    out = []
    if kind == "struct":
        for field in body.split(";"):
            if not field.strip():
                continue
            if "#" in field:
                out.append(field)
                continue
            out.append(field.rpartition(":")[0] if ":" in field else field)
    else:
        for variant in body.split(";"):
            if not variant.strip():
                continue
            if "#" in variant:
                out.append(variant)
                continue
            m = _VARIANT.match(variant)
            rest = variant[m.end():] if m else variant
            if not rest.startswith("("):
                continue                      # a tag, or a tag `= value`
            depth, j = 0, 0
            for j, ch in enumerate(rest):
                depth += (ch == "(") - (ch == ")")
                if depth == 0:
                    break
            out += [t for t in rest[1:j].split(",") if t.strip()]
    return out


def _deny_reason(text, decls, params, seen):
    """Why a type text is NOT cleared, or None when every name in it is."""
    if "#" in text:
        # A MACRO SPLICE (`#Fields();` in a struct body -- live at `c3bdae2`,
        # `p_parse_record`) is a member whose type this check cannot see until
        # the macro is expanded, and it does not expand macros. The fifth audit's
        # N-24 cleared an owning `string` field that way: `#ByteSet()` was read as
        # the POD struct `ByteSet`. Refused, with an attribute beside it.
        return (f"`{text.strip()}`, a macro splice or an attribute -- a member whose "
                f"expansion a lexical check cannot see, so it clears none")
    t = _FIELD_QUALS.sub(" ", text)
    if "->" in t:
        return "a pointer (`->`), which holds a block"
    if re.search(r"\[\s*\]", t):
        return "a slice (`[]`), a view of a block"
    t = re.sub(r"\[[^\]]*\]", " ", t)          # a fixed array's size is not a type
    for name in _IDENT_RE.findall(t):
        if name in _POD_SCALARS:
            continue
        if name in _BLOCK_QUALS:
            return f"`{name}` storage, a block"
        if name in params:
            return (f"`{name}`, a bare type parameter -- a lexical check cannot "
                    f"follow an instantiation, so it clears none")
        if name not in decls:
            return (f"`{name}`, which is neither a scalar this check clears nor a "
                    f"type declared under src/ -- a prelude type, a type parameter or "
                    f"a name it cannot resolve, and it clears nothing it cannot see")
        if name in seen:
            continue
        seen = seen | {name}
        many = len(decls[name]) > 1
        for rel, kind, own_params, body in decls[name]:
            for member in _members(kind, body):
                why = _deny_reason(member, decls, own_params, seen)
                if why:
                    also = (f", one of {len(decls[name])} declarations of that name, "
                            f"all judged because this check does not resolve imports"
                            if many else "")
                    return f"`{name}` ({rel}{also}) holds {why}"
    return None


def check_vec_elements_own_nothing(root):
    """Every `Vec` element named under `src/` is CLEARED as owning nothing -- S-23a.

    `Vec<T>` IS SPECIFIED FOR A NON-OWNING `T` (RX-155), AND NOTHING IN THE
    LANGUAGE SAYS SO. Until the third cycle 0.0 audit (BL-5) this repository
    believed `TYPE-046` refused an owning element -- four sites said a copy out
    of a `Vec` was refused, and the specifications credited the language with
    keeping every array element POD. It does not: `TYPE-046` asks for `move`,
    `pass` moves implicitly, and D-264 checks a generic body once with `T`
    treated as owning, so `vec_get` compiles at `Vec<string>` and MOVES the
    element out of its slot -- a second read is empty and `count` still counts
    it -- while `vec_set`, `vec_remove`, `vec_swap_remove`, `vec_truncate`,
    `vec_clear` and `vec_free` orphan what they discard. Measured at
    `c3bdae2`, and pinned per verb by the `vec_owning_*` units.
    *(Since cycle 0.0.4e, compiler `c970483`: `vec_get` takes `T: Pod` and an
    owning `T` is refused at compile time, NITPICK-TYPE-017 (RX-168). The six
    orphaning verbs are as stated, and this check is still the rule for them and
    the belt for `vec_get`, whose bound an impl declaring `move` defeats.)*
    *(Since cycle 0.1.0b, compiler `5fbaf4a`: the bound is the prelude's `Copy`
    (RX-177), a marker no impl can mis-declare -- the belt stays for the six.)*
    *(Since cycle 0.1.1b the bound is the TYPE's, `Vec<T: Copy>` (RX-188): the
    compiler refuses an element that drops, at every verb, so for "owns nothing"
    this check is the belt. It is still the RULE for "holds no block of its own":
    a `Copy` struct may hold a pointer or a slice, which the compiler admits and
    this check refuses -- and the compiler refuses a POD struct that does not
    derive `Copy`, which this check clears. Measured at `5fbaf4a`; neither
    contains the other, so both run (RX-190).)*

    So the restriction is this library's, and this is what makes it a rule
    rather than a request: `src/` is the code that ships, and a `Vec` whose
    element this check cannot clear fails the run. Today that is `SparseSet`'s
    two `Vec<int32>` fields and its two `vec_init_zeroed::<int32>` calls; cycle
    0.1's parser is its first real subject.

    DEFAULT-DENY, SINCE RX-158 -- the paragraph above `_POD_SCALARS` says what is
    cleared and why the denylist before it was walked past twelve ways. What it
    examines: every `Vec<...>` (a space before the bracket too) and every
    `vec_...::<...>` turbofish, which instantiates a `Vec` without writing one;
    every name in the element is cleared as a scalar, or followed into EVERY
    struct or enum of that name under `src/` -- all of them, because this check
    does not resolve imports and a POD namesake must not clear an owning one.

    WHAT IT DOES NOT FOLLOW, stated rather than implied: an instantiation. A
    `Vec<T>` over a bare type parameter FAILS -- anywhere but `vec.npk`'s own
    generic definition, where the element is exactly one of that file's type
    parameters and is exempt. Any other `Vec` in `vec.npk` is judged. A generic
    struct is judged with its parameters unbound, so it fails too; teaching the
    check to substitute is the widening a decision would make, if a cycle needs
    one. And `tests/` is out of scope on purpose: the owning units instantiate
    `Vec<string>` precisely to measure what the verbs do there. *(Retired at cycle
    0.1.1b, RX-188; `tests/` stays out because it ships nothing, and the compiler
    refuses an owning element there too.)*

    Source is read through `lexical.py` (RX-157), so a comment or string naming
    `Vec<string>` is not reported and a `'"'` earlier on the line hides nothing.
    Measured when RX-158 was written: the audit's twelve plants all fail, the
    third triage's four positive plants still fail, and its comment plant and
    POD plant still pass."""
    fl, notes = [], []
    files = npk_files(root, "src")
    codes, decls = {}, {}
    for path in files:
        code = lexical.blank(_read(path))
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        codes[rel] = code
        for m in _TYPE_DECL.finditer(code):
            own = set()
            for p in (m.group(3) or "").split(","):
                p = p.strip().split(":")[0].strip()
                if _IDENT_RE.fullmatch(p):
                    own.add(p)
            decls.setdefault(m.group(2), []).append((rel, m.group(1), own, m.group(4)))
    owner = _VEC_OWNER.replace(os.sep, "/")
    counts = {"Vec": 0, "turbofish": 0}
    exempt = 0
    for rel, code in sorted(codes.items()):
        params = _params_of(code)
        for off, elem, how in _vec_elements(code):
            # The declaration's own list is not an element, and since RX-188 it reads
            # `Vec<T: Copy>` -- the parameter with its bound.
            if rel == owner and elem.split(":")[0].strip() in params:
                exempt += 1
                continue
            counts[how] += 1
            why = _deny_reason(elem, decls, params, set())
            if why:
                ln = code.count("\n", 0, off) + 1
                col = off - (code.rfind("\n", 0, off) + 1) + 1
                shown = f"`Vec<{elem}>`" if how == "Vec" else f"a `vec_...::<{elem}>` call"
                fl.append(
                    f"{rel}:{ln}:{col}: {shown} -- the element is not cleared: {why}. "
                    f"`Vec<T>` is for a `T` that owns nothing and holds no block of its "
                    f"own (SAFETY.md S-23a, RX-155), and this check clears only what it "
                    f"can see is so (RX-158): the compiler refuses an element that drops "
                    f"(`Vec<T: Copy>`, RX-188), and one that holds a pointer or a slice "
                    f"is this check's to refuse (RX-190). Keep "
                    f"the element POD -- an offset into a `Bytes`, as HIR.md H-2 does "
                    f"for group names -- or widen the check by a decision.")
    ndecl = sum(len(v) for v in decls.values())
    notes.append(f"{ndecl} struct/enum declaration(s) under src/, every one of a "
                 f"name followed; {exempt} exempt as {owner}'s own `Vec<T>` over its "
                 f"type parameter, and nothing else there.")
    return Result("check_vec_elements_own_nothing", "SAFETY.md S-23a (RX-155, RX-158, RX-190)",
                  f"{counts['Vec'] + counts['turbofish']} element type(s) -- "
                  f"{counts['Vec']} `Vec<...>` and {counts['turbofish']} "
                  f"`vec_...::<...>` -- in {len(files)} file(s) under src/", fl, notes)


# --- check_no_recursion ---------------------------------------------------------------

# A function's declaration, `pub` or not, generic or not. Its body is the first `{`
# after the name: a signature's `( … )` and a bound's `< … >` hold no brace.
_FUNC_DECL = re.compile(r"(?<![A-Za-z0-9_])func\s*:\s*([A-Za-z_]\w*)")
# A call: a name, an optional turbofish, then `(` -- `f(x)`, `raw f(x)`,
# `vec_init::<Frame>(8i64)`, and any of them split by blanks, a comment or a line
# break, which the blanked text holds as whitespace. A name after `.` is a field and
# after `:` a declaration or a binding; neither is a call.
_CALL = re.compile(r"(?<![A-Za-z0-9_.:])([A-Za-z_]\w*)\s*(?:::\s*<[^(){};]*?>\s*)?\(")


def _function_bodies(code):
    """Every `func:` in blanked text, as `(name, declaration offset, body start, body
    end)`, the body's braces matched."""
    out = []
    for m in _FUNC_DECL.finditer(code):
        i = code.find("{", m.end())
        if i < 0:
            continue
        depth, j = 0, i
        while j < len(code):
            if code[j] == "{":
                depth += 1
            elif code[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        out.append((m.group(1), m.start(), i, j))
    return out


def _at(code, off):
    """`line:column` of an offset, both from 1."""
    return f"{code.count(chr(10), 0, off) + 1}:{off - (code.rfind(chr(10), 0, off) + 1) + 1}"


def _cyclic_groups(nodes, edges):
    """Tarjan's strongly connected components, ITERATIVELY -- a recursion check that
    recursed would be its own counter-example. Returns each component holding a
    cycle: more than one member, or one member that calls itself."""
    index, low, on, stack, out = {}, {}, set(), [], []
    for start in nodes:
        if start in index:
            continue
        index[start] = low[start] = len(index)
        stack.append(start)
        on.add(start)
        work = [(start, iter(edges.get(start, ())))]
        while work:
            v, it = work[-1]
            for w in it:
                if w not in index:
                    index[w] = low[w] = len(index)
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(edges.get(w, ()))))
                    break
                if w in on:
                    low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work:
                    u = work[-1][0]
                    low[u] = min(low[u], low[v])
                if low[v] == index[v]:
                    comp = []
                    while True:
                        w = stack.pop()
                        on.discard(w)
                        comp.append(w)
                        if w == v:
                            break
                    if len(comp) > 1 or v in edges.get(v, ()):
                        out.append(sorted(comp))
    return out


def check_no_recursion(root):
    """No function under `src/` on a call cycle -- `SAFETY.md` S-18 and S-19 (RX-032,
    RX-192).

    THE RULE IS THE EXPLICIT STACK, AND THIS IS ITS BELT. A pattern controls how deep
    the parser nests, and later how deep the HIR and program walks go (S-19), so every
    such depth is held on an explicit stack -- a `Vec` of frames and one `while`, as
    `src/syntax/parse.npk`'s walk holds it -- and refused at a bound before a frame
    past it exists. A recursion deeper than its thread's stack does not refuse: it
    traps `StackExhausted` and ends the whole program (RX-191, probe 19), at a depth
    set by the optimiser's frame and the caller's thread. The gate unit
    `parse_nest_deep` shows the parser refusing; this shows no function anywhere under
    `src/` can recurse at all, at any depth, whatever a test happens to reach.

    ALL OF `src/`, AND EVERY CYCLE, NOT A SELF-CALL IN `src/syntax/` ALONE. The cycle
    0.1 README asked for a grep of `src/syntax/` for a function that calls itself.
    A mutual pair recurses as deep as a self-call does; two modules may import each
    other, so a pair may sit in two files (measured at `5fbaf4a`); and S-19's walks
    are written in `src/hir/` and `src/compile/`, where a check over `src/syntax/`
    would never look. So the call graph is every function under `src/`, and any
    strongly connected component with a cycle fails, named with each member's place.

    BY NAME, AND WHAT THAT CANNOT SEE. A call is a name, an optional turbofish, and
    `(`, read in the blanked text (`lexical.py`); it resolves to its own file's
    function of that name, else to every function of that name under `src/` -- so a
    name declared in two files does not join their callers into a cycle that is not
    there (self-check case 30's clean control). A call through a `dyn` receiver or a
    function value names no function and is no edge here, as it is no edge in the
    compiler's own recursion analysis (its D-304 (5)); `src/` holds no `dyn`, no
    trait, no `impl` and no `func` as a type, and every one of its functions has a name
    of its own (measured at cycle 0.1.2), so today the graph is exact.

    IT CANNOT TELL A DEPTH AN INPUT CONTROLS FROM ONE IT DOES NOT, so it refuses
    both. A recursion that needs to exist is a decision that says so, not an edit to
    this check."""
    files = npk_files(root, "src")
    owners = {}             # a function's name -> the files declaring it
    sites = {}              # (file, name) -> its declaration's `line:column`
    calls = []              # (file, caller, callee name, call's `line:column`)
    for path in files:
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        code = lexical.blank(_read(path))
        for name, at, b0, b1 in _function_bodies(code):
            owners.setdefault(name, []).append(rel)
            sites[(rel, name)] = _at(code, at)
            for m in _CALL.finditer(code, b0, b1):
                calls.append((rel, name, m.group(1), _at(code, m.start(1))))
    edges, first_call, n_calls = {}, {}, 0
    for rel, name, callee, where in calls:
        if callee not in owners:
            continue            # a builtin, a type, a keyword: nothing under src/
        n_calls += 1
        targets = [rel] if rel in owners[callee] else owners[callee]
        for t in targets:
            edges.setdefault((rel, name), set()).add((t, callee))
            first_call.setdefault(((rel, name), (t, callee)), f"{rel}:{where}")
    fl = []
    why = ("-- native recursion under src/, which SAFETY.md S-18 and S-19 forbid "
           "(RX-032, RX-192): a depth an input controls is held on an explicit "
           "stack, a `Vec` of frames and one `while` as `src/syntax/parse.npk`'s "
           "walk holds it, and refused at a bound -- because a recursion deeper "
           "than its thread's stack traps `StackExhausted` and ends the whole "
           "program (RX-191).")
    for comp in _cyclic_groups(sorted(sites), edges):
        if len(comp) == 1:
            node = comp[0]
            fl.append(f"{node[0]}:{sites[node]}: `{node[1]}` calls itself, at "
                      f"{first_call[(node, node)]} {why}")
        else:
            members = ", ".join(f"`{n}` ({f}:{sites[(f, n)]})" for f, n in comp)
            fl.append(f"{comp[0][0]}:{sites[comp[0]]}: {len(comp)} functions call "
                      f"one another in a cycle -- {members} {why}")
    shared = sorted(n for n, fs in owners.items() if len(fs) > 1)
    notes = ["by name: a call resolves to its own file's function of that name, else "
             "to every function of that name under src/, so a cycle across two "
             "modules is seen and a name two files share invents none."]
    if shared:
        notes.append(f"{len(shared)} name(s) declared in more than one file, each "
                     f"call resolved in its own file first: "
                     + ", ".join(f"`{n}`" for n in shared))
    return Result("check_no_recursion", "SAFETY.md S-18, S-19 (RX-032, RX-192)",
                  f"{len(sites)} function(s) in {len(files)} file(s) under src/, "
                  f"{n_calls} call(s) of one by another, "
                  f"{sum(len(v) for v in edges.values())} distinct edge(s)", fl, notes)


# --- check_error_kinds_tested ---------------------------------------------------------

_KINDS_FILE = os.path.join("src", "syntax", "pattern_error.npk")
_KINDS_ENUM = re.compile(r"(?<![A-Za-z0-9_])pub\s+enum\s*:\s*PatternErrorKind\s*=\s*\{([^}]*)\}")
_KIND_USE = re.compile(r"(?<![A-Za-z0-9_.])PatternErrorKind\s*\.\s*([A-Za-z_]\w*)")
# A kind named as the first argument of `pattern_error(...)` is a value the unit BUILDS -- the `??` fallback every
# refusal unit writes, or a sentence held without a pattern that raises it -- never one it provokes.
_KIND_BUILT = re.compile(r"(?<![A-Za-z0-9_.])pattern_error\s*\(\s*$")
# What turns a pattern into a refusal: the parse, and the two refusals it makes before any grammar.
_PARSES = re.compile(r"(?<![A-Za-z0-9_.])(?:parse_pattern|parse_check_length|parse_check_encoding)\s*\(")
_KINDS_TABLE = "| Kind no pattern reaches yet | Provoked from | Why the parser cannot |"
_TABLE_ROW = re.compile(r"^\|\s*`([A-Za-z_]\w*)`\s*\|\s*([^|]*?)\s*\|")
_CYCLE = re.compile(r"^cycle (\d+\.\d+)(?:\.\d+)?$")


def _kinds_table(root):
    """`SYNTAX.md` Y-25's table, as `[(kind, cycle cell, line)]` -- the rows under its header line, to the first line
    that is no table row -- and whether the header was found."""
    path = os.path.join(root, "meta", "specs", "SYNTAX.md")
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
    except OSError:
        return [], False
    rows, seen = [], False
    for n, line in enumerate(lines, 1):
        if not seen:
            seen = line.strip() == _KINDS_TABLE
            continue
        if line.startswith("|---"):
            continue
        m = _TABLE_ROW.match(line)
        if not m:
            break
        rows.append((m.group(1), m.group(2), n))
    return rows, seen


def check_error_kinds_tested(root):
    """Every `PatternErrorKind` is provoked by a test, or listed with the cycle that will provoke it -- `SYNTAX.md`
    Y-25 (RX-219), the cycle 0.1 Gate.

    WHY. A kind nothing can produce is a promise the documentation makes and the code does not keep -- the shape the
    compiler found three times and named the dormant-rule pattern, and what its `check_codes_tested` refuses. Four of
    this library's kinds are raised by no parser: a product of repetitions, a class's ranges and a program's size are
    counted where they are computed, and a class that resolves to nothing is open question O-Y3. So each such kind is a
    row of Y-25's table, naming the cycle that will raise it, and the check holds the table BOTH WAYS: a kind no test
    provokes and no row lists fails it; a row whose kind a test provokes fails it -- the row is stale, and the next
    reader would take a provoked kind for a promise; and a row that names no kind the enum declares, or no cycle, or a
    cycle whose README does not name the kind, fails it -- a destination nobody plans is the next C8.

    WHAT "A TEST PROVOKES IT" MEANS HERE, AND WHAT IT CANNOT SEE. A unit under `tests/unit/` that parses -- calls
    `parse_pattern`, `parse_check_length` or `parse_check_encoding` -- and names `PatternErrorKind.<kind>` in its code,
    comments and strings blanked, outside the first argument of a `pattern_error(...)` it builds: as a `refused`
    helper's argument, beside `.kind`, or as a `pick` arm, the four shapes the units hold. It reads names, not
    meaning: a unit that names a kind only to require it ABSENT would count it provoked, so a test of that shape says
    why in its own header, and review is the guard. The enum is read from `src/syntax/pattern_error.npk`."""
    fl, notes = [], []
    kinds_path = os.path.join(root, _KINDS_FILE)
    try:
        code = lexical.blank(lexical.read(kinds_path))
    except (OSError, ValueError):
        code = ""
    m = _KINDS_ENUM.search(code)
    if not m:
        return Result("check_error_kinds_tested", "SYNTAX.md Y-25 (RX-219)", "no enum",
                      [f"{_KINDS_FILE} declares no `pub enum:PatternErrorKind`, so there is no list of kinds to hold "
                       f"to the tests -- SYNTAX.md §9 is the list, and Y-25 the rule (RX-172, RX-219)."])
    kinds = [k.strip() for k in m.group(1).split(";") if k.strip()]
    provoked, units, parsing = {}, npk_files(root, os.path.join("tests", "unit")), 0
    for path in units:
        text = _read(path)
        c = lexical.blank(text)
        if not _PARSES.search(c):
            continue
        parsing += 1
        rel = os.path.relpath(path, root)
        for u in _KIND_USE.finditer(c):
            if _KIND_BUILT.search(c, max(0, u.start() - 48), u.start()):
                continue
            provoked.setdefault(u.group(1), []).append(rel)
    rows, seen = _kinds_table(root)
    listed = {}
    for kind, cell, line in rows:
        where = f"meta/specs/SYNTAX.md:{line}"
        if kind in listed:
            fl.append(f"{where}: Y-25's table lists `{kind}` twice. One row per kind (RX-219).")
            continue
        listed[kind] = cell
        if kind not in kinds:
            fl.append(f"{where}: Y-25's table lists `{kind}`, which `PatternErrorKind` does not declare. Strike the "
                      f"row, or declare the kind in §9 and `{_KINDS_FILE}` by a decision (RX-219).")
            continue
        if kind in provoked:
            fl.append(f"{where}: Y-25's table lists `{kind}` as a kind no pattern reaches yet, and "
                      f"{provoked[kind][0]} provokes it. Strike the row in the commit that made the test: a provoked "
                      f"kind left on the list reads as a promise still owed (RX-219).")
            continue
        cyc = _CYCLE.match(cell)
        if not cyc:
            fl.append(f"{where}: Y-25's table gives `{kind}` no cycle -- `{cell}`. Write the cycle that will provoke "
                      f"it, as `cycle 0.3.4`: a destination nobody can find is a deferral with no owner (RX-219).")
            continue
        readme = [os.path.join(root, "meta", "roadmap", sub, cyc.group(1), "README.md") for sub in ("", "done")]
        found = [p for p in readme if os.path.exists(p)]
        said = False
        for p in found:
            with open(p, encoding="utf-8") as fh:
                if f"`{kind}`" in fh.read():
                    said = True
        if not said:
            fl.append(f"{where}: Y-25's table says `{kind}` is provoked from {cell}, and "
                      f"{'no README of cycle ' + cyc.group(1) + ' exists' if not found else os.path.relpath(found[0], root) + ' does not name it'}. "
                      f"The cycle's checklist names the kind it will raise, or the row names the cycle that does "
                      f"(RX-219).")
    for kind in kinds:
        if kind not in provoked and kind not in listed:
            fl.append(f"{_KINDS_FILE}: `{kind}` is provoked by no unit under tests/unit/ and listed in no row of "
                      f"SYNTAX.md Y-25's table. A kind nothing can produce is a promise the documentation makes and the "
                      f"code does not keep: write the test that provokes it, or list it with the cycle that will "
                      f"(SYNTAX.md Y-25, RX-219).")
    if not seen:
        notes.append("SYNTAX.md holds no table headed `" + _KINDS_TABLE + "`, so every kind must be provoked.")
    for kind in kinds:
        if kind in listed and kind not in provoked:
            notes.append(f"`{kind}`: listed, {listed[kind]}.")
    return Result("check_error_kinds_tested", "SYNTAX.md Y-25 (RX-219)",
                  f"{len(kinds)} kind(s) in PatternErrorKind, {sum(1 for k in kinds if k in provoked)} provoked by "
                  f"{parsing} unit(s) that parse, {len(listed)} listed with the cycle that will provoke them",
                  fl, notes)


# --- check_hir_kinds_total -------------------------------------------------------------

_HIR_KINDS_FILE = os.path.join("src", "hir", "repr.npk")
_HIR_BUILDER = os.path.join("src", "hir", "build.npk")
_HIR_ENUM = re.compile(r"(?<![A-Za-z0-9_])pub\s+enum\s*:\s*HirKind\s*=\s*\{([^}]*)\}")
_HIR_USE = re.compile(r"(?<![A-Za-z0-9_.])HirKind\s*\.\s*([A-Za-z_]\w*)")
# A kind that is an operand of `==` or `!=` is one the code READS; a node it writes names its kind anywhere else -- a
# call's argument, or the value a kind variable is assigned. The operator is found past ANY white space between it
# and the kind -- a line break, or a comment `lexical.blank` has made spaces -- however far: no window of fixed width.
_HIR_READ_OPS = ("==", "!=")
# H-4's two halves no code holds yet, each owned by a box of its cycle's README.
_HIR_HALVES = [("compiler", os.path.join("src", "compile"), "consumed"),
               ("oracle", os.path.join("tests", "oracle"), "handled")]
_HIR_BOX = re.compile(r"^\s*- \[([ x])\] .*`check_hir_kinds_total`'s (compiler|oracle) half")


def _hir_boxes(root):
    """Every checklist box of a cycle README, live or archived, that names one of the check's halves, as
    `{half: [(cycle, ticked, where)]}`."""
    found = {}
    for sub in ("", "done"):
        base = os.path.join(root, "meta", "roadmap", sub)
        if not os.path.isdir(base):
            continue
        for cyc in sorted(os.listdir(base)):
            p = os.path.join(base, cyc, "README.md")
            if not re.match(r"^\d+\.\d+$", cyc) or not os.path.isfile(p):
                continue
            with open(p, encoding="utf-8") as fh:
                for n, line in enumerate(fh.read().split("\n"), 1):
                    m = _HIR_BOX.match(line)
                    if m:
                        found.setdefault(m.group(2), []).append((cyc, m.group(1) == "x",
                                                                 f"{os.path.relpath(p, root)}:{n}"))
    return found


def check_hir_kinds_total(root):
    """Every `HirKind` is produced by the parser, consumed by the compiler and handled by the oracle -- `HIR.md` H-4
    (RX-246), the cycle 0.2 close's box.

    WHY. A kind no code produces is a promise H-4 makes and the code does not keep, and a kind the compiler or the
    oracle does not handle is a pattern one engine answers and another cannot: `check_error_kinds_tested`'s reason, at
    the HIR, and `check_inst_kinds_total`'s, one layer down (`TESTING.md` §8).

    WHAT EACH HALF READS. The kinds are `src/hir/repr.npk`'s `pub enum:HirKind`, comments and strings blanked. PRODUCED
    is `hir_build`'s -- RX-228's note on the box: `src/hir/build.npk`'s code names the kind other than as an operand of
    `==` or `!=`, the operator found past any white space between the two, a line break or a comment included, however
    far -- so a node it writes counts, by a call's argument or by a kind variable's assigned value, and a kind it names
    only as such an operand, only in a comment, or never does not. CONSUMED BY THE COMPILER and HANDLED BY THE ORACLE are
    `src/compile/`'s and `tests/oracle/`'s code, and neither holds any yet: each half is owned by a box of its cycle's
    README naming "`check_hir_kinds_total`'s compiler half" or "... oracle half" -- 0.6.1's and 0.5.0's. While every
    such box is unticked the half is pending, and the check notes it; once one is ticked, every kind must be named in
    that half's code, a read included, or the run fails; and a half no box owns fails it -- a destination nobody plans
    is a deferral with no owner (RX-219's reason). It reads names, not meaning: a write the builder makes on a path no
    pattern reaches still counts, and the units -- `hir_build`'s among them -- are where that is asked."""
    fl, notes = [], []
    try:
        code = lexical.blank(lexical.read(os.path.join(root, _HIR_KINDS_FILE)))
    except (OSError, ValueError):
        code = ""
    m = _HIR_ENUM.search(code)
    if not m:
        return Result("check_hir_kinds_total", "HIR.md H-4 (RX-246)", "no enum",
                      [f"{_HIR_KINDS_FILE} declares no `pub enum:HirKind`, so there is no list of kinds to hold to "
                       f"the parser, the compiler and the oracle -- H-4 is the list (RX-223, RX-246)."])
    kinds = [k.strip() for k in m.group(1).split(";") if k.strip()]
    try:
        built = lexical.blank(lexical.read(os.path.join(root, _HIR_BUILDER)))
    except (OSError, ValueError):
        built = ""
    produced = set()
    for u in _HIR_USE.finditer(built):
        if built[:u.start()].rstrip().endswith(_HIR_READ_OPS) or built[u.end():].lstrip().startswith(_HIR_READ_OPS):
            continue
        produced.add(u.group(1))
    for kind in kinds:
        if kind not in produced:
            fl.append(f"{_HIR_BUILDER}: `{kind}` is produced by no code of src/hir/build.npk -- it is never written, "
                      f"only compared or named in a comment if at all. A kind the parser never produces is a promise "
                      f"H-4 makes and the code does not keep: build it, or strike it from H-4 by a decision (RX-246).")
    boxes, said = _hir_boxes(root), []
    for half, where, verb in _HIR_HALVES:
        rows = boxes.get(half, [])
        if not rows:
            fl.append(f"meta/roadmap: no cycle's README holds a box for `check_hir_kinds_total`'s {half} half. A half "
                      f"no cycle owns is a deferral with no owner: give the cycle that writes {where}/ its box "
                      f"(H-4, RX-246).")
            said.append(f"the {half}'s half unowned")
            continue
        ticked = [r for r in rows if r[1]]
        if not ticked:
            said.append(f"the {half}'s half pending until cycle {rows[0][0]}")
            notes.append(f"the {half}'s half is pending until cycle {rows[0][0]} ticks its box, {rows[0][2]}.")
            continue
        names = set()
        for path in npk_files(root, where):
            names |= {u.group(1) for u in _HIR_USE.finditer(lexical.blank(_read(path)))}
        for kind in kinds:
            if kind not in names:
                fl.append(f"{where}: `{kind}` is {verb} by no code under {where}/, and {ticked[0][2]} ticks "
                          f"`check_hir_kinds_total`'s {half} half. Name every kind in the {half}'s code, or untick "
                          f"the box: the half is live from the tick (H-4, RX-246).")
        said.append(f"the {half}'s half live, {sum(1 for k in kinds if k in names)} {verb}")
    return Result("check_hir_kinds_total", "HIR.md H-4 (RX-246)",
                  f"{len(kinds)} kind(s) in HirKind, {sum(1 for k in kinds if k in produced)} produced by "
                  f"{_HIR_BUILDER}; " + ", ".join(said), fl, notes)


# --- check_specs_current --------------------------------------------------------------

_SPEC_LINK = re.compile(r'\[[^\]]*\]\(([^)]+\.md)(?:#[^)]*)?\)')
_SPEC_CITE = re.compile(r'`?(?:meta/specs/)?([A-Z_]+\.md)`?\s*§\s*([0-9]+[a-z]?)')


def check_specs_current(root):
    """REPORTS, NEVER FAILS (`0.0.3.md` §4).

    Two things: a relative markdown link under `meta/` that no longer resolves,
    and a `SPEC.md §N` citation whose section heading is not in that file.

    WHY IT ONLY REPORTS. A citation can be stale for a good reason in the middle
    of a cycle -- the section is being written in the same commit that cites it
    -- and a check that blocked the commit for that would be routinely bypassed
    with a flag, which is worse than one that is read. `check_refs.py` in the
    workbench is the one that fails; this is the one that notices drift the day
    it happens."""
    reports = []
    scanned = 0
    specs = {}
    specdir = os.path.join(root, "meta", "specs")
    if os.path.isdir(specdir):
        for n in sorted(os.listdir(specdir)):
            if n.endswith(".md"):
                specs[n] = open(os.path.join(specdir, n),
                                encoding="utf-8", errors="replace").read()

    heads = {}
    for name, text in specs.items():
        heads[name] = {m.group(1) for m in
                       re.finditer(r'^##+\s*([0-9]+[a-z]?)\b', text, re.M)}

    for dirpath, dirnames, names in os.walk(os.path.join(root, "meta")):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for n in sorted(names):
            if not n.endswith(".md"):
                continue
            p = os.path.join(dirpath, n)
            rel = os.path.relpath(p, root)
            scanned += 1
            text = open(p, encoding="utf-8", errors="replace").read()
            for ln, line in enumerate(text.split("\n"), 1):
                for m in _SPEC_LINK.finditer(line):
                    tgt = m.group(1)
                    if tgt.startswith(("http://", "https://")):
                        continue
                    if not os.path.exists(os.path.normpath(
                            os.path.join(os.path.dirname(p), tgt))):
                        reports.append(f"{rel}:{ln}: the link `{tgt}` does not resolve")
                for m in _SPEC_CITE.finditer(line):
                    fname, sec = m.group(1), m.group(2)
                    if fname not in heads:
                        continue
                    if sec not in heads[fname]:
                        reports.append(f"{rel}:{ln}: cites `{fname}` §{sec} and that "
                                       f"file has no such section")
    return Result("check_specs_current", "0.0.3.md §4 -- reports, does not fail",
                  f"{scanned} markdown file(s) under meta/, {len(specs)} spec(s)",
                  [], reports)




# --- check_dated_measurements ---------------------------------------------------------

# "at the pin", "at this pin", "at the current pin" -- a measurement dated to a  # check_dated_measurements: exempt
# name that RE-POINTS. Deliberately narrow: it does not match "the pinned
# compiler", "held to the pin", "the pin moves", or a phrase already carrying a
# commit, because a check with false positives gets switched off.
_UNDATED = re.compile(r'\bat (?:the|this|the current) pin\b', re.IGNORECASE)

# Where the class does NOT apply, and each exclusion has a reason rather than a
# convenience.
#   meta/roadmap/  -- execution records. They say what was measured WHEN THEY
#                     WERE WRITTEN and are superseded, never edited (W-28); a
#                     check that demanded they be rewritten would be a check
#                     against the record rule.
#   meta/audits/   -- another session's filed report, reproduced verbatim.
#   *TRANSCRIPT*   -- the same, for measurement transcripts.
#   harness/baseline/RX120.txt -- the narrative that states this very rule.
#   meta/DECISIONS.md -- a settled decision's TEXT IS NEVER REWRITTEN; it is
#                     superseded by a numbered decision that says why (this
#                     repository's first non-negotiable rule about its own
#                     documents). A check demanding edits there would be a check
#                     against that rule. Seven lines in it are in this class, and
#                     the remedy for a decision whose dating went stale is a
#                     SUPERSEDING decision, not a sed.
_UNDATED_SKIP_DIRS = ("meta/roadmap/", "meta/audits/")
_UNDATED_SKIP_NAMES = ("TRANSCRIPT.txt", "RX120.txt", "DECISIONS.md")

# DIRECTORIES PRUNED BY NAME, AND *BY NAME* IS THE WHOLE POINT -- RX-145.
#
# The walk used to prune `not d.startswith(".")`, which reads as "skip the
# machinery" and actually means "SKIP `.github/`". `.yml` is in `_UNDATED_EXTS`
# and the docstring's scope sentence ends "and the workflow", so the check
# declared a file class, named the file in prose, and then made the only
# directory it can live in unreachable. The cycle 0.0 second audit instrumented
# it: 115 files opened, **0 of them `.yml`**, `failures: []` -- while the
# check's own regex found two violations in `.github/workflows/ci.yml`.
#
# The tell was already in the tree: `_UNDATED_SKIP_DIRS` carried `.internal/`
# and `.git/`, which the leading-dot prune had already removed, so they were
# DEAD CODE -- and dead code in a skip list is evidence that the author expected
# the list to be doing the skipping. It is now doing it.
#
# `__pycache__` and `build` are not dotted and were always walked; they hold no
# tracked text file, so naming them here costs nothing and states the intent.
_UNDATED_PRUNE_DIRS = (".git", ".internal", "__pycache__", "build")

# A NESTED REPOSITORY IS NOT THIS TREE -- RX-147. CI checks the
# pinned compiler out at `.nitpick/`, INSIDE the workspace, and since RX-145
# this walk prunes by NAME -- so it walked the whole compiler: run 34047719942
# on `ab93eae` opened 1016 files and failed on the compiler's own roadmap.
# Invisible on a developer machine, where the compiler is a sibling and not a
# child. By SHAPE -- a directory holding a `.git` entry is another repository --
# and by NAME for `.nitpick`, so an export with no `.git` is caught too
# (`nitpick-time`'s TM-146, carried here by the board's shared finding 5).
_NESTED_NAMES = (".nitpick",)


def _nested_repo(parent, name):
    return name in _NESTED_NAMES or os.path.exists(os.path.join(parent, name, ".git"))

# One line may opt out by carrying this marker, which is greppable and has to be
# written on purpose. The only intended user is a line that QUOTES the forbidden
# phrase in order to forbid it.
_UNDATED_EXEMPT = "check_dated_measurements: exempt"

_UNDATED_EXTS = (".md", ".py", ".npk", ".txt", ".toml", ".yml", ".sh")


def check_dated_measurements(root):
    """A measurement is dated by a COMMIT or it is not dated -- RX-142.

    "The pin" is a name that re-points. A sentence saying a thing was measured
    "at the pin" (check_dated_measurements: exempt) becomes false the day the
    pin moves, WHILE NOBODY EDITS IT and
    with nothing lexically wrong to find: it is a true sentence about a
    different compiler. This repository has now met that twice.

    RX-120 is the expensive one. `check_no_syscalls`'s first layer "cannot see a
    syscall" was measured at `950bb1d`, recorded as a permanent property, and
    carried to four sibling repositories as current fact. At `3d15ac9` the
    compiler's D-262 trimmed the prelude and the layer CAN see one -- floor 2,
    syscaller 3, difference exactly `npk_sys6`. The claim reversed and no
    document moved.

    THE FIRST SWEEP CLOSED THE PHRASE AND NOT THE CLASS. Cycle 0.0.5 corrected
    the three sites saying the exact words "measured at the pin". The cycle 0.0  # check_dated_measurements: exempt
    audit then found **39 lines across 20 files** in the same class, spot-checked
    the two most load-bearing, and found both still TRUE -- so nothing was wrong
    that day, and the class was thirteen times larger than the sweep that was
    said to have closed it. A grep is a sweep; only a check is a rule.

    Records are out of scope by design -- see `_UNDATED_SKIP_DIRS`. What is IN
    scope is everything a reader takes as current: the specifications, the
    harness, `src/`, the probe headers, the manifest and the workflow."""
    fl, notes = [], []
    seen = 0
    by_ext = {}
    pruned = []
    for dirpath, dirnames, names in os.walk(root):
        # BY NAME, NEVER BY LEADING DOT (RX-145) -- AND NEVER INTO ANOTHER
        # REPOSITORY (RX-147), which is said out loud below.
        pruned += sorted(os.path.relpath(os.path.join(dirpath, d), root).replace(os.sep, "/")
                         for d in dirnames
                         if d not in _UNDATED_PRUNE_DIRS and _nested_repo(dirpath, d))
        dirnames[:] = [d for d in dirnames
                       if d not in _UNDATED_PRUNE_DIRS and not _nested_repo(dirpath, d)]
        for n in sorted(names):
            if not n.endswith(_UNDATED_EXTS):
                continue
            path = os.path.join(dirpath, n)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            if any(rel.startswith(d) for d in _UNDATED_SKIP_DIRS):
                continue
            if n in _UNDATED_SKIP_NAMES:
                continue
            try:
                text = open(path, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            seen += 1
            ext = os.path.splitext(n)[1]
            by_ext[ext] = by_ext.get(ext, 0) + 1
            for ln, line in enumerate(text.split("\n"), 1):
                if _UNDATED_EXEMPT in line:
                    continue
                m = _UNDATED.search(line)
                if m:
                    fl.append(f"{rel}:{ln}:{m.start() + 1}: `{m.group(0)}` dates a "
                              f"measurement to a name that RE-POINTS. Name the "
                              f"commit -- `at `3d15ac9`` -- so the sentence stays "
                              f"true or becomes checkably false when the pin moves. "
                              f"RX-142. (A line that quotes the phrase in order to "
                              f"forbid it says `{_UNDATED_EXEMPT}`.)")
    notes.append(f"records are out of scope: {', '.join(_UNDATED_SKIP_DIRS)} and "
                 f"{', '.join(_UNDATED_SKIP_NAMES)} say what was true when they were "
                 f"written and are superseded rather than edited (W-28).")
    # PER-EXTENSION DENOMINATORS, BECAUSE THAT IS WHAT WOULD HAVE CAUGHT RX-145.
    # This file's own docstring says a check finding nothing because it LOOKED
    # NOWHERE is indistinguishable in the output from one that found nothing
    # because there was nothing to find -- and then this check declared `.yml`
    # and opened zero of them for a whole subcycle while reporting a single
    # aggregate number that looked healthy. A class with a zero beside it is a
    # question a reader can ask; a class absorbed into a total is not.
    covered = ", ".join(f"{e} {by_ext.get(e, 0)}" for e in sorted(_UNDATED_EXTS))
    notes.append(f"opened by declared extension -- {covered}. A ZERO HERE IS A "
                 f"FINDING, not a clean bill: it means the class is declared and "
                 f"the walk reaches none of it (RX-145).")
    notes.insert(0, f"{len(pruned)} nested repositor{'y' if len(pruned) == 1 else 'ies'} "
                    f"pruned: {', '.join(pruned) or 'none'} -- another repository is not "
                    f"this tree (RX-147).")
    return Result("check_dated_measurements", "RX-142, RX-145",
                  f"{seen} text file(s) outside the records", fl, notes)


ALL = [check_layering, check_error_budget, check_constants_named,
       check_no_division, check_accessor_confinement,
       check_vec_elements_own_nothing, check_no_recursion, check_error_kinds_tested,
       check_hir_kinds_total, check_dated_measurements, check_specs_current]
REPORTING_ONLY = {"check_specs_current"}


def run_all(root, say):
    """Every live tree check, in order. Returns the failing ones.

    `check_no_syscalls` is NOT here: it is a BUILD STEP (B-2, P-11), it landed
    at 0.0.2, and it runs per program object in `build.py` where it can fail
    the build rather than report on it afterwards. Naming it here as well would
    put one check in two places and let the two drift."""
    say("")
    say("-- tree checks (P-16: every one runs on every full invocation) --")
    bad = []
    for fn in ALL:
        r = fn(root)
        mark = "ok  " if r.ok else "FAIL"
        if r.name in REPORTING_ONLY:
            mark = "note"
        say(f"  {mark}  {r.name}  [{r.rule}]  over {r.examined}")
        for n in r.notes:
            say(f"        {n}")
        for f in r.failures:
            say(f"  FAIL  {f}")
        if not r.ok and r.name not in REPORTING_ONLY:
            bad.append(r)
    say(f"      check_no_syscalls is not in this list ON PURPOSE: it is a BUILD "
        f"STEP (B-2, B-2a, P-11), it ran above per program object, and a check "
        f"living in two places is a check whose two copies drift.")
    return bad
