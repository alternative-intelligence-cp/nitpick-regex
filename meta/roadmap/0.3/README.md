# Cycle 0.3 — Unicode

**`src/unicode/`: generated property, script and case-folding tables, and the
lookups over them.**

## Decisions in

RX-021, RX-022, RX-023. Settled.

**Open questions to settle:** *(2026-10-08 — cycle 0.1.6b, RX-219: and O-Y3, what `EmptyClass` names, at 0.3.4.)* Q-1 / O-U2 (the version to pin — data, not
design; recorded when chosen).

## What cycle 0.2 hands on

*(2026-10-20, cycle 0.2's close — [`../done/0.2/0.2.6.md`](../done/0.2/0.2.6.md).)*

- **The HIR a class resolves into, and its two hooks.** `hir_build` stops at a class's unresolved item at `resolve_items`
  and at `i`'s folding at `fold_ranges`, both in `src/hir/build.npk`, and in `leaf` for a bare Perl class, a bare property
  and a negated class; `tests/unit/hir_build_classes.npk` and `hir_build_fold.npk` are pending until 0.3.4, whose boxes
  say how each goes green (RX-228, RX-229).
- **`ClassRange` is declared by hand**, in `src/unicode/class_range.npk`, and `src/unicode/unicode.npk` is the layer's
  entry; the generated tables import the type, and `check_tables_regenerate` reads the generated files alone — 0.3.0's
  box (RX-222).
- **`check_hir_kinds_total` is live** (RX-246): a kind this cycle adds to `HirKind` is held to `hir_build`'s code on
  every run, and to `HIR.md` H-4.
- **A HIR is compared by its dump text** (RX-248), so a test of what 0.3.4 builds compares dumps.
- **The compiler's landings past the pin**, from 119 on, are not carried at `c9baa9e`: `0.3.0.md` names each by its
  commit, and a re-pin brings them as a subcycle of its own, in the order 0.2.1a's and 0.2.5a's adoptions kept — a
  rename the new pin needs made at the old pin first, then the pin moved (`../done/0.2/0.2.5a.md` §7).
  *(2026-12-16: 0.3.0a carried them, to `84f79d41`.)*
- **A keyword is `NITPICK-PARSE-001` at `c9baa9e`** as the name of a field, a variant, a parameter, a `for` binding, a
  module binding or a local that `wild` or `fixed` leads, and a local declared `T:name` is `NITPICK-PARSE-002`; but a
  generic parameter's (bar `comptime`), a variadic's and a macro parameter's name still compiles with one (RX-244).
  Check every planned name against the compiler's `src/frontend/keywords.npk`, those three included
  (`../done/0.2/0.2.5a.md` §7). (2026-12-16: from landing 136 a generic parameter's, a variadic's and a macro parameter's
  name is refused too, DEF-258/259; the census at `84f79d41` finds none — cycle 0.3.0a, RX-257.)

## Subcycles

| # | Topic | Ends with |
|---|---|---|
| 0.3.0a | **The adoption of compiler `84f79d41`** (W-31), directly from `c9baa9e`, landings 119 … 177d2v — `bytes.npk`'s two writes through a header's `.ptr`, three probes' wild reads and stores, three moved expectations, CI pinned with its LLVM asset held to a digest; the second layer of refusals it uncovers mended (four `=>! wild` crossings each under its own fail-closed check, `parse_run` re-spelt) — **[`0.3.0a.md`](0.3.0a.md)**, RUNNING since 2026-12-16 (planned 2026-12-15, amended 2026-12-16 to the rulings on RX-254 (top_14) and RX-256 and Q2 (management_167)), its decisions RX-249, RX-250, RX-251, RX-252, RX-253, RX-254, RX-255, RX-256, RX-257, RX-258, RX-259 | regex's own suites on `84f79d41`, counts as run; the old-pin leg on `c9baa9e`; the census against the live rules' §4 |
| 0.3.0 | **The generator** — `tools/gen_unicode.py`, the pinned UCD, the emitted shape — **[`0.3.0.md`](0.3.0.md)**, written at cycle 0.2's close, measured and not rehearsed, its decisions drafted under PD labels for the dispatching seat | tables that regenerate byte-identically |
| 0.3.1 | **Properties and scripts** — the lookup, UAX #44 loose name matching | every alias in the UCD's own alias files resolves |
| 0.3.2 | **Perl and POSIX classes** — `UNICODE.md` §3's pinned definitions | `\w` is Annex C, not `[A-Za-z0-9_]` |
| 0.3.3 | **Case folding** — the inverse fold map, the orbit closure | `(?i)k` matches `U+212A`; `(?i)s` matches `U+017F` |
| 0.3.4 | **Class resolution** — 0.1's unresolved items to range lists, with the set operations | `[\p{L}&&\p{ASCII}]` is a sorted disjoint range list |
| 0.3.5 | **Close** — the table checks live | `done/0.3/`, `0.4.0.md` written |

## Checklist

### 0.3.0 — the generator
- [ ] Q-1 answered: the UCD version pinned, recorded in `src/unicode/version.npk` and in `meta/DECISIONS.md` beside RX-021
- [ ] reads `DerivedGeneralCategory.txt`, `Scripts.txt`, `ScriptExtensions.txt`, `DerivedCoreProperties.txt`, `PropList.txt`, `CaseFolding.txt`, `PropertyAliases.txt`, `PropertyValueAliases.txt` *(2026-10-01 — cycle 0.1.4, RX-207: and holds the parser's twenty-one white-space codepoints past ASCII, named in `parse.npk` for `x` (`SYNTAX.md` Y-42), to the White_Space and Pattern_White_Space it generates)*
- [ ] the UCD files themselves **gitignored**; the generated tables **committed**
- [ ] the emitted shape is `ClassRange { uint32:lo; uint32:hi; }` arrays, sorted and disjoint (U-4) *(2026-10-08, cycle 0.2.0 — RX-222: `ClassRange` is declared already, by hand, in `src/unicode/class_range.npk`, and `unicode.npk` is the layer's entry; the tables import the type, the entry re-exports them, and `check_tables_regenerate` reads the generated files, not those two)*
- [ ] every generated file carries the Unicode version and the generator's name in its header
- [ ] `check_tables_regenerate` live and **seen to fail** against a hand-edited table
- [ ] `check_table_invariants` live: sorted, disjoint, `lo <= hi`, every range within `U+10FFFF`, and **no range overlapping the surrogates** (C-3)

### 0.3.1 — properties and scripts
- [ ] General_Category (long and short), the category groups, Script, Script_Extensions, the standard binary properties
- [ ] UAX #44 loose matching: case, whitespace, `-` and `_` ignored in both name and value (U-6)
- [ ] **the gate**: every alias in `PropertyAliases.txt` and `PropertyValueAliases.txt` resolves to the same set as its canonical name
- [ ] `UnknownUnicodeProperty` with the offset, **never an empty class** (U-7) — an engine that silently matches nothing for a typo turns a mistake into a pattern that never fires
- [ ] **blocks refused**, naming `Script` (U-8, RX-023) *(2026-10-02 — cycle 0.1.5, RX-212: as `UnknownUnicodeProperty` with detail 4, at the `\`, through the property's `}` — its sentence is written and held by `pattern_error_text.npk` case 79; this subcycle raises it where a name resolves to a block)*

### 0.3.2 — Perl and POSIX classes
- [ ] `\d`, `\w`, `\s` and their complements, per `UNICODE.md` §3's table, in both Unicode and byte mode
- [ ] **`\w` is `[\p{Alphabetic}\p{M}\p{Nd}\p{Pc}\p{Join_Control}]`** (U-10) — a test asserts a Devanagari word and an emoji ZWJ sequence are matched by `\w+` without splitting
- [ ] complements taken **within the relevant universe** — all codepoints in Unicode mode, all 256 bytes in byte mode — with a test showing `\W` differs between the two *(2026-10-08, cycle 0.2.1: `UNICODE.md` U-9's example of it, *"`\W` in Unicode mode includes `U+00E9`"*, reads backwards — U+00E9 is a letter, so `\w` holds it in Unicode mode and `\W` does not, while in byte mode `\W` holds its first byte, 0xC3; read U-9 against the pinned UCD here and amend it — `../done/0.2/0.2.1.md` §7)*
- [ ] the fourteen POSIX bracket classes, inside a class only
- [ ] *(2026-10-08 — cycle 0.1.6a, the cycle 0.1 audit's D1)* **a rule in `UNICODE.md` §3 giving each of the fourteen POSIX classes its set in Unicode mode and in byte mode, decided before the code** — `SYNTAX.md` Y-43 cites U-9 for their ASCII meanings, and U-9 pins `\d`, `\w` and `\s` alone; Rust's `regex` reads every POSIX class as ASCII in either mode, and UTS #18 gives each a Unicode set — thirteen in its Annex C, `ascii` as its ASCII property — so which this library takes is a decision with a research item

### 0.3.3 — case folding
- [ ] `CaseFolding.txt`'s `C` and `S` entries only (RX-022)
- [ ] the **inverse** fold map generated — fold target to every codepoint reaching it — because that is the direction the orbit computation needs (U-14)
- [ ] the orbit closure: for each codepoint in a class, add every codepoint folding to the same value
- [ ] **the gate**: `(?i)k` matches `U+212A` KELVIN SIGN and `(?i)s` matches `U+017F` LONG S. Those two assertions are the whole reason folding is a table and not `± 32`
- [ ] a test over the full `CaseFolding.txt` `C`+`S` set: folding each codepoint's singleton class produces its whole orbit
- [ ] full folding's affected codepoints enumerated into `docs/` as the documented limitation (U-12)

### 0.3.4 — class resolution
- [ ] 0.1's unresolved class items resolved to `ClassRange` lists *(2026-10-08, cycle 0.2.1 — RX-228, RX-229: through the HIR build's first hook, `resolve_items` in `src/hir/build.npk`, where the build stops until then at a Perl class, a POSIX class, a property, a negated class and an operator inside a class; `tests/unit/hir_build_classes.npk` is pending on this subcycle, and goes red the day it builds as written, when its marker and its line in `harness/baseline/PENDING.txt` are deleted)* *(2026-10-08, cycle 0.2.1 — the orchestrator's decision, from the plan verifier's finding: `leaf` in `src/hir/build.npk` stops a bare Perl class, a bare property and a negated class before any hook, so filling `resolve_items` alone leaves `tests/unit/hir_build_classes.npk` at exit 1 — this subcycle widens `leaf` too)*
- [ ] union, intersection (`&&`), difference (`--`), symmetric difference (`~~`) over sorted range lists, with Y-17's precedence *(2026-10-01, cycle 0.1.3 — RX-196 replaces Y-17's order: the three share one precedence and apply left to right, union tighter and negation last, and cycle 0.1.3's parser builds the tree in that order — this subcycle evaluates the tree as built)*
- [ ] negation within the correct universe
- [ ] folding applied **at resolution**, so the engine never folds (U-13)
- [ ] `NREGEX_CLASS_RANGES` enforced; `ClassTooLarge` *(2026-10-08 — cycle 0.1.6b, RX-219: a row of `SYNTAX.md` Y-25's table, struck by the test that provokes it)* *(2026-10-12, cycle 0.2.3 — RX-236: `hir_normalise` merges a class's overlapping and touching ranges, so a class's ranges in the normal form are never more than the build's; which count the bound reads is this box's to decide)*
- [ ] *(2026-10-08 — cycle 0.1.6b, RX-219)* open question O-Y3 decided — `EmptyClass` raised where a class resolves to nothing, or retired as `EmptyAlternate` was — and its row in `SYNTAX.md` Y-25's table struck either way
- [ ] 0.2's `(?i:…)` hook filled, and its pending test now green *(2026-10-08, cycle 0.2.1 — RX-228, RX-229: the hook is `fold_ranges` in `src/hir/build.npk`, where the build stops until then at every literal, class and `.` under `i` that reaches it; the test is `tests/unit/hir_build_fold.npk`, pending on this subcycle with exit 1, and "now green" is the run going red to say its marker is stale and the marker and its line deleted)* *(2026-10-10, cycle 0.2.2 — RX-232: and once both hooks build and `leaf` is widened, the build stops nowhere: its answer is `HIR_NONE` or a `Repeat` the product refused, which `hir_build_refusal` makes a `PatternError`. Whether the build then answers `PatternError?` itself is this subcycle's to decide — RX-232 declined it while a stop remained)*

### 0.3.5 — close
- [ ] both table checks live and green
- [ ] the generated table sizes recorded, so a future version bump's diff is visible
- [ ] findings written; `0.4.0.md` written; archived

## Gate

`(?i)k` matches `U+212A` and `(?i)s` matches `U+017F`; every UCD alias
resolves; and `check_tables_regenerate` has been seen to fail.

## Watch for

- **`\w` is the one everybody gets wrong.** `[A-Za-z0-9_]` is the ASCII answer
  and it is not what UTS #18 says. Leaving out `\p{M}` splits Devanagari words;
  leaving out `\p{Join_Control}` splits emoji sequences.
- **`± 32` is not case folding.** Two codepoints outside the Latin range fold
  into ASCII, and a test asserts both.
- **The tables are `fixed` module state**, so they are read-only memory and cost
  nothing at run time. A table built at startup would be a different and worse
  thing.
- **The hot path never reads these tables** (U-4): a class is compiled into the
  program at 0.4/0.6. That is why the range-array representation is fine and
  why a trie would be optimising something that does not run.
