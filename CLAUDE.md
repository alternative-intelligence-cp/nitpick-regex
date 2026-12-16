# CLAUDE.md

Guidance for Claude Code sessions working in this repository.

## What this is

`nregex` — a regular-expression library for **Nitpick**, the safety-critical
systems language at `../../nitpick`. **Status: cycle 0.1, the pattern parser, CLOSED on 2026-10-08 — its
audit ACCEPTED it once C1 was fixed, and it is archived in `meta/roadmap/done/0.1/`; cycle 0.2, the HIR, CLOSED on
2026-10-20 — its close triaged the documents audit's RA-9 … RA-13 and every item carried to it, and it is archived in
`meta/roadmap/done/0.2/` — and its 0.2.0, the arena, is done — `src/hir/` holds the HIR as a flat arena of nine kinds of node that own nothing,
built and read through accessors that check every index, and as one line of text read back byte for byte, and
`src/unicode/` holds `ClassRange` (RX-222 … RX-225, `meta/roadmap/done/0.2/0.2.0.md`); and its 0.2.1, the desugaring, is
done — `hir_build` builds a HIR from a pattern's AST, `HIR.md` H-5's table and nothing else, every flag erased into what
it means, and stops where cycle 0.3.4 must fill one of its two hooks or widen its `leaf`, the two tests of what it will
build pending until then (RX-226 … RX-229, `meta/roadmap/done/0.2/0.2.1.md`); and its 0.2.1a, the adoption of compiler
`7e91730`, is done — a string's bytes are a read-only view there, and every slice the library takes or holds says so,
`fixed uint8[]`; LLVM is 20.1.8 (RX-230, RX-231, `meta/roadmap/done/0.2/0.2.1a.md`); and its 0.2.2, the repetition product, is
done — `hir_build` refuses a pattern whose nested repetitions multiply past `NREGEX_REPEAT_PRODUCT`, as its walk enters
the repetition that takes the product past it, at that quantifier's `{`, and two units under one memory cap show the
refusal comes before the request (RX-232 … RX-234, `meta/roadmap/done/0.2/0.2.2.md`); and its 0.2.3, normalisation, is done
— `hir_normalise` writes a HIR's tree in its normal form into a fresh arena, a pass of its own after the build, where
structurally equal patterns — equal up to `HIR.md` H-13's rewrites read as identities — are one tree and one dump; a
generated corpus of pairs and its near misses is the Gate, and the oracle's test of both forms is pending until cycle
0.5.5 (RX-235 … RX-237, `meta/roadmap/done/0.2/0.2.3.md`); and its 0.2.4, the computed properties, is done — `hir_props`
answers a node's four facts, whether it may match the empty string, whether every match begins at the haystack's start or
ends at its end, and whether it is a plain literal or a union of them, computing a tree's in one pass when they are not
and caching them in each node's `flags`; a computed tree is finished, fifty patterns' facts written by hand are the
reference, and the Gate's seventh kind of noise has its floor (RX-238 … RX-240, `meta/roadmap/done/0.2/0.2.4.md`); and its
0.2.5, literal extraction, is done — `hir_literals` extracts a tree's three literals for the prefilters, the prefix every
match begins with, the first-byte set and a literal every match holds, each erring towards saying less and bounded by
`NREGEX_LITERAL_BYTES` and `NREGEX_LITERAL_LIMIT`, into `Hir.literals` after the facts, over a finished tree; the dump
writes their section and `hir_read` holds it to the extraction; fifty-five patterns' literals written by hand are the
reference, a fuzz holds 3 000 seeded trees' literals to strings drawn from them, and the property test over the oracle is
pending until cycle 0.5.5 (RX-241 … RX-243, `meta/roadmap/done/0.2/0.2.5.md`); and its 0.2.5a, the adoption of compiler
`c9baa9e`, is done — a keyword names nothing there, a field included, so the parser's explicit stack is
`Parser.frames`, and every emission is `7e91730`'s but for the compiler's own two changes, an attribute on each function
and drops made unconditional (RX-244, RX-245, `meta/roadmap/done/0.2/0.2.5a.md`); and its 0.2.6, the close, is done —
`check_hir_kinds_total` holds every `HirKind` to the code of `hir_build`, the compiler's and the oracle's halves each
pending on its cycle's box; the literal extraction's two bounds are rows of `SAFETY.md` S-12's table; and a HIR is
compared by its dump text, no node deriving `Eq` (RX-246 … RX-248, `meta/roadmap/done/0.2/0.2.6.md`). *(2026-12-16, cycle 0.3.0a, the adoption of compiler `84f79d41`, directly from `c9baa9e` — landings
119 … 177d2v — is under way (RX-249 … RX-259): `bytes.npk`'s two writes through a header's `.ptr` are `b.buf[i]` now
(`NITPICK-TYPE-106` at the old spelling), four `=>! wild uint8->` crossings each stand directly under a fail-closed check
(`SAFETY.md` S-26, three units each shown to exit 50 with its check deleted), `parse_run` reads `p.c.src`, three probes' wild
reads and stores are crossed, `probe12b` expects `NITPICK-TYPE-117`, the swap of two `SparseSet` fields through a pointer is a
rejection fixture, and CI holds LLVM's asset to its digest. What is red and why, and the suites' counts at the new pin, are
the subcycle's record's and the runner's summary's; nothing is pushed.)* Cycle 0.3,
Unicode, is next, its first plan, `meta/roadmap/0.3/0.3.0.md`, written at the close.
Cycle 0.1's 0.1.0, 0.1.0b, 0.1.1, 0.1.1b, 0.1.2, 0.1.3, 0.1.4, 0.1.5, 0.1.6a, 0.1.6b and 0.1.6 are done** — the pieces the parser is written
in, in `src/syntax/` (RX-171 … RX-175, `meta/roadmap/done/0.1/0.1.0.md`); the adoption of
compiler `5fbaf4a` (RX-176 … RX-180, `0.1.0b.md`); and the core grammar —
`parse_pattern` builds the AST for literals, `.`, `^`, `$`, groups, alternation and
quantifiers, refuses what is wrong with the byte it is at, and
`pattern_error_text` says what to write instead (RX-181 … RX-187, `0.1.1.md`); and
the bound on `Vec`'s type — `Vec<T: Copy>`, an owning element refused wherever it is
written (RX-188 … RX-190, `0.1.1b.md`); and the explicit stack's bound — a `(` that would
nest groups past `NREGEX_NEST_DEPTH` is `NestTooDeep` at it, 10 000 levels and the longest
pattern refused so, no function under `src/` on a call cycle, and the reason restated: a
recursion deeper than its stack traps (RX-191 … RX-195, `0.1.2.md`); and classes — members,
ranges, nested classes and the operators, left to right, each shape read as Rust's `regex` reads
it or refused with what to write; Perl classes, properties and POSIX classes unresolved; groups and
classes nesting 250 deep together; and open question O-Y2 decided (RX-196 … RX-201, `0.1.3.md`); and escapes
and flags — every escape of §1 read as a codepoint, a class or an anchor, in a class and out, and every other refused
with what to write, `\<` and `\>` among them; flag groups scoped to their enclosing group; `x` skipping white space
between constructs and refusing what the engines read two ways; `(?-u)` reading every literal as a byte; a detail
that names no codepoint for the end of the pattern; and `check_constants_named` reading every spelling of an integer
(RX-202 … RX-208, `0.1.4.md`); and the refusals — every escape §8 declines refused by its own kind, `\g` among them
and `\K` as lookaround, by the author's amendment, each sentence saying what is wrong, where, and the guarantee or
what to write, none that it is unsupported, and `regex_escape` writing a text as a pattern that matches exactly it
(RX-209 … RX-213, `0.1.5.md`); and the cycle audit's library findings, the first of the close's three subcycles —
`regex_escape` escaping `:`, so a text stays itself straight after a nested class's `[`, where `:alpha:` was read as
the POSIX class with no error; a `{` after `\b` naming Rust's and Perl's boundaries only when a letter follows it;
`NestTooDeep` saying what is open around the byte it refuses; question 23, and `SAFETY.md` S-2's lookaround row,
recorded as what is true; and the audit's records (RX-214 … RX-218, `0.1.6a.md`); and the instruments — the
cycle's Gate amended, every kind provoked by a unit or listed in `SYNTAX.md` Y-25's table with the cycle that will
provoke it, and `check_error_kinds_tested` holding the table both ways; `check_constants_named` reading a character
literal and a literal behind a widening, its spellings asked of the pinned compiler; and a fuzz pass of 120 000 seeded
patterns, each a tree inside the pattern or a refusal at a valid offset (RX-219 … RX-221, `0.1.6b.md`).
Cycle 0.0, foundations, CLOSED on 2026-09-26 — the sixth audit accepted it, and
it is archived in `meta/roadmap/done/0.0/`. The
specifications, the decisions and the roadmap are complete; `tests/probe/` holds
**33** language probes with recorded verdicts, split **25 / 8** by kind (16 / 7,
then 17 / 6 when the `94874ce` re-pin discharged O-N10 and `probe02b` stopped
being refused — RX-125; then 19 / 6 when the `3d15ac9` re-pin made
`limit<Rules>` live and `probe13b` stopped being refused — RX-127; then 22 / 5
when the `c3bdae2` re-pin made `prove`, `requires` and `ensures` live — RX-152;
then 22 / 6 when probe 15 recorded that the compiler's lexer closes a block string
at the first `""` — found by the cycle 0.0 close's fourth triage, RX-157; then
24 / 7 when cycle 0.0.4d added probe 16 and its refused twin, the language fact
`Vec`'s move-only marker rests on, and probe 17, a compiler defect a lent
parameter shows — RX-161, RX-162; then 25 / 7 when cycle 0.0.4e moved probe 15 out
of `refused/` and probe 17 into it — the compiler's lexer and its loan rule fixed —
and added probe 18, a compiler defect an impl's `move` shows — RX-168 … RX-170;
then 24 / 8 when cycle 0.1.0b moved probe 18 into `refused/`, refused
`NITPICK-TYPE-014` at `5fbaf4a` — RX-176; then 25 / 8 when cycle 0.1.2 added probe 19,
a recursion deeper than its stack trapping `StackExhausted` — RX-191);
`tests/rejection/` holds twenty-five consumer-facing refusals (five of them the
containers' seal, since 0.0.4c; one a `Bytes` copy refused `TYPE-046`, since the
fourth triage; since 0.0.4d five `Vec` and `SparseSet` copies refused
`TYPE-046` and a write through `Bytes.buf` refused `TYPE-080`; and since 0.0.4e the
six loan and pass-out pins, refused `TYPE-085` and `TYPE-047`, and `vec_get` at an
owning element, refused `TYPE-017`; and since 0.1.0 the syntax layer's three — a
`PatternError` literal and a cursor's position written, each refused `TYPE-079`,
and the AST's `Vec` read, refused `TYPE-080`; and since 0.2.0 the HIR's `Vec` read,
refused `TYPE-080`); `harness/` builds, sweeps,
diffs and judges them, **and proves first that it can fail**; and since 0.0.4
`src/core/` is real — `Vec<T>`, `Bytes`, `ByteSet`, `SparseSet` and `limits.npk`,
with 37 unit programs of their own — 48 until cycle 0.1.1b retired the ten that measured each
`Vec` verb at an owning element type, and `vec_oob_free_owning_after_free`, because
`Vec<T: Copy>` refuses an owning element at the type and at every verb (RX-188, RX-189; the
refusal is `tests/rejection/vec_owning_get_moves_out.npk`, one site per verb, where
`vec_get`'s alone was refused from cycle 0.0.4e); the swap and the moves a move-only
`Vec` still allows (RX-161); and `loan_spellings`, the spellings the six loan and pass-out
refusals prescribe — the six were units pinning a compiler defect until `c970483` refused them
(RX-169); and `vec_get_pod_struct`, a consumer's own `Copy` for a POD struct (its own `Pod`
until 0.1.0b), read back through `vec_get` — RX-168's positive half, pinned at the cycle 0.0
close (the sixth audit's N-30), and RX-177's. **Since 0.1.0 `src/syntax/` holds the
parser's pieces** — `pattern_error.npk`, `cursor.npk`, `ast.npk` and `parse.npk`
behind its layer entry, with ten unit programs and three refusals of their own —
**and since 0.1.1 it parses the core grammar**, with five unit programs more:
`parse_grammar`, `parse_refusals`, `parse_encoding`, `parse_limits` and
`pattern_error_text` — **and since 0.1.2 its stack is bounded**: a `(` that would nest
groups past `NREGEX_NEST_DEPTH` is `NestTooDeep` at it, before a byte after it is read
(`SYNTAX.md` Y-35), with one unit program more, `parse_nest_deep`, the gate at 10 000
levels and at the longest pattern, forty runs a leg — **and since 0.1.3 it parses classes**
(`SYNTAX.md` Y-36 … Y-38), with two unit programs more, `parse_classes` and
`parse_class_refusals` — **and since 0.1.4 it reads escapes and flags** (`SYNTAX.md` Y-40 … Y-43), with four
unit programs more, `parse_escapes`, `parse_escape_refusals`, `parse_flags` and `parse_flag_refusals` — **and since
0.1.5 it refuses what §8 declines by its own kind and writes a text as a pattern** (`SYNTAX.md` Y-44, Y-45), with two
unit programs more, `parse_declined` and `regex_escape`; nothing is refused provisionally any more — **and since 0.1.6b
a fuzz pass**, `parse_fuzz`, holds it to its offsets over 120 000 seeded patterns a run. **Since 0.2.0 `src/hir/`
holds the arena** (`HIR.md` H-2 … H-4a, H-15) — `repr.npk`, nine kinds of 40-byte node that own nothing behind
accessors, and `dump.npk`, the HIR as one line of text and back — with nine unit programs and one refusal of its own,
and `src/unicode/` holds `ClassRange`, written by hand, which a class's ranges are — **and since 0.2.1 the desugaring**,
`build.npk` (`HIR.md` H-16), with six unit programs more, two of them pending until cycle 0.3.4 — **and since 0.2.2
the repetition product** (`HIR.md` H-8), with four unit programs more, two of them a pair under one memory cap — **and
since 0.2.3 normalisation** (`HIR.md` H-13), `normal.npk`, with eight unit programs more, one of them pending until cycle
0.5.5 — **and since 0.2.4 the computed properties** (`HIR.md` H-17, H-18), in `repr.npk`, with eight unit programs more
— **and since 0.2.5 literal extraction** (`HIR.md` H-19, H-20), in `repr.npk` and `dump.npk`, with seven unit programs
more, one of them pending until cycle 0.5.5.
**No matching
happens yet**: `src/compile/`, `src/engine/` and `src/api/` are still one
placeholder module each. A full green run at compiler `c9baa9e` is
**347 units** (after cycle 0.2.5a, the adoption of that pin, four pending units outside them, as after cycle 0.2.5, literal extraction, at `7e91730`; 334 after cycle 0.2.4, the computed properties, three pending outside them, as after cycle 0.2.3; 318 after cycle 0.2.3, normalisation; 302 after cycle 0.2.2, the repetition product, two pending outside them, as after cycle 0.2.1a; 294 after cycle 0.2.1a, the adoption of `7e91730`, as after cycle 0.2.1 at `5fbaf4a`; 283 after cycle 0.2.0; 260 after cycle 0.1.6b; 258 after cycle 0.1.6a, as after cycle 0.1.5; 254 after cycle 0.1.4; 246 after cycle 0.1.3; 242 after cycle 0.1.2; 238 after cycle 0.1.1b; 260 after cycle 0.1.1; 250 after cycle 0.1.0b, the adoption of that pin; 250 after cycle 0.1.0 at `c970483`; 220 after the cycle 0.0 close; 218 after cycle 0.0.4e; at `c3bdae2`, 214 after the cycle 0.0 close's fifth audit triage, 210 after cycle 0.0.4d, 194 after the fourth triage, 174 after the third), plus eleven tree checks (ten until cycle 0.2.6's `check_hir_kinds_total`, nine until cycle 0.1.6b's `check_error_kinds_tested`, eight until cycle 0.1.2's `check_no_recursion`); take those numbers from the runner's
summary rather than from here. **Four units are PENDING, each on a later subcycle of this library**:
`tests/unit/hir_build_classes.npk` and `hir_build_fold.npk` until cycle 0.3.4 fills the HIR build's hooks and widens
its `leaf` (RX-226, RX-229), and `tests/unit/hir_normalise_oracle.npk` and `hir_literal_oracle.npk` until cycle
0.5.5's oracle (RX-237, RX-243) — and the runner prints all four, outside its count. *(None was pending from cycle
0.0.4b, when `tests/unit/bytes_copy_string_empty.npk`, committed red under `pending-until: fe42dba` while this tree was
pinned below that fix (DEF-25), started passing at `c3bdae2`, the harness reddened the run and the marker was
deleted, until cycle 0.2.1's two. Rewritten 2026-10-20 at cycle 0.2.6, the documents audit's RA-11: this said
*"Nothing is PENDING any more"* above three dated notes that each added a unit.)*
**This file said 98 and six in one paragraph and *four* tree checks 220 lines
lower**, and the cycle 0.0 audit found it (N-2) in the document every session is
told to read first. Two sections of one file disagreeing is the shape this
repository named a durable lesson and then left standing in its own onboarding
page: **proximity is not review**, and a number written twice is a number that
will be corrected once. There is now ONE statement of each count in this file,
and the runner's summary is the authority for both.

