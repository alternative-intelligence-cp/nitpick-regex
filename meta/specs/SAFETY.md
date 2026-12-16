# Safety: the linear-time guarantee, the error budget, and the bounds

The constraints. Read this first. §2 contains the one decision the whole
library is arranged around, and it is the reason several things a reader will
expect from a regex library are absent.

---

## 1. What the language imposes

Each row is a language decision, not ours. The consequence column is what it
costs a library that compiles and executes patterns.

| Language rule | Where | Consequence for `nregex` |
|---|---|---|
| Borrows are second class — they never pass **up** the call stack | D-004, D-070 | **A `Match` cannot be a slice.** It carries byte offsets. §6, `API.md` §2 |
| A struct holding a borrow cannot be returned | D-004 | sub-views are built by struct literal at the call site, never returned from a helper |
| Owning values are move-only | TYPE-046, D-264 | a copy of an owning PLACE must be spelled `move(...)`, and **nothing keeps an owner out of an array or a `Vec`** — a by-value read of one MOVES it out. So the values this library stores are POD **by design** (C-1, H-2), and `Vec<T>` is for a non-owning `T` (S-23a, RX-155) |
| Plain integer `+ - *` **traps** on overflow | D-210 | program-size and repetition arithmetic widens explicitly and narrows with `=>!` at a proven point |
| Indexing **a type that carries a length** is bounds-checked and traps | D-070 | a slice `T[]` and a fixed array `T[N]` trap; **a `wild T->` block does not** — and `Vec<T>.items` is one, so every index in this library is unchecked unless the library checks it. §5.3, RX-111 |
| `/` and `%` by zero trap | D-007 | no divisor is unproven on its path |
| There are **no closures** | D-018 | replacement is a template string or a bare function value; iteration is a struct with `next`, never a callback. `API.md` §5 |
| `failsafe`'s `pick` must **name** every reachable error | REACH-002 | **every public `error:` is an arm every consuming program owes.** §4 |
| Reachability is **import-scoped** | 1.4.8 | module decomposition is part of the budget |
| `exit 0` with live `wild` allocations traps | D-151 | every `wild` byte is paired on every path; the test programs exit 0 so a leaked **`wild` block** is a trap. **It sees nothing else** — D-151 counts `wild` blocks, D-188 counts live drivers, and neither sees a managed body, so a container freed without dropping its owning elements exits 0. §8b, RX-110 |
| There are no static methods | D-185 | construction is `regex_compile(pattern)`, never `Regex.new(…)` |
| No operator overloading | OP_REFERENCE | `a.eq(b)`, never `==`, on anything that is not a scalar |
| `comptime` cannot index a string | measured, §7 | **a compile-time-validated pattern literal is not currently expressible.** §7, O-G1 |
| `Default` is not derivable | D-123 | there is no default `Regex`; a pattern is always written |

**Read `../../nitpick/meta/specs/` rather than trusting this table.** It is a
summary of documents that are themselves the summary, and the compiler is
moving.

*(The move-only row read "a value stored in an array declares no owning field"
until 2026-09-25, as though the language enforced it, and three sections below
leaned on that reading. Measured at `950bb1d`, `3d15ac9` and `c3bdae2`: a
`string[2]` and a fixed array of a struct holding a `string` compile, link and
run, and at `c3bdae2` so do `Vec<string>` and `Bytes[2]`. What TYPE-046 refuses
is a COPY of an owning place; where an owner is stored it does not govern. The
third cycle 0.0 audit's BL-5, RX-155.)*

*(Since cycle 0.0.4d a `Vec` is an owner itself — S-23b, RX-161 — so a copy of
one, or of any struct holding one, is refused like any owner's. A by-value
parameter is a loan, not a copy, and S-23b says what it still reaches.)*

*(Since cycle 0.0.4e, at compiler `c970483`: a loan is READ-ONLY — every write
through one is `NITPICK-TYPE-085`, and a generic body's pass-out of a lent `T` is
`NITPICK-TYPE-047` (S-23b, RX-169) — and `vec_get` takes `T: Pod`, so a by-value read
of an owning element out of a `Vec` is refused rather than a move (S-23a,
RX-168).)* *(Since cycle 0.1.0b, compiler `5fbaf4a`, the bound is the prelude's
`Copy` — RX-177.)*

*(2026-09-28, cycle 0.1.1b — RX-188: for a `Vec` the move-only row's **"nothing keeps
an owner out"** is false. `Vec` is `Vec<T: Copy>`, so an owning element is
`NITPICK-TYPE-017` at the type and at every verb, measured at `5fbaf4a`. An array
still accepts one.)*

*(2026-09-26, cycle 0.1.0 — RX-173: the second row is narrower than it reads.
D-004 keeps a BORROW of a local, `@x`, out of `pass`. A struct holding a view of
a PARAMETER, or a pointer parameter, IS returned, and runs, at `c970483` and at
`c3bdae2` — what it borrows is the caller's. What the compiler refuses is the
unsound case: a struct holding a view of a LOCAL, returned, is
`NITPICK-BORROW-001` at the `pass`. So `cursor_init` returns the parser's
`Cursor`. Open at `c970483`: writing the viewed value while the view is live —
a `Cursor`'s pattern reassigned — reads freed memory; the compiler's DEF-107
refuses it, `NITPICK-BORROW-015`, in no pin of ours yet.)* *(Closed at `5fbaf4a`,
cycle 0.1.0b: the pin carries DEF-107, and that write is `NITPICK-BORROW-015` —
RX-176.)*

*(2026-09-27, cycle 0.1.0b — RX-179: the REACH-002 row is narrower than it reads,
and wider. Measured at `5fbaf4a`, as the ecosystem audit's EC3 measured at
`c970483`, each with `NITPICK-REACH-003` on a consumer that imports one module and
has no `failsafe`: an identity a reachable `fail` raises is owed even when it is
PRIVATE, named by its module (`m.EPriv`, seven identities where the floor is six),
and a declaration nothing raises is owed by nobody (two public ones, never raised:
the floor of six). So S-10's check refuses every declaration but
`api.ERegexPattern`, public or private.)*

---

## 2. The linear-time guarantee, and what it costs

**Rule S-1 (RX-003) — a search runs in time bounded by `O(m · n)`**, where `m`
is the size of the compiled program and `n` is the length of the haystack in
bytes. There is no input, and no pattern, for which it is worse. The lazy DFA
brings the common case to `O(n)` amortised; the Pike VM is the floor and the
floor is still linear in `n`.

**The failure this exists to prevent.** A backtracking engine explores a search
tree, and for patterns with nested ambiguous quantifiers that tree is
exponential in the length of the input. `(a+)+$` against thirty `a`s and a `!`
takes longer than the age of the universe on every backtracking engine in
production use. It is called **catastrophic backtracking**, or ReDoS when
somebody does it to you deliberately, and it is:

- **triggered by data the attacker controls**, against a pattern that looks
  entirely reasonable;
- **invisible to review** — nothing about `(a+)+` says "this will hang";
- **not fixable by a timeout** in a language where a timeout means abandoning
  a task mid-computation, which Nitpick deliberately has no way to do
  (D-062: there is no cancellation, because there is no way to name a task).

In a language whose whole proposition is that a stop is controlled and chosen,
a library that lets a remote string hang the process is not one that belongs in
it. So the engine is a finite automaton, and the bound is structural.

**Rule S-2 — the price, stated plainly and not softened.**

| Absent | Because |
|---|---|
| **backreferences** (`(a)\1`) | the language they describe is not regular. Matching one is NP-hard in general, and every implementation does it by backtracking |
| **lookahead / lookbehind** (`(?=…)`, `(?<=…)`) | not regular either; intersection and complement of automata can express *some* of it, at a cost in program size that is exponential in the worst case, and the general case needs backtracking |
| **atomic groups** (`(?>…)`) and **possessive quantifiers** (`a*+`) | these are backtracking-*control* constructs. Under an automaton there is no backtracking to control, and pretending to honour them would change which strings match |
| **recursion / subroutine calls** (`(?R)`, `(?1)`) | context-free, not regular |

*(2026-10-08, cycle 0.1.6a — RX-218, the author's answer to the workbench's question 20 (d): the lookaround row's reasons,
read against the published algorithms ([`../research/lookaround-linear-time.md`](../research/lookaround-linear-time.md),
as of 2026-10-01), are not what is true. Finite automata do decide matching with lookahead and lookbehind — a
deterministic one doubly exponential in the pattern in the worst case — and two 2024 algorithms match them in O(m·n),
backtracking nowhere: Mamouras and Chattopadhyay's makes right-to-left passes over the haystack for a lookahead, and
Barrière and Pit-Claudel's for every lookaround keeps an oracle as long as the haystack, memory a search may not take
(S-6); a lookbehind alone streams in one pass, and Barrière and Pit-Claudel's captureless lookbehind needs no extra space,
whatever the pattern syntax, JavaScript's or another. So the refusal stands on what does hold here — RX-003 keeps the
engines automata that read no lookaround, and S-6 keeps every search from allocating — not on lookaround being "not
regular" or needing backtracking.
The row's two examples stand for a class the parser refuses whole: `(?=…)`, `(?!…)`, `(?<=…)`, `(?<!…)` (`SYNTAX.md`
Y-30) and `\K` (Y-44).)*

