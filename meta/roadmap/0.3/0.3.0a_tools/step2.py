#!/usr/bin/env python3
"""0.3.0a step 2 -- the pin moves.  python3 -I -B step2.py REPO   (writes under REPO's working tree only)

Every edit is anchored on the exact text it replaces and asserts it matched ONCE; a mismatch stops with the
anchor named.  PD-191 (bytes.npk's two writes), PD-194 (probe12b re-baselined), PD-195 (vec_owning_get_moves_out),
PD-196 (A) (sparseset_alias_swap's shape 2 moved to a rejection fixture, with the specification corrected in the
same commit, RX-002).  rx120.sh's pin.  Written by the planner; run by the step-2 worker."""
import re
import sys

REPO = sys.argv[1].rstrip('/')


def rd(p):
    return open(REPO + '/' + p, encoding='utf-8').read()


def wr(p, s):
    open(REPO + '/' + p, 'w', encoding='utf-8').write(s)


def sub1(p, a, b):
    s = rd(p)
    if s.count(a) != 1:
        sys.exit("step2: %s: anchor matched %d times, wanted 1: %r" % (p, s.count(a), a[:70]))
    wr(p, s.replace(a, b))


# ---- PD-191: bytes.npk's two writes, in place, no line added (the check and crossing edits are step 2x's)
sub1('src/core/bytes.npk', "    b.buf.ptr[i] = x;\n", "    b.buf[i] = x;\n")
sub1('src/core/bytes.npk', "    b.buf.ptr[b.len] = x;\n", "    b.buf[b.len] = x;\n")

# ---- rx120.sh's pin
sub1('harness/baseline/rx120.sh', "PIN=c9baa9e    # 7e91730 until cycle 0.2.5a",
     "PIN=84f79d41    # c9baa9e until cycle 0.3.0a (the same 5, 6 and {npk_sys6} at both, measured); 7e91730 until cycle 0.2.5a")

# ---- PD-194: probe12b re-baselined under rule 177
P12 = 'tests/probe/refused/probe12b_for_over_borrow_refused.npk'
sub1(P12, "// expect-error: NITPICK-BORROW-009\n", "// expect-error: NITPICK-TYPE-117\n")
sub1(P12, "// argument evaporates. The explicit `next` form in `probe12` is the driver.\n",
     "// argument evaporates. The explicit `next` form in `probe12` is the driver.\n"
     "//\n"
     "// *(2026-12-16, cycle 0.3.0a -- PD-194, rule 177: RE-BASELINED, NOT RE-SPELT. At compiler `84f79d41` the\n"
     "// head of this `for` is refused first, `NITPICK-TYPE-117`: \"`Matches` is an `Iterator`, and a\n"
     "// `for` walks only a range, a slice or an array (D-377)\" -- a `for` over ANY `Iterator` -- so this file\n"
     "// no longer reaches the `NITPICK-BORROW-009` quoted above, which stays as `950bb1d` said it. The claim\n"
     "// the file holds is unchanged and stronger: no `for` drives this library's `Matches`, whatever it\n"
     "// borrows, and `probe12`'s explicit `next` is the driver. What it no longer separates is a\n"
     "// borrow-holding `Matches` from any other `Iterator`. BORROW-009 is reachable at `84f79d41` by its own\n"
     "// faces, none of them a `for` head.)*\n")

# ---- PD-195: vec_owning_get_moves_out names its five TYPE-107
VO = 'tests/rejection/vec_owning_get_moves_out.npk'
pairs = "".join("// expect-error: NITPICK-TYPE-107\n// expect-error-at: %s\n" % x
                for x in ("57:20", "60:31", "61:30", "62:20", "63:25"))
note = ("\n// *(2026-12-16, cycle 0.3.0a -- PD-195: at compiler `84f79d41` five of the thirteen verbs report a second\n"
        "// code at their call, `NITPICK-TYPE-107` -- \"this generic hands a value of wild provenance to a slot of\n"
        "// a type parameter's type\" -- so the header names it once per site, as B-7b has it. The `TYPE-017`\n"
        "// sites are unchanged; this note stands below the body, so it moves no site.)*\n")
s = rd(VO)
marker = "// expect-error-at: 66:18\n"
if s.count(marker) != 1:
    sys.exit("step2: %s: marker matched %d times" % (VO, s.count(marker)))
s = s.replace(marker, marker + pairs, 1).rstrip('\n') + '\n' + note
DELTA = 10   # the five pairs add ten lines above the body; the note is below it
s = re.sub(r"(?m)^// expect-error-at: (\d+):(\d+)$",
           lambda m: "// expect-error-at: %d:%d" % (int(m.group(1)) + DELTA, int(m.group(2))), s)
wr(VO, s)

# ---- PD-196 (A): shape 2 leaves the unit and becomes a rejection fixture
U = 'tests/unit/sparseset_alias_swap.npk'
s = rd(U)
a, b = s.index("struct:Cache"), s.index("func:main")
s = s[:a] + s[b:]
for x, y in [
    ("    if ((raw flips(1000i64)) != 1000i64) { exit 24i32; }\n", ""),
    ("""//   2. two FIELDS of a struct reached through a pointer -- the `Cache` shape
//      (`ENGINES.md` R-10) -- flipped a thousand times, with a clear and an
//      insert before each flip.
//
// Each block is freed exactly once, at the end, so `exit 0` also says no `wild`
// block leaked. 21-23: shape 1 answered a membership wrongly; 24: shape 2 found
// a member missing after a flip.""",
     """//   2. two FIELDS of a struct reached through a pointer -- the `Cache` shape
//      (`ENGINES.md` R-10) -- flipped a thousand times.
//
// *(2026-12-16, cycle 0.3.0a -- PD-196, ruled (A) by top_14: THIS UNIT HOLDS SHAPE 1 ONLY. At compiler
// `84f79d41` shape 2 is `NITPICK-TYPE-104` at both moves through the pointer (D-065, DEF-416), and no
// re-spelling is accepted; it is `tests/rejection/sparseset_field_swap_refused.npk`, and the question
// of how the Pike VM holds two sets is `meta/OPEN_QUESTIONS.md` O-E1, handed to 0.7.0.)*
//
// Each block is freed exactly once, at the end, so `exit 0` also says no `wild`
// block leaked. 21-23: shape 1 answered a membership wrongly. (24 was shape 2's.)"""),
]:
    if s.count(x) != 1:
        sys.exit("step2: %s: anchor matched %d times: %r" % (U, s.count(x), x[:60]))
    s = s.replace(x, y)
wr(U, s)

FAILSAFE = '''
func:failsafe = int32(Error:e) {
    pick (e) {
        (HeapBadRequest)    { exit 91i32; },
        (HeapOom)           { exit 92i32; },
        (IntOverflow)       { exit 93i32; },
        (OutOfBounds)       { exit 94i32; },
        (Unreachable)       { exit 95i32; },
        (WildLeak)          { exit 96i32; },
        (StackExhausted)    { exit 106i32; },
        (MachineFault)      { exit 107i32; },
        (DecreasesViolated) { exit 108i32; },
        (LimitViolated)     { exit 109i32; },
        (*)                 { exit 99i32; }
    }
    exit 9i32;
};
'''
wr('tests/rejection/sparseset_field_swap_refused.npk', '''// expect-error: NITPICK-TYPE-104
// expect-error-at: 22:25
// expect-error: NITPICK-TYPE-104
// expect-error-at: 23:19
//
// SHAPE 2 OF `tests/unit/sparseset_alias_swap.npk`, REFUSED: TWO `SparseSet` FIELDS SWAPPED BY THREE
// `move`s THROUGH A POINTER -- the `Cache` shape `ENGINES.md` R-10 draws. At compiler `84f79d41`
// `move` takes an owning place and a place through a plain pointer stands nearest storage whose owner
// is not this frame (D-065, DEF-416): `NITPICK-TYPE-104` at the second and third `move`. Three other
// spellings are `NITPICK-MOVE-001` (`meta/roadmap/0.3/0.3.0a.md` section 1.5). RULED (A), PD-196.
// OPEN QUESTION for 0.7.0: how the engine holds two sets -- `meta/OPEN_QUESTIONS.md` O-E1.
mod:sparseset_field_swap_refused;

use "../../src/core/sparseset.npk".*;

struct:Cache = {
    SparseSet:cur;
    SparseSet:nxt;
};

func:flip = NIL(Cache->:c) never fails {
    SparseSet:t = move(c.cur);
    c.cur = move(c.nxt);
    c.nxt = move(t);
    pass NIL;
};

func:main = int32(cstring[]:_~argv) {
    Cache:c = Cache{ cur: raw sset_init(8i64), nxt: raw sset_init(8i64) };
    drop flip(@c);
    drop sset_free(@c.cur);
    drop sset_free(@c.nxt);
    exit 0i32;
};
''' + FAILSAFE)

