#!/usr/bin/env python3
"""0.3.0a step 2x -- the five mends of PD-198 (A), RULED by management_167 (Addendum E).
python3 -I -B step2x.py REPO     (writes under REPO's working tree only; reads s26.md beside itself)

  a. src/core/bytes.npk: the four BORROW-011 sites take `=>! wild uint8->`, each DIRECTLY under its own check, one
     line, the OutOfBounds trap through vec_oob (PD-200); the crossing inline as the builtin's argument.
  b. src/syntax/parse.npk: parse_run drops `pat` and reads p.c.src (BORROW-015, a re-spelling inside D-325).
  c. tests/unit/bytes_check_*.npk: three units drive each check's failing branch through a Mirror struct (PD-201).
  d. meta/specs/SAFETY.md: S-26, the rule and its three rows.
Every edit is anchored on the exact text it replaces and asserts one match."""
import os
import re
import sys

REPO = sys.argv[1].rstrip('/')
HERE = os.path.dirname(os.path.abspath(__file__))


def rd(p):
    return open(REPO + '/' + p, encoding='utf-8').read()


def wr(p, s):
    open(REPO + '/' + p, 'w', encoding='utf-8').write(s)


def sub1(p, a, b):
    s = rd(p)
    if s.count(a) != 1:
        sys.exit("step2x: %s: anchor matched %d times, wanted 1: %r" % (p, s.count(a), a[:70]))
    wr(p, s.replace(a, b))


B = 'src/core/bytes.npk'
# (a) site 1 and 2: bytes_reserve's mcpy -- both headers it reads, `b.buf` and `bigger`
sub1(B, """    if (b.len > 0i64) {
        discard(mcpy(bigger.ptr, b.buf.ptr, b.len));
    }""", """    if (b.len > 0i64) {
        // PD-198 (a1) -- the count `b.len` against BOTH headers `mcpy` reads, `b.buf` and `bigger`, and the
        // crossings (D-223) inline below it; fails closed through `vec_oob`'s `OutOfBounds`. `SAFETY.md` S-26.
        if ((b.len > b.buf.len) || (b.len > bigger.len)) { drop vec_oob(b.len); }
        discard(mcpy(bigger.ptr =>! wild uint8->, b.buf.ptr =>! wild uint8->, b.len));
    }""")
# (a) site 3: bytes_extend's mcpy -- the offset not below the header's start, the end not past its end
sub1(B, """    drop bytes_reserve(b, src.len);
    discard(mcpy(#ptr_add<uint8>(b.buf.ptr, b.len), src.ptr, src.len));""", """    drop bytes_reserve(b, src.len);
    // PD-198 (a1) -- the room `mcpy` writes into: the offset `b.len` is not below the header's start and
    // `b.len + src.len` is not past its end, against `b.buf`'s header, DIRECTLY above the crossing (the reserve
    // above is a call and sits above the check, not between); `src.ptr` is the slice's own header with its
    // own `.len`. Fails closed through `OutOfBounds`. `SAFETY.md` S-26.
    if ((b.len < 0i64) || (b.len + src.len > b.buf.len)) { drop vec_oob(src.len); }
    discard(mcpy(#ptr_add<uint8>(b.buf.ptr =>! wild uint8->, b.len), src.ptr, src.len));""")
# (a) site 4: bytes_copy_string's string_from_bytes -- the one header it reads
sub1(B, """    pass string_concat("", string_from_bytes(b.buf.ptr, b.len));""",
     """    // PD-198 (a1) -- the count `b.len` against the one header `string_from_bytes` reads, `b.buf`; `SAFETY.md` S-26.
    // (A count below zero is the builtin's own trap, `OutOfBounds`, measured with this line absent.)
    if (b.len > b.buf.len) { drop vec_oob(b.len); }
    pass string_concat("", string_from_bytes(b.buf.ptr =>! wild uint8->, b.len));""")

# (b) parse_run: no `pat` parameter; its body reads p.c.src; no line added or removed
P = 'src/syntax/parse.npk'
L = rd(P).split('\n')
i0 = next(i for i, x in enumerate(L) if x.startswith("func:parse_run = PatternError?(fixed uint8[]:pat, Ast->:out, Parser->:p) never fails {"))
i1 = next(i for i in range(i0, len(L)) if L[i] == "};")
body = [re.sub(r'\bpat\b', 'p.c.src', x) for x in L[i0:i1 + 1]]
body[0] = body[0].replace("(fixed uint8[]:p.c.src, Ast->:out, Parser->:p)", "(Ast->:out, Parser->:p)")
L[i0:i1 + 1] = body
wr(P, '\n'.join(L))
sub1(P, "raw parse_run(pat, out, @p)", "raw parse_run(out, @p)")

