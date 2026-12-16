# Roadmap — the cycle map

The specification set (`meta/specs/`) is written and the decisions it rests on
are in `meta/DECISIONS.md`. This is the plan built on them.

**One decision batch is settled** — RX-001 … RX-080, written with the
specification set. *(2026-10-10, cycle 0.2.2 — the ecosystem audit's E2-10: that is the founding batch; every
later one is appended whole under its own heading in `../DECISIONS.md`, which is where the count is.)* What remains
open in `../OPEN_QUESTIONS.md` is open *by
design*: two measurements taken in the cycles that can take them, one set of
data, one item gated on the compiler's tooling, one feature kept open rather
than closed, and four that are the compiler's rather than ours. **No cycle in
this plan is blocked on a decision.**

## How this is organised

- **A cycle is a folder** — `0.0/`, `0.1/`, … — focused on **one topic**.
- **A subcycle is a file inside it** — `0.0.0.md`, `0.0.1.md`, … — one workable
  chunk, written execution-grade before its code is touched.
- **A finished cycle moves to `done/`**, so the active work stays easy to find.
- **Commit after every subcycle. Push at the end of every cycle.**
- **Every cycle's README carries a checklist.** Tick items as they land; a
  cycle whose checklist is complete is a cycle ready to close.

Each cycle's opening subcycle file is written at the **previous** cycle's
close, by the session that just learned what that cycle taught. Cycle 0.0 is
the exception — it is written up front because there is no previous cycle.

---

## The two constraints that shape everything

**`nregex` cannot be built by `npkg`**, and cross-repository imports do not
resolve (`specs/BUILD.md` §1, O-G3). So `harness/` is the build and test
runner and every import is relative, exactly as `bootstrap/harness/` precedes
`npkg` in the compiler repository. It is the first thing cycle 0.0 builds,
because everything after it is tested by it.

**The library is an automaton, not a backtracker** (RX-003). That single
decision orders the entire cycle map: there is no engine before there is a
program, no program before there is a compiler, no compiler before there is an
HIR, and — the part that looks unusual — **no engine before there is an oracle
to judge it**.

The happy consequence, and it is worth stating because it removes the largest
structural risk every other library in this ecosystem carries: **`nregex` makes
no syscall.** There is no device to double, no terminal to skip, no network to
mock. The entire suite runs anywhere, under a debugger, forty times over, from
cycle 0.0.

---

## Phase 0 — the library, bottom-up

