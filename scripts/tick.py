"""Usage: python scripts/tick.py "text in a checklist line" ["another"] [--log "session note"]"""
import sys
from pathlib import Path

p = Path("HANDOFF.md")
text = p.read_text(encoding="utf-8")
args = sys.argv[1:]
log = None
if "--log" in args:
    i = args.index("--log")
    log = args[i + 1]
    args = args[:i] + args[i + 2:]
lines = text.split("\n")
for key in args:
    hit = 0
    for j, line in enumerate(lines):
        if key in line and line.lstrip().startswith(("- [ ]", "- [~]")):
            lines[j] = line.replace("- [ ]", "- [x]", 1).replace("- [~]", "- [x]", 1)
            hit += 1
    print(f"{key!r}: {hit} line(s) ticked")
text = "\n".join(lines)
if log:
    text = text.rstrip("\n") + f"\n- {log}\n"
p.write_text(text, encoding="utf-8", newline="\n")