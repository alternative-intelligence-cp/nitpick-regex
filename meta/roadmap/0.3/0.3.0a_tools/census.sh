#!/bin/bash
# census.sh NPKC TREE OUT -- every tracked .npk of TREE compiled as a ROOT by NPKC, 4 at a time.
# OUT gets one block per file, in path order:  "@@ <path> exit <n>"  then one line per report,
# "<CODE> <path>:<line>:<col>", the path made relative to TREE's manifest root with any leading ../ removed.
# Writes nothing under TREE: the emitted IR goes to a temporary directory and is deleted.
# Reads: git ls-files only. Run it as `bash census.sh ...` (no cd).
set -u
NPKC="$1"; TREE="$2"; OUT="$3"
work="$(mktemp -d -p "${TMPDIR:-/tmp}" census.XXXXXX)"
export NPKC TREE work
git --no-optional-locks -C "$TREE" ls-files '*.npk' | LC_ALL=C sort > "$work/files"
one() {
  local f="$1" ll out c
  ll="$work/$BASHPID.ll"
  out="$("$NPKC" "$TREE/$f" -o "$ll" 2>&1)"; c=$?
  rm -f "$ll"
  { echo "@@ $f exit $c"
    printf '%s\n' "$out" | command grep -oE '^NITPICK-[A-Z]+-[0-9]+ [^ ]+:[0-9]+:[0-9]+' \
      | sed -E 's|^(NITPICK-[A-Z]+-[0-9]+) (\.\./)*|\1 |' | LC_ALL=C sort -u
  } > "$work/out.$(echo "$f" | tr '/' '_')"
}
export -f one
xargs -P 4 -I{} bash -c 'one "$1"' _ {} < "$work/files"
: > "$OUT"
while read -r f; do cat "$work/out.$(echo "$f" | tr '/' '_')" >> "$OUT"; done < "$work/files"
rm -rf "$work"
echo "census: $(command grep -c '^@@' "$OUT") files, $(command grep -c ' exit 0$' "$OUT") exit 0, $(command grep -c ' exit 1$' "$OUT") exit 1, other $(command grep '^@@' "$OUT" | command grep -vc ' exit [01]$')"