# ---- the specification, corrected by the same decision (RX-002)
sub1('meta/specs/SAFETY.md',
     "| two `SparseSet`s swapped: three `move`s, of locals or of fields through a pointer | compiles and runs — `../../tests/unit/sparseset_alias_swap.npk`; `ENGINES.md` R-5 |",
     "| two `SparseSet`s swapped: three `move`s, of locals or of fields through a pointer | of **locals**: compiles and runs — `../../tests/unit/sparseset_alias_swap.npk`; `ENGINES.md` R-5. Of **fields through a pointer**: `NITPICK-TYPE-104` at `84f79d41` (D-065, DEF-416) — `../../tests/rejection/sparseset_field_swap_refused.npk`; *(2026-12-16, cycle 0.3.0a, PD-196: the row said \"compiles and runs\" of both shapes, true at `c9baa9e`)* |")
sub1('meta/specs/ENGINES.md', "nothing; subcycle 0.7.0 chooses between them.)*",
     "nothing; subcycle 0.7.0 chooses between them.)*\n"
     "*(2026-12-16, cycle 0.3.0a — PD-196: **the second spelling, two fields of the `Cache` through a pointer, is `NITPICK-TYPE-104` at `84f79d41`** "
     "(`../../tests/rejection/sparseset_field_swap_refused.npk`) and three re-spellings are `NITPICK-MOVE-001`; only the three-locals shape compiles "
     "(`sparseset_alias_swap.npk`). A `SparseSet[2]` indexed by a flipping `int64` compiled and exited 0 in a scratch run at `84f79d41`, which is a lead and "
     "not a unit. How the Pike VM holds two sets, and what R-10's `Cache` is, is `../OPEN_QUESTIONS.md` O-E1.)*")
sub1('meta/OPEN_QUESTIONS.md', "- **O-A1 — whether `Matches` implements",
     "- **O-E1 — how the Pike VM holds its two `SparseSet`s, since two fields swapped through a pointer is refused (PD-196, 2026-12-16).** "
     "`ENGINES.md` R-5 and R-10 draw a `Cache` whose `cur` and `nxt` are flipped by three `move`s through a pointer; at `84f79d41` that is "
     "`NITPICK-TYPE-104` (`tests/rejection/sparseset_field_swap_refused.npk`), and the by-value, `pass Cache{…}` and `swap2(move, move)` re-spellings are "
     "`NITPICK-MOVE-001`. **Decided by 0.7.0**, which should measure first: a `SparseSet[2]` and a flipping index (compiled and exited 0 once in scratch at "
     "`84f79d41`), a `Cache` of locals, or the compiler's wording on a swap of owners through a pointer. Recommendation: the array. "
     "*Open because it is a design choice of the engine cycle, not data.*\n"
     "- **O-A1 — whether `Matches` implements")
sub1('tests/rejection/README.md', "And `buf` is `hidden` (RX-163):",
     "And two `SparseSet` fields swapped through a pointer (PD-196, 2026-12-16):\n\n"
     "- **`sparseset_field_swap_refused.npk`** — `NITPICK-TYPE-104` at both moves through the pointer, `84f79d41`; `c9baa9e` compiled it.\n\n"
     "And `buf` is `hidden` (RX-163):")
print("step2: applied")
