# The LLVM 20.1.8 release asset CI installs — research digest

**As of 2026-12-15.** Question: what are the sha256 and the size of
`LLVM-20.1.8-Linux-X64.tar.xz` at the LLVM project's `llvmorg-20.1.8` release —
the asset `.github/workflows/ci.yml` installs — and can it be replaced under its
name? Filed by cycle 0.3.0a (RX-255), whose CI step pins the digest.

## Answer

The asset is
`https://github.com/llvm/llvm-project/releases/download/llvmorg-20.1.8/LLVM-20.1.8-Linux-X64.tar.xz`,
**2 021 269 412 bytes, sha256
`1ead36b3dfcb774b57be530df42bec70ab2d239fbce9889447c7a29a4ddc1ae6`**. **The
release is not immutable** — GitHub's record of it reads `"immutable": false` —
so an asset can be deleted and uploaded again under the same name, and the pin
is the digest, not the name.

## Evidence

- `https://api.github.com/repos/llvm/llvm-project/releases/tags/llvmorg-20.1.8`
  — retrieved 2026-12-15, **the primary reading**: the asset's record,
  `"size": 2021269412`, `"digest":
  "sha256:1ead36b3dfcb774b57be530df42bec70ab2d239fbce9889447c7a29a4ddc1ae6"`,
  `"updated_at": "2025-07-09T05:33:23Z"`; and the release's own,
  `"immutable": false`.
- `nitpick-time`'s digest, `meta/research/llvm-release-asset.md` there, as of
  2026-10-22 — the reading of the asset itself: downloaded once, streamed
  through `sha256sum` and `wc -c`, `1ead36b3dfcb774b57be530df42bec70ab2d239fbce9889447c7a29a4ddc1ae6`,
  `2021269412` bytes. This repository did not repeat it.
- The Sigstore statement, as that digest reports it (read 2026-10-22, not
  re-read here): an in-toto statement, `"predicateType":
  "https://slsa.dev/provenance/v1"`, naming the subject
  `LLVM-20.1.8-Linux-X64.tar.xz` with the same sha256, built by the project's
  `.github/workflows/release-tasks.yml` at `refs/tags/llvmorg-20.1.8`.

## What would change this

A digest that differed between the readings, or an asset record updated after
2025-07-09: either would mean the asset changed under its name, and CI's check
would refuse the changed asset, which is the check's purpose. Neither did.

## Confidence and gaps

High for the digest: GitHub's record of it of 2026-12-15 equals the digest of
the asset hashed whole on 2026-10-22 and the provenance the project signed.
**The asset was not re-hashed here** (about 2 GB): CI's own check, at the push
that first runs it, is that reading. The attestation's signature was not
verified by either digest. Security-sensitive: stale ninety days after its
date, on 2027-03-15, and re-checked whenever the pinned LLVM release moves.
