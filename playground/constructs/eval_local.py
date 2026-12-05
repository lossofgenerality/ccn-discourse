"""Ask the base model, Mochi and Onigiri eval_voices.py's fixed test questions, using
transformers + PEFT directly on the Mac (no llama.cpp needed). Same system turn as
eval_voices.py: the persona card, plus the memory line when there is one.
Usage: python eval_local.py <constructs_dir> <base_dir> <adapters_dir> [samples]
Last updated: 2026-12-05 · © Computational Classnotes · CC BY-NC-SA 4.0
"""
import ast
import sys
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

cdir, base, adir = (Path(x) for x in sys.argv[1:4])
samples = int(sys.argv[4]) if len(sys.argv) > 4 else 1
src = (cdir / "eval_voices.py").read_text()
tree = ast.parse(src)
PROMPTS = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "DEFAULT")

dev = "mps" if torch.backends.mps.is_available() else "cpu"
tok = AutoTokenizer.from_pretrained(base)
model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16).to(dev)
model = PeftModel.from_pretrained(model, adir / "mochi", adapter_name="mochi")
model.load_adapter(adir / "onigiri", adapter_name="onigiri")
model.eval()


def ask(who, system, q):
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": q}]
    ids = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True).to(dev)
    gen = dict(max_new_tokens=80, do_sample=True, temperature=0.7, top_p=0.95)
    if who:
        model.set_adapter(who)
        out = model.generate(**ids, **gen)
    else:
        with model.disable_adapter():
            out = model.generate(**ids, **gen)
    return tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()


torch.manual_seed(1)
print("| Prompt | Base model | Mochi | Onigiri |\n|---|---|---|---|")
for p in PROMPTS:
    for _ in range(samples):
        cells = []
        for who in (None, "mochi", "onigiri"):
            card = (cdir / "cards" / f"{who or 'mochi'}.md").read_text().strip()
            system = card + (f"\n\nWhat you remember about this person:\n{p['memory']}" if p.get("memory") else "")
            cells.append(ask(who, system, p["q"]).replace("\n", " ").replace("|", "/"))
        q = p["q"] + (f" (memory: {p['memory']})" if p.get("memory") else "")
        print(f"| {q} | " + " | ".join(cells) + " |", flush=True)
