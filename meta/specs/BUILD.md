# Building, testing, and the module conventions

How `nregex` is built today, how it will be built when the tooling catches up,
and the file-and-import conventions everything in `src/` follows.

---

## 1. What cannot build this yet, measured

Read at the compiler's commit for cycle 1.5.0:

- **`npkg build` is the compiler's own bootstrap ladder.** It assembles
  `runtime/npkrt.ll` and `bootstrap/seed/stage1.ll` into a builder, has that
  builder compile `[build] entry`, scans, links, and names the result `npkc`.
  There is no generic-project path and no `target = "library"` behaviour; the
  key is accepted by the schema and read by nothing.
- **`[dependencies]` resolves to nothing.** The loader's dependency-root list
  (`RootList`, `src/frontend/resolve_path.npk`) is created empty in
  `src/driver/pipeline.npk` and `rootlist_add` is never called. A
  `use "nregex/api.npk"` path — the dependency-root form — resolves against an
  empty set. Only `./` and `../` paths work.

**Decision RX-004: `harness/` builds and tests `nregex` until `npkg` can, and
retires into it.** That is precisely the relationship `bootstrap/harness/` has
to `npkg` in the compiler repository, including the part where both run side by
side and a parity stage holds them to each other before the older is retired.
Python is not a dependency violation: **zero-dependency governs the artifact,
not the workbench** — the compiler's `ORCHESTRATION.md` §6 says so in as many
words, about valgrind — and the compiler's own harness is Python for the same
reason.

---

## 2. The build, step by step

```
a PROGRAM ROOT  (and every module it reaches by `use`, including src/lib.npk)
   → npkc              →  build/<program>.ll
   → IR call-edge scan, differential against the baseline (B-2a)
   → llc               →  build/<program>.o       at the manifest's flags
   → undefined-symbol scan, differential against the baseline (B-2)
   → ld.lld -static    →  build/<program>         one program object + npkrt.o
   → run, judged by its exit code

and again, on the check leg (B-3):
   the same .ll → opt -O2 → llc -O2 → the symbol scan → ld.lld → run
                                      (minting direction only: `opt` legitimately
                                       REMOVES symbols — measured 29 → 28)
```

**Rule B-0 (RX-115) — the unit `npkc` accepts is a program root, and there is no
library object.** This diagram used to start at `src/lib.npk` and produce
`build/nregex.o`. Neither is achievable at compiler commit `950bb1d`: every file
in `src/` compiles at **`npkc` exit 0** and every one is then refused by `llc`
with `use of undefined value '@npk_failsafe'`, because `npkc` emits calls to
that symbol into every translation unit and never emits a `declare` for it. A
program is saved by its own `failsafe` producing a `define`; a library file has
nothing to produce one and, under D-248, may not. So **the library reaches the
compiler only by being imported from a program root**, and
`tests/conformance/import.npk` is the smallest such root.

`npkc src/lib.npk` is still worth running — it parses and resolves the whole
module graph, which is a real check — but **it is not evidence that the library
builds**, and `npkc` exiting 0 has never meant a program is well-formed
(registry O-N11). `nitpick.toml`'s `[build] output = "build/libnregex"` is kept
and annotated: it is the key `npkg` will read the day O-G3 closes, not a
description of anything that exists. Provisional workbench **O-N14**.

**B-0's mechanism expired at `94874ce`, and the rule did not — RX-151 (cycle
0.0.4b, 2026-09-25).** Since `94874ce` `npkc` declares `@npk_failsafe` in every
module that calls it (O-N14's recommendation, made upstream; measured at six
pins, `llc` refusing only at `950bb1d`), and at `c3bdae2` every one of the
thirteen files in `src/` compiles **and assembles**. The object is still not a
library: it links neither alone (`ld.lld: undefined symbol: npk_failsafe`, and
`main`) nor beside a program, because a program's object already carries every
function it reaches, as a global, and the module's object duplicates it —
`ld.lld: duplicate symbol` (`npk.bytes.bytes_init`, `npk.vec.vec_oob`,
`npk.sparseset.sset_init`, each module beside its own unit program). So the
unit is still a program root and the library is still consumed as source; the
reason is the link, not the assembler.

**Rule B-1.** Every tool invocation is built from `nitpick.toml`'s
`[toolchain]` lists. No tool ever runs at its own defaults — `llc` defaults to
`-O2` and would optimise a build the manifest declined, which cost the compiler
project a measured 25× on one module.

**Rule B-2 (amended by RX-116).** The undefined-symbol scan is a **build step,
not a test**, and it is **differential**, not an allowlist.

**`nregex` makes no syscall at all** (RX-008), and that rule is unchanged. What
changed is how it is checked. An absolute allowlist of *"the allocator,
`memcpy`/`memset`, the string primitives"* cannot express it, because there is no
library-only object to scan (B-0) and a whole-program object carries the
prelude's floor whatever the library contains: the consumer in
`tests/conformance/` — which calls nothing — has **29** undefined symbols,
including `npk_open`, `npk_read`, `npk_write` and `npk_sys6`, and `opt -O2`
removes exactly one of them.

So the harness builds a **baseline**: an empty `main`, a `failsafe`, importing
nothing. The undefined-symbol set of every `nregex` program object must **equal**
the baseline's, and anything in one and not the other is attributable to this
library and fails the run. The baseline's set is committed, so a prelude change
in a moving compiler is a visible one-line update rather than a mysterious red.
Measured at `950bb1d`: baseline 29, consumer 29, symmetric difference empty.
The baseline program and its two committed sets are `harness/baseline/`.