Each is **refused at compile time, by name, with the byte offset** — never
silently accepted and never quietly reinterpreted. A user who needs one needs a
parser, and `COMPAT.md` §4 says so with a pointer.

**Rule S-3 — a bounded backtracker was considered and is declined.** The
tempting middle path is a second engine behind an opt-in that supports
lookaround with a step budget, failing rather than hanging. It is declined for
1.0, on three grounds:

1. **It makes the guarantee conditional**, and a conditional guarantee is one
   every caller has to read the documentation to understand. "Linear, always"
   is a property; "linear unless you used this feature" is a footnote.
2. **The budget is a wrong answer, not a slow one.** A search that gives up
   returns "no match" or an error for a haystack that *does* match, and which
   one you get depends on the size of the input. That is worse than a refusal
   at compile time.
3. **It doubles the correctness surface** — a second engine that must agree
   with the first everywhere they overlap, tested by the same oracle, for a
   feature set the first cannot express.

Recorded as O-R1 rather than closed: if a consumer arrives with a real need,
the shape it would take is written down there.

---

## 3. What the guarantee buys

**Rule S-4 (RX-061) — matching cannot fail.** Every way a pattern can be wrong is found
when it is compiled. Once a `Regex` exists, a search returns a `Match` or the
absence of one:

```nitpick
Match?:m = regex_find(re, @cache, hay);      // NOT Result<Match?>
```

There is no error channel on the search path at all. This is the library's
cleanest property and several other rules exist to protect it.

**Rule S-5 — matching cannot trap.** No allocation (the `Cache` is
pre-allocated and reused, `ENGINES.md` §5), no division, no arithmetic that can
overflow at haystack scale, and every index through a checked accessor whose
bound is established by construction. The verification obligations in
`VERIFICATION.md` §3 are the machine-checked form of this claim.

**Rule S-6 — matching allocates nothing.** The `Regex` owns its program; the
`Cache` owns every scratch buffer. A search touches neither allocator.

**Rule S-7 — a `Regex` is immutable and shareable.** The mutable state a lazy
DFA needs is in the caller's `Cache`, not in the `Regex`, so a `Regex` may be
borrowed by any number of threads at once with no lock. `ENGINES.md` §5 has the
reasoning; it is the single most consequential API decision after §2.

---

## 4. The error budget

**Rule S-8 (RX-060) — `nregex` declares exactly ONE public `error:` identity.**

```nitpick
pub error:ERegexPattern;    // the pattern could not be compiled
```

**Importing `nregex` costs your program's `failsafe` exactly one arm.** That is
the strongest statement in this document and it falls out of §2 and §4
together: compilation is the only thing that can fail, and a shutdown handler
does not care *which* way a pattern was malformed.

**Rule S-9 — the detail is a value, not an identity.** `regex_compile` returns
`Result<Regex>`; on failure the caller reads a `PatternError`:

```nitpick
pub struct:PatternError = {
    PatternErrorKind:kind;    // §4.1 — the closed list
    int64:offset;             // byte offset into the pattern
    int64:span_len;           // 0 when the position is a point
    uint32:detail;            // kind-specific: the offending codepoint, the bound exceeded
};
```

Thirty ways a pattern can be malformed are thirty `PatternErrorKind` variants
and **one** error identity, because REACH-002 counts identities and not
variants. A caller that wants to report "unclosed group at byte 14" has
everything it needs; a `failsafe` that wants to stop has one arm.