## Before starting a session here

Check **[`../BOARD.md`](../BOARD.md)** — it says whether this repository
is claimed by a stream, and by which. **One writer per repository, always.**
[`../WORKSTREAMS.md`](../WORKSTREAMS.md) is the dependency graph and the
stream partition: what gates this repository, what this repository gates, and
what to do when a cross-stream gate is not ready yet.

## Read these first, in this order

1. **`meta/specs/SAFETY.md`** — the constraints, and §2's decision that the
   whole library is arranged around. Most proposals that look reasonable in the
   abstract die on §1 or §2.
2. **`meta/specs/SYNTAX.md`** — what the pattern language accepts and refuses.
3. **`meta/specs/README.md`** — the index and reading order for the rest.
4. **`meta/DECISIONS.md`** — every settled decision with its reasoning. **Read
   before proposing a change**, because it is recorded why.
5. **`meta/roadmap/ROADMAP.md`**, then the current cycle's `README.md`.
6. **`meta/OPEN_QUESTIONS.md`** — what is not settled, each with a
   recommendation.
7. **`../PLAYBOOK.md`** — the shared house rules for every library in this
   ecosystem, if you have the sibling checkouts.

## The rules that are not negotiable

- **Automata only** (RX-003). No backreferences, no lookaround, no atomic
  groups, no recursion. A search is `O(m·n)`, always, on every input. This is
  not a performance preference: catastrophic backtracking is a denial of
  service triggered by untrusted data, and the language has no cancellation
  (D-062) with which to survive one.