**Rule B-2b (RX-131) — the equality above became an emptiness claim about
nothing when the prelude was trimmed, so the difference is now a REVIEWED
RESIDUE LIST.** The compiler's D-262 (its 1.5.2d) emits a prelude item only if
it is REFERENCED. Re-measured at `3d15ac9`: the floor is **2** undefined symbols
(`npk_dalloc`, `npk_ofd_close`) and **2** call edges, both from the drop glue,
against 29 and 237 before. *(At `c3bdae2` — cycle 0.0.4b, RX-148 — the floor is
**5** symbols and **4** edges: `__morestack` (the compiler's D-305) and
`failsafe`'s own `npk_trap` and `npk_chain_reset`, with the edges
`npk_failsafe → npk_chain_reset` and `npk_failsafe → npk_trap`; the two left
`RESIDUE.txt`, because a residue entry is what this library needs beyond the
floor.)* An object's undefined set is therefore exactly what
the program uses, and a four-line program making one `wild` block already
differs from the floor by three symbols — so the equality would fail on every
correct program in this library.

The `got - base` direction is now diffed against
`harness/baseline/RESIDUE.txt`: one line per symbol with **its reason**,
committed, refused at read time if the reason is missing, and checked **both
ways** so an entry no program references fails the run too. It is the absolute
allowlist the paragraph above says cannot be expressed — which was true while
the prelude was emitted whole, and is not any more. RX-120's kernel deny list is
applied on top and independently, so no edit to that file can admit a syscall.

**And this layer can now see a syscall, which RX-120 measured that it could
not.** At `950bb1d` a `sys(39i64)` program had the same 29 undefined symbols as
the floor, because `npk_sys6` was already the prelude's. At `3d15ac9` the floor
has no `npk_sys6` and the difference is exactly that symbol. **RX-120's second
layer stands regardless** — it names the calling function and survives a prelude
that emits `npk_sys6` again — and what is corrected is one supporting clause
inside it, not its decision.

**Rule B-2a (RX-120) — and the symbol difference is not enough, because it
cannot see a syscall.** A second layer scans the **-O0 IR's call edges**: every
`(enclosing function, callee)` pair whose callee is declared and not defined in
the module. A pair the program has and the baseline does not was written here,
and if its callee reaches the kernel or a descriptor it is a red run, named with
the function it is in.

The reason is measured, not argued. Two four-line programs at `950bb1d`
differing only by a `sys(39i64)` call in `main`:

| | undefined symbols | `call i64 @npk_sys6` sites |
|---|---|---|
| baseline | 29 | 2 |
| the same program plus one `sys(…)` | 29 | 3 |

The symmetric difference of the symbol sets is **empty**. `npk_sys6` is already
in every object because the prelude's `ByteReader.seek` and `std_dup` call it,
so **a program that starts making syscalls adds no symbol**, and B-2's first
layer reports a clean run over it. Cycle 0.0.2's own acceptance item — *"a
deliberately introduced `sys(…)` call fails `check_no_syscalls`, by name"* —
could not have been met by the instrument that was specified for it.

Three things the first run over the real suite forced, each of them a false
positive on all sixteen probes *(the suite held sixteen `program`-stage probes
when this was measured at 0.0.2; it holds **22** today, at `c3bdae2`, 27 counting
`refused/` — the number is left as the historical one because it describes that
run, and flagged because the next sentence's is not)*:

- **`llvm.*` is not the floor.** `llvm.sadd.with.overflow.i64` is declared,
  never defined, and is an *instruction* — it reaches no symbol table.
- **Compiler-generated glue is numbered and the number moves.** The baseline's
  `npk.drop.365` is probe04's `npk.drop.367`; the trailing digits are not part
  of a function's identity and are normalised away.
- **The list is a DENY list, not a permit list.** A permit list has to swallow
  `npk_trap`, the `defer` chain (`npk_chain_push`/`npk_chain_reset`), the
  allocator and `npk_string_concat`, which is most of what any program calls.
  What RX-008 forbids is *reaching the kernel*, and that is seven symbols:
  `npk_sys6`, `npk_open`, `npk_read`, `npk_write`, `npk_ofd_close`,
  `npk_io_register`, `npk_io_unwatch`.

**Rule B-2b (RX-121) — both layers apply to an `nregex` PROGRAM, which is one
whose module graph reaches `src/`.** RX-116's rule says *"every `nregex`
program object"* and the distinction is load-bearing: `tests/probe/` holds
**language** probes that import nothing from `src/` and never will
(`tests/probe/README.md` P-1). They allocate, they trap, they `await`. Holding
them to a library's zero-syscall rule costs the check its teeth — the residue
over **the 19 program-stage probes** is `npk_trap`, the `defer` chain, the
allocator and `npk_string_concat`, and widening the rule to swallow those would
swallow a real finding with them. *(This said "over the sixteen" in the present
tense until cycle 0.0.5, describing a suite three probes smaller. The harness
prints the number it actually ran on, per run, precisely so this sentence never
has to be the source of truth — read that instead.)* **The harness says, per run, how many units the scans
ran on and how many they did not**, because a check that quietly did not apply
reads exactly like one that passed.
*(Amended 2026-09-25 by RX-157: the module graph is read the way the compiler
reads it — `harness/lexical.py`, the harness's one reading of source. The walk
took any line beginning `use "` for an import, so it followed a `use` inside a
`/* */` block and missed a `pub use`.)*
*(And by RX-165, the fifth cycle 0.0 audit's BL-9: each file is opened as bytes
and a path is the literal's decoded value. A `// note<CR>/*` above a real `use`,
and a path spelled with `\x2f`, each answered "does not reach `src/`" — so
neither scan ran over a `sys(39i64)` in `src/`, `213/213` GREEN.)*

**Rule B-3.** The optimised leg runs on every program, every time: the same
program re-emitted through `opt -O2` + `llc -O2` must produce the **same exit
code**, and the zero-dependency scan is repeated on the optimised object
because `opt` may mint libcalls. This is the compiler's 1.3.8 instrument, and
its first run there found a real defect that had passed for six cycles.
*(A pending unit included, since RX-159: until the fourth cycle 0.0 audit (N-19)
one returned before its optimised leg was built, and "every program" here was
true of every program but those. B-5b says what it is held to.)*

**Rule B-4 — reproducibility.** Two builds of the same tree from different
working directories produce byte-identical IR. `nregex` inherits this from the
compiler (D-078, D-204, D-236) and the harness has a `repro` stage that
measures it.
*(2026-10-01, cycle 0.1.2 — RX-195: each of the two copies carries the manifest, so
each is a tree of its own and renders its paths as the tree it came from does (B-4c),
and the second sits below a decoy manifest on every run. Until then a `TMPDIR`
inside this repository failed the stage on an unchanged tree: the compiler's walk to
its manifest root (D-236) went past the copies to the repository's own.)*

**Rule B-4c (RX-133) — an emission depends on a file's POSITION IN ITS TREE and
not on how the compiler was invoked, and CI records the compiler's own digest
because of it.** D-236 renders every site-table path relative to the **manifest
root** — the directory holding `nitpick.toml` — so the working directory and
whether the argument was absolute or relative change nothing, while moving a
file *within* the tree changes the bytes. Measured here with four controls at
`3d15ac9`: three invocations sharing no directory, no argument form and no
common working directory emitted byte-identical IR; the same source copied to a
sibling directory whose name is eight characters longer emitted 24 more bytes,
one per character per site row.

Two things follow, and the second is the point. **State the rule as
tree-position-dependent rather than "path-dependent"** — the looser wording
reads as *"an emission cannot be compared between machines"*, which is false and
would have made the next rule pointless. And **the compiler's own emission is
therefore comparable across machines**, since `src/npkc.npk` sits at one
position relative to its own manifest on every checkout — so CI prints
`sha256sum` and the byte count for every artefact the pinned compiler's build
leaves, `npkc.ll` first. It **prints and asserts nothing**: this repository has
not been given an expected value it could honestly check against, and the
comparison belongs to whoever holds both numbers. *(Since 2026-09-27, cycle 0.1.0b,
it asserts `npkc.ll` against the pinned commit's row and prints the rest — both
numbers were held at `c970483`: RX-180, §8a.)*

---

## 3. Test stages

The harness mirrors the compiler's stage vocabulary
(`BUILD_REFERENCE.md` §7.1) so that the eventual move to `npkg` is a change of
runner and not a change of suite.

| Stage | Directory | Passes when |
|---|---|---|
| `parse` | every `.npk` in the tree | accepted by **`npkc`** with no diagnostic, each file **as a root** — ~~`tools/parse_check`~~, **B-4b (RX-124)** |
| `compile`, `kind = "positive"` | `tests/conformance/` | compiles, links, runs, and exits with the expected code (RX-117) |
| `check` | `tests/rejection/` | refused by the frontend with **exactly** the expected codes |
| `program` | `tests/unit/`, `tests/probe/` | emitted, scanned, assembled, linked, run at -O0 and again under `opt -O2`, the same exit both times |
| `corpus`† | `tests/fixtures/` | every committed pattern/haystack/expectation triple gives the expected answer, **through every engine** |
| `oracle`† | `tests/oracle/` | the naive reference matcher and each real engine agree, over a generated corpus |

† **`corpus` and `oracle` are this library's own**, not the compiler's. The rest
of the column is `BUILD_REFERENCE.md` §7.1's vocabulary exactly, so the move to
`npkg` is a change of runner and not of suite; these two are extensions and will
need a decision from the compiler, or a translation, when that move happens.

**Rule B-4b (RX-124) — and neither is `tools/parse_check`, for B-4a's own
reason.** The `parse` row above said *"accepted by `tools/parse_check`"* until
cycle 0.0.3, two rows above the `accept` row that B-4a struck for depending on a
compiler-repository tool. **It is the same tree and the same prohibition.** Read
at pin `94874ce` rather than assumed: `tools/parse_check.npk` opens with
`mod:parse_check;` and **nineteen** `use "../src/frontend/…"` imports — lexer,
parser, AST, diagnostics writer — so having it means compiling the compiler's
frontend, which RX-007 forbids depending on and W-18 forbids building from here.
`npkc` has no parse-only flag; its usage line at `3d15ac9` is
`npkc <root.npk> [-o out.ll] [--obligations DIR] [--elide …] [--extra-picky=…]`.

So the stage is **`npkc` itself, and it is strictly stronger than parsing** —
the whole frontend runs and IR is emitted. A file with no `expect-error:` must
exit 0 **with an empty diagnostic channel**, because a warning on a clean exit is
still a finding (B-6) and exit 0 is the one place nobody looks for one; a file
with `expect-error:` is held to its own codes by B-7. **Every file is judged as a
root**, including one another file imports — "each file once" means once *as
itself*, and this is what re-checks the six `src/` files that `src/lib.npk` does
not reach.

*The general lesson, and it is the second instance in this repository within one
subcycle (see RX-123):* **when a rule strikes one row of a table, read the other
rows for the same reason.** A correction stops where its author's attention
stopped.

**Rule B-4a (RX-117) — the conformance suite runs at `compile`/`positive`, and
the `accept` stage is not available to this library.** `accept` is defined as
*"accepted by `tools/check` in silence"*, and `tools/check` is a
**compiler-repository** tool `nregex` does not have and, under RX-007, may not
import. `accept` also neither links nor runs, and linking and running is the
whole point: `npkc` exit 0 does not mean a program is well-formed (registry
O-N11), and B-0 is a fresh instance of exactly that — eight files that compile
at exit 0 and are refused by the next tool in the chain.

**Rule B-4d (RX-157, RX-165) — a program suite judges every program, and the
harness reads source the way the compiler does.** `npkg`'s rule stands: a file
another file in the SAME suite imports is a helper, judged through its importer
rather than on its own. Two defences make it safe here, and **they share no
reader** — a file is skipped only when both say so:

- **the import is the compiler's.** Every `.npk` file the harness reads — this
  skip, B-2b's reach, the expectation markers and every tree check — is opened
  by `lexical.read`, as **bytes**, so `\n` is the only line end and a carriage
  return is whitespace, as in the compiler's lexer; and it is read through
  `harness/lexical.py`, which mirrors that lexer at `5fbaf4a` (re-read by B-4e
  at cycle 0.1.0b, RX-176, and unchanged since `c970483`; at `c3bdae2` until
  cycle 0.0.4e, RX-170 — the block string's close): comments (`/* */`
  does not nest), plain, raw and block strings, character literals and template
  text are not code, a template's `&{…}` is, and a `use` is the keyword followed
  by a plain string literal, `pub` or not, **whose path is the literal's decoded
  value** by the compiler's escape rules;
- **a file the COMPILER says defines `main` is never skipped.** It is a program,
  and D-248 already refuses a real import of one (`NITPICK-RESOLVE-013`), so the
  exception costs nothing legitimate. The candidate is compiled by `npkc` as a
  root and its IR asked for `@main`; one `npkc` does not compile is judged too.
  **The answer is not the reader's**, so a reader defect that invents an import
  cannot take a program out of the count. Self-check case 23 holds it to that
  with the reader stubbed to invent every import and see no code.

The run prints, per program suite, which files it judged through an importer.

The fourth cycle 0.0 audit (BL-7) measured the first gap: a `use` inside a
sibling's `/* */` took a red unit out of a GREEN run, `173/173`, exit 0 — while
the compiler read the same line as a comment. Self-check case 15 is that shape,
and case 18 feeds the reader each lexical form that has mattered (`TESTING.md`
V-20). *(Amended 2026-09-25 by RX-165, the fifth audit's BL-9. The first bullet
said the reading was the compiler's, and every caller opened files in Python's
text mode, which makes a lone CR a line end; and the path was the literal's
text, not its value. The second bullet read "a file that declares `main`",
asked of the SAME reader, and said the exception "holds whatever the reader gets
wrong next" — so `// see<CR>use …` in a sibling and `// note<CR>/*` above the red
unit's `main` defeated both at once: `209/209`, GREEN, exit 0. Case 19 is that
plant; cases 20 and 21 are the CR and the escaped path hiding a syscall from
B-2. Measured: either defence removed alone, the plant stays red; both, GREEN.)*
*(2026-10-09, cycle 0.2.1a — RX-231: "mirrors that lexer at `5fbaf4a`" — and at `7e91730`, re-read by B-4e at
cycle 0.2.1a: no span it finds moved.)*
*(2026-10-16, cycle 0.2.5a — RX-245: and at `c9baa9e`, re-read by B-4e at cycle 0.2.5a: no span it finds moved.)*

**Rule B-4e (RX-176) — every adoption re-reads what the reader mirrors.** Before
an adoption's first run at a new pin, `git diff --stat <old> <new>` over the
compiler's `src/frontend/lexer.npk`, `src/frontend/escapes.npk`,
`src/frontend/parse_decl.npk` (`p_parse_import`) and
`meta/specs/LEXICAL_REFERENCE.md`, every hunk that touches what the reader mirrors
read, and the verdict — `harness/lexical.py` moves, or it does not and why —
written in the adoption's record and in the reader's docstring beside the pin.
Self-check case 18 fixes the forms that have mattered, in Python; only a re-read
finds the next one. *(Made a rule by the ecosystem audit of 2026-09-26, its ED1:
`nitpick-time` had one, TM-202, and this repository — whose reader time's is a
port of — had none. The first re-read, `c970483` to `5fbaf4a`: a character
literal's width (DEF-145), not its span; the mirror did not move.)*
*(2026-10-01, cycle 0.1.4 — RX-202: and `LEXICAL_REFERENCE.md` §6.2, with the lexer's scan of a numeric
literal, which `harness/treecheck.py`'s literal reader for `check_constants_named` mirrors: a token from a
decimal digit through letters, digits and `_`, its base suffix and its width suffix. A change there is a
change to that reader, and self-check case 32 holds six of its spellings.)*
*(2026-10-08, cycle 0.1.6b — RX-220: and `src/frontend/numeric.npk` and `src/frontend/num_width.npk`, which `lexer.npk`
imports at `5fbaf4a` and where a literal's value is decided — `num_scan` and `num_width_of`, which that reader's
`_int_value` mirrors — and `escapes.npk`'s escapes for a character literal's code point, which its `_char_value`
reads; and self-check case 32 asks the pinned compiler about every spelling it holds, so a re-pin that moves one is a
red run and not only a re-read. `numeric.npk` and `num_width.npk` are unchanged from `c970483` to `5fbaf4a`; this list
named neither — the cycle audit's C5.)*
*(2026-10-09, cycle 0.2.1a — RX-231: the second re-read, `5fbaf4a` to `7e91730`. `lexer.npk`, `numeric.npk`,
`parse_decl.npk` and `LEXICAL_REFERENCE.md` moved: a float literal's scan (the compiler's DEF-166, DEF-164), a refused
integer literal kept a literal token, and §6.2's float production — while `p_parse_import` and `num_scan` are byte for
byte as they were, and `escapes.npk` and `num_width.npk` did not move. Neither reader moves; `harness/lexical.py`'s
docstring and `harness/treecheck.py`'s literal reader say so beside their pins.)*
*(2026-10-16, cycle 0.2.5a — RX-245: the third re-read, `7e91730` to `c9baa9e`. `lexer.npk`, `numeric.npk`, `parse_decl.npk`
and `LEXICAL_REFERENCE.md` moved: the float scan's end field renamed `tail_end`, since a keyword names no field from
the compiler's landing 113 (DEF-235); more declared names read as identifiers, a parameter's, a field's and a variant's
among them, though not a generic parameter's, a variadic's or a macro parameter's; and a note in §4, the keywords,
stating the rule for every kind of name — while `lexer_skip_trivia`, `p_parse_import`, `num_scan`, `num_width_of`,
`escape_decode` and `decode_string` are byte for byte as they were, and `escapes.npk` and `num_width.npk` did not move.
Neither reader moves; `harness/lexical.py`'s docstring and `harness/treecheck.py`'s literal reader say so beside their
pins.)*

**Rule B-1a (RX-176) — the manifest pins the target, and the runner holds every
emission it links to it.** `[toolchain]` carries `triple` and `datalayout`
(the compiler's E-8, D-322 (5), its landing 71). `harness/toolchain.py` requires
the layout to be what the pinned `opt` derives from the triple, and
`harness/build.py` requires each linked program's `target` lines to be exactly the
two pinned ones, in that order — the compiler's own `check_datalayout_pin` and
`check_module_header`, ported. Self-check cases 24 and 25 are the two reds.

**Rule B-5 — expectations live in the test file**, in the compiler's marker
grammar, marker for marker:

```
// expect-exit: 7            // expect-error: NITPICK-TYPE-046
// expect-error-at: 14:9     // stress: 40
```

Marker for marker means marker for marker: a line whose **stripped** form starts
with `//`, the body dispatched on its **prefix**, the value the **whole** rest of
the line. So `// see \`expect-exit: 94\`` is prose and
`// expect-exit: 94 -- the OutOfBounds arm` is **unreadable**, not 94 — and a
test whose expectation cannot be read is a failing test, never a silently
defaulted one.

**Rule B-5a (RX-122) — two expectations are refused at read time, and both are
refusals of something that can never be met rather than a different judgement
of something that can.**

- **`expect-exit:` above 255.** An exit status is one byte: a process that
  exits 321 reports **65**, silently, and the compiler's own reader accepts the
  321 and then compares it against a number that can only be 0–255. Nothing in
  this ecosystem carries such a value today (swept 2026-09-04), so this refuses
  no test that exists; it refuses the one somebody writes next. A negative value
  keeps `npkg`'s meaning — `run_binary` reports a killed process as
  `0 - signal`, so `expect-exit: -11` is SIGSEGV — and below −64 there is no
  such signal.
- **`stress:` below 1.** `npkg` silently clamps it to one run
  (`run_binary`: `if (runs < 1i64) { runs = 1i64; }` — read at `3d15ac9`, not
  assumed). That is not a hole there, and it is still a marker whose meaning is
  quietly rewritten, which is what this grammar exists to prevent.

**Rule B-5b (RX-146) — this runner adds TWO markers `npkg` does not have, and
each is declared here so the parity stage that retires the runner (RX-004,
O-G3) has a row for it rather than a surprise.**

- **`mem-cap-mib: N`** caps the child's address space, and runs `/bin/true`
  under the identical cap first. It exists because S-22 makes half this
  library's memory obligations invisible to `exit 0`; a marker is how a file
  asks for the instrument that can see them.
- **`pending-until: <commit> exit <N>`** marks a unit that is **correct and
  red**, because the defect it asserts against is in the pinned compiler and is
  already fixed in a commit this repository has not pinned yet. The file is
  built, linked and **run**; its actual exit is printed; and it is counted as
  **neither a pass nor a failure**, which is the rule `selfcheck.py`'s pending
  cases already follow (P-18): *a pending case is not a passing case.*

  **The marker excuses the failure it names and no other (RX-154).** It names
  the exit the unit is pending on, and a pending unit that gives **any other**
  exit, or hangs, is a **failure** — B-7's reasoning applied to this marker,
  since a unit held only to "it failed" passes for the wrong reason. A marker
  pending on the exit the file expects is unreadable: it would excuse the pass.

  **On every leg and every run (RX-159).** A pending unit is built, scanned and
  linked at −O0 and through `opt -O2` like any other (B-3), and run `stress`
  times on each leg. It is PENDING only when every run on every leg gives the
  named exit, stale only when every one meets the expectation, and a failure
  otherwise — one leg disagreeing with the other, or one run with the next.
  **What is still keyed on the exit alone:** a code is an identity, not a cause.
  A unit pending on 92 is excused for ANY `HeapOom` under its cap, and one
  pending on a trap's code for any trap of that identity — so where the defect
  allows, a pending unit exits with a code of its own, which only its own
  assertion can produce, rather than a shared trap code. *(Until the fourth
  cycle 0.0 audit (N-19) a pending unit was observed once, at −O0 only: no
  optimised build, no optimised B-2 scan, no `stress`.)*
  *(The every-run and the every-leg halves had no self-check case until the
  fifth cycle 0.0 audit's N-27 — with `range(exp.stress)` narrowed to one run,
  the self-check stayed green. Case 22 now holds a pending unit whose exit
  changes from run to run, and one whose legs disagree, to a red, beside a
  control that must stay PENDING — on the instrument, with stand-in executables,
  because no real program can promise a changing answer.)*

  **Every pending unit is a line in `harness/baseline/PENDING.txt`** —
  `path<TAB>commit<TAB>exit<TAB>reason` — **checked both ways**: a marker the
  list does not name is a failure, and on a full run a line no pending unit
  matches is a failure. A pending unit is outside the denominator, so taking
  one out is two edits in two files, one of them a reviewed line with a reason.
  *(The marker is not the only route out of the count, which RX-154 said the
  language had closed: B-4d is the other, and RX-157 closes it twice. Both
  directions of this list have a self-check case since RX-159 — 11 and 16.)*
  *(2026-09-25, RX-165: "closes it twice" was false by construction — both of
  RX-157's defences read source through one reader, and the fifth audit's BL-9
  opened the route through both with two lone carriage returns, two edits in two
  files and neither of them a reviewed line. Since RX-165 the second defence is
  the compiler's own answer; B-4d says what each covers.)*

  **The marker retires itself, and that is the point of it.** If a pending unit
  starts **meeting** its expectation, the run goes **RED** and names the action —
  delete the marker and its line. The three wrong answers it exists to refuse are
  weakening the test, guarding around a compiler defect in library code
  (forbidden by name), and not writing the test until the re-pin, which is how a
  defect gets forgotten between the day it is understood and the day it could be
  caught. **The commit is a label**: it must have a commit's shape — 7 to 40
  lowercase hex digits — and it is **never resolved**. It tells whoever moves the
  pin which fix the unit waits on; the unit's own exit is what retires it.

  *(Amended 2026-09-25 by RX-154, the third cycle 0.0 audit's BL-6. This rule
  read `pending-until: <compiler-commit>`, one token, and said nothing about
  which exit was excused, and the harness's docstring said the run would redden
  "the day the pin moves past the named commit". Measured by the audit, three
  full runs each exit 0: a marker naming no commit was accepted and behaved
  identically; a pending unit trapping 94 where its defect gives 92 stayed
  pending; and one marker line on an ordinary unit with a wrong expectation
  moved it out of the denominator — `140/140`, GREEN, which defeated the
  self-check's own case 1.)*

  *(2026-10-08, cycle 0.2.1 — RX-226: the label may be a SUBCYCLE of this library
  instead, `0.3.4` — digits, two dots and digits, a letter at most — for a unit
  that is correct and red because what it asserts through is a later subcycle's
  to build. It is the same label nothing resolves, the same reviewed line and the
  same exit, and the unit retires itself the same way; the run prints "until
  cycle 0.3.4". A commit holds no dot, so the shapes never meet. Self-check case
  34 is case 11's plant under such a label.)*

**Rule B-6 — assert on codes and exit codes, never on message text.**

**Rule B-7 — unexpected diagnostics fail a test as surely as missing ones**
(D-237). The set of codes a rejection test reports must **equal** the set its
expectations name.

**And this one is load-bearing rather than tidy.** A missing or mistyped import
exits **1** with `NITPICK-RESOLVE-005` — the very code a rejection fixture
expects — so a rejection test whose fixture path is typo'd, or whose file is
later moved, **passes for the wrong reason**: it wanted a refusal, it got a
refusal, and the refusal was about the *path* rather than about the thing under
test. Nothing anywhere reports it. Measured both ways in
[`../../tests/conformance/TRANSCRIPT.txt`](../../tests/conformance/TRANSCRIPT.txt)
§G. Every import here is relative until O-G3 closes (B-15), so a moved path is
the **ordinary** case in this repository, not the exotic one. Code-set equality
is the single thing that makes the hole unreachable, and the harness names
`RESOLVE-005` specially when it fires so the reader is not left guessing.

**Rule B-7a — a `negative` test that names no code is itself a failure.** Exit
1 alone cannot tell "refused for the reason this test is about" from "the file
was not there", so a rejection fixture without an `// expect-error:` asserts
nothing at all.

**Rule B-7b (RX-178) — and the COUNT of sites per code is asserted too.** A code
reported at N sites is named by exactly N `expect-error` lines, each with its
`expect-error-at` where the site is measured — the compiler's D-332, held by both
of its runners since its landing 82 and by this one since cycle 0.1.0b. A set
cannot see a silent site: a code expected at two places and reported at one
passes B-7, and so does one reported at four and named once
(`tests/rejection/pattern_error_literal.npk`, until 0.1.0b). Measured at
`5fbaf4a` over all thirty-one files carrying `expect-error`: that one was the
only file whose count differed. Self-check cases 26 and 27 are the two
directions.

**Rule B-8 — the harness is itself tested.** A self-check feeds it wrong
expectations and requires it to report every one as a failure, and it runs
first.

---

## 4. Dependencies

**Rule B-9 (RX-007).** `nregex` depends on the language, its prelude, and
nothing else. `[dependencies]` is empty and stays empty until a decision says
otherwise. That includes, specifically:

- **not the compiler's `src/`.** `npkg` imports `../src/frontend/list.npk`
  because `npkg` lives in that tree; `nregex` does not, and reaching into a
  compiler's internals for a growable array would couple this library's
  correctness to a file whose header says it exists for the compiler's own
  tables.
- **not the compiler's `lib/`.** It is on its way out of that repository into
  an `nlibc` sibling, so importing it today is importing a path that will
  change. `nregex` needs nothing from it in any case: it makes no syscall.
- **not `nitpick-tui`**, even though both generate Unicode tables from the same
  UCD and both need `Vec` and `Bytes`. That overlap is real and is recorded as
  **O-X1**, resolvable when dependency resolution lands.

**Rule B-10.** The prelude is used heavily: `Optional`, `Result`, `Ordering`,
the seven derivable traits, `string_bytes`, `string_from_bytes`,
`string_concat`, and the trap error identities. Every module has it bound with
no import.

---

## 5. Storage primitives

**Rule B-11a (RX-129) — the container API is FREE FUNCTIONS**, `vec_push(@v, x)`
and not `v.push(x)`, following the compiler's own `list.npk` shape (D-209).
Probe 04 compiled and ran BOTH forms, at two instantiations, so this is a choice
and not a default; cycle 0.0.0's verdict table deferred it here in as many
words. The deciding reason is that `SAFETY.md` S-23 makes the accessor pair
load-bearing and `VERIFICATION.md` P-2 writes its obligations on free functions.

**Rule B-11 (RX-006).** `nregex` declares its own, in `src/core/`:

- **`Vec<T>`** — the compiler's `List<T>` in shape (a `wild` block, a count, a
  capacity, doubling through `#size_of<T>()`), because that shape is right and
  has been exercised across twenty-two families. Ours because a library must
  not import a compiler's internals.
- **`Bytes`** — an owning byte sink over `buffer`, for building replacement
  output and diagnostic text. Every replacement is composed into one of these:
  `string_concat` allocates per call and a replacement over a large haystack is
  thousands of small pieces, which the compiler measured as quadratic in
  `npkg`'s first full run.
- **`ByteSet`** — a 256-bit class bitmap as `uint64[4]`, with union,
  intersection, complement and `contains`. The unit of a byte-level class after
  compilation, and small enough to live inside an instruction.
- **`SparseSet`** — the Pike VM's thread set: an integer-keyed set with `O(1)`
  insert, `O(1)` membership and `O(1)` clear, over two `Vec<int32>`s. This is
  the data structure that makes the Pike VM linear (`ENGINES.md` §3) and it is
  in `core` because the DFA's state-set construction uses it too.

*Since cycle 0.0.4c (RX-153) the fields of `Vec`, `Bytes` and `SparseSet` say
who may touch them: `Vec.items` is `hidden`, every other field is `sealed`, and
the four counts carry the prelude's `ListLen` — `SAFETY.md` S-24a and S-23.
`ByteSet` needs neither: it is a fixed array, so D-070's guard is emitted for it.*

*Since cycle 0.0.4d (RX-161, RX-163) `Vec` carries a fourth field,
`hidden string[0]:move_only` — zero bytes, and it makes `Vec`, and everything
holding one, move-only (`SAFETY.md` S-23b) — and `Bytes.buf` is `hidden`, its
capacity read through `bytes_capacity`.*

**Rule B-11b (RX-138) — a primitive that HANDS BYTES OUT returns an owned copy,
and the test is `BUILTIN_REFERENCE.md` §1's `Views` column rather than the return
type.** `bytes_copy_string` allocates: it is `string_concat("", view)`, one
allocation and one copy, and it is named for what it costs because this library's
whole cost model is about not allocating per piece. It was `bytes_take_string`
and it returned `string_from_bytes(...)` — a **view**, which the compiler's
runtime marks with `cap 0`, *"the not-mine bit"* — so a growth freed the bytes
underneath every string handed out, and the shipped unit suite constructed that
stale alias without reading it. **`uint8[]` announces that it is a view and
`string` does not**, so "no view escapes" cannot be checked by reading types at
a signature; it is checked by reading the `Views` column of every primitive a
`pub` function returns the result of. P-21 is unchanged and is about LOOPS: `src/`
still composes output into a `Bytes` and never by repeated concatenation.

**Rule B-12.** `nregex` declares no other container. Anything graph-shaped uses
an index into a `Vec`, not pointers — which is also what keeps every node POD
and every structure serialisable for a fixture.

---

## 6. Modules, files, and imports

**Rule B-13.** One module per file, and **a file's `mod:` name must equal its
basename** — the loader reports `NITPICK-RESOLVE-005` at line 1 otherwise, and
says nothing about the name.

**Rule B-14.** Public names carry the module's short prefix and nothing else
carries it: `regex_compile`, `hir_build`, `prog_emit`, `pike_search`. A
`pub struct` takes PascalCase (`Regex`, `Match`, `Cache`). Constants are
`SCREAMING_SNAKE`.

**Rule B-15 — imports are relative today.** Until dependency roots are
populated, every internal import is `use "./x.npk".*;` or `use "../y/z.npk".*;`,
and a **consumer** imports `nregex` by a relative path to its `src/lib.npk`,
which is the umbrella that `pub use`s the public surface.

> **`use` is not transitive** (`MODULE_REFERENCE.md` §2.3): a symbol imported
> into a module is not re-exported. `src/lib.npk` therefore re-exports
> deliberately, which is a feature — the public surface is a list in one file a
> reviewer can read.

**Rule B-15a (RX-113; its rule 2 retired by RX-171) — how the umbrella
re-exports.** Measured in 0.0.1 over a matrix of a type, an `error:` identity
and a function:

1. **Every line in `src/lib.npk` is `pub use`.** A plain `use` re-exports
   nothing, for any kind of symbol — still so at `c970483`, where a consumer of
   an umbrella whose one line is a plain `use` is refused `NITPICK-RESOLVE-002`
   at its `(ERegexPattern)` arm. `check_layering` fails every plain `use` in
   the umbrella.
2. ~~**No file plain-`use`s a path it also `pub use`s.**~~ **Retired
   2026-09-26 by RX-171.** Its reason was a compiler defect: `symtab_bind_import`
   declined a name already bound and returned the prior binding without merging
   the new flags, so a plain `use` above a `pub use` of the same path cancelled
   the re-export at no diagnostic — the workbench registry's O-N13, the
   compiler's DEF-7, fixed at `94874ce`. Measured at cycle 0.1.0: at `950bb1d`
   the shape cancels the re-export and the consumer is refused
   `NITPICK-RESOLVE-002`; at `94874ce` and at `c970483` it does not — above the
   `pub use` or below it, a wildcard or the same name, in `src/lib.npk` and in
   `src/core/core.npk` — and a `pub use` binds its name in its own file, so no
   file needs a plain `use` of a path for a name it re-exports. What remained
   of the rule was style.
3. **One name per line.** Several single-name `pub use` lines from one path do
   compose, in either order, so `API.md` §1's list stays one name to a line.

**Rule B-16a — `src/lib.npk` is above the layering diagram, not in it.** It
imports `api` (and, as the surface grows, whichever layers export a public
name) and nothing in `src/` imports it. `check_layering` reads that exception
from this rule rather than special-casing a filename.

**Rule B-16 — the layering, and the direction of every arrow.**

```
   api  ──►  engine  ──►  compile  ──►  hir  ──►  syntax
    │           │            │           │          │
    └───────────┴────────────┴───────────┴──────────┴──►  unicode  ──►  core
```

`core` depends on nothing. `unicode` depends on `core`. Nothing depends on
`api`. A module may not import a module to its left. `check_layering` diffs
every `use` edge against this diagram on every full run, because the compiler's
experience is that a layering violation arrives as a cycle six months after
somebody moved one function.

**Rule B-17 — `tests/oracle/` may import `core` and `hir` and nothing else.**
The naive reference matcher must not share code with the engines it judges: a
shared bug would make them agree. Enforced by the same check.

---

## 7. Reserved words that will bite

The compiler's table, filtered to what this domain reaches for. Each reads like
an ordinary name and is not:

| Wanted as a name | Actually |
|---|---|
| `range` | the builtin generic type — and a class is made of them |
| `end` | the `when`/`then`/`end` terminator — and a `Match` wants `.end` |
| `in` | the `for … in` keyword — and a parser wants an input cursor called `in` |
| `limit` | the verification keyword — and this library is made of limits |
| `any` | the type — and `.` is "any character" |
| `is`, `is_err` | keyword forms |
| `pick`, `fall`, `give`, `pass`, `fail`, `relay`, `move`, `drop` | keywords |
| `raw` | the unwrap keyword |
| `buffer` | the owning byte cell type |
| `error` | the declaration keyword; `Result`'s field is `.err` |
| `mod` | the module keyword |
| `on`, `as`, `with`, `where`, `never`, `fails` | keywords |
| `Rules`, `fixed`, `Self`, `impl`, `trait`, `assoc` | keywords |
| `arena` | a keyword at `5fbaf4a` — `mod:arena;` is `NITPICK-PARSE-001` — and the HIR is an arena (RX-223) |
| `Reader` | the prelude's trait at `5fbaf4a` — `struct:Reader` is `NITPICK-RESOLVE-001` — and the dump has a reader (RX-225) |
| `stack` | a memory qualifier, beside `wild`, `wildx` and `defer` — and an explicit-stack parser's state wants `.stack`: a local declared `T:stack` is `NITPICK-PARSE-002` at the declaration, and a field `NITPICK-PARSE-001` at its name from `c9baa9e` (RX-244, RX-245) |

The substitutes this library uses, fixed here so they are used consistently:
`hi` for a range's upper bound and for a `Match`'s end offset (**not** because
`Match.end` is refused — it is not, RX-134; because the pair reads better and
`API.md` A-3 settled it); `src` for an
input cursor; `bound` for a limit; `dot` for the any-character construct;
`rng` for a codepoint range value; `sel` for a selection; `repr` for the HIR's
arena module (RX-223); `ReadState` for a reader's state (RX-225); `frames` for the
explicit stack's field (RX-244).
*(2026-10-16, cycle 0.2.5a — RX-245: *"not because `Match.end` is refused — it is not"*: through `7e91730`, where a keyword
field compiled as the EMPTY name, one to a struct. From `c9baa9e` it is: a keyword names nothing, a field included, so
every keyword in the table above is `NITPICK-PARSE-001` as a field's name, where it is written (the compiler's DEF-235),
measured word by word. `Reader` is no keyword but the prelude's trait, and a field so named compiles and reads back at
both pins. `hi` stands by A-3.)*

**Rule B-18 — `Match`'s fields are `lo` and `hi`.** Stated in `API.md` §2 and
here, because `start`/`end` is what everyone reaches for and `end` does not
parse.

---

## 8. Three shapes that are not what a C or Rust habit expects

- **Adjacent string literals do not concatenate.** `"a" "b"` is two literals; a
  long pattern in a test is built with `Bytes` or written on one line.
- **`discard(expr);` takes parentheses; `defer { … }` takes no trailing
  semicolon.** Both wrong forms are parse errors.
- **Declarations end `};`; control-flow blocks do not.** A semicolon after an
  `if`'s closing brace is a syntax error.

---

## 8a. The emission digest CI prints, and why it is not an assertion

*(Since 2026-09-27, cycle 0.1.0b, it IS an assertion — RX-180, the ecosystem audit's
ED3. The condition this section ends on was met at `c970483`: CI run 36253106675
printed `npkc.ll` `d36a7e23…` / 28 188 736 B, the workbench's pin record held the
same row, and cycle 0.1.0's verifier wrote down that they matched. So the workflow
carries the pinned commit's `npkc.ll` row — notice 82's, `5630c2b4…` /
30 232 291 B at `5fbaf4a`, moved with every pin — and a runner whose emission
differs fails the run, as the compiler defect it would be; the binary rows stay
prints. What follows is RX-141's reasoning, kept as the record of why it waited.)*
*(2026-10-09, cycle 0.2.1a: notice 103's row since then, `b79f89c5…` / 31 527 001 B at `7e91730`.)*
*(2026-10-16, cycle 0.2.5a: notice 118's row since then, `1f48a31a…` / 31 731 079 B at `c9baa9e`.)*
*(2026-12-16, cycle 0.3.0a, RX-255: the row since then is DERIVED, `f31c741f…ddf` / 40,468,808 B at `84f79d41` — the pinned `npkc` compiling the compiler's own `src/npkc.npk`, as `meta/roadmap/0.3/0.3.0a.md` §1.9 measured it. The runner's own is unread, because nothing is pushed; a difference at CI's first run is a compiler finding, not a pin to bump.)*

**RX-141.** `.github/workflows/ci.yml` digests the compiler's emission
(`.internal/quickemit/npkc.ll`) on every run and **prints** it, for the
compiler's own cross-machine question (its S-42). It does not assert, and the
cycle 0.0 audit's suggestion that it now could is declined with its reason
recorded so a later session does not re-open it.

The audit established, `cmp`-identical, that `build/npkc.ll` and
`.internal/quickemit/npkc.ll` are the same 21 514 197 bytes on a developer
machine — so the SUBSTITUTION is legitimate and that half is settled by
measurement. **That comparison is same-machine.** The cross-machine value has
never been observed. Asserting a developer machine's digest would make CI red on
the first genuine cross-machine difference and report it as a broken pin rather
than as the compiler defect it would be. The number becomes an expectation when
somebody holds both sides of it, and not before.

---

## 9. Open items

- **O-B1 — when `npkg` can build a library.** The trigger to migrate is
  `npkg build` honouring `target = "library"` and `[dependencies]` populating
  the resolver's root list. Neither is on the compiler's 1.5 or 1.6 map, so
  this is a request to be made, not a date to wait for. Tracked as O-G3.
- **O-B2 — whether `nregex` ships as source or as an object.** Source keeps the
  closed-world link and the whole-program verification story intact.
  **Settled for now in favour of source**; revisit only if build times become a
  real complaint.
