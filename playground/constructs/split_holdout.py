"""Stratified hold-out: from each section take every 10th exchange (spread out), same ids for both creatures.
Usage: python split_holdout.py <constructs_dir> <conversations.txt> <rows_dir> [every=10]
Last updated: 2026-12-05 · © Computational Classnotes · CC BY-NC-SA 4.0"""
import json, sys
from pathlib import Path
cdir, src, rows = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
every = int(sys.argv[4]) if len(sys.argv) > 4 else 10
sys.path.insert(0, str(cdir))
from pyon_to_training import parse
sec = {}
for b in parse(src):
    sec.setdefault(b["section"], []).append(b)
held = {}
for s, bs in sec.items():
    k = max(1, round(len(bs) / every))
    for i in range(k):
        b = bs[round((i + 0.5) * len(bs) / k)]
        held[b["n"]] = s
# Make sure one AI question is held out (Privacy and AI section): swap 320 for 314.
if "320" in held: del held["320"]; held["314"] = "Privacy and AI questions"
for c in ("mochi", "onigiri"):
    lines = (rows / f"{c}.jsonl").read_text(encoding="utf-8").splitlines()
    tr = [l for l in lines if json.loads(l)["id"] not in held]
    te = [l for l in lines if json.loads(l)["id"] in held]
    (rows / f"{c}.train.jsonl").write_text("\n".join(tr) + "\n", encoding="utf-8")
    (rows / f"{c}.test.jsonl").write_text("\n".join(te) + "\n", encoding="utf-8")
    print(c, len(tr), "train", len(te), "test")
(rows / "heldout.json").write_text(json.dumps(held, indent=1, ensure_ascii=False))
print(sorted(held.items()))
