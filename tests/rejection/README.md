# `tests/rejection/` — refusals about **using this library**

Created at cycle 0.0.3. Declared as `[[test]] name = "rejection"`, stage
**`check`** — *"refused by the frontend with **exactly** the expected codes"*
(`../../meta/specs/BUILD.md` §3, rules B-6, B-7, B-7a).

## How this differs from `../probe/refused/`

Both directories hold files that must **not** compile, and the distinction is
the subject, not the mechanism:

| | Subject | Example |
|---|---|---|
| `tests/probe/refused/` | **the language** — what Nitpick will not let anyone write | `for … in` over a struct holding a borrow is `NITPICK-BORROW-009` (`probe12b`) |
| `tests/rejection/` | **this library's contract** — what a consumer can get wrong | a `failsafe` that does not name a system arm |

A probe's refusal is a fact about the compiler. A rejection fixture's refusal is
a promise `nregex` makes to the programs that import it, and it is the only kind
of test that can hold one.

## Why these two, and not the one you would write first

- **`failsafe_missing_system_arm.npk`** — `NITPICK-REACH-002`. `(*)` discharges
  exhaustiveness and **nothing else**; the diagnostic says so in as many words:
  *"`(*)` counts for nothing here"*.
- **`failsafe_not_exhaustive.npk`** — `NITPICK-PICK-003`. The `(*)` is missing
  and every named arm is present. Two rules, two codes, and **neither discharges
  the other** — which is what a consumer gets wrong, because "I added a
  wildcard" reads like "I am covered".

**The obvious third fixture does not exist, and the reason is measured.** A
consumer that omits the `(ERegexPattern)` arm **still compiles**: nothing in it
can raise one while the public surface has no callable entry point, so
REACH-002 does not demand the arm yet. That was control **E4** at cycle 0.0.1
(`../conformance/TRANSCRIPT.txt`). The day `regex_compile` exists, it changes,
and that is when the fixture is worth writing.

## The seal's five — cycle 0.0.4c

Since 0.0.4c `core`'s containers carry the compiler's field qualifiers
(`../../meta/specs/SAFETY.md` S-24a and S-23; `../../meta/DECISIONS.md`
RX-153): `Vec.items` is `hidden`, and every other field of `Vec`, `Bytes` and
`SparseSet` is `sealed`. That is a promise to the programs importing `core`, so
its instruments live here, one code each, at a measured position:

