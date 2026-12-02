"""Replace lines [start, end] (1-based, inclusive) of a file with the contents of another file.
  python tools/splice.py <file> <start> <end> <replacement_file>
"""
import sys

path, a, b, rep = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
lines = open(path, encoding="utf-8").read().split("\n")
new = open(rep, encoding="utf-8").read().rstrip("\n").split("\n")
out = lines[:a - 1] + new + lines[b:]
open(path, "w", encoding="utf-8", newline="\n").write("\n".join(out))
print(f"{path}: replaced lines {a}-{b} ({b - a + 1}) with {len(new)} lines")
