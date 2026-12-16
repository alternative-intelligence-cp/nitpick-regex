# `harness/baseline/` — the floor, measured

`baseline.npk` is an empty Nitpick program: an empty `main`, a `failsafe`, and
no import at all. It is not a test and nothing in `nitpick.toml` declares it.

It exists because **`check_no_syscalls` is a difference and not a list**
(`../../meta/DECISIONS.md` RX-116). At compiler `950bb1d` a program containing
no library code had 29 undefined symbols — among them `npk_open`, `npk_read`,
`npk_write` and `npk_sys6` — because they were the prelude's, emitted into every
translation unit. An absolute allowlist fails on this file; a difference against
it is exactly "what did `nregex` add". *(The count is one compiler's: 2 at
`3d15ac9` and 5 at `c3bdae2`, below.)*

Two sets are recorded, both by `python3 harness/run.py --record-baseline`:

| File | What | Catches |
|---|---|---|
| `SYMBOLS.txt` | the object's undefined symbols | a floor symbol the library newly **needs** |
| `EDGES.txt` | every `function → floor symbol` call edge in the −O0 IR | a floor symbol the library newly **calls** |

**The second exists because the first cannot say WHERE a syscall is** (RX-120,
as amended by RX-131).

Measured at `950bb1d`, when the reason was stronger still: a four-line program
with a `sys(39i64)` call in `main` had the same 29 undefined symbols as this one
and the same empty symmetric difference, because `npk_sys6` was already here. It
had one more `call i64 @npk_sys6` site, and that site was in `main`.

**At `3d15ac9` the first layer CAN see that a syscall exists** — D-262 emits a
prelude item only when it is referenced, so this file's floor is 2 symbols with
no `npk_sys6` and a syscaller's is 3. The reproduction of both pins, command by
command with every exit code, is [`RX120.txt`](RX120.txt). The second layer is
not retired by that and is not weaker for it: it names the calling function,
which no symbol set can, and it is indifferent to what the prelude emits — so a
future prelude that carries `npk_sys6` again blinds the first layer and not
this one.

**At `c3bdae2` the floor is five symbols** — measured 2026-09-25 at cycle
0.0.4b and re-recorded in a commit of its own (RX-148): `__morestack`,
`npk_chain_reset`, `npk_dalloc`, `npk_ofd_close` and `npk_trap`; four call
edges, the two new ones `npk_failsafe → npk_chain_reset` and
`npk_failsafe → npk_trap`; a syscaller is **6**, and the difference is still
exactly `{npk_sys6}`, which is the claim that matters. What moved, and why:

- **`__morestack`** is the compiler's D-305: every function it emits carries
  LLVM's `split-stack` prologue, which compares the stack pointer less the
  function's frame against a per-thread limit before the frame exists, and the
  floor's `__morestack` turns an overflow into the controlled trap
  `StackExhausted`. So every program references it, the empty one included —
  and every `failsafe` must now name `StackExhausted`, with D-307's
  `MachineFault` beside it.
- **`npk_trap` and `npk_chain_reset` were `RESIDUE.txt` entries and are the
  floor's now**: `failsafe`'s own machinery reaches both, so the empty program
  has them, and a residue entry is what this library needs *beyond* the floor.
  Their reasons, kept here rather than deleted with the lines, as `RESIDUE.txt`
  gave them at `3d15ac9`:
  - `npk_trap` — *"the trap path. EVERY bounds check in this library reaches
    it: `vec_oob` is a deliberate `OutOfBounds`, and D-210's overflow and
    D-007's division traps land here too. It is not a syscall; it is the
    controlled stop this ecosystem exists to produce."*
  - `npk_chain_reset` — *"the `defer` machinery (D-014), emitted for scope exits
    rather than written by hand here. Note that `npk_chain_push` is NOT on this
    list: it was added on the assumption that the pair travels together, and the
    both-directions check refused it because no scanned program references it.
    That is the list working -- an entry added by reasoning rather than by
    measurement is exactly what it exists to catch."*

`rx120.sh` asserts 5 / 6 / `{npk_sys6}` at `c3bdae2`, at `c970483` (the
floor unchanged by the compiler's 1.6.0 chain, cycle 0.0.4e) and at `5fbaf4a` (the
same five symbols through landings 67 … 82, the anchor's move at 78 included --
cycle 0.1.0b, RX-176) and at `7e91730` (the same five through landings 83 … 103, and
under LLVM 20.1.8 -- cycle 0.2.1a, RX-231) and at `c9baa9e` (the same five through landings
104 … 118 -- cycle 0.2.5a, RX-245), and its `950bb1d` leg
still reproduces RX-120 as first measured — 29 / 29, identical, `npk_sys6` in
the floor — by compiling both programs with the two arms that compiler does not
have removed (RX-148).

**Re-recording is a deliberate act**, like re-recording a golden. A difference
here is a **prelude change** in a moving compiler, not a library change, and it
belongs in its own commit where a reviewer sees it as a one-line diff.

*(2026-12-16, cycle 0.3.0a, RX-257: `rx120.sh`'s `PIN` is `84f79d41` since then, and the harness's run at that pin held its asserted leg, `ok    rx120` in the full run's output, 355/355 GREEN; the list of pins above stops at `c9baa9e` and is not rewritten.)*

## `PENDING.txt` — the other reviewed list

Not about the floor; it lives here because this is where the harness keeps the
lists a reviewer signs, and `RESIDUE.txt` set its shape. **One line per unit a
`// pending-until: <commit> exit <N>` marker takes out of the run's denominator**
— `path<TAB>commit<TAB>exit<TAB>reason` — checked both ways by `run.py`: a
marker the list does not name is a failure, and on a full run a line no pending
unit matches is a failure. Without it one comment line could move a red out of
a green run, which the third cycle 0.0 audit measured (BL-6, M3; RX-154).
*(2026-10-08, cycle 0.2.1 — RX-226: the marker's label is a commit, or a subcycle of this
library, `0.3.4`, for a unit pending on what a later subcycle builds.)*
**Empty since cycle 0.0.4b**, when the one unit it would have listed started
passing at `c3bdae2`. *(2026-10-08, cycle 0.2.1 — RX-229: two lines since, the HIR's
two hooks' tests, pending on cycle 0.3.4.)*
*(2026-10-12, cycle 0.2.3 — RX-237: three since, the third normalisation's oracle test, pending on cycle 0.5.5.)*
*(2026-10-15, cycle 0.2.5 — RX-243: four since, the fourth literal extraction's property test, pending on cycle 0.5.5.)*