- **`vec_count_write.npk`** — `NITPICK-TYPE-079`. A count written from outside
  is the defect class the cycle shipped (BL-3's `count == -1`).
- **`vec_items_read.npk`** — `NITPICK-TYPE-080`. A consumer's `v.items[i]` is
  the unchecked index RX-111 found; `hidden` refuses even the read.
- **`bytes_len_write.npk`** — `NITPICK-TYPE-079`. `len` is the only bound
  `bytes_get`/`bytes_set` check.
- **`sparseset_count_write.npk`** — `NITPICK-TYPE-079`. `count` decides which
  stale entries are members; raised from outside, they come back.
- **`sparseset_dense_address.npk`** — `NITPICK-TYPE-079`. The ADDRESS of a
  sealed field is a write form, whatever the callee does with it.

## The copy that is already refused — the cycle 0.0 close's fourth triage

- **`bytes_copy.npk`** — `NITPICK-TYPE-046`. `Bytes` holds a `buffer`, which owns
  its body, so the compiler makes the whole struct move-only and a consumer's
  `Bytes:c = b;` is refused. It is the control for the board's question 9, which
  the author decided on 2026-09-25: `Vec` becomes MOVE-ONLY BY CONSTRUCTION at
  0.0.4d, before cycle 0.0 closes. Today a `Vec` copy compiles and aliases its
  block (`../unit/vec_alias_*.npk`, `../unit/sparseset_alias_*.npk`); on that day
  those become fixtures here, refused the way this one is (RX-160).

## The copies refused, and the write through `buf` — cycle 0.0.4d

Since 0.0.4d `Vec` is move-only by construction (`../../meta/specs/SAFETY.md`
S-23b; `../../meta/DECISIONS.md` RX-161): its last field is a zero-length array of
an owning type, so the compiler treats every `Vec` — and every struct holding
one — as an owner, and a copy of one is `NITPICK-TYPE-046`. The five shapes the
fourth cycle-0.0 audit measured through a copy were units under `../unit/` until
then, each asserting the wrong answer the copy gave; they are refusals here now,
under the same names:

- **`vec_alias_double_free.npk`** — a `Vec` and its copy both freed: a double free, 95.
- **`vec_alias_read_after_free.npk`** — a read through the copy after the free returned the poison.
- **`vec_alias_struct_copy.npk`** — `COMPILE.md` C-1's `Program` in miniature, copied; the copy read the poison.
- **`sparseset_alias_double_free.npk`** — a `SparseSet` and its copy both freed: 95.
- **`sparseset_alias_read_after_free.npk`** — through the copy a member read ABSENT while the count said one.

And two `SparseSet` fields swapped through a pointer (RX-254, 2026-12-16):

- **`sparseset_field_swap_refused.npk`** — `NITPICK-TYPE-104` at both moves through the pointer, `84f79d41`; `c9baa9e` compiled it.

And `buf` is `hidden` (RX-163):

- **`bytes_buf_ptr_write.npk`** — `NITPICK-TYPE-080`. A consumer's
  `b.buf.ptr[0i64] = 65u8;` wrote into the body through the sealed field until 0.0.4d.
  *(2026-12-16, cycle 0.3.0a — RX-256: inside the module, at `84f79d41`, a write through a header's `.ptr[i]` is
  `NITPICK-TYPE-106`, its spelling `x[i]`; and a header's `.ptr` handed to a builtin with a count that is not its own `.len` is
  `NITPICK-BORROW-011`, spelt `=>! wild uint8->` under a check — `SAFETY.md` S-26. This fixture's refusal is the sealed
  field's, and is not either.)*

**Each is a test of the marker or the qualifier and not of its file, and the
controls say so** (`../../meta/roadmap/done/0.0/0.0.4d.md` step 5): against the tree
before 0.0.4d all six compile cleanly, and the five copies compile cleanly again
with the marker's element made `int64`, which owns nothing. `../unit/vec_moves.npk`
and `../unit/sparseset_alias_swap.npk` are the positive twins — the moves, loans
and element-by-element copy a move-only `Vec` still allows, and the Pike VM's swap
spelled with `move(...)`.

**What this does not close is a LOAN.** A by-value parameter is lent, not copied,
so it compiles for a move-only `Vec`, and a callee that writes through its address
still frees or grows its caller's block — a compiler defect, pinned in `../unit/`
(`vec_alias_param_free`, `vec_alias_param_grow`, `sparseset_alias_param_free`,
`bytes_alias_param_grow`) and by `../probe/probe17_lent_field_drop.npk`, and raised
(RX-162). The day the compiler holds a loan read-only, those move here.
*(That day was cycle 0.0.4e's re-pin to `c970483` — the section below.)*

**Each is a test of the seal and not of its own file, and both halves are
measured.** Against the tree before 0.0.4c's declarations all five compile
cleanly (`../../meta/roadmap/done/0.0/0.0.4c.md` step 4, the control), and
`../unit/sealed_reads.npk` makes every READ a consumer is entitled to and runs —
without it, the five would also pass a compiler that refused every access to
these fields. **What the seal does not close** is stated in S-23: a write
THROUGH `b.buf.ptr` still compiles from a consumer, and so does a whole-`Vec`
copy. *(Both closed at 0.0.4d — RX-163 and RX-161, the section above.)*

## The loan and the generic pass-out refused, and `vec_get` at an owner — cycle 0.0.4e

Since cycle 0.0.4e the pin is compiler `c970483`, which holds a LOAN read-only
(DEF-102, `NITPICK-TYPE-085`) and asks `NITPICK-TYPE-047` of a lent `T` in a generic
body (DEF-104) — `../../meta/DECISIONS.md` RX-169. The six files that pinned what a
loan still reached were units under `../unit/` until then, PINNED, NOT ENDORSED;
they are refusals here now, under the same names, each refused exactly its code at
the `@` or the `pass`:

- **`vec_alias_param_free.npk`**, **`vec_alias_param_grow.npk`** — a callee freeing or
  growing its caller's `Vec` through `@v`: `NITPICK-TYPE-085`.
- **`sparseset_alias_param_free.npk`** — the same for a `SparseSet`: `NITPICK-TYPE-085`.
- **`bytes_alias_param_grow.npk`** — a callee growing a lent `Bytes`, whose field
  overwrite dropped the caller's body: `NITPICK-TYPE-085`.
- **`vec_alias_for_binding_free.npk`** — a `for` binding freed through:
  `NITPICK-TYPE-085` at `@x`.
- **`vec_alias_generic_passout.npk`** — a generic identity handing back its lent
  `T`: `NITPICK-TYPE-047` at the `pass`.

Two of them name their free's `T` — `vec_free::<int64>(@v)` — because written
`vec_free(@v)` the refused argument leaves `T` nothing to be inferred from, and the
compiler adds `NITPICK-TYPE-022` at the same call: a code about the cascade, which
B-7's equality would make part of what the file asserts. Their language twin,
`../probe/refused/probe17_lent_field_drop.npk`, moved with them.

And `vec_get` takes `T: Copy` (RX-177; `T: Pod` from RX-168):

- **`vec_owning_get_moves_out.npk`** — `vec_get` at `Vec<string>`: `NITPICK-TYPE-017`.
  Through `c3bdae2` it moved the element out of its slot; the name is kept so RX-155
  still finds it.
  *(Since cycle 0.1.1b, 2026-09-28 — RX-188: `Vec` is `Vec<T: Copy>`, and the file pins
  the refusal at every verb — the type and thirteen calls, fourteen sites, each
  diagnostic naming its verb.)*

**Each refusal is shown to be the pin's or the bound's**
(`../../meta/roadmap/done/0.0/0.0.4e.md` step 6): the six loan and pass-out files and probe
17 still compile and run at `c3bdae2`, each with the exit it asserted as a unit; and
`vec_owning_get_moves_out` compiles and runs against the tree before 0.0.4e.
*(Its body since cycle 0.1.1b reports one site against the tree before 0.1.1b —
`vec_get`'s — so the other thirteen are the type's bound, RX-188.)*
`../unit/loan_spellings.npk` is the positive twin: a callee that frees takes `move`,
one that grows takes a pointer, a loop reads its binding, a generic takes `move T` —
and all of it runs.

## The syntax layer's three — cycle 0.1.0

Each pins a guarantee the compiler now holds for `src/syntax/`, and each compiles
with the one qualifier it tests deleted (`meta/roadmap/done/0.1/0.1.0.md`'s controls):

- **`pattern_error_literal.npk`** — a `PatternError` literal outside
  `src/syntax/pattern_error.npk`: `NITPICK-TYPE-079`, once per sealed field. So
  `pattern_error(…)`, which takes an offset and refuses a negative one, is the
  only way to build an error (RX-172).
  *(2026-10-09, cycle 0.2.1a — RX-231: once for the literal since compiler `7e91730`, the compiler's DEF-165.)*
- **`cursor_pos_write.npk`** — a write of a `Cursor`'s `pos`: `NITPICK-TYPE-079`.
  So nothing outside `cursor.npk` moves a cursor, and the parser's one byte of
  lookahead is the compiler's rule (RX-173).
- **`ast_nodes_read.npk`** — a read of `Ast.nodes`: `NITPICK-TYPE-080`. So every
  access to the arena goes through `ast_get`, `ast_set` and `ast_push` (RX-174).
  It reads `.count` rather than an element, so the `TYPE-022` cascade the
  compiler adds at a generic call — gone at its next landing — cannot join its
  code set.

## The HIR's one — cycle 0.2.0

- **`hir_nodes_read.npk`** — a read of `Hir.nodes`: `NITPICK-TYPE-080`. So every
  access to the arena goes through `hir_get`, `hir_set` and `hir_push`, and the
  accessor pair underneath them is the only bounds check (RX-223). It reads
  `.count`, as `ast_nodes_read.npk` does and for its reason, and it compiles with
  `hidden` replaced by `sealed` on `nodes` (`meta/roadmap/done/0.2/0.2.0.md`'s control).

## Why they are the standing instance of rule B-7

All twenty-five import `src/` by a **relative** path — the two `failsafe_*` fixtures
`../../src/lib.npk`, nineteen the `../../src/core/` modules they test, three
`../../src/syntax/syntax.npk` and one `../../src/hir/hir.npk` (*"all seven" went stale
when the fourth triage added `bytes_copy.npk`; corrected at 0.0.4d; "fourteen" and
"twelve" at 0.0.4e; "twenty-one" at 0.1.0; "twenty-four" at 0.2.0*) —
because every import here is relative until O-G3 closes (B-15). If any path is
typo'd or the file moves, `npkc` exits **1** with `NITPICK-RESOLVE-005` — a genuine refusal, and
these tests want a refusal. Under a *subset* rule they would pass, having
refused the **path** rather than the thing under test, and nothing anywhere
would report it.

**Code-set equality (B-7, D-237) is the single thing that closes that hole**, and
the harness names `RESOLVE-005` specially when it fires so the reader is not left
guessing. `harness/selfcheck.py` case 3a constructs the mistyped-path version on
every run and requires the harness to catch it.

## Writing another

- **Name every code you expect**, and only those. A `check` test that names no
  code asserts nothing (B-7a): exit 1 alone cannot tell "refused for the reason
  this test is about" from "the file was not there". **And name a code once per
  site it is reported at** — one `expect-error` line, each with its
  `expect-error-at`, per site (B-7b, RX-178, the compiler's D-332):
  `pattern_error_literal.npk` names `NITPICK-TYPE-079` four times.
  *(Once since cycle 0.2.1a, RX-231: at compiler `7e91730` a literal writing several `sealed` fields is one
  report, the compiler's DEF-165 — the count is the compiler's sites, whatever they are.)*
- **`// expect-error-at: L:C` is worth pinning** — it separates "refused with
  this code" from "refused with this code *at the failsafe*". It is also
  brittle: adding a line above the span moves it, and the first two fixtures
  here had their line numbers corrected by measurement rather than by counting;
  the seal's five were pinned by measurement from the start
  (`../../meta/roadmap/done/0.0/0.0.4c.md` step 3).
- **Measure, never predict.** Run
  `$NPKC tests/rejection/<file>.npk -o /dev/null` and read the span it prints.
- **Assert the specific exit integer.** `npkc` exit **2** is not a refusal — the
  driver could not proceed and judged nothing, silently, with an empty stderr.
  The harness says so by name; a test that treated `!= 0` as a refusal would
  pass on a broken command line.
- **`main` takes ONE parameter: `func:main = int32(cstring[]:_~argv)`.** The
  compiler's D-089 §4 fixes it, and its 1.6.0 step 3c refuses any other `main`
  `NITPICK-TYPE-083` (its DEF-96) — landed at `d156c4f`, in our pin since
  `c970483` — a code beside the one the fixture names, which B-7's
  equality would fail. The two `failsafe_*` fixtures declared
  `int32(int32:argc, cstring[]:argv)` until cycle 0.0.4c; `npkc` accepted it
  without a word through `c3bdae2`.
