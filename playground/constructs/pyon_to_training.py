"""Turn the team's Pyon newcomer conversations into training rows, one file per creature.

Input: the human-written file (numbered blocks with Newcomer / optional Memory /
Mochi / Onigiri lines, grouped under underlined section titles), plus optional
override files in the same shape whose blocks replace or add to the main file by
number (for example the team's honest "are you an AI?" answers).

Output per creature: ShareGPT JSONL (the format resurrection-portal and
train_voice.py read). The system turn is built the same way creature.py builds
it at run time: the persona card from cards/<creature>.md, then the Memory line
(when the block has one) under "What you remember about this person:".

Templated sections (one sentence with the trick swapped) are cut down to a
spread-out sample so the voice does not learn the repetition. Blocks listed in
--exclude are left out (default 008, until the team's new wording arrives).
Nothing here writes or edits any creature line.

Usage: python pyon_to_training.py <conversations.txt> <out_dir> [--override f.txt ...]
       [--per-templated 12] [--exclude 008]
Last updated: 2026-12-04 · © Computational Classnotes · CC BY-NC-SA 4.0
"""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CREATURES = ("Mochi", "Onigiri")
TEMPLATED = {"Two-trick stories", "Repeat a line", "Walk the square", "Lamp choices", "Cubes routes"}


def parse(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    blocks, section, cur = [], "", None
    for i, raw in enumerate(lines):
        line = raw.strip()
        if re.fullmatch(r"─{3,}", line):
            section = lines[i - 1].strip()
            continue
        if re.fullmatch(r"\d{3,4}", line):
            cur = {"n": line, "section": section}
            blocks.append(cur)
            continue
        m = re.match(r"(Newcomer|Memory|Mochi|Onigiri):\s*(.*)", line)
        if m and cur is not None:
            cur[m.group(1)] = m.group(2)
    return [b for b in blocks if "Newcomer" in b]


def spread(items: list, k: int) -> list:
    if len(items) <= k:
        return items
    return [items[round(i * (len(items) - 1) / (k - 1))] for i in range(k)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--override", type=Path, action="append", default=[])
    ap.add_argument("--per-templated", type=int, default=12)
    ap.add_argument("--exclude", nargs="*", default=["008"])
    a = ap.parse_args()

    blocks = {b["n"]: b for b in parse(a.src)}
    for f in a.override:
        for b in parse(f):
            b["section"] = blocks.get(b["n"], {}).get("section", b["section"] or "Overrides")
            blocks[b["n"]] = b
            if b["n"] in a.exclude:
                a.exclude.remove(b["n"])
    by_section = defaultdict(list)
    for b in sorted(blocks.values(), key=lambda b: b["n"]):
        if b["n"] not in a.exclude:
            by_section[b["section"]].append(b)
    kept = []
    for sec, bs in by_section.items():
        chosen = spread(bs, a.per_templated) if sec in TEMPLATED else bs
        kept += chosen
        print(f"{sec or '(intro)'}: {len(chosen)} of {len(bs)}")

    a.out.mkdir(parents=True, exist_ok=True)
    for c in CREATURES:
        card = (HERE / "cards" / f"{c.lower()}.md").read_text(encoding="utf-8").strip()
        rows = 0
        with (a.out / f"{c.lower()}.jsonl").open("w", encoding="utf-8") as f:
            for b in kept:
                if not b.get(c):
                    continue
                system = card
                if b.get("Memory"):
                    system += "\n\nWhat you remember about this person:\n" + b["Memory"]
                f.write(json.dumps({"id": b["n"], "conversations": [
                    {"from": "system", "value": system},
                    {"from": "human", "value": b["Newcomer"]},
                    {"from": "gpt", "value": b[c]}]}, ensure_ascii=False) + "\n")
                rows += 1
        print(f"{c}: {rows} rows -> {a.out / (c.lower() + '.jsonl')}")
    print(f"kept {len(kept)} of {len(blocks)} blocks; excluded {', '.join(a.exclude) or 'none'}")


if __name__ == "__main__":
    main()