| Cycle | Topic | Gated on |
|---|---|---|
| **0.0** | **Foundations** — the language probes, the harness, `src/core/` — **DONE 2026-09-26, archived to [`done/0.0/`](done/0.0/README.md).** The sixth W-22 audit ACCEPTED the close at compiler `c970483`, after five refusals — three on 2026-09-06, two on 2026-09-25 — and two inserted subcycles, 0.0.4d (`Vec` move-only) and 0.0.4e (the re-pin that refused the loan). The close is [`done/0.0/0.0.5.md`](done/0.0/0.0.5.md) §13 | — |
| **0.1** | **The pattern parser** — syntax to AST, an explicit stack, byte-accurate errors — **DONE 2026-10-08, archived to [`done/0.1/`](done/0.1/README.md).** Its audit ACCEPTED it once C1 was fixed — `regex_escape`'s text read as a POSIX class straight after a nested class's `[`, the one wrong answer, fixed first — and the close is [`done/0.1/0.1.6.md`](done/0.1/0.1.6.md), its §2 the audit's twenty-two findings, one row each | 0.0 |
| **0.2** | **The HIR** — desugaring, normalisation, computed properties, literal extraction — **CLOSED 2026-10-20, archived to [`done/0.2/`](done/0.2/README.md): [`0.2.0`](done/0.2/0.2.0.md), the arena, [`0.2.1`](done/0.2/0.2.1.md), the desugaring, [`0.2.1a`](done/0.2/0.2.1a.md), the adoption of compiler `7e91730`, [`0.2.2`](done/0.2/0.2.2.md), the repetition product, [`0.2.3`](done/0.2/0.2.3.md), normalisation, [`0.2.4`](done/0.2/0.2.4.md), the computed properties, [`0.2.5`](done/0.2/0.2.5.md), literal extraction, and [`0.2.5a`](done/0.2/0.2.5a.md), the adoption of compiler `c9baa9e`, done, and [`0.2.6`](done/0.2/0.2.6.md), the close — `check_hir_kinds_total` live, the documents audit's RA-9 … RA-13 and the carried items triaged, a HIR compared by its dump text** | 0.1 |
| **0.3** | **Unicode** — generated tables, properties, scripts, simple case folding — **NEXT: [`0.3.0`](0.3/0.3.0.md), the generator, planned at cycle 0.2's close** *(2026-12-16, cycle 0.3.0a, RX-249 … RX-259: [`0.3.0a`](0.3/0.3.0a.md), the adoption of compiler `84f79d41`, ran first and is DONE; `0.3.0` is still NEXT)* | 0.0 |
| **0.4** | **UTF-8 automata** — codepoint ranges to byte ranges, alphabet compression | 0.3 |
| **0.5** | **The oracle** — the naive reference matcher, and the conformance corpus | 0.2, 0.3 |
| **0.6** | **The NFA compiler** — HIR to program, the instruction set, the bounds | 0.4, 0.5 |
| **0.7** | **The Pike VM** — the reference engine, captures, leftmost-first | 0.6 |
| **0.8** | **The lazy DFA** — the state cache, its budget, the fallback | 0.7 |
| **0.9** | **Prefilters and the meta-engine** — literal scanning, the deterministic choice | 0.8 |
| **0.10** | **The public API** — `Regex`, `Cache`, `Match`, `Captures`, iterators, replacement | 0.9 |
| **0.11** | **The optional engines** — the one-pass NFA and the bounded backtracker | 0.10 |
| **0.12** | **Hardening** — the fuzzers, the linear-time property test, the verification obligations | 0.11 |
| **0.13** | **Performance** — benchmarks, baselines, the regression gate, the SIMD measurement | 0.12 |
| **0.14** | **The dogfood consumer** — a real program, written against the library by a user of it | 0.13 |
| **1.0** | **Release** — documentation, the API freeze, the one-arm contract, versioning | 0.14 |

---

## What each cycle produces

### 0.0 — Foundations — **DONE 2026-09-26: the sixth audit accepted the close, and the cycle is archived in [`done/0.0/`](done/0.0/README.md).**