# (c) the three units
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


def unit(name, what, site, setup, call, control):
    wr('tests/unit/' + name + '.npk', '''// expect-exit: 94
//
// `Bytes` -- THE CHECK DIRECTLY ABOVE A `wild` CROSSING FAILS CLOSED: %(what)s
//
// PD-198, `SAFETY.md` S-26: `src/core/bytes.npk`'s %(site)s crosses `b.buf.ptr` with `=>! wild uint8->`
// (D-223, D-019) and asserts the count is inside the header's body; the check just above it is what makes
// the assertion true, and it traps `OutOfBounds` (94, this file's arm) where it fails. A count outside a
// header cannot be reached through `bytes.npk`'s own verbs (`len` is `sealed`, `buf` `hidden`), so this
// file reaches it the way a fault would: `Mirror` is `Bytes`' two fields in their order, `(@b) =>! wild
// Mirror->` is the one crossing, and the write through it is the corruption. 47 and 48 say the mirror
// is `Bytes`' layout at `84f79d41` (a drift would make the write land elsewhere and the file pass for the
// wrong reason); 49 says the control -- the same call, uncorrupted -- returned. One case per file: a
// trapping call cannot be followed by an assertion in the same program.
mod:%(name)s;

use "../../src/core/bytes.npk".*;

struct:Mirror = {
    buffer:buf;
    int64:len;
};

func:main = int32(cstring[]:argv) {
    Bytes:b = raw bytes_init(8i64);
    drop bytes_push(@b, 65u8);
    drop bytes_push(@b, 66u8);
    wild Mirror->:m = (@b) =>! wild Mirror->;
    if (m.len != (raw bytes_len(@b))) { exit 47i32; }
    if (m.buf.len != (raw bytes_capacity(@b))) { exit 48i32; }
%(control)s
%(setup)s
%(call)s
    exit 50i32;                     // unreachable while the check exists
};
''' % dict(name=name, what=what, site=site, setup=setup, call=call, control=control) + FAILSAFE)


unit('bytes_check_reserve_past_header',
     "`bytes_reserve`'s `mcpy`, a count past the old header.",
     "`bytes_reserve` (the `mcpy` of its growth)",
     "    m.len = (raw bytes_capacity(@b)) + 1i64;     // one past the body",
     "    drop bytes_reserve(@b, 100i64);              // grows, then copies `b.len` bytes: the check traps here",
     "    drop bytes_reserve(@b, 100i64);\n    if ((raw bytes_len(@b)) != 2i64) { exit 49i32; }")
unit('bytes_check_extend_negative_offset',
     "`bytes_extend`'s `mcpy`, an offset below the header's start.",
     "`bytes_extend` (its `mcpy`, offset `b.len`)",
     "    m.len = 0i64 - 1i64;                         // below the body's first byte",
     "    drop bytes_extend(@b, string_bytes(\"xy\"));   // reserve passes (-1 + 2 fits), then the check traps",
     "    drop bytes_extend(@b, string_bytes(\"xy\"));\n    if ((raw bytes_len(@b)) != 4i64) { exit 49i32; }")
unit('bytes_check_copy_string_past_header',
     "`bytes_copy_string`'s `string_from_bytes`, a count past the header's end.",
     "`bytes_copy_string` (its `string_from_bytes`)",
     "    m.len = (raw bytes_capacity(@b)) + 1i64;     // one past the body",
     "    discard(raw bytes_copy_string(@b));          // the check traps here",
     "    discard(raw bytes_copy_string(@b));\n    if ((raw bytes_len(@b)) != 2i64) { exit 49i32; }")

# (d) SAFETY.md S-26, before section 5
S = 'meta/specs/SAFETY.md'
s = rd(S)
anchor = "---\n\n## 5. Bounds"
if s.count(anchor) != 1:
    sys.exit("step2x: %s: section 5 anchor matched %d times" % (S, s.count(anchor)))
wr(S, s.replace(anchor, open(HERE + '/s26.md', encoding='utf-8').read() + "\n" + anchor))
print("step2x: applied")
