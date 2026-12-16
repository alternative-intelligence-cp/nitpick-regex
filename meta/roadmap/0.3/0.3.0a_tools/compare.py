"""compare.py OLD.txt NEW.txt [CLASS] -- two census.sh outputs, one tree at two pins.

Prints the counts by class (the measure's five): OK-BOTH, NEW-REFUSED, NEW-ACCEPTED, BOTH-REFUSED-SAME,
BOTH-REFUSED-DIFF (a file refused at both, with a different SET OF CODES), and with CLASS lists that class's files.
Run as `python3 -I -B compare.py ...`. Reads two files; writes nothing."""
import collections
import sys


def load(path):
    d, cur = {}, None
    for line in open(path):
        line = line.rstrip("\n")
        if line.startswith("@@ "):
            _, f, _, code = line.split()
            cur = f
            d[f] = [int(code), set()]
        else:
            d[cur][1].add(line)
    return d


def codes(s):
    return {x.split()[0] for x in s}


old, new = load(sys.argv[1]), load(sys.argv[2])
want = sys.argv[3] if len(sys.argv) > 3 else None
count = collections.Counter()
for f in sorted(old):
    a, b = old[f], new[f]
    if a[0] == 0 and b[0] == 0:
        k = "OK-BOTH"
    elif a[0] == 0:
        k = "NEW-REFUSED"
    elif b[0] == 0:
        k = "NEW-ACCEPTED"
    else:
        k = "BOTH-REFUSED-SAME" if codes(a[1]) == codes(b[1]) else "BOTH-REFUSED-DIFF"
    count[k] += 1
    if want == k:
        print(f)
print(dict(sorted(count.items())))