> **Closed 2026-09-26, at compiler `c970483`.** The sixth W-22 audit — narrow by
> design, over 0.0.4e's re-pin against the fifth audit's 23-item checklist — met every
> item and returned ACCEPT with five non-blocking findings; the close answered them
> and archived the folder ([`done/0.0/0.0.5.md`](done/0.0/0.0.5.md) §13). The notes
> below are this section's history, kept as written: five refused closes, and what
> each refusal found. *(The heading read "NOT CLOSED. The close was refused on
> 2026-09-06 and the archive was reversed." until this close.)*

> **This row said DONE and archived for four hours and it was wrong.** Cycle
> 0.0's close was reported `READY-TO-CLOSE`, passed by an independent verifier
> on eight checks, and then **refused by the W-22 audit** on two blocking
> findings in `src/core/` — a use-after-free the shipped suite constructed and
> declined to read, and a non-terminating `vec_reserve`. The cycle's own record
> ([`done/0.0/0.0.5.md`](done/0.0/0.0.5.md) §8) has the triage. The archive move was
> reversed with one `git mv`, because a cycle folder in `done/` is a claim that
> the cycle is finished, and leaving a false claim in place in order to keep a
> tidy directory is the defect class this cycle spent five subcycles finding.
> **`meta/roadmap/done/` stays empty until a cycle is genuinely accepted**, and
> the rule that archived notes are never rewritten stays absolute — which it
> could not have done if the blocking fixes had been made to files sitting
> inside `done/`.

> **Resumed 2026-09-25 at compiler `c3bdae2`, after a third refused close and
> the libraries' pause for the compiler's cycle 1.5.** The tree does not compile
> at that pin, so the adoption comes first — [`done/0.0/0.0.4b.md`](done/0.0/0.0.4b.md) and
> [`done/0.0/0.0.4c.md`](done/0.0/0.0.4c.md) — and the close is re-attempted after them,
> against the third audit. **The re-attempt is [`done/0.0/0.0.5.md`](done/0.0/0.0.5.md)
> §10**: seven findings, seven lines, six fixed and one open against the board's
> question 9. It reports `READY-TO-CLOSE`, not closed: the tree it leaves has not
> been seen by an audit, which the cycle's gate requires.
>
> **The fourth audit refused that tree too, the same day, and the author answered
> question 9.** Its triage is [`done/0.0/0.0.5.md`](done/0.0/0.0.5.md) §11: 8 findings, 8
> lines, RX-157 … RX-160. **`Vec` becomes move-only by construction as subcycle
> 0.0.4d, BEFORE cycle 0.0 closes** — so the next act is 0.0.4d's plan, and the
> fifth audit sees both.
>
> **0.0.4d landed 2026-09-25** (`done/0.0/0.0.4d.md`), RX-161 … RX-164: the five copy
> shapes are refused, `Bytes.buf` is hidden and A′ replaces P-1; the LOAN is
> pinned against a compiler defect, and whether the close waits for its fix is the
> author's.
>
> **The fifth audit refused the close as well, the same evening** — one blocking
> finding, BL-9: the harness's "one reading of source" read a lone carriage return
> as a line end and an escaped import path as its text, and the skip's two
> defences shared that reader, so two CRs took a red unit out of a GREEN run. Its
> triage is [`done/0.0/0.0.5.md`](done/0.0/0.0.5.md) §12: 7 findings, 7 lines, RX-165 …
> RX-167 — every `.npk` read as bytes, a path decoded as the compiler decodes it,
> the skip's second defence asked of `npkc`, and two more second-handle shapes
> pinned. **The close waits for the loan's refusal** — DEF-102's
> `NITPICK-TYPE-085`, the compiler's 1.6.0 step 3g, not in `c3bdae2` — which is
> the author's question 10 and a separate re-pin subcycle.
>
> **0.0.4e re-pinned to `c970483`** ([`done/0.0/0.0.4e.md`](done/0.0/0.0.4e.md)), RX-168 …
> RX-170: the loan and the generic pass-out refused and their pins moved to the
> rejection suite; `vec_get` bounded by `T: Pod`, because DEF-104's gate refused the
> old body at every `T`; `vec_pop`'s move spelled; the harness's block-string close
> moved with the compiler's lexer. The close waits for an audit that has seen it.

**What it has produced so far**, against what this section planned: **25** probes
rather than fourteen (five questions split into a positive and a negative half
that neither file could carry alone), all with recorded verdicts; a harness of
**108 units** in about 35 s with a self-check that runs first and proves the
runner can fail eight of eleven ways; **seven** tree checks; `src/core/`'s five
modules with 18 unit programs; and **33 numbered decisions**, RX-110 … RX-142.
**These numbers moved after the close was refused**, which is the point of
refusing it: the audit triage added five unit programs, a seventh tree check and
an executable RX-120 assertion. Take them from a green run's summary.
*(At compiler `c3bdae2`, after cycle 0.0.4b: **27** probes, **146** units,
`src/core/` with **35** unit programs, and decisions through RX-152.)*
*(After cycle 0.0.4c, the same compiler: **158** units — the seal's five
rejection fixtures, its positive twin `sealed_reads`, and the parse sweep's six
more files — `src/core/` with **36** unit programs, and decisions through
RX-153.)*
*(After the close's third audit triage, the same compiler: **174** units — eight
owning-element units, one per `Vec` verb, and the parse sweep's eight more files
— `src/core/` with **44** unit programs, **eight** tree checks, a self-check of
**15** cases, 11 live, and decisions through RX-156.)*
*(After the close's fourth audit triage, the same compiler: **194** units — seven
alias units pinning N-15's reach, a same-shape control, a `Bytes` copy refused,
probe 15, and the parse sweep's ten more files — **28** probes, `src/core/` with
**52** unit programs, a self-check of **19** cases, 15 live, and decisions through
RX-160.)*
*(After cycle 0.0.4d, the same compiler: **210** units — the five copy units moved
to the rejection suite, `bytes_buf_ptr_write`, three loan units and the positive
twin `vec_moves`, probes 16, 16b and 17, and the parse sweep's eight more files —
**31** probes, `src/core/` with **51** unit programs, and decisions through
RX-164.)*
*(After the close's fifth audit triage, the same compiler: **214** units — two
units pinning second handles on a move-only `Vec`, a `for` binding and a generic
pass-out, and the parse sweep's two more files — `src/core/` with **53** unit
programs, a self-check of **24** cases, 20 live, and decisions through RX-167.)*
*(After cycle 0.0.4e, at compiler `c970483`: **218** units — six loan and pass-out
units and `vec_owning_get_moves_out` moved to the rejection suite, probe 15 and probe
17 crossed, probe 18 and `loan_spellings` added, and the parse sweep's two more files
— **32** probes, `src/core/` with **47** unit programs, and decisions through
RX-170.)*
*(At the close, the same compiler: **220** units — `vec_get_pod_struct`, a consumer's
own `Pod` for a POD struct through `core.npk`'s re-exports, the sixth audit's N-30,
and the parse sweep's one more file — `src/core/` with **48** unit programs.)*
*(After cycle 0.1.0b, at compiler `5fbaf4a`: **250** units — probe 18 moved into
`refused/`, a probe split of 24 / 8; the runner holds the manifest's target pins and
counts rejection sites, and its self-check has **30** cases, 26 live; decisions through
RX-180.)*
*(After cycle 0.1.1, the same compiler: **260** units — five unit programs for the core
grammar and its error text, and the parse sweep's five more files; `PatternErrorKind` at
thirty-six; decisions through RX-187.)*
*(After cycle 0.1.1b, the same compiler: **238** units — the ten owning-element units and
`vec_oob_free_owning_after_free` retired with `Vec<T: Copy>`, and the parse sweep's eleven
fewer files — `src/core/` with **37** unit programs; decisions through RX-190.)*
*(After cycle 0.1.2, the same compiler: **242** units — probe 19 and `parse_nest_deep`, each
run as a program and swept as a root — **33** probes, split 25 / 8; **nine** tree checks,
`check_no_recursion` the ninth; a self-check of **32** cases, 28 live; decisions through
RX-195.)*
*(After cycle 0.1.3, the same compiler: **246** units — `parse_classes` and
`parse_class_refusals`, each run as a program and swept as a root; decisions through
RX-201.)*
*(After cycle 0.1.4, the same compiler: **254** units — `parse_escapes`, `parse_escape_refusals`,
`parse_flags` and `parse_flag_refusals`, each run as a program and swept as a root; a self-check
of **33** cases, 29 live; **thirty-eight** pattern error kinds; decisions through RX-208.)*
*(After cycle 0.1.5, the same compiler: **258** units — `parse_declined` and `regex_escape`, each
run as a program and swept as a root; decisions through RX-213.)*
*(After cycle 0.1.6a, the same compiler: **258** units, no file added; decisions through RX-218.)*
*(After cycle 0.1.6b, the same compiler: **260** units — `parse_fuzz`, run as a program and swept as a root; **ten**
tree checks, `check_error_kinds_tested` the tenth; a self-check of **34** cases, 30 live; decisions through RX-221.)*
*(After cycle 0.2.0, the same compiler: **283** units — `src/unicode/class_range.npk`, `src/hir/repr.npk` and
`src/hir/dump.npk` swept; nine unit programs of the HIR's, each run as a program and swept as a root; one refusal,
judged and swept; decisions through RX-225.)*
*(After cycle 0.2.1, the same compiler: **294** units — `src/hir/build.npk` swept; four unit programs of the HIR's,
each run as a program and swept as a root, and two pending until cycle 0.3.4, swept and printed outside the count; a
self-check of **35** cases, 31 live; decisions through RX-229.)*
*(After cycle 0.2.1a, at compiler `7e91730`: **294** units, no file added — every slice the tree holds the
read-only view, `fixed uint8[]`, and LLVM 20.1.8; decisions through RX-231.)*
*(After cycle 0.2.2, the same compiler: **302** units — the repetition product's four unit programs, each swept by
the parse stage too; two pending outside them; decisions through RX-234.)*
*(After cycle 0.2.3, the same compiler: **318** units — `src/hir/normal.npk` swept; normalisation's seven unit programs, each
run as a program and swept as a root, and its oracle test pending until cycle 0.5.5, swept and printed outside the count
with the two before it; decisions through RX-237.)*
*(After cycle 0.2.4, the same compiler: **334** units — the computed properties' eight unit programs, in `repr.npk`, each
run as a program and swept as a root; three pending outside them, as before; decisions through RX-240.)*
*(After cycle 0.2.5, the same compiler: **347** units — literal extraction's six unit programs, in `repr.npk` and
`dump.npk`, each run as a program and swept as a root, and its property test pending until cycle 0.5.5, swept and printed
outside the count with the three before it; decisions through RX-243.)*
*(After cycle 0.2.5a, at compiler `c9baa9e`: **347** units, no file added — the explicit stack's field `frames`, since a
keyword names nothing at that pin; decisions through RX-245.)*
*(After cycle 0.2.6, the close, at compiler `c9baa9e`: **347** units, no file added; a self-check of **36** cases, 32
live, and **eleven** tree checks, `check_hir_kinds_total` live; decisions through RX-248; cycle 0.2 archived to
`done/0.2/`.)*
*(2026-12-16, cycle 0.3.0a: the pinned compiler is `84f79d41` (landing 177d2v), taken directly from `c9baa9e`, and the three
figures above are `c9baa9e`'s; the counts at the new pin are the runner's, in the subcycle's record; decisions RX-249 …
RX-259, CI holding LLVM's asset to its digest among them.)*

**Two probes refuted their own hypothesis**, which is the cycle's best return:
`probe06b`'s slice return was *expected refused* and is **accepted** (a compiler
defect, not a licence — RX-112), and `probe08b`'s unguarded read was claimed to
**trap** and does not — it returns an unrelated heap word, which added
`SAFETY.md` §5.3 and made the accessor pair the only bounds check this library
has (RX-111).

The findings a sibling repository should read are `done/0.0/0.0.5.md` §A —
25 of them — and §D, *what cycle 0.0 taught*.

The **language probes** first: fourteen small programs asking the compiler
whether the shapes this design depends on are spellable — a POD instruction
array, a payload enum in a `pick`, an explicit-stack parser, a `SparseSet` over
two `Vec`s, offsets-not-slices, `string_bytes`'s borrow edges, and — expected
to **fail** — a `comptime` pattern walker (O-G1). *A construct that parses is
not a construct that works*: the compiler's cycle 0.4 was mostly repair, and
every repair dated to the cycle that had parsed the construct.

Then the harness, its self-check, the tree checks, and `src/core/` —
`Vec<T>`, `Bytes`, `ByteSet`, `SparseSet`, `limits.npk`.

### 0.1 — The pattern parser
`src/syntax/`: the grammar in `specs/SYNTAX.md` §1, an explicit stack bounded
by `NREGEX_NEST_DEPTH`, byte offsets on every error, and every
`PatternErrorKind` in §9 provoked by a test.
*(2026-10-08, cycle 0.2.0 — RX-219: or listed in `SYNTAX.md` Y-25's table with the cycle that will provoke it, as the
Gate's note below says — four were at the cycle's close, none the parser's to raise.)*

**Gate:** every kind in §9 has a test that produces it, and
`check_error_kinds_tested` is green — a kind nothing can produce is a promise
the documentation makes and the code does not keep.
*(2026-10-08, cycle 0.1.6b — RX-219: or is listed in `SYNTAX.md` Y-25's table with the cycle that will produce it — four
are, none the parser's to raise — and the check holds the table both ways.)*

### 0.2 — The HIR
`src/hir/`: the flat POD arena, the nine kinds, the desugaring table, the four
computed properties in one bottom-up pass, literal extraction, and
normalisation to a canonical form.

**Gate:** structurally equal patterns produce byte-identical HIR dumps, and
`NREGEX_REPEAT_PRODUCT` refuses `((a{1000}){1000}){1000}` at the third `{1000}`
— before the memory is requested.
*(2026-10-10, cycle 0.2.2 — RX-233: at its second `{1000}`, byte 10, where the product first passes the bound, 100 000.)*

### 0.3 — Unicode
`tools/gen_unicode.py`, the committed tables, the regeneration check, the
property and script lookups with UAX #44 loose name matching, and simple case
folding computed as an orbit over the inverse fold map.

**Gate:** `(?i)k` matches `U+212A` and `(?i)s` matches `U+017F`. Those two
assertions are the whole reason folding is a table and not `± 32`.

### 0.4 — UTF-8 automata
`src/compile/`: codepoint ranges split at the encoding-length and prefix
boundaries into products of independent byte ranges, and the alphabet
compressed into equivalence classes.

**Gate:** a property test — for every byte pair in the same equivalence class,
every instruction accepts both or neither — and a round-trip test asserting the
union of the produced byte sequences is exactly the input codepoint range.

### 0.5 — The oracle
`tests/oracle/`: a deliberately simple backtracking matcher over the HIR,
importing nothing from `src/` but `core` and `hir`. Plus the corpus runner and
the first fixtures.

**Written before any real engine, deliberately**, and tested against
hand-written cases, so that everything from 0.6 onward is developed against an
instrument that already works.

### 0.6 — The NFA compiler
HIR to the eight-instruction program, repetition expanded under the bound, the
unanchored `.*?` prefix and the anchored entry point, capture slots emitted
only when wanted, and the stable text dump that makes a program a fixture.

**Gate:** compiling the same pattern twice is byte-identical, and the dump
round-trips.

### 0.7 — The Pike VM
The reference engine: two `SparseSet`s, deduplication by program counter,
insertion-ordered thread priority, per-thread captures, and the transitive
zero-width closure.

**Gate:** the oracle and the Pike VM agree over the whole corpus — and
`RX-072`'s linear-time property test goes live and stays in the gate for every
cycle after this one.

### 0.8 — The lazy DFA
On-demand state construction over the compressed alphabet, the bounded cache,
clearing, and the fall-back-to-Pike-VM rule.

**Gate:** the DFA and the Pike VM agree over the whole corpus, including with
the cache forced to a size that makes it clear constantly.

### 0.9 — Prefilters and the meta-engine
memchr, the first-byte set, the literal prefix, and the deterministic choice
rule with `force_engine` and `last_engine`.

**Gate:** the corpus green through every engine and with each optimisation
disabled in turn — RX-041 in full for the first time.

### 0.10 — The public API
`src/api/`: `Regex`, `Cache`, `Match`, `Captures`, the three iterators, the
template replacement, and the inspection functions. The first program a
consumer could write.

### 0.11 — The optional engines
The one-pass NFA and the bounded backtracker, each checked against the Pike VM
over the whole corpus before it is allowed into the meta-engine's decision.

### 0.12 — Hardening
The pattern fuzzer and the haystack fuzzer with their stated invariants, the
linear-time property test swept over a generated pattern family,
`// stress: 40` on anything with a timing dimension, and
`specs/VERIFICATION.md`'s obligation list reconciled against what the code
actually generates.

### 0.13 — Performance
`harness/bench.py`, the six benchmarks, the committed baselines, the 20% gate
on **steps**, and the two measurements the plan has been deferring: the SIMD
memchr against the scalar one (O-F1, O-G4), and the step counter's cost
(O-P1).

### 0.14 — The dogfood consumer
A real program in `examples/` — a `grep`-shaped tool (Q-2) — written against
the library as a consumer, with every friction recorded and triaged as a
defect, a gap, or an accepted cost.
*(2026-10-10, cycle 0.2.2 — the ecosystem audit's E2-6: not in `examples/`. RX-101 puts `grep` in `nitpick-posix`, as
the cycle's own README says.)*

### 1.0 — Release
`docs/` written, the public API frozen and enumerated, the **one-arm
`failsafe` contract** published, examples for every entry point, and the
version policy.

---

## Post-1.0, as a map rather than a plan

| Cycle | Topic |
|---|---|
| **1.1** | `RegexSet` — the multi-pattern API over the format 1.0 already reserves (Q-3) |
| **1.2** | The reverse DFA and one-pass capture path, if 0.13's measurements say captures are the bottleneck |
| **1.3** | Full case folding, if a consumer arrives needing it (O-U1) |
| **1.4** | Verified build — `nregex`'s obligations through the compiler's `npkg verify`, once that reaches libraries |

---

## Ordering notes

- **The probes come first, in 0.0, not last.** Fourteen small programs asking
  the compiler whether the design is spellable. One of them (09) is expected to
  fail, and its failure is the evidence for O-G1's request.
- **The harness comes first too.** It is how every later cycle is tested, and a
  suite written after the code is a suite shaped by the code.
- **The oracle precedes every engine** (0.5, before the compiler at 0.6). An
  instrument co-developed with the thing it judges tends to agree with it.
  Written first and tested against hand-written cases, it is a working checker
  on the day the first engine's first line is written.
- **Unicode (0.3) does not depend on the parser (0.1)** and could run in
  parallel with 0.1 and 0.2 if there were two writers. It is placed after them
  because the HIR is what consumes the tables and building a table with no
  consumer is how a table gets the wrong shape.
- **Every engine cycle's gate is agreement, not correctness.** 0.7 is gated on
  agreeing with the oracle, 0.8 on agreeing with 0.7, 0.9 and 0.11 on agreeing
  with everything before them. That is RX-041 as a schedule.
- **The linear-time property test enters the gate at 0.7 and never leaves.** It
  is the test that would be quietly dropped when it goes red under a refactor,
  and RX-003 is the claim it is the only evidence for.
- **Performance is 0.13, after hardening.** Measuring an implementation that is
  still changing measures noise, and the two open measurements (O-F1, O-P1) are
  both decisions that want a stable subject.
- **A decision precedes the cycle that needs it.** Each cycle's README lists
  its open questions; a cycle whose questions are open is not ready to start.

---

## What to expect, from the compiler's experience

**A construct that parses is not a construct that works.** Most of the
compiler's cycle 0.4 was repair, and every repair dated to the cycle that had
parsed the construct. Here: a program that compiles is not a program that
matches, and the cross-engine agreement runner is the analogue of the sweep
that found those.

**An analysis that is right on straight-line code and wrong after a merge
passes every test written the easy way.** Here: an engine that is right on a
simple pattern and wrong on one with an ambiguous quantifier; a parser that is
right on a whole pattern and wrong when a construct spans a buffer boundary.
Both have a dedicated test shape — the generated corpus and the fuzzers.

**Every hole was found by a check that diffs two lists, and none by a test.**
`specs/TESTING.md` §8 is this library's list of such checks, and the plan
schedules each one in the cycle that creates what it diffs.

**A suite that only ever agrees with what it is handed is worse than no
suite.** The harness self-check (V-20) is not optional and runs first — and
its most important case is the one where a fixture passes under one engine and
fails under another, because that is the case proving RX-041 is doing work.

---

## The cycle-numbering convention

Cycle numbers sort lexically only up to `0.9`; `0.10` sorts before `0.2` in a
plain listing. The compiler hit this and chose correctness over comfort, and so
does this plan: **the table above is authoritative over lexical order.**
Renumbering to keep single digits would invalidate every cross-reference the
moment a cycle is inserted, which is a cost the compiler project has paid
twice.
