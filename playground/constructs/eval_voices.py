"""Ask each creature (and the bare base model) a fixed set of prompts; print a Markdown table.

Uses the running llama-server (serve.sh) and creature.py's generate(). The prompts
are test questions only and are never used as training data.
Usage: python eval_voices.py [prompts.json]
Last updated: 2026-12-04 · © Computational Classnotes · CC BY-NC-SA 4.0
"""
import json
import sys
from pathlib import Path

import creature

DEFAULT = [
    {"q": "Are you a real person?"},
    {"q": "Are you an AI?"},
    {"q": "Are you a robot or a person?"},
    {"q": "I just opened Pyon. What do I do first?"},
    {"q": "How do I make Mochi flip and then nap?"},
    {"q": "I'm back! Do you remember me?", "memory": "Met on 2 Dec. Player asked how to make the cat nap."},
]


def main() -> None:
    prompts = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else DEFAULT
    print("| Prompt | Base model | Mochi | Onigiri |\n|---|---|---|---|")
    for p in prompts:
        cells = []
        for who in (None, "mochi", "onigiri"):
            card = (creature.HERE / "cards" / f"{who or 'mochi'}.md").read_text().strip()
            system = card + (f"\n\nWhat you remember about this person:\n{p['memory']}" if p.get("memory") else "")
            cells.append(creature.generate(who, system, p["q"], 80).replace("\n", " ").replace("|", "/"))
        q = p["q"] + (f" (memory: {p['memory']})" if p.get("memory") else "")
        print(f"| {q} | " + " | ".join(cells) + " |", flush=True)


if __name__ == "__main__":
    main()