- **One public `error:` identity** (RX-060). REACH-002 makes every one a
  mandatory `pick` arm in every consuming program's `failsafe`. A second is a
  **major version**. Detail rides in a `PatternError` value with a closed kind
  enum — a closed list of the ways to be malformed, one identity.
  *(Sharper, measured at `5fbaf4a` by cycle 0.1.0b — the ecosystem audit's EC3,
  RX-179: the arm is owed for every identity a reachable `fail` raises, a PRIVATE
  one included, named by its module, and for no declaration nothing raises. So
  `check_error_budget` refuses every `error:` in `src/` but `api.ERegexPattern`,
  public or private.)*
- **Matching cannot fail, cannot trap, and cannot allocate** (RX-061). Every
  way a pattern can be wrong is found at compile time. `regex_find` returns
  `Match?`, not `Result<Match?>`. Anything that would put an error channel on
  the search path is wrong.
- **Every engine gives the same answer** (RX-041), and the suite proves it by
  running every case through every engine and with each optimisation disabled
  in turn. An engine is a performance decision, never a semantic one.
- **The specifications are the authority** (RX-002). Code that disagrees is a
  defect in the code. A specification that is wrong is amended by a decision
  recorded in `meta/DECISIONS.md`, in the same commit — never by a comment.
- **A settled decision's text is never rewritten.** Supersede it with a new
  numbered decision that says why.
