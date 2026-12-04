"""PLACEHOLDER voice data for the plumbing test only. Delete once real text exists.

Source: chatterbot-corpus 1.3.3 (BSD-3-Clause, Gunther Cox and contributors),
short human-written English exchanges, fetched from PyPI. No Claude-written text.
The two "voices" are mechanical transforms of the same human replies, so a
working adapter is easy to see:
  mochi   -> reply in lower case, followed by " ~"
  onigiri -> reply in UPPER CASE
Output is in the same Markdown shape people will use for the real replies
(`**USER:** ...` / `**AI:** ...`), so it goes through resurrection-portal's
md_to_sharegpt.py exactly as the real data will.

Usage: python placeholder_data.py <chatterbot_corpus/data/english> <out_dir> [pairs]
"""
import random
import sys
from pathlib import Path

import yaml

TRANSFORMS = {
    "mochi": lambda s: s.lower() + " ~",
    "onigiri": lambda s: s.upper(),
}
TOPICS = ["greetings", "conversations", "emotion", "food", "humor", "ai", "botprofile", "computers", "science"]


def main(src: str, out: str, n: int = 160) -> None:
    pairs = []
    for topic in TOPICS:
        data = yaml.safe_load(Path(src, f"{topic}.yml").read_text(encoding="utf-8"))
        for conv in data["conversations"]:
            if len(conv) >= 2 and isinstance(conv[0], str) and isinstance(conv[1], str) and len(conv[1]) < 160:
                pairs.append((conv[0].strip(), conv[1].strip()))
    random.Random(7).shuffle(pairs)
    pairs = pairs[:n]
    for name, f in TRANSFORMS.items():
        d = Path(out, name)
        d.mkdir(parents=True, exist_ok=True)
        lines = [f"<!-- PLACEHOLDER for the plumbing test: chatterbot-corpus (BSD-3), transformed for {name}. Delete after the test. -->", ""]
        for user, reply in pairs:
            lines += [f"**USER:** {user}", "", f"**AI:** {f(reply)}", ""]
        Path(d, "ghost_pcp_1.md").write_text("\n".join(lines), encoding="utf-8")
        print(f"{name}: {len(pairs)} pairs -> {d}/ghost_pcp_1.md")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 160)
