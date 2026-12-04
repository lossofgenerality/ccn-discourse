"""Train one creature's voice adapter (LoRA) on CPU or GPU.

A CPU port of resurrection-portal's training/train_sft.py (MIT, Kelly Spear):
same ShareGPT JSONL input, same LoRA rank/alpha/target modules, same
response-only loss, but plain PyTorch + PEFT instead of Unsloth, so it runs on
a machine with no GPU. On a GPU machine the original train_sft.py can be used
instead, with MODEL_NAME pointing at the same base model.

Usage:
  python train_voice.py --base models/gemma4-e2b --data voices/mochi/train.jsonl \
      --out adapters/mochi [--epochs 1] [--max-steps N] [--lr 2e-4]
"""
import argparse
import json
import math
import random
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

ROLE = {"human": "user", "gpt": "assistant", "system": "system"}
# The language model's own projections only (not the vision or audio towers).
TARGETS = r".*language_model.*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)"


def load_rows(path: Path) -> list[list[dict]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append([{"role": ROLE[t["from"]], "content": t["value"]} for t in json.loads(line)["conversations"]])
    return rows


def encode(tok, messages, max_len):
    """Token ids and labels; loss only on the final assistant reply (train_on_responses_only)."""
    prompt = tok.apply_chat_template(messages[:-1], tokenize=False, add_generation_prompt=True)
    full = tok.apply_chat_template(messages, tokenize=False)
    p_ids = tok(prompt, add_special_tokens=False)["input_ids"]
    f_ids = tok(full, add_special_tokens=False)["input_ids"][:max_len]
    labels = [-100] * min(len(p_ids), len(f_ids)) + f_ids[len(p_ids):]
    return torch.tensor([f_ids]), torch.tensor([labels])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=float, default=1)
    ap.add_argument("--max-steps", type=int, default=0)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--max-len", type=int, default=512)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--device", default="", help="cpu, mps (Apple silicon) or cuda; default: best available")
    a = ap.parse_args()
    if a.threads:
        torch.set_num_threads(a.threads)

    device = a.device or ("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"device: {device}", flush=True)
    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(a.base)
    dtype = torch.bfloat16
    model = AutoModelForCausalLM.from_pretrained(a.base, dtype=dtype, low_cpu_mem_usage=True)
    model.to(device)
    model.config.use_cache = False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    cfg = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.0, bias="none", target_modules=TARGETS, task_type="CAUSAL_LM")
    model = get_peft_model(model, cfg)
    for p in model.parameters():
        if p.requires_grad:
            p.data = p.data.float()  # LoRA weights in fp32, base stays bf16
    model.print_trainable_parameters()
    print(f"loaded in {time.time() - t0:.0f}s", flush=True)

    rows = load_rows(a.data)
    examples = [encode(tok, m, a.max_len) for m in rows]
    total = math.ceil(len(examples) * a.epochs / a.grad_accum)
    if a.max_steps:
        total = min(total, a.max_steps)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=a.lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 5) * max(0.0, 1 - s / total))
    rng = random.Random(3407)
    order = []
    model.train()
    for step in range(total):
        t1 = time.time()
        loss_sum = 0.0
        for _ in range(a.grad_accum):
            if not order:
                order = list(range(len(examples)))
                rng.shuffle(order)
            ids, labels = examples[order.pop()]
            with torch.autocast("cpu", dtype=dtype, enabled=device == "cpu"):
                loss = model(input_ids=ids.to(device), labels=labels.to(device)).loss / a.grad_accum
            loss.backward()
            loss_sum += loss.item()
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step(); sched.step(); opt.zero_grad()
        print(f"step {step + 1}/{total} loss {loss_sum:.3f} ({time.time() - t1:.1f}s)", flush=True)
    model.save_pretrained(a.out)
    print(f"adapter saved to {a.out}; total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