- **No dependencies** (RX-007). Not the compiler's `src/`, not its `lib/`, not
  `nitpick-tui` even though both generate Unicode tables from the same UCD.
- **No syscalls** (RX-008). `check_no_syscalls` enforces it. A convenience that
  reads a file or an environment variable costs the library its
  target-independence.
- **Never work around a compiler defect.** Record the reproduction, stop, and
  raise it. A workaround buried in library code outlives the bug.

## The compiler constraints that shape everything

Full statement in `meta/specs/SAFETY.md` §1. The ones that bite hardest:

- **Borrows never pass up the call stack** (D-004), so a `Match` is byte
  offsets and not a slice, and an iterator cannot be returned from a function.
- **Owning values are move-only (TYPE-046) — and NOTHING keeps an owner out of an
  array or a `Vec`.** TYPE-046 asks for `move` when an owning place is copied;
  `pass` moves implicitly, so `vec_get` at `Vec<string>` compiles and MOVES the
  element out, leaving an empty slot `count` still counts. So instructions, HIR
  nodes and thread entries are POD **by design**, and `Vec<T>` is for a `T` that
  owns nothing (`SAFETY.md` S-23a, RX-155), enforced over `src/` by
  `check_vec_elements_own_nothing`, which is default-deny (RX-158): it clears an
  element only when it can see that it owns nothing. This bullet said until the third cycle 0.0
  audit that the language forced it.
  *(Since cycle 0.0.4e, compiler `c970483`, it does for `vec_get`: the old body is refused at
  every `T` (DEF-104), and `vec_get` takes `T: Pod`, which an owning type cannot implement as
  declared — so `vec_get` at `Vec<string>` is `NITPICK-TYPE-017`, not a move (RX-168). An impl
  that declares `move` on its `self` defeats that: a compiler defect,
  `tests/probe/probe18_impl_adds_move.npk`.)*
  *(Since cycle 0.1.0b, compiler `5fbaf4a`: the bound is the prelude's `Copy`, a marker
  with no method, and that impl is `NITPICK-TYPE-014` — RX-176, RX-177.)*
  *(Since cycle 0.1.1b, `5fbaf4a`: for a `Vec` something keeps an owner out — the TYPE,
  `Vec<T: Copy>`, every verb repeating the bound, so `Vec<string>` is `NITPICK-TYPE-017`
  at the type and at each verb, and an element type derives `Copy` (RX-188). The check
  stays: a `Copy` struct may hold a pointer or a slice, which the compiler admits and
  the check refuses (RX-190).)*
  **And since cycle 0.0.4d a `Vec` IS itself an owner** — a hidden zero-length array of
  `string` makes it one — so a `Vec`, a `SparseSet` and any struct holding one are
  move-only: copy one and it is `TYPE-046`; transfer it with `move(...)`; lend it BY VALUE
  only to a function that reads it; hand it by POINTER to anything that changes it
  (`SAFETY.md` S-23b; RX-161, RX-162). **Move-only is not "one handle"**: a callee can
  still free through its loan's address, a `for` binding is a loan too, and a GENERIC
  function passing out its lent `T` compiles and hands back a second owner — TYPE-047 is
  not asked of a lent `T` in a generic body (the registry's O-N22, the compiler's DEF-104).
  So no generic in `src/` takes a lent bare `T` (RX-167).
  *(At `c970483`, cycle 0.0.4e, all three are refused — a write through a loan
  `NITPICK-TYPE-085`, the generic pass-out `NITPICK-TYPE-047` (RX-169). A callee that
  changes a container takes `move T:p` or a pointer: `tests/unit/loan_spellings.npk`.)*
- **There are no closures** (D-018), so replacement is a template and iteration
  is a struct with `next`.
- **Integer overflow and division by zero trap. OUT-OF-RANGE INDEXING DOES NOT,
  on the type this library indexes most** (RX-111). D-070's check attaches to
  types that carry a length — a slice `T[]`, a fixed array `T[N]`. A
  `wild T->` block is a bare pointer and `Vec<T>.items` is one, and so is a
  `buffer` through `.ptr`, which has no slice route at all (RX-118). An
  out-of-range index there **reads and returns a heap word**, silently. The
  `vec_get`/`vec_set` and `bytes_get`/`bytes_set` pairs are the only bounds
  check this library has. `SAFETY.md` §5.3.
- **`comptime` cannot index a string**, so a compile-time-validated pattern is
  not currently expressible — see O-G1, which is the most valuable request on
  the list.
- **There are no static methods** (D-185), so construction is
  `regex_compile(…)`.

## Reserved words that read like ordinary names

`meta/specs/BUILD.md` §7 has the table. The ones this domain wants most:
`range`, `end`, `in`, `limit`, `any`, `buffer`, `raw`, `move`, `error`, `mod`,
`on`, `as`, `with`, `where`, `is`, `is_err`, `never`, `fails`, `pick`, `fall`,
`give`, `pass`, `fail`, `relay`, `drop`, `Rules`, `fixed`, `Self`, **`stack`** — and
`arena`, a keyword, and `Reader`, the prelude's trait, which cycle 0.2.0 met (RX-223, RX-225).