*(2026-09-26, cycle 0.1.0 — RX-172: `src/syntax/pattern_error.npk` declares it,
every field `sealed` (the compiler's D-313), so outside that file a
`PatternError` literal is `NITPICK-TYPE-079` and `pattern_error(kind, offset,
span_len, detail)` is the only way to build one — Y-10's offset on every error,
held by the compiler (`tests/rejection/pattern_error_literal.npk`). The
constructor stops on a negative offset or length, a defect in the code that
built the error. Thirty-two bytes, measured. `SYNTAX.md` §9 lists thirty-seven
kinds; "thirty" above is a round number.)* *(Thirty-six since cycle 0.1.1, which
retired `EmptyAlternate` — RX-181.)* *(Thirty-eight since cycle 0.1.4, which added
`DuplicateFlag` and `ExtendedAmbiguity` — RX-206, RX-207.)*

### 4.1 `PatternErrorKind`

A closed enum, exhaustive over everything the parser and the compiler can
refuse. The list is normative and lives in `SYNTAX.md` §9 beside the grammar
that produces each one; it includes the four §2 refusals
(`BackreferenceUnsupported`, `LookaroundUnsupported`,
`AtomicGroupUnsupported`, `RecursionUnsupported`), each of which names the
guarantee in its message rather than saying "unsupported".

**Rule S-10 — a harness check enforces the budget.** The count and names of
public `error:` declarations are diffed against this section on every full run.
*(Since cycle 0.1.0b the check reads every `error:` declaration in `src/`,
public or private, keyed by its module as the compiler names an identity, and
passes only `api.ERegexPattern`, public — RX-179.)*
A second identity is a **major version** (RX-005), because it is a
compiler-enforced source break in every consumer.

**Rule S-11 — module decomposition keeps the budget honest.** REACH is
import-scoped, and `nregex`'s layering (`BUILD.md` §6) puts `core`, `unicode`
and `hir` below the error: a program importing `nregex/unicode.npk` to ask
whether a codepoint is alphabetic owes **nothing**.

*(2026-09-26, cycle 0.1.0 — RX-175: `syntax` is below the error too; it sits
under `hir` in B-16's diagram and cannot import `api`. So the parser answers a
`PatternError` as a value, `PatternError?`, and `api` turns the first one into
`ERegexPattern`. `src/syntax/syntax.npk` reaches `core`, so a program importing
it owes `core`'s eleven arms, measured at `c970483`: the language's six,
`IntOverflow`, `OutOfBounds`, `DecreasesViolated`, `LimitViolated` and
`ShiftRange` — none of this library's own.)*

### 4.2 The budget is charged by more than `error:` declarations

**Rule S-24 (RX-127) — `nregex` declares no `limit<Rules>` anywhere in `src/`,
because a limited binding charges every consuming program a second mandatory
`failsafe` arm.**

S-8's promise — *importing `nregex` costs your program's `failsafe` exactly one
arm* — is a claim about the whole reachable graph, not about the `error:`
declarations alone. Three things were measured at pin `3d15ac9`, each against a
control differing only in the clause:

| Measurement | Control | Result |
|---|---|---|
| a `pub` limited callee in an imported module | the same callee without `limit` | consumer refused **`NITPICK-REACH-002`**, "`failsafe` does not name `LimitViolated`"; control **exit 0** |
| a **module-private** limited callee reached only through a `pub` wrapper | the same, unlimited | consumer refused the same way; control **exit 0** |
| a violation met with an explicit `?\| 55i32` fallback | — | **exit 97**, this library's `LimitViolated` arm. The fallback never fires *(109 since cycle 0.0.4b, when the arm moved off 97, which means `DivByZero` elsewhere — RX-149)* |

So visibility does not contain it — reachability follows the call graph — and
the arm it charges is not one a caller can decline, because the violation takes
the trap route (the compiler's D-241) and no `?|`, `?!` or `is_err` at the call
site can observe it. `tests/probe/probe13b_limit_enforced.npk`,
`probe13e_limit_violation_traps.npk` and
`tests/probe/refused/probe13f_limit_arm_missing.npk` are the three probes; the
decision and the commands are RX-127.

**This does not touch `requires` and `ensures`**, which `VERIFICATION.md` P-2
writes and which still refuse `NITPICK-RUNG-001` at `3d15ac9`. Their consumer
cost is **unknown and unmeasurable here**, because `3d15ac9` cannot answer a
question about unlanded work; the day the compiler's 1.5.3 lands them, the
measurement above is run again before a single clause is uncommented. That is
`VERIFICATION.md` P-1a.

*Run again 2026-09-25 at `c3bdae2`, cycle 0.0.4b (RX-152): 1.5.3 has landed and
both are live. **One arm per contract kind** — a program whose reachable code
holds a `requires` owes `RequiresViolated`, one holding an `ensures` owes
`EnsuresViolated` (`probe13c_requires_arm_missing`,
`probe13d_ensures_arm_missing`), and each violation traps past a `?|` fallback
(`probe13g`, `probe13h`, exits 116 and 117). No clause in `src/` was
uncommented: that is `../OPEN_QUESTIONS.md` Q-6's to decide, and until it is
the obligations stay comments.*
*(Q-6 was answered on 2026-09-25: A′ — `VERIFICATION.md` P-1b, RX-164. The
obligations stay comments; a live clause is a numbered decision that accepts its
arm.)*

**The general form, which is why this is a rule and not a note:** the error
budget is charged by *anything that can reach `failsafe`*, and this repository
has now met three kinds — a declared `error:` (S-8), arithmetic (`%` and `/`
each add `DivByZero` and `DivOverflow`), and a **contract clause**. A budget
audit that counts only `error:` declarations is counting one of three.

*Dated 2026-09-25, cycle 0.0.4b, compiler `c3bdae2` — and the count is now
FIVE.* **Every** `failsafe` owes six identities before the program does anything
— `StackExhausted` (the compiler's D-305) and `MachineFault` (D-307) join the
four. **Every `while` states `decreases` or `unbounded`** (D-304), and a
measured loop reachable from a consumer charges it **`DecreasesViolated`** —
the fourth kind of charge; and **a computed shift charges `ShiftRange`** — the
fifth. Measured with O-B3's instrument (`NITPICK-REACH-003` on a program that
imports one module and has no `failsafe`), per public module, `3d15ac9` at
`ab93eae` → `c3bdae2` adopted:

| module | before | after | what joined |
|---|---|---|---|
| `src/core/vec.npk`, `bytes.npk`, `sparseset.npk` | 6 | 9 | `StackExhausted`, `MachineFault`, `DecreasesViolated` |
| `src/core/byteset.npk`, `core.npk` | 6 | 10 | the same, and `ShiftRange` |
| `src/core/limits.npk`, `src/lib.npk`, `src/api/api.npk`, `src/syntax/syntax.npk` | 4 | 6 | `StackExhausted`, `MachineFault` — the language's floor |

**S-8's promise is untouched TODAY**, because `lib.npk` reaches only `api` and
costs a consumer the language's floor and nothing of this library's. The day a
cycle makes `api` reach `core`, that consumer owes `core`'s bill — ten
identities here — and `../OPEN_QUESTIONS.md` O-B3's check is what turns that
into a rule. *(Eleven since cycle 0.0.4c: S-24a below adds `LimitViolated`.)*

**Rule S-24a (RX-153, cycle 0.0.4c) — the containers' counts carry the
prelude's `ListLen`; S-24 stands for everything else.** `Vec<T>`'s `count` and
`cap`, `Bytes`' `len` and `SparseSet`'s `count` are
`sealed limit<ListLen> int64`: written only by their own module, and checked
against `ListLen`'s `{ $ >= 0, $ <= 2^47 }` after every write, in every build,
trapping `LimitViolated` (the compiler's D-308 and D-313). It costs every
consumer of `vec.npk`, `bytes.npk` or `sparseset.npk` one arm (measured with
O-B3's instrument: 9 → 10; `core.npk` 10 → 11), and it catches the defect
class this cycle shipped — a count driven negative by a stop that did not stop
(the second audit's BL-3, re-planted at `c3bdae2`: **109, `LimitViolated`, at
the bad write**, where the unsealed tree ran on to a wrong exit, 60). **S-24 is
unchanged for every other binding**: no `limit<Rules>` on a parameter, and no
`Rules` of this library's own, because RX-127's reasons for those still hold.

The difference from what RX-127 declined is the whole argument. RX-127 declined
a limit on the ACCESSORS' PARAMETERS — a bound `vec_get` already checks by hand,
charged to every consumer for nothing. This limits the COUNTS, which nothing
checked: every write to them is inside this library, so no consumer can trip
the check, and it fires only on this library's own defect. The same seal makes
the counts read-only outside their module (`../../tests/rejection/`'s five
refusals, and `../../tests/unit/sealed_reads.npk` for the reads that stay legal), and
S-23 below says what hiding `items` changed about the accessor rule.

**Rule S-25 (RX-132) — `src/` contains no `/` and no `%`, and a tree check
enforces it.** The row above says arithmetic charges the budget; this is what
follows from it, and it was measured rather than deduced.

`bytes_put_uint` was first written with `x / 10u64` and `x % 10u64`. Two test
programs that **never call it** — `bytes_oob_get_at_len.npk` and
`bytes_oob_set_negative.npk`, which use only `bytes_init`, `bytes_push` and the
accessor pair — were refused `NITPICK-REACH-002` for **both** `DivByZero` and
`DivOverflow`, **merely for importing `bytes.npk`**. Reachability is
import-scoped, so a division anywhere in a module is a division every consumer
of that module pays for. Rewritten by subtraction against a descending power of
ten, the same two programs compile with the ordinary arm set.

Neither arm could ever have fired: the divisor was a literal and the operands
are unsigned, so there is no zero and no `MIN / -1`. **That is the point rather
than a mitigation** — a budget is charged by what CAN reach `failsafe`, and the
reachability walk does not reason about values. `(*)` discharges neither.

The substitutes are exact and not approximations: a shift and a mask on a power
of two (`>> 6` and `& 63` for a 64-bit word, in `byteset.npk`), and repeated
subtraction where the divisor is not a power of two. `tests/` may divide freely
— a test declares its own arms and nobody imports a test — so
`check_no_division` is scoped to `src/`, and it blanks comments and string
literals before scanning, because the file most likely to break such a check is
the one that documents the rule.

**Rule S-26 (RX-256, the live rules' Addendum E, D-223 and D-019) — a `=>! wild uint8->` in `src/` stands DIRECTLY under a
runtime check of its count against every header the builtin reads, and the check fails CLOSED.** A header's `.ptr` enters
a builtin's `wild` slot uncast only with that header's own `.len` as the count; `src/core/bytes.npk` hands `mcpy` and
`string_from_bytes` a count that is `Bytes.len` or a sum with it, so each crossing *asserts* what the compiler does not
check, and the assertion is made true by the statement above it. Four conditions, each read by line (`meta/roadmap/0.3/0.3.0a.md`
§1.6's table): **(1)** the check is the crossing's neighbour in the same block — no call, write, `await` or loop head between
them; **(2)** it fails closed, `drop vec_oob(…)`, the `OutOfBounds` trap that every consumer of `bytes.npk` already owes
(measured: the arm set of a consumer is the same with and without the checks, and `OutOfBounds` is in it either way) — never an
`Error`, which would be a second public identity (RX-060, S-8), and never a clamp that goes on; **(3)** the crossing is spelt
inline as the builtin's argument, never stored in a local; **(4)** the row below names the check and a unit drives its failing
branch.

| crossing | the check, directly above it | a unit that drives the failing branch |
|---|---|---|
| `bytes_reserve`'s `mcpy(bigger.ptr, b.buf.ptr, b.len)` | `b.len` past `b.buf.len` or `bigger.len` | `bytes_check_reserve_past_header` (exit 94) |
| `bytes_extend`'s `mcpy(#ptr_add<uint8>(b.buf.ptr, b.len), src.ptr, src.len)` | `b.len` below 0 or `b.len + src.len` past `b.buf.len` | `bytes_check_extend_negative_offset` (exit 94) |
| `bytes_copy_string`'s `string_from_bytes(b.buf.ptr, b.len)` | `b.len` past `b.buf.len` | `bytes_check_copy_string_past_header` (exit 94) |

A count outside a header cannot be reached through `bytes.npk`'s verbs (`len` is `sealed`, `buf` `hidden`), so the units reach it
as a fault would: a `Mirror` struct of `Bytes`' two fields in order and the one crossing `(@b) =>! wild Mirror->`, after
controls (47, 48: the mirror is `Bytes`' layout; 49: the same call, uncorrupted, returned). **Measured with the checks deleted**,
the same three units exit 50 — the corruption goes unnoticed and the call returns — so each unit tells the check from its
absence. Two disjuncts no unit separates, and why: `b.len > bigger.len` (never true: `nc >= want >= b.len` by the loop above it)
and `b.len + src.len > b.buf.len` after `bytes_reserve` (the same predicate as the reserve's own, so never true once it has
passed); both are kept because the rule asks the check to stand on its own beside the crossing. A negative count to
`string_from_bytes` is the builtin's own `OutOfBounds` trap (measured with the check absent), so `bytes_copy_string` carries
no lower-bound disjunct.

---

## 5. Bounds

**Rule S-12 (RX-062) — every bound is a named constant in `src/core/limits.npk`, and
nowhere else.** A tree check enforces it. Exceeding one at compile time is a
`PatternError`; there is nothing to exceed at match time.

| Constant | Default | Bounds |
|---|---|---|
| `NREGEX_PATTERN_BYTES` | 65536 | the pattern text |
| `NREGEX_NEST_DEPTH` | 250 | group and alternation nesting — the parser's explicit stack (§8). *Counted in groups, since an alternation nests only inside one, and refused at the `(` that goes too deep — `SYNTAX.md` Y-35, RX-193, 2026-10-01. And classes since cycle 0.1.3, counted together with groups and refused at the `[` that goes too deep — Y-35, RX-198, 2026-10-01* |
| `NREGEX_PROGRAM_INSTRUCTIONS` | 100000 | the compiled program |
| `NREGEX_REPEAT_MAX` | 1000 | a single `{n,m}` bound |
| `NREGEX_REPEAT_PRODUCT` | 100000 | the **product** across nested repetitions — §5.1 |
| `NREGEX_CAPTURE_GROUPS` | 250 | capture groups, named and numbered |
| `NREGEX_CLASS_RANGES` | 20000 | codepoint ranges in one class after folding |
| `NREGEX_DFA_CACHE_BYTES` | 2 MiB | the lazy DFA's state cache, per `Cache` — §5.2 |
| `NREGEX_DFA_MIN_STATES` | 32 | below this the DFA gives up permanently rather than thrashing |
| `NREGEX_LITERAL_LIMIT` | 64 | the first-byte set's members, each a one-byte literal a prefilter scans for — `HIR.md` H-19 |
| `NREGEX_LITERAL_BYTES` | 1024 | the bytes of each literal extracted, the prefix's and the inner literal's — `HIR.md` H-19 |

*(2026-10-20, cycle 0.2.6 — RX-247, the documents audit's RA-13: the last two rows are `HIR.md` §5's bounds, the
literal extraction's since cycle 0.2.5 (RX-241), and rows of this table since; `check_constants_named` holds all eleven
declared, and `hir_literal` cases 30 … 38 sit on each of the two and past it. The next paragraph's *"overridable at
compile time through a `RegexOptions` value"* was written of the first nine.)*

Each is overridable at compile time through a `RegexOptions` value, and each
has a test sitting exactly on it and one exceeding it.

### 5.1 The repetition bomb

**Rule S-13 (RX-015).** `a{1000}` is a thousand instructions. `(a{1000}){1000}` is a
million, and `((a{1000}){1000}){1000}` is a billion — a pattern of thirty
characters that would exhaust memory during *compilation*. This is the
program-size analogue of ReDoS and it is closed the same way: by a bound, not
by a timeout.

`NREGEX_REPEAT_PRODUCT` is checked **as the HIR is built**, multiplying
nesting factors on the way down, so the refusal happens before the memory is
requested rather than after. The multiply is a `uint64` widening with the
narrow refused if it would exceed the bound, per D-210.
*(2026-10-10, cycle 0.2.2 — RX-232: and it is, in `src/hir/build.npk`: the product is a `uint64`, each factor and the
product compared with the bound before a multiply can pass it, so no multiply traps. RX-233: the pattern above is
refused at its second `{1000}`, the first factor past 100 000, as `HIR.md` H-8 now says; and it is twenty-three bytes,
not thirty.)*
*(2026-10-10, cycle 0.2.2 — RX-234: and before the request — `tests/unit/hir_build_product_capped.npk` and its control,
under one 64 MiB cap, the request emission will make stood in for until cycle 0.6.2.)*

### 5.2 The DFA cache

**Rule S-14 (RX-042) — the lazy DFA's cache never grows past its budget and
never fails.** When it is full it is cleared and rebuilt; if clearing happens too
often to be worth it (measured as states-per-byte falling below a threshold),
the meta-engine **abandons the DFA for that search and falls back to the Pike
VM**, which needs no cache and is still linear.

The user never sees this. It changes the time, never the answer, and
`TESTING.md` §5's cross-engine oracle is what proves that.

### 5.3 Indexing, and what D-070 does not cover

**Rule S-23 (RX-111) — a `wild T->` block is indexed without a bounds check, so
every `Vec` access in this library is checked by this library or not at all.**

D-070's guarantee attaches to types that carry a length:

| Type | Carries a length | Out-of-range index |
|---|---|---|
| slice `T[]` | yes — `{ ptr, len }` | **traps**, `OutOfBounds` |
| fixed array `T[N]` | yes — in the type | **traps**, `OutOfBounds` |
| `wild T->` block | **no** — a bare pointer | **reads**, silently |
| `buffer`, through `.ptr` | the *value* carries `.len`; **the index does not use it** | **reads**, silently (RX-118) |

**The `buffer` row is not the exception it looks like** (RX-118). A `buffer`
does carry `.len` and `.cap`, so it reads like a checked type — but there is no
route from a `buffer` to a slice: `buffer_bytes` is on the compiler's
*"deliberately NOT landed"* list (`TYPE_REFERENCE.md` §23), and §23's own
example gives the byte access as `buf.ptr[0i64]`. `.ptr` is a `uint8->`, so
every byte of a `buffer` is reached through row three, and `.len` sits beside
the index doing nothing unless this library compares against it.

Measured as a pair, same offset and same program shape:
`tests/probe/probe08c_slice_index_traps.npk` (a slice, index 999 into four
elements) exits **94**; `tests/probe/probe08b_wild_index_unchecked.npk` (a
`wild int64->` block, the same index) exits **0**, having read 7 992 bytes past
its allocation and returned the result.

**`Vec<T>.items` is a `wild T->`** (RX-006), so `Program.insts`, `Hir.nodes`,
`Program.classes`, the Pike VM's thread lists and the sparse set are all in the
second category. This is not a compiler defect — `wild` is the language's
unchecked primitive and says so in its name. It was an error in this document,
which read a language guarantee onto a type that never carried it.

**What follows, and it is the reason this rule is in the safety document rather
than a style note:**

- **The "one accessor pair" is now load-bearing.** Every read and write of a
  `Vec` goes through `vec_get` / `vec_set`, which check against `count`, and a
  tree check enforces that **no `.items[` appears anywhere under `src/` outside
  `src/core/vec.npk`**.
  **THE SCOPE IN THAT SENTENCE IS THE CHECK'S, and it was not until the cycle
  0.0 audit (N-6).** It read "no `.items[` appears outside `src/core/vec.npk`",
  unqualified, while `check_accessor_confinement` examines `src/` only — 13
  files. Outside that scope the tree holds **84 occurrences across 20 files**,
  every one currently benign and verified so: no probe imports
  `src/core/vec.npk`, `probe01` and `probe08` define their own `struct:Vec`,
  and the rest is prose. The check's docstring and its `over N file(s) under
  src/` line were honest all along; the rule's words were wider than the thing
  enforcing them, which is the same defect as a check that does not exist —
  and 0.0.5 fixed *that* half here without noticing this one. **A rule whose
  words exceed its enforcement is a rule nobody can tell is being broken.**
  **`Bytes` owes the identical pair over its `buffer`** (RX-118): `bytes_get` /
  `bytes_set` checking against `len`, and no `.ptr[` outside
  `src/core/bytes.npk`. `Bytes` is `BUILD.md` B-11's byte sink and every
  replacement in this library is composed into one, from bytes a caller
  controls — so it is the second-most exposed accessor here and it was outside
  this rule until the `buffer` row was added.
  Before this rule that pair was tidiness; it is now the only bounds check.
  *(2026-12-16, cycle 0.3.0a — RX-256, RX-258: at compiler `84f79d41` a write through a header's `.ptr[i]` is
  `NITPICK-TYPE-106` and its spelling is `x[i]`, `b.buf[i]`; a header's `.ptr` handed to a builtin with a count that is not
  the header's own `.len` is `NITPICK-BORROW-011`, and its spelling is `=>! wild uint8->` directly under a check — rule S-26,
  below.)*
  **The tree check named twice above is `check_accessor_confinement`, and it did
  not exist until cycle 0.0.5** — this rule asserted an enforcement for five
  subcycles while `treecheck.ALL` held four checks and neither of them. It runs
  over `src/` on every full invocation, blanks prose first (the files that
  document this rule name the banned text while doing so), and checks **both
  directions**: a use outside the owning file fails, and an owning file that no
  longer contains its own accessor fails too, because a confinement list decays
  through its reason rather than its membership. Seen to fail in both, with
  `src/core/core.npk` — which names both patterns in comments — as the clean
  control. RX-136.
  *(Dated 2026-09-25, cycle 0.0.4c, compiler `c3bdae2` — RX-153: **`Vec`'s half
  of this rule is the compiler's now.** `items` is `hidden` (the compiler's
  D-314), so `.items` outside `src/core/vec.npk` is `NITPICK-TYPE-080` in every
  module — a consumer's as well as `src/`'s, which the tree check never covered
  (`../../tests/rejection/vec_items_read.npk`). **`Bytes`' half stays this
  library's**: `buf` is `sealed`, not `hidden`, and a sealed field admits a
  write THROUGH its pointer — a consumer's `b.buf.ptr[0i64] = 65u8;` compiles
  and runs, measured — so no-`.ptr[`-outside-`bytes.npk` is enforced over `src/`
  by the tree check and over a consumer by nothing, as before. The check stays
  for both halves, because it also watches the owning files themselves. Nor
  does either qualifier stop a whole-`Vec` copy, which names no field and is a
  second handle on the block (after `vec_free`, the copy reads the free poison,
  exit 170). Both residues are the board's question 9 and are recorded in
  `../roadmap/done/0.0/0.0.4c.md`.)*
  *(Dated 2026-09-25, the fourth cycle 0.0 audit's BL-8 — RX-160. The copy's
  reach is wider than one binding: a whole-`SparseSet` copy freed twice exits 95,
  and read after the free it reports a member ABSENT while its count says one —
  a silent wrong answer, no trap; a by-value `Vec` parameter is a second handle
  its callee can free through; and any struct holding a `Vec` — `COMPILE.md`
  C-1's `Program`, the parser's state — copies it silently. Seven units pin
  each (`../../tests/unit/vec_alias_*`, `sparseset_alias_*`). **The copy half is
  DEFERRED TO 0.0.4d, before cycle 0.0 closes, by the author's decision on
  question 9: `Vec` becomes move-only by construction**, as `Bytes` already is
  (`../../tests/rejection/bytes_copy.npk`). The pointer half — a write through
  `b.buf.ptr` — is question 9's other item and is not changed here.)*
  *(2026-09-25, cycle 0.0.4d — RX-161, RX-162, RX-163. Both of question 9's items
  are closed for a consumer: a copy of a `Vec`, a `SparseSet` or a struct holding
  one is `NITPICK-TYPE-046` (S-23b; the five copy fixtures in
  `../../tests/rejection/`), and `Bytes.buf` is `hidden`, so a write through
  `b.buf.ptr` is `NITPICK-TYPE-080` (`bytes_buf_ptr_write.npk`) — `Bytes`' half of
  this rule is the compiler's too. What stays open is a LOAN, which is not a
  copy: S-23b's last two rows.)* *(Closed at `c970483`, cycle 0.0.4e: S-23b's
  rows say how — RX-169.)*
- **A VIOLATION TRAPS `OutOfBounds` (RX-130, and the trap itself was broken —
  RX-143).** `vec_get`, `vec_set`, `bytes_get` and `bytes_set` do not return a
  `Result` on an out-of-range index: S-4 says matching cannot fail and
  `regex_find` returns `Match?` and not `Result<Match?>`, so an error channel
  here would land on the search path. The trap is spelled by indexing a
  one-element **fixed array** — a type that does carry a length — so it is the
  language's own `OutOfBounds` rather than a code this library invented, and it
  is what a `requires` clause will do by itself when the compiler's 1.5.3 lands
  it (D-241's trap route, measured for `limit` in RX-127).
  *(Dated 2026-09-25, cycle 0.0.4b: 1.5.3 has landed at `c3bdae2`, and "what a
  `requires` clause will do by itself" is a trap — but a DIFFERENT one. Measured
  with `vec_get`'s obligation made live in a scratch copy: the empty-`Vec` read
  traps `RequiresViolated` (116), not `OutOfBounds` (94), and a consumer that
  does not name the new arm is refused `NITPICK-REACH-002`. So a live clause
  here would pre-empt this bullet's stop and change its identity; the clauses
  stay comments by `../OPEN_QUESTIONS.md` Q-6, which records the cost — RX-152.)*
  *(Q-6 was answered on 2026-09-25 — A′, `VERIFICATION.md` P-1b, RX-164 — and
  under it this bullet's stop keeps its identity: no live `requires` is written
  where the body already stops.)*

  **THIS BULLET WAS UNQUALIFIED AND IT WAS FALSE, FOR ONE VALUE, FOR THE WHOLE
  OF CYCLE 0.0.** The stop's index into that one-element array was the caller's
  own `i`, and **0 is in range for a one-element array**, so `vec_oob(0)`
  returned. Every call site is `drop vec_oob(…)` and `drop` continues, so **nine
  `pub` entry points then performed the access they had just refused** — every
  guard of the form `i >= <count|len>` reached with an empty or freed container.
  Measured at `3d15ac9`: `vec_get` on an empty `Vec` returned a heap word,
  `vec_set` on a freed one completed the write through a dangling `items`,
  `vec_remove` left `count == -1` and the next `vec_push` corrupted the heap
  header, and `sset_at` returned the phantom member the bullet below predicts in
  writing. The stop now indexes at `0i64 - 1i64 - (i & 1i64)`, which is −1 or −2
  and therefore out of range for an array of **any** length. RX-143.

  **THE CASES GATED WERE FOUR AND THIS SENTENCE READ AS EXHAUSTIVE; THEY ARE NOW
  SIXTEEN, AND THE FIFTH WAS THE UNGUARDED ONE.** One file each, because a
  trapping call cannot be followed by an assertion. The original four: `i ==
  count`, a negative `i`, the write side of `i == count`, and a pop from empty.
  RX-139 added four more for a `Vec` with `cap <= 0` — `vec_reserve`,
  `vec_push`, `vec_insert` on a freed `Vec`, and `vec_init_zeroed` of a negative
  — and one for `bytes_get` after a clear. **RX-143 added the twelve that
  matter most:** `i == 0` at each of the nine broken entry points, plus a
  three-file self-check asserting `vec_oob(k)` does not return for
  k ∈ {−1, 0, 1}. **The self-check is the durable one**, because it tests the
  primitive rather than an entry point: it fails for the next spelling of the
  trap whatever that spelling is, and it does not have to be extended when a
  tenth accessor is written. Twelve out-of-range units existed when RX-143 was
  found and every one of them passed a non-zero argument — **a count of gated
  cases is not a measure of coverage, and a list of boundaries is not the list
  of boundaries that break.**
- **THE DESTRUCTION PATHS TRAP TOO, AND DID NOT — RX-144.** RX-139 gave the
  three growth paths a `cap <= 0` guard and wrote that `cap <= 0` traps
  `OutOfBounds` *"like every other misuse in this file"*. Measured at
  `3d15ac9`, it was not true of the free paths: `vec_free` twice,
  `vec_free_owning` after `vec_free` and `sset_free` twice all exited **95,
  `Unreachable`** — stopping deterministically, but on the **allocator's**
  double-free check, reporting a broken heap invariant where what happened is
  that a freed container was used. The same guard now heads `vec_free` and
  `vec_free_owning`; `sset_free` inherits it, because the guard belongs to the
  container that owns the block. **A claim of the form "like every other X" is a
  claim about a set, and that set was never enumerated** — it was written while
  five entry points were being fixed and was false about the two nobody had
  looked at.
  *(Dated 2026-09-25, the third cycle 0.0 audit's N-14 and N-15 — RX-156. The
  95 this bullet calls a broken heap invariant was the LANGUAGE's code for a
  double free: the runtime files one under `-4102 HEAP_INTEGRITY`, and the
  prelude's `Unreachable` is *"the runtime's integrity defects"* (both read at
  `c3bdae2`). So the guard's 94 is a trade, kept: earlier, this library's own,
  one identity for every use of a dead `Vec` — and a consumer's `failsafe` can no
  longer tell a double free from an out-of-range index. And the guard reads the
  `cap` of the header it is handed, so it reaches the SAME binding only: through
  a whole-`Vec` copy, a second `vec_free` or `vec_free_owning` exits 95 and a read
  after the free returns the poison, 170. That is N-15, open against the board's
  question 9.)*
  *(Dated 2026-09-25 — RX-160. N-15 was deferred on a premise that was false —
  that nothing copies a `Vec` before cycle 0.8 — and its reach was a `SparseSet`
  copy's silent wrong answer and a by-value parameter wider. It is DEFERRED TO
  0.0.4d, BEFORE CYCLE 0.0 CLOSES, by the author's decision on the board's
  question 9: `Vec` becomes move-only by construction, and the guard's reach
  stops mattering because the second handle stops compiling.)*
  *(2026-09-25, cycle 0.0.4d — RX-162: for a COPY it does. A BY-VALUE parameter is
  a loan, still compiles, and carries the old `cap` into its callee, so the guard
  reaches one binding there as before — `vec_alias_param_grow.npk` is a double
  free it cannot see, 95.)* *(Refused at `c970483`, cycle 0.0.4e: that file is a
  rejection fixture, `NITPICK-TYPE-085` — RX-169.)*
  *(2026-09-28, cycle 0.1.1b — RX-189: `vec_free_owning` is gone, a `Vec` holding
  nothing to drop since RX-188; the guard heads `vec_free`, and
  `vec_oob_free_owning_after_free.npk` went with its function.)*
- **An unchecked index is a WRONG ANSWER, not a crash.** That inverts the
  failure mode §1 advertises. A wrong program counter in an engine reads an
  unrelated heap word as an instruction; a wrong sparse-set probe adds a thread
  for a state the automaton is not in and the library returns a match that is
  not there. Both are silent, and both are reachable from bytes the caller does
  not control.
- **Signedness is half the check.** An index derived from an `int32` field can
  be negative, `n < count` accepts it, and a negative index reads backwards off
  the block. Every accessor checks `0 <= i` as well as `i < count`.
- **`TESTING.md`'s fuzzer invariants gain one**: no accessor is ever called
  with an out-of-range index, asserted in the debug build.

### 5.3a What a `Vec` may hold

**Rule S-23a (RX-155) — `Vec<T>` is for a `T` that owns nothing: one that
drops nothing and holds no block of its own. Nothing in the language says so;
this rule does, and `check_vec_elements_own_nothing` enforces it over `src/`.**
*(Amended 2026-09-25 by RX-158, the fourth cycle 0.0 audit's N-18: the check is
DEFAULT-DENY. It clears an element only when every name in it is one of the
language's non-owning scalars or a struct or enum declared under `src/` that
clears the same way, and fails everything else — a pointer, a slice, `wild`
storage, a prelude type, a bare type parameter, a name it cannot resolve. It
was a denylist of nine words, and the audit walked twelve shapes past it, six
of them showing `vec_get`'s move-out. What it still cannot follow is an
instantiation, so a generic over `Vec<T>` outside `vec.npk` fails rather than
passes.)*
*(Amended again 2026-09-25 by RX-166, the fifth cycle 0.0 audit's N-24: a member
holding a `#` — a macro splice or an attribute — fails, because a `#ByteSet();`
splice in a struct body was read as the POD struct `ByteSet` and an owning
`string` field was cleared; the qualifiers `fixed`, `nodrop` and `move` are
stripped and the type after them judged, so `fixed int32` clears and
`fixed string` does not; and an enum's payload is read only from `Name(…)`, never
from a discriminant `= (…)`. And since RX-165 it reads each file as the compiler
does — bytes, `\n` the only line end — which is what a `// …<CR>/*` had defeated.)*
*(Amended 2026-09-26 by RX-168, cycle 0.0.4e: FOR `vec_get` THE COMPILER SAYS SO
TOO. At `c970483` the old `vec_get` does not compile at any `T`, and it takes
`T: Pod` — one `never fails` method returning its lent `self`, which an owning type
cannot implement as declared (`pass self` of a lent owner is `NITPICK-TYPE-047`). So
`vec_get` at an owning `T` is `NITPICK-TYPE-017` for every consumer, not a move. The
other verbs are unchanged, and the rule and its check stand for them — and for
`vec_get` too, as the belt: an impl that declares `move` on its `self` defeats the
bound, a compiler defect pinned by `tests/probe/probe18_impl_adds_move.npk`.)*
*(Amended 2026-09-27 by RX-177, cycle 0.1.0b: at `5fbaf4a` the bound is the prelude's
`Copy` (the compiler's D-327), a marker with no method, which an owning type cannot
implement (`NITPICK-TYPE-087`) — and the hole above is refused `NITPICK-TYPE-014`
since the compiler's landing 69 (`tests/probe/refused/probe18_impl_adds_move.npk`).
The rule's check stays the belt for the other verbs.)*
*(Amended 2026-09-28 by RX-188, cycle 0.1.1b: THE TYPE SAYS SO. `Vec` is
`Vec<T: Copy>` and every verb repeats the bound, so an element that is not `Copy`
is `NITPICK-TYPE-017` wherever `Vec` is instantiated with it — at the type, at a
turbofish, at each verb's call — in `src/` and `tests/` alike: anything that drops,
and a pointer, a slice, an optional, a `cstring` or an array written as `T` itself,
measured at `5fbaf4a`. The paragraph and the table below — *"The language accepts
`Vec<string>`"* — are RX-155's measurement at `c3bdae2`, kept as history: no row of
it can be written now, and its units are retired. An element type derives `Copy`.)*
*(Amended 2026-09-28 by RX-190, cycle 0.1.1b: the check is not only a belt. `Copy` is
the compiler's "drops nothing", and it admits what this rule's other half refuses:
a `#[derive(Copy)]` struct holding a pointer or a slice compiles as a `Vec` element
at `5fbaf4a`, and `check_vec_elements_own_nothing` fails it — while the compiler
refuses a POD struct that does not derive `Copy`, which the check clears. So the
check is the belt for the first half and the rule for the second, and both run.)*

The language accepts `Vec<string>`. `TYPE-046` asks for `move` when an owning
place is copied, `pass` moves implicitly, and D-264 checks each generic body in
`vec.npk` once with `T` treated as owning — so every verb compiles at every
`T`. What they then do at an owning `T` was measured by the third cycle 0.0
audit (BL-5, at `3d15ac9`) and again at `c3bdae2`, one unit per verb:

| verb | at an owning `T` | unit |
|---|---|---|
| `vec_push`, `vec_insert`, `vec_pop`, `vec_free_owning` | ownership-correct | `vec_owning_freed`, `vec_owning_insert_moves`, `vec_owning_pop_moves_out` |
| `vec_get` | **refused, `NITPICK-TYPE-017`, since cycle 0.0.4e**: it takes `T: Pod` (RX-168), `T: Copy` since cycle 0.1.0b (RX-177). Through `c3bdae2` it MOVED the element out — the slot emptied and still counted, so a second read was empty | `vec_owning_get_moves_out`, a rejection fixture since 0.0.4e |
| `vec_set` | orphans what it overwrites | `vec_owning_set_orphans` |
| `vec_remove`, `vec_swap_remove` | orphan what they remove | `vec_owning_remove_orphans`, `vec_owning_swap_remove_orphans` |
| `vec_truncate`, `vec_clear`, `vec_free` | orphan what they discard | `vec_owning_truncate_orphans`, `vec_owning_clear_orphans`, `vec_owning_leak` |

An orphan is invisible to `exit 0` (S-22), so each orphaning unit is required to
meet `HeapOom` under the managed-half cap, where the same rounds without the
verb exit 0 — `vec_owning_freed` for `vec_set`, `vec_truncate` and `vec_clear`
(500 rounds of 1 000), and `vec_owning_freed_small_rounds` for `vec_remove` and
`vec_swap_remove` (40 000 of 16). *(This named `vec_owning_freed` for all five
until the fourth cycle 0.0 audit (N-23), which built the second control by hand
and found it uncommitted.)* At a `T` that owns nothing every verb is
correct and a move is a copy, and **every `Vec` this specification declares
either already holds one or holds a type it has not yet shaped**: `Inst`,
`ByteSet` and `uint8` (C-1), `HirNode` (H-2), `ClassRange` (`UNICODE.md`) and
the engines' integers own nothing as specified; `Literal` and `GroupInfo`
(`HIR.md` §2) and the parser's `Frame` (`SYNTAX.md` §3) are named and not yet
shaped, and S-23a requires their cycles to shape them as H-2 shapes group
names — offsets into a `Bytes`. So the rule costs the design nothing it had
decided, and constrains three types it had not. It is enforced because
it is the only thing standing between a later cycle's `Vec<string>` and a
`vec_get` that silently empties its container.
*(2026-09-27, cycle 0.1.1 — RX-182: the parser's `Frame` is shaped, and owns
nothing — twelve `int64`s and its flags — and so does the `GroupName` it keeps
for Y-8, an offset, a length and a group number. Each refers to a group's name
by its place in the pattern, which the caller keeps, as `SYNTAX.md` Y-26 holds
an AST node's (RX-174) — the same rule as an offset into a `Bytes`, nothing
owned — and `check_vec_elements_own_nothing` clears `Vec<Frame>` and
`Vec<GroupName>`, as it has cleared `Vec<AstNode>` since cycle 0.1.0. Two types
are left to shape, `Literal` and `GroupInfo`, at cycle 0.2.)*
*(2026-09-28 — RX-188: what stands between a `Vec<string>` and the verbs is the
compiler now, at the type; and each of those two derives `Copy`.)*
*(2026-10-08, cycle 0.2.0 — RX-224: `GroupInfo` is shaped — a group name's offset and length in `Hir.names`, two
`int64`s, deriving `Copy` — and `check_vec_elements_own_nothing` clears `Vec<GroupInfo>`, as it clears `Vec<HirNode>`
and `Vec<ClassRange>` (RX-223, RX-222); `Literal` is cycle 0.2.5's, shaped with the extraction that fills it.)*
*(2026-10-15, cycle 0.2.5 — RX-242: `Literal` is shaped — a role, and its bytes' offset and length in `Hir.lits`, three
`int64`s, deriving `Copy` — and the check clears `Vec<Literal>`: the last of the three types this rule left to shape.)*

*A cycle that needs an owning element lifts S-23a by a decision*, and the
compiler's own `List<T>` at `c3bdae2` is the shape it would take: removals that
return the element, discards that drop it, and no by-value get — `l[i]` is a
bounds-checked place. A scratch `vec.npk` given those discards turns all five
orphaning units to exit 0, measured; the verbs are not built because nothing
here needs them.
*(Since RX-188 that decision lifts the type's `T: Copy` as well, and the units it
retired are in the history to start from.)*

### 5.3b What a `Vec` copy is, and what a loan still reaches

**Rule S-23b (RX-161, RX-162, cycle 0.0.4d; RX-167) — `Vec` is move-only by
construction; a by-value parameter is a loan, and no type refuses it.**
`Vec<T>`'s last field is `hidden string[0]:move_only`: a fixed array of no
strings, which occupies no bytes and holds nothing, and whose element type owns —
so the compiler treats every `Vec<T>` as an owner (D-183's layout walk), and an
owner is move-only (TYPE-046). A struct holding a `Vec` owns by containment:
`SparseSet`, `COMPILE.md` C-1's `Program`, `SYNTAX.md` Y-9's parser state.

| written | at `c3bdae2`, since 0.0.4d — and at `c970483`, since 0.0.4e |
|---|---|
| `Vec<T>:w = v;`, `SparseSet:t = s;`, a struct holding a `Vec` copied | `NITPICK-TYPE-046` — the five copy fixtures in `../../tests/rejection/` |
| `Vec<T>:w = move(v);`; a struct built by moving a `Vec` in, then moved | compiles and runs; `v` is invalid after (D-065) — `../../tests/unit/vec_moves.npk` |
| two `SparseSet`s swapped: three `move`s, of locals or of fields through a pointer | of **locals**: compiles and runs — `../../tests/unit/sparseset_alias_swap.npk`; `ENGINES.md` R-5. Of **fields through a pointer**: `NITPICK-TYPE-104` at `84f79d41` (D-065, DEF-416) — `../../tests/rejection/sparseset_field_swap_refused.npk`; *(2026-12-16, cycle 0.3.0a, RX-254: the row said "compiles and runs" of both shapes, true at `c9baa9e`)* |
| a `Vec`'s content copied | element by element into a fresh `Vec`, which shares no block — `vec_moves.npk`; `ENGINES.md` R-8 |
| `f(v)`, where `f` takes `Vec<T>` by value | compiles WITHOUT `move`: the parameter is a LOAN (D-065, D-183), and `move` of it is `NITPICK-TYPE-047`. `vec_get` is one; since 0.0.4e it keeps that parameter and takes `T: Pod` (RX-168; the prelude's `T: Copy` since 0.1.0b, RX-177), and the loan is read-only |
| a callee freeing or growing through its loan's address, `vec_free(@v)`, `vec_push(@v, x)` | **refused `NITPICK-TYPE-085` at `c970483`**, at the `@` (DEF-102). Through `c3bdae2` it compiled, and the caller's header named a released block — `vec_alias_param_free`, `vec_alias_param_grow`, `sparseset_alias_param_free`, rejection fixtures since 0.0.4e |
| a callee overwriting an owning field of a loan | **refused `NITPICK-TYPE-085` at `c970483`**, at the write (DEF-102). Through `c3bdae2` it compiled and dropped the caller's value — a double free with no `wild` block: `../../tests/probe/refused/probe17_lent_field_drop.npk`, `bytes_alias_param_grow` |
| a `for` binding over an array of containers freed through, `for (Vec<int64>:x in arr) { drop vec_free(@x); }` | **refused `NITPICK-TYPE-085` at `c970483`**, at `@x` — the binding is a loan like a parameter (DEF-102). Through `c3bdae2` it compiled, and the array's element read the free poison — `../../tests/rejection/vec_alias_for_binding_free.npk` |
| a generic function passing out its lent `T`, `func:id<T> = T(T:x) { pass x; }`, at `T = Vec<int64>` | **refused `NITPICK-TYPE-047` at `c970483`**, at the `pass` (DEF-104), as the same body written for one type always was. Through `c3bdae2` it compiled and the result was a second owner of the block — `../../tests/rejection/vec_alias_generic_passout.npk` |

The last four rows are compiler defects, raised and not worked around (W-11).
The first three are one — a loan is not held read-only: the workbench registry's
O-N21, the compiler's DEF-102, refused `NITPICK-TYPE-085` from its 1.6.0 step 3g,
which the pin `c3bdae2` does not carry. The fourth is `TYPE-047` not asked of a
lent `T` inside a generic body: O-N22, the compiler's DEF-104, riding with the
same step. Until they are fixed, a function that changes a container takes it by
pointer (`Vec<T>->`, `SparseSet->`, `Bytes->`), as every function in `src/core/`
does, a by-value container parameter is for reading, and no generic in `src/`
takes a lent bare `T`. *(This said "the last two rows are a compiler defect"
until the fifth cycle 0.0 audit's N-25 and N-26, which added the last two —
RX-167. The re-pin to a compiler carrying 3g measures each row rather than
assuming it.)*
*(2026-09-26, cycle 0.0.4e, compiler `c970483` — RX-169. The re-pin measured each
row, and each is refused as the table now says; every file a row names still runs
at `c3bdae2`, so each refusal is the pin's. "No type refuses it" stands and matters
less: the COMPILER refuses it. A callee that must change a container takes `move T:p`
with `move(...)` at the call, or a pointer — `../../tests/unit/loan_spellings.npk`
runs each. And DEF-104's gate reached `src/` after all, through a `T` place rather
than a `T` parameter — `vec_get`, `vec_pop`; RX-168.)*
**The marker costs nothing measured:** `#size_of<Vec<int64>>()` is 24 as before;
the generated drop frees nothing, so the block stays `wild`, freed by `vec_free`,
and D-151 still traps one never freed (S-22 is unchanged); no consumer's bill
moves. The language fact it rests on is probe 16 and its refused twin; if a
later compiler refuses a zero-length array or stops counting its element's
ownership, the fallback is a `string` field holding `""` — measured identical on
every file, at 24 more bytes a `Vec`.

---

## 6. Offsets, not slices

**Rule S-15 (RX-050).** A slice is a second-class borrow: it passes down the
call stack and never up (D-004, D-070). A function therefore **cannot return
one**, so:

```nitpick
pub struct:Match = { int64:lo; int64:hi; };     // byte offsets, half-open [lo, hi)
```

*(The fields read `start` and `end` here until cycle 0.0.5. `API.md` A-3 and
`BUILD.md` B-18 had said `lo`/`hi` since 0.0.0 — **three documents declare this
struct and two of them were updated**, leaving the rule that OWNS the
offsets-not-slices decision spelling it the old way. B-18 even says "stated in
`API.md` §2 and here", naming two of the three. **The correction is the field
names only; RX-134 measured that the stated REASON was false** — a struct field
MAY be named `end`, at all three kept pins.)*
*(2026-10-16, cycle 0.2.5a — RX-245: and from compiler `c9baa9e` it may not — `NITPICK-PARSE-001` at the field's name, the
compiler's DEF-235. The field names stand.)*

The caller slices its own haystack. This is not a workaround — it is better
than the alternative in three ways that are worth stating, because a reader
arriving from Rust will expect `&str` and should know why they are not being
short-changed: a `Match` is a plain 16-byte value that can be stored in a
`Vec`, sent through a channel, and held across an `await`; the haystack's
lifetime is the caller's business and not encoded in a type; and offsets are
what a caller wants anyway when the haystack is a mapped file.

**Rule S-16.** Offsets are **byte** offsets into the haystack, always, and they
always land on a UTF-8 boundary when the pattern was compiled in Unicode mode
(`UNICODE.md` §6). Never codepoint indices and never character counts.

---

## 7. What cannot be done today, and is wanted

**Rule S-17 — a compile-time-validated pattern literal is not currently
expressible, and this was measured rather than assumed.**

The obvious safety win for this library would be `#regex("…")` — a macro or
`comptime` form that parses the pattern **while compiling the program**, so a
malformed pattern is a compile error and `regex_compile` never fails at run
time at all. Nitpick has a real `comptime` interpreter with loops, mutable
locals and `comptime func:` calls (`MACRO_REFERENCE.md` §8), so this looks
available.

It is not. Measured at the compiler's cycle 1.5.0, reading
`src/frontend/resolve_type.npk` — **which is now `src/frontend/type_resolve.npk`;
the file was renamed and this citation was re-verified under the new name at pin
`3d15ac9` on 2026-09-06, both claims unchanged.** Cite `fold_expr` and
`fold_string_builtin` by name, since a symbol survives a rename:

- `fold_expr` dispatches on integer, bool, char and string literals; `comptime`
  expressions; unary, binary, cast and unchecked-cast expressions; builtins;
  identifiers; calls; the iteration variable; and `raw` unwraps. **There is no
  arm for an index expression, a member access, an array literal or a struct
  literal.**
- `fold_string_builtin` handles exactly four names — `string_concat`,
  `string_equals`, `string_byte_length`, `string_is_empty`.

*(2026-10-10, cycle 0.2.2 — found by this subcycle's second sweep, the twin of the documents audit's RA-3:
`OPEN_QUESTIONS.md`'s O-G1 states both claims too, and both were re-read at compiler `7e91730`. `fold_expr` has
twenty `ExprKind` arms there, and one is a member access since the compiler's D-338 — it folds a payload-less
`Enum.Variant`, not a field of a value; there is still none for an index expression, an array literal or a struct
literal, and `fold_string_builtin` still handles exactly the four. A pattern walker is still not expressible.)*

So a `comptime func:` can concatenate, compare and measure a pattern string,
and cannot **look at a byte of it**. A pattern walker is not expressible, and
therefore neither is compile-time validation.

**PROBE 09 MEASURED THIS AND MOVED THE WALL ONE STEP EARLIER THAN THE READING
ABOVE PREDICTED.** The prediction from the source was *"no arm for an INDEX
expression"*. It is not the index. Nine `comptime func:` bodies, each adding one
construct: a plain constant, a mutable local with arithmetic, a counted `while`,
and all four foldable string builtins **fold**; `string_bytes` followed by
`.len` **does not**, and neither does `string_bytes` followed by an index.
**`string_bytes` is the wall and `.len` alone is already past it** — the view is
never produced, so the index never gets a chance.

So the gap is **two** arms rather than one: fold `string_bytes` (or add a
comptime byte accessor), *and* an index arm on the slice it yields. It is raised
as **O-G1**, whose entry in `meta/OPEN_QUESTIONS.md` carries the isolation
table, the verbatim diagnostic and the request in raisable form.

*(This paragraph said "the gap is small — one more `fold_expr` arm" until cycle
0.0.5, while calling itself "the evidence for the request". The evidence
document was the stale one: probe 09 reported at 0.0.0 and the correction landed
in `OPEN_QUESTIONS.md` and not here. Re-verified at pin `3d15ac9`: the probe
still refuses, the diagnostic is byte-identical, `fold_string_builtin` still
handles exactly four names, and `fold_expr` still has no index arm — RX-135.)*

*(A related documentation defect found in the same reading:
`MACRO_REFERENCE.md` §8 says "a `const` global folds", and `const` was retired
from the language at 1.4.2c by D-222. The implementation is correct — it checks
`QUAL_FIXED` — so this is stale prose, raised as **O-G2**.)*

---

## 8. Adversarial input

`nregex` is handed patterns and haystacks that somebody else may control, and
both are attack surfaces.

**Rule S-18 — no native recursion anywhere on a path whose depth an input
controls.** The pattern parser uses an **explicit stack** with
`NREGEX_NEST_DEPTH` entries (`SYNTAX.md` §3). A recursive-descent parser on
`((((((…` blows the call stack, and the language has no stack-depth guard —
the failure is a segfault, not a controlled stop, which is precisely what this
ecosystem exists to prevent.
*(2026-10-01, cycle 0.1.2 — RX-191: the reason above has been false since
`c3bdae2`. Every function the compiler emits checks its stack before its frame
exists (the compiler's D-305), so a recursion deeper than its stack traps
`StackExhausted` and leaves through `failsafe` — a controlled stop, never a
segfault: `tests/probe/probe19_native_recursion_traps.npk`, exit 106 at both legs
at `5fbaf4a`. The rule stands for what remains true: a trap ends the consumer's
whole program where it is owed a `PatternError`, and the depth a recursion
survives is the frame the optimiser sizes and the stack the caller's thread was
given — a recursion of the parser's frame size runs 16 911 levels at −O0 and
52 425 through `opt -O2` on the main thread's 8 MiB, neither the library's to
know.)*
*(2026-10-01, cycle 0.1.3 — RX-198: a class nests too, read on an explicit stack of its
own, a `Vec<ClassFrame>`, and groups and classes together nest at most
`NREGEX_NEST_DEPTH` deep, refused at the `(` or `[` that would go deeper (`SYNTAX.md`
Y-35). A class's operators fold into a chain one node deeper per operator (Y-27's
note), which the pattern's length bounds and this bound does not: a walk over a class
(S-19) holds its explicit stack for that depth too.)*

**Rule S-19 — the same rule applies to every HIR and program walk.** Desugaring,
literal extraction and program emission all walk a tree that a pattern
controls the depth of, and all three use an explicit stack.
*(2026-10-01, cycle 0.1.2 — RX-192: this rule and S-18 have a belt,
`check_no_recursion`: no function under `src/` may sit on a call cycle, read by
name over every file — a self-call, a mutual pair, or a pair across two modules.)*

**Rule S-20 — the haystack is never validated as UTF-8.** It is `uint8[]`.
Matching over invalid UTF-8 is defined (`UNICODE.md` §6) rather than refused,
because a systems library that can only search validated text cannot search a
network buffer.

**Rule S-21 — the fuzzer's invariants are stated** (`TESTING.md` §7): never
traps, always terminates, never allocates during a search, the answer agrees
with the naive oracle, and every engine agrees with every other.

---

## 8b. What the leak gate actually covers

**Rule S-22 (RX-110) — `exit 0` proves that no `wild` block was left live, and
proves nothing else.** The formulation to use, because it is exact:

> **D-151 counts `wild` blocks, D-188 counts live drivers, and neither sees a
> managed body.**

A `string`'s body, a `Vec`'s owning elements and a `dyn`'s cell are *managed*.
Freeing a container's block does **not** drop its elements, and the controlled
exit does not notice: `nitpick-time` measured a `Vec<string>` retaining
**125 MiB over two million elements at exit 0**, and the same program hit
`HeapOom` only when squeezed under a 64 MiB address-space cap.
*(2026-09-28, cycle 0.1.1b — RX-188: a `Vec` has no owning elements now,
`Vec<T: Copy>` refusing one; the measurement is `nitpick-time`'s and stands.)*

**What follows for this library, concretely:**

- **`Program`, `Hir` and every engine's thread list are POD** (C-1, H-2,
  `ENGINES.md` R-6), so for those the block *is* the whole obligation and
  `exit 0` covers it exactly. This is not luck — it is the design, and since
  2026-09-25 a rule, S-23a — and it is the main practical reason the POD shape is
  worth its awkwardness. *(This said "it is TYPE-046 forcing the representation"
  until the third cycle 0.0 audit's triage. Nothing forces it: the language
  accepts an owning element in an array or a `Vec`, measured at three pins —
  RX-155.)*
  *(Since RX-188 it refuses one in a `Vec`: `Vec<T: Copy>`.)*
- **The exceptions are the ones to watch**: `Hir.names`, `Vec<GroupInfo>` if a
  group name is ever an owning `string` rather than an offset into `Bytes`, and
  any future `Vec<string>`. Each must drop its elements before its block goes.
  *(Since RX-155 none of these may exist in `src/` without a decision lifting
  S-23a: `Hir.names` is a `Bytes` (H-2), `GroupInfo` holds offsets, and
  `check_vec_elements_own_nothing` refuses a `Vec` of owners. The sentence
  stands for the day a decision lifts it.)*
  *(Since RX-188 an owning `Vec<GroupInfo>` and any `Vec<string>` are the
  compiler's to refuse, in `tests/` as in `src/`.)*
- **Where the obligation is managed, the gate is a memory cap, not an exit
  code** (`TESTING.md` §7's invariant list is the place it belongs).
- **A better instrument is coming.** The compiler's `NPK_HEAP_STATS` will make
  retained managed bytes measurable rather than inferable; when it lands, this
  rule's test becomes a `peak_live` assertion and the memory cap becomes a
  backstop.

**Do not write "the suite's programs exit 0, so a missing `free` on any path is
a trap" without saying which allocations that covers.** It was written four
different ways in this repository's own plan and was false of managed bodies in
every one of them.

**AND IT WAS WRITTEN A FIFTH TIME, IN `src/`, AFTER THIS RULE EXISTED — RX-146.**
`bytes_copy_string`'s header justified its empty path with *"Measured … exit 0"*,
twenty lines from a test file that says in as many words that `exit 0` proves
nothing here. The empty path leaks **32.2 bytes per call**: measured at
`3d15ac9` under this rule's own instrument, 8 000 000 calls under a 64 MiB cap
exit **92 `HeapOom`** where the non-empty control exits 0, with `/bin/true`
passing under the same cap. The cited measurement was **not in the tree** — no
committed test called the function on an empty `Bytes` at all.

Three things worth keeping from it:

- **The root cause was a COMPILER defect** (`@npk_string_concat` has no empty
  short-circuit while `@npk_string_slice` does), confirmed as DEF-25 and fixed
  at `fe42dba`. It was raised rather than guarded around: a
  `if (b.len == 0i64) { pass ""; }` in this library would outlive the bug.
- **The gate is the pair** `bytes_copy_string_empty.npk` /
  `bytes_copy_string_nonempty.npk`, the shape `vec_owning_leak` /
  `vec_owning_freed` established *(that pair retired since RX-188)*. **Neither half
  means anything alone**, and the
  `/bin/true` control at the same cap is what makes the number a statement.
- **The empty half is committed RED**, carrying `pending-until: fe42dba`,
  because this tree is not pinned to the fix. It is counted as neither a pass
  nor a failure, and **it reddens the run the day it starts passing** so the
  marker cannot outlive its reason. A test that is correct and red is worth more
  than no test, and worth far more than a weakened one.
  *(Dated 2026-09-25, cycle 0.0.4b: that was the state at `3d15ac9`. At
  `c3bdae2`, the first pin this repository has taken that contains `fe42dba`,
  the empty half exits 0 under its cap, the run reddened with "IS NOW STALE" as
  RX-146 designed, and the marker was deleted — the unit is an ordinary member
  of the denominator, and no file carries `pending-until` any more. That is a
  fact about this one unit and not about the mechanism, which is the third
  cycle 0.0 audit's BL-6.)*
  *(2026-10-08, cycle 0.2.1 — RX-226, RX-229: two files carry it again, each pending on
  a subcycle of this library rather than a compiler — `tests/unit/hir_build_classes.npk`
  and `hir_build_fold.npk`, on cycle 0.3.4, which fills the HIR's hooks.)*
  *(2026-10-12, cycle 0.2.3 — RX-237: and a third, `tests/unit/hir_normalise_oracle.npk`, on cycle 0.5.5, whose oracle
  its hook meets.)*
  *(2026-10-15, cycle 0.2.5 — RX-243: and a fourth, `tests/unit/hir_literal_oracle.npk`, on cycle 0.5.5 too, the property
  test of the literals over the oracle.)*

**The general form: a citation of `exit 0` in a comment about a managed body is
a defect in the comment, and it will be written again — it has now been written
five times in this repository by four different sessions, three of them after
this rule was in force.** The instrument is the cap; if the cap has not been
run, the honest sentence is "not measured".

---

## 9. Open items

- **O-S1 — whether `RegexOptions` should be a `comptime` parameter rather than
  a value.** A `comptime` bound would let the program-size limit be a type-level
  fact and the arrays be fixed. Against: it makes `Regex` generic over its
  options, which infects every signature that takes one. Recommendation: a
  plain value. Decide at cycle 0.10.