**`stack` is the one that costs an hour**, and cycle 0.0.0 paid it. It is a
MemoryQualifier beside `wild`, `wildx` and `defer`, it is the natural name for
an explicit-stack parser's local — which is `src/syntax/`'s whole shape — and
**it does not fail where you write it**: you get `PARSE-002` at the declaration
and then "this `{` is never closed" pointing at an enclosing brace dozens of
lines away, plus a cascade to the end of the file. *If a parse error claims an
unclosed brace and the braces are balanced, look for a local named after a
qualifier before you touch a brace.*
*(2026-10-16, cycle 0.2.5a — RX-244: *"it does not fail where you write it"* — a local declared `T:stack` still fails
so at compiler `c9baa9e`; a FIELD named after a keyword fails where it is written there, `NITPICK-PARSE-001` at the
name (the compiler's DEF-235), as does a local that `wild` or `fixed` leads, so the parser's field is `frames`, as
probe 05's local is.)*

The substitutes this library uses, so the tree stays consistent: **`hi`** for a
range's upper bound and for a `Match`'s end (the fields are `lo` and `hi` by
`API.md` A-3's choice — **not** because `Match.end` is refused, which **RX-134
measured to be false at all three kept pins**: a reserved word is refused as a
**binding** name and accepted as a **field** name), **`src`** for an input
cursor, **`bound`** for a
limit, **`rng`** for a range value, **`dot`** for the any-character construct,
**`sel`** for a selection, **`repr`** for the HIR's arena module, **`ReadState`** for a
reader's state and **`frames`** for the explicit stack's field (RX-244).
*(2026-10-16, cycle 0.2.5a — RX-245: *"accepted as a **field** name"* — through `7e91730`, as the EMPTY
name, one to a struct; from `c9baa9e` `Match.end` IS refused, `NITPICK-PARSE-001` at the field, the compiler's
DEF-235. The fields stay `lo` and `hi`, A-3's choice.)*

Three shapes that surprise a C or Rust habit: adjacent string literals do not
concatenate; `discard(x);` takes parentheses and `defer { … }` takes no
trailing semicolon; declarations end `};` and control-flow blocks do not. And a
file's `mod:` name must equal its basename.

## What cycles 0.0.0, 0.0.1 and 0.0.2 measured, that a reader would otherwise assume

Each of these was written the other way round in some document here before it
was measured. `meta/roadmap/done/0.0/0.0.0.md` §7,
`tests/conformance/TRANSCRIPT.txt` and `meta/roadmap/done/0.0/0.0.2.md` §5 are the
evidence.

- **An `Optional` is not `pick`-able.** `pick (m) { (NIL) {…}, (Match:g) {…} }`
  is `NITPICK-PARSE-005`; an `Optional` has no readable members. Test with
  `== NIL`, read with `??`. This is caller-visible on every entry point in
  `API.md` §2, because `regex_find` returns `Match?`.
- **`npkc` exit 0 does not mean a program is well-formed** (registry O-N11), and
  this library was a standing example: at `950bb1d` **every file in `src/`
  compiled at exit 0 and every one was refused by `llc`** (RX-115), because
  `npkc` never declared `@npk_failsafe`. **That mechanism expired at
  `94874ce`** — `npkc` declares it now, and at `c3bdae2` all 13 `src/` files
  compile and assemble — **and the conclusion did not** (RX-151): a module's
  object links neither alone (no `npk_failsafe`, no `main`) nor beside a
  program, which already carries everything it reaches (`ld.lld: duplicate
  symbol`). **There is no library object.** `src/` reaches the compiler only
  through a program root, and `tests/conformance/import.npk` is the smallest
  one. Run all four steps — `npkc`, `llc`, `ld.lld`, the binary — on anything
  you claim compiles.
- **`src/lib.npk` re-exports with `pub use`, one name per line** (RX-113). A
  plain `use` re-exports nothing, and the failure lands in the consumer, not in
  `src/lib.npk`. *(Until cycle 0.1.0 this bullet also said a file must never
  plain-`use` a path it also `pub use`s, because a plain `use` above the
  `pub use` silently cancelled the re-export — the compiler's DEF-7, fixed at
  `94874ce`. Measured at `c970483` it no longer does, and that rule is retired:
  RX-171.)*
- **`exit 0` traps on a leaked `wild` block and sees nothing else** (RX-110).
  D-151 counts `wild` blocks, D-188 counts live drivers, and neither sees a
  managed body — so a container freed without dropping its owning elements
  exits 0. Where the obligation is managed, the gate is a memory cap.
- **`%` and `/` each add two mandatory `failsafe` arms**, `DivByZero` and
  `DivOverflow`. The error budget is charged by arithmetic, not only by a
  declared `error:`.
- **`limit<Rules>` is LIVE, ENFORCED, and it charges every consumer a `failsafe`
  arm** (**RX-127**, measured here at the `3d15ac9` re-pin). It refused
  `NITPICK-RUNG-001` until the compiler's 1.5.2; it is now checked in every
  build, and a violation traps `LimitViolated`. **A limited binding anywhere in
  a program's reachable call graph makes `(LimitViolated)` a mandatory
  `failsafe` arm** — measured with controls at both `pub` and module-private
  visibility, because reachability follows the call graph and not visibility.
  That is a second arm on top of `SAFETY.md` S-8's one, so `src/` declares no
  `limit` of its own (S-24) — **and since cycle 0.0.4c the one limit `src/`
  carries is the prelude's `ListLen`, on its containers' counts** (`Vec.count`,
  `Vec.cap`, `Bytes.len`, `SparseSet.count`; S-24a, RX-153): every consumer of
  `vec.npk`, `bytes.npk` or `sparseset.npk` owes `LimitViolated`, and a count
  driven negative traps at the write. `requires` and `ensures` refused `NITPICK-RUNG-001`
  through `3d15ac9`; **at `c3bdae2` both are live**, each checked at run time and
  each charging every consumer one more arm — `RequiresViolated`,
  `EnsuresViolated` (`probe13c`/`probe13g`, `probe13d`/`probe13h`) — and `prove`
  is accepted and **checks nothing** in a plain build (`probe13a_prove_unchecked`).
  So the comment-form obligations in `src/` are comments by A′ — the answer to
  `meta/OPEN_QUESTIONS.md` Q-6, `VERIFICATION.md` P-1b (RX-164) — not because
  anything refuses them: a live clause is a numbered decision that accepts the arm
  it costs every consumer, and a comment is evidence of nothing (RX-152).
- **`never fails` may carry `limit`, `requires` and `ensures`** — the compiler's
  **D-241**, 2026-09-03. This repository shipped the opposite claim, that they
  are *mutually exclusive* by a *permanent* `NITPICK-TYPE-037`, and wrote it
  into cycle 0.0.0's record as deciding which `src/core/` functions could carry
  an obligation at 1.5. It is false, and `VERIFICATION.md` §4's own P-2 example
  is `requires … never fails` — the shape the claim forbade.
- **`#[derive(Eq)]` and `#[derive(Ord)]` on a payload enum WORK, and read every
  payload field** — measured here at the re-pin, 2026-09-04 (**RX-125**). This is
  the reverse of what cycles 0.0.0–0.0.2 recorded: at pin `950bb1d` the `Eq`
  derive was refused `NITPICK-TYPE-034` and the `Ord` derive compared **tags
  only**, so `Repeat(2,5).cmp(Repeat(9,9))` answered `Equal`. That was registry
  **O-N10** and it is **DISCHARGED**. `Repeat(2,5) < Repeat(2,9)` now, so the
  second payload field breaks the tie.
  **But `.eq()` returns `Result<bool>` and `.cmp()` returns `Result<Ordering>`** —
  `if (a.eq(b))` is `NITPICK-TYPE-007`, "there is no truthiness in Nitpick".
  Unwrap with `?! E`. So replacing a hand-written comparison with a derive
  threads an error channel and charges `SAFETY.md` §4's budget; it is a cycle 0.2
  decision, not a free deletion.
- **Measure `#size_of`, never derive it.** `Inst` is 12, `Match` is 16,
  `ByteSet` is 32, `string` is 24.
  **`HirNode` is 40** — a tag and a flags word, then `int64` operands and a `next` —
  measured at cycle 0.2.0, compiler `5fbaf4a`, by `tests/unit/hir_size.npk`, which
  exits with `#size_of` so the number cannot be transcribed wrongly (RX-135, RX-223);
  H-2's drawing measures 20, `GroupInfo` is 16 and `ClassRange` 8. *(Until cycle 0.2.0
  it was unmeasured and did not exist in `src/`, and the 24 a probe had measured
  belonged to the payload spelling of `HirKind`, the shape H-2 declined — quoting it
  for the node would have been a measurement of the rejected alternative given to the
  accepted one, which RX-135 names. Rewritten 2026-10-20 at cycle 0.2.6, the
  documents audit's RA-11: this said **unmeasured** above the dated note that gave 40.)*
- **`npkc`'s exit codes are an alphabet, and `2` is not a refusal.** `0`
  success; `1` **refused, with diagnostics**; `2` the driver **could not proceed
  and judged nothing**, silently, with an empty stderr; `3` a trap. A test
  expecting 1 that receives 2 was never compiled and proved nothing. Assert the
  specific integer, never `!= 0`. `tests/conformance/TRANSCRIPT.txt` §F and §G.
- **A missing import exits `1` with `NITPICK-RESOLVE-005` — the very code a
  rejection fixture expects.** So a rejection test whose path is typo'd or later
  moved passes for the wrong reason, and only B-7's code-set equality tells the
  two refusals apart. Every import here is relative until O-G3 closes, so this
  is the ordinary case, not the exotic one.
- **`check_no_syscalls` needs two layers, and the reason changed under it —
  which is the more useful half** (RX-120, amended by RX-131). At `950bb1d` the
  undefined-symbol difference **could not see a syscall at all**: a program with
  `sys(…)` had the *same* 29 symbols as one without, because `npk_sys6` was
  already the prelude's. At **`3d15ac9` it can** — D-262 emits a prelude item
  only when referenced, so the floor is **2** symbols, a syscaller **3**, and
  the difference is exactly `npk_sys6` (at **`c3bdae2`** the floor is **5** and a
  syscaller **6** — `__morestack` and `failsafe`'s own `npk_trap` and
  `npk_chain_reset` joined the floor — and the difference is still exactly
  `npk_sys6`; RX-148). Both pins are run back to back in
  `harness/baseline/RX120.txt`. **The second layer is not retired**: a symbol
  set reports *that* a kernel symbol is needed and never *where* it is called
  from, and a prelude that emits `npk_sys6` again blinds the first layer once
  more. **The moral is the durable part — that measurement was recorded as a
  permanent property and was a property of one compiler commit.**
- **At compiler `c3bdae2` (cycle 0.0.4b) a program owes more before it has done
  anything, and every loop states why it ends.** Every `failsafe` owes **six**
  identities — `StackExhausted` (D-305: every function's stack is checked) and
  `MachineFault` (D-307: the four fault signals reach `failsafe`) join the four.
  **Every `while` states `decreases E` or `unbounded`** (D-304) — 61 loops
  at the adoption, the reading in `meta/roadmap/done/0.0/decreases_read.txt`
  (RX-150), 81 at the fourth triage and 86 after cycle 0.0.4d, none `unbounded` (a count, dated: this
  said 61 until the fourth audit found 79, N-23; the compiler enforces the clause) — and a measured loop reachable from a consumer charges it
  `DecreasesViolated`: the **fourth** kind of charge `SAFETY.md` §4.2 counts.
  **A computed shift charges
  `ShiftRange`**, the fifth (`byteset.npk`). Arms are 106, 107, 108 and 115 here,
  the ecosystem's cross-stream codes; `LimitViolated` is 109 and the contracts
  116 and 117 (RX-149). A `core` consumer's bill went 6 → 9 or 10, measured the
  way `meta/OPEN_QUESTIONS.md` O-B3 says to — and 10 or 11 since cycle 0.0.4c,
  whose `ListLen` on the containers' counts adds `LimitViolated` (S-24a).
- **At compiler `c970483` (cycle 0.0.4e) the language refuses more, and misses one
  thing it should refuse.** A write through a loan is `NITPICK-TYPE-085` and a generic
  body's pass-out of a lent `T` is `NITPICK-TYPE-047` (RX-169); a `T` PLACE passed out
  of a lent or pointed-to container is `TYPE-047` too, at every `T`, which is why
  `vec_get` takes `T: Pod` and `vec_pop` spells `move(...)` (RX-168). A function that
  can reach its closing brace is `NITPICK-FLOW-001`, `NIL` functions included —
  **none in this tree did**: the compiler's own sweep of every file, where a file the
  type checker refuses is not flow-checked (measured), and the refused files' bodies
  read. A keyword cannot be a declared name (`NITPICK-PARSE-001`) and `main` is
  exactly `int32(cstring[]:argv)` (`NITPICK-TYPE-083`) — none here either. A block
  string closes at `"""` (DEF-98, RX-170). **What it should refuse and does not:** an
  impl that declares `move` on a parameter its trait lends compiles, and a call
  through the trait then double-frees — `tests/probe/probe18_impl_adds_move.npk`,
  the workbench registry's O-N28.
  *(2026-10-20, cycle 0.2.6 — RX-244: *"A keyword cannot be a declared name"* is over-broad as history. Measured at
  `7e91730`, `acquire`, `any`, `nit` and `trit` compile as a function's, a type's or a module's name — `c970483`'s
  `p_declared_name` passes the same four, read and not run — and a field's, a variant's, a parameter's, a `for`
  binding's, a `fixed` module binding's, a `wild`- or `fixed`-led local's, a variadic's, a macro parameter's and a
  generic parameter's name compiles whatever the keyword, a generic parameter's bar `comptime`; from `c9baa9e` only a
  generic parameter's, a variadic's and a macro parameter's still do (`meta/roadmap/done/0.2/0.2.5a.md` §1.4).)*
- **At compiler `5fbaf4a` (cycle 0.1.0b) that one is refused too, and three things
  the harness holds changed.** Probe 18's impl is `NITPICK-TYPE-014` (DEF-116), and it
  lives in `tests/probe/refused/`; the owner of a live view written is
  `NITPICK-BORROW-015` (DEF-107) — `cursor.npk`'s old hazard; `Pod` retired into the
  prelude's `Copy` (D-327): `vec_get<T: Copy>`, and `AstNode` and `AstKind` each
  `#[derive(Copy)]` — a user enum is not `Copy` until it says so (RX-176, RX-177). The
  manifest pins `triple` and `datalayout`, and the runner holds every linked emission's
  two `target` lines to them (`BUILD.md` B-1a); a rejection file names a code once per
  reported SITE, not once per code (D-332, B-7b, RX-178); and CI asserts the emission's
  digest (RX-180). Landing 78's move-only `cstring` refuses nothing here: every
  `cstring` in the tree is `main`'s `argv`.
- **At compiler `7e91730` (cycle 0.2.1a) a string's bytes are READ-ONLY, and every slice
  here says so.** `string_bytes` returns `fixed uint8[]`, the read-only view (the compiler's
  D-348 (ii), D-350 and D-351, its landing 103): a plain `uint8[]` converts to it and nothing
  converts it back (`NITPICK-TYPE-007`), and a write through one is `NITPICK-TYPE-086`. So
  the pattern, the dump's text, the cursor's view, a group's name and `bytes_extend`'s
  source are `fixed uint8[]` — none is written through — and a caller holding a writable
  buffer passes its view as before (RX-230). A RE-POINTABLE binding of the view is
  `(fixed uint8[]):v`, which nothing here needs and `5fbaf4a` cannot parse; `fixed` before a
  return type is that type now, and meant nothing at `5fbaf4a` (DEF-247). LLVM is 20.1.8
  (D-349), and a literal writing several `sealed` fields is one `NITPICK-TYPE-079`
  (DEF-165) — RX-231.
- **At compiler `c9baa9e` (cycle 0.2.5a) a keyword names nothing — a field included — and every emission
  moved by the compiler's own two changes and nothing else.** A keyword declared as the name of a field, a variant,
  a parameter, a `for` binding, a module binding or a local that `wild` or `fixed` leads is `NITPICK-PARSE-001` at
  the name, where it is written (the compiler's DEF-235, its landing 113), so the parser's explicit stack,
  `Vec<Frame>:stack` until then, is `Parser.frames` (RX-244); a local declared `T:name` is `NITPICK-PARSE-002` at its
  declaration, as before. Through `7e91730` a keyword field compiled as the EMPTY name, one to a struct, which is all
  RX-134's *"accepted as a FIELD name"* ever was (RX-245). Every `define` carries `null_pointer_is_valid` (landing
  115), and an address-taken owning binding's drop runs with no flag test (landing 105), so an emission compared
  across the two pins is read through the compiler's `attrnorm.py` and `dropnorm.py` — and through them no file here
  moved. A callee storing a view it was handed into a holder outside the view's block is `NITPICK-BORROW-002`
  (landing 116), and no file here does.
  *(2026-12-16, cycle 0.3.0a — RX-257: *"a keyword names nothing"* extends to the three kinds that still compiled with one — from
  the compiler's landing 136 (DEF-258, DEF-259) a generic parameter's, a variadic's and a macro parameter's name is refused
  too. The census at `84f79d41` finds none in this tree: 0 `PARSE`/`LEX` reports in 188 roots.)*
- **A recursion deeper than its stack is a `StackExhausted` trap, not a segfault — and
  the explicit stack stands** (cycle 0.1.2, RX-191, measured at `5fbaf4a`). Since
  `c3bdae2` every emitted function checks its stack before its frame exists (the
  compiler's D-305), so the reason RX-032 and `SAFETY.md` S-18 gave — *"no stack-depth
  guard … a segfault"* — is false: `tests/probe/probe19_native_recursion_traps.npk` leaves
  through `failsafe`'s arm, 106, at both legs. A recursion of the parser's frame size runs
  16 911 levels at −O0 and 52 425 through `opt -O2`, the same on every run, so 10 000
  levels trap at neither leg and the gate asks the length bound's 65 536 too. The rule
  stands because a trap ends the whole program, where a refusal returns.
- **A sealed field is read anywhere and written only by its own module; a
  hidden one is not even read outside it** (the compiler's D-313 and D-314,
  measured here at `c3bdae2`, cycle 0.0.4c, RX-153). `Vec.items` is hidden and
  every other field of `Vec`, `Bytes` and `SparseSet` sealed, so outside its
  module a write is `NITPICK-TYPE-079`, a read of `items` `NITPICK-TYPE-080` —
  **and `@s.dense` is a write too**, even for a callee that only reads, so read
  `SparseSet`'s arrays by value (`vec_get(s.sparse, k)`). What neither closes:
  a write THROUGH a sealed pointer (`b.buf.ptr[0i64] = x` compiles) and a
  whole-`Vec` copy, which is a second handle on the block (a use-after-free
  after `vec_free`, exit 170) — and so is a whole-`SparseSet` copy, which after
  the free reports a member ABSENT with no trap, and a by-value `Vec` parameter.
  **The copy is DEFERRED TO 0.0.4d, before cycle 0.0 closes, by the author's
  decision on the board's question 9: `Vec` becomes move-only by construction**
  (RX-160; `tests/unit/*_alias_*.npk` pin today's behaviour). A limited field is written
  `sealed limit<ListLen> int64:f`; the other order is `NITPICK-PARSE-001`.
  *(Since cycle 0.0.4d both are closed: `buf` is `hidden` too — read the capacity with
  `bytes_capacity` (RX-163) — and a `Vec` copy is `TYPE-046` (RX-161). What stays open is
  a LOAN: a by-value parameter is lent, not copied, and a callee that writes through its
  address frees or grows its caller's block — a compiler defect, raised (RX-162;
  `tests/unit/*_alias_param_*.npk`, `tests/probe/probe17_lent_field_drop.npk`) — the
  registry's O-N21, the compiler's DEF-102, refused `NITPICK-TYPE-085` from its 1.6.0
  step 3g, not in `c3bdae2`. A `for` binding is the same loan, and a generic identity is
  a second owner (O-N22, DEF-104): RX-167, `tests/unit/vec_alias_for_binding_free.npk`
  and `vec_alias_generic_passout.npk`.)*
  *(Since cycle 0.0.4e, compiler `c970483`, none of that stays open: the loan is
  `NITPICK-TYPE-085` and the generic pass-out `NITPICK-TYPE-047`, and each file named
  above is a refusal in `tests/rejection/` or `tests/probe/refused/` — RX-169.)*
  *(2026-12-16, cycle 0.3.0a — RX-256, RX-258: *"a write THROUGH a sealed pointer (`b.buf.ptr[0i64] = x` compiles)"* — at
  `c9baa9e` and before; at `84f79d41` a write through a header's `.ptr[i]` is `NITPICK-TYPE-106` and the write form is
  `b.buf[i]`, and a header's `.ptr` handed to a builtin with a count that is not the header's own `.len` is
  `NITPICK-BORROW-011`, spelt `=>! wild uint8->` directly under a check, `SAFETY.md` S-26.)*
- **An exit status is one byte.** `exit 321` reports 65, silently. Compose
  weights that cannot sum past 255, or print the value and assert on stdout.
- **`&{…}` interpolates only inside a backtick template.** `"&{k}"` in double
  quotes is the four characters `&{k}`, measured at `c3bdae2`; `` `&{k}` `` is the
  number. `vec_owning_freed.npk` and `vec_owning_leak.npk` build their tags the
  first way, which is harmless there — the pair measures bytes, not content — and
  is why no program here has ever referenced `npk_int_to_string` (RX-131). *(Both
  retired at cycle 0.1.1b, RX-188.)*
- **At compiler `84f79d41` (cycle 0.3.0a) four crossings of `bytes.npk` stand each directly under its own check, and the
  check is what makes them true** (RX-256, RX-258, RX-259; 2026-12-16). A header's `.ptr` passed to a builtin with a count
  that is not that header's own `.len` is `NITPICK-BORROW-011`; `=>! wild uint8->` asserts what the compiler does not check,
  and `SAFETY.md` S-26 requires the assertion's check — `if (<count outside the header>) { drop vec_oob(n); }`, the
  `OutOfBounds` trap every consumer already owes — as the crossing's neighbour in the same block. Three units
  (`bytes_check_reserve_past_header`, `bytes_check_extend_negative_offset`, `bytes_check_copy_string_past_header`) drive the
  failing branches through a `Mirror` of `Bytes`' layout and exit 94; with the checks deleted they exit 50, which is how
  each is told from a decoration. A check that cannot be told from its absence is not a check.

## Building and testing

**`npkg` cannot build this yet** (`meta/specs/BUILD.md` §1, O-G3): it is the
compiler's own bootstrap ladder, and `[dependencies]` resolves to nothing.
`harness/run.py` is the runner until that changes (RX-004), and **since cycle
0.0.2 it is real**:

```
NPKC=… NPKRT=… python3 harness/run.py
```

builds every declared suite with the pinned `npkc`, and every PROGRAM it also
assembles, scans, links closed-world, runs and judges by exit code — every
`program`-stage file twice, at −O0 and through `opt -O2`; the sweep, the refusals
and the rejection fixtures are judged by `npkc` alone and neither link nor run.
Every reading of source it makes goes through `harness/lexical.py`, which opens each
`.npk` file as BYTES — `\n` the only line end — and mirrors the compiler's lexer, a
`use` path being the literal's decoded value (RX-157, RX-165); and the program suites'
"imported by a sibling" skip asks `npkc` itself whether a file defines `main`, so its
two defences share no reader. It reads `nitpick.toml` for every path and every
flag and hardcodes none. **Since 0.0.3 it also sweeps every `.npk` in the tree with the `parse`
stage, judges `tests/rejection/` at the `check` stage, runs the tree checks (the count is
the one stated at the top of this file), and
— the one that matters — **runs the self-check FIRST** (`TESTING.md` V-21): every live
case feeds it a wrong expectation and requires a red, and the pending ones print as
PENDING on stages that do not exist until 0.3, 0.5 and 0.8 — the runner prints how
many of each, from `harness/selfcheck.py`'s own list. Four of its cases are the
`pending-until:` marker's reds — three until cycle 0.2.1's case 34, a subcycle's label
(RX-226) — because a marker takes a unit out of the denominator
and must name the exit it excuses and a line in `harness/baseline/PENDING.txt`
(RX-154). `harness/README.md` states the boundary. `TMPDIR` may sit anywhere, this
repository's `.internal/` included: the `repro` step's two copies each carry the manifest
since cycle 0.1.2 (RX-195). CI (`.github/workflows/ci.yml`) pins the
compiler by full commit sha and LLVM by exact patch release, and **asserts**
both rather than reporting them.

The compiler binary is the **pinned toolchain** the board names
(`../BOARD.md`, W-18): `$NPKC` and `$NPKRT` are supplied to every session by the
orchestrator, or set by hand from `../.internal/toolchain/<commit>/`. Never build the
compiler from here and never read its `build/` directly — the guard refuses
the first, and the second is rebuilt under you. LLVM 20.1.8 exactly, pinned (20.1.2 until cycle
0.2.1a, RX-231 — the compiler's D-349); `llvm-config --version` to check.

## Where things go

```
src/       the library, Nitpick only, layered per meta/specs/BUILD.md §6
tests/     probe, conformance, unit, oracle, rejection, fixtures
harness/   the Python build and test runner, until npkg can
tools/     generators — the Unicode tables, the corpus fetcher, the fuzzers
examples/  runnable demonstrations, built and run by the harness
docs/      user-facing documentation, written at cycle 1.0
meta/      specs, decisions, open questions, the roadmap, research
.internal/ gitignored scratch — never commit anything from here
```

## When you find something

- A **compiler defect**: record the reproduction, stop, raise it. Do not work
  around it.
- A **specification error**: fix the specification and record the decision, in
  the same commit as the code that revealed it.
- A **finding that is neither**: write it into the current subcycle's execution
  record. This project's execution records are load-bearing; the compiler's
  cross-cycle patterns exist only because one writer kept them.
