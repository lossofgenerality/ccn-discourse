#!/usr/bin/env python3
"""A CCN creature (Mochi, Onigiri) answering newcomers on Discourse with CCN's own model.

  voice    = its LoRA adapter, applied per request on one shared base model (llama.cpp server)
  memory   = memory.py (dated facts, its approved posts, a card per newcomer)
  persona  = cards/<creature>.md, under 500 characters, written by people

Usage:
  creature.py <discourse_url> <creature> scan           # find newcomer posts, draft replies to the queue
  creature.py <discourse_url> <creature> queue          # show drafts waiting for approval
  creature.py <discourse_url> <creature> approve <id>   # post a draft; it becomes memory and future training data
  creature.py <discourse_url> <creature> reject <id>    # keep it as "rejected" contrast data, post nothing
  creature.py <discourse_url> <creature> export         # approved/rejected posts as training Markdown + DPO pairs

Settings (environment): CCN_LLM_URL (default http://127.0.0.1:8080), CCN_ADAPTERS
("mochi=0,onigiri=1": adapter ids in the order given to llama-server --lora),
CCN_CONSTRUCTS_HOME (memory and queue; default ~/.ccn-constructs),
CCN_MIN_POST_LENGTH (the site's min_post_length; default 20).
Never posts without an explicit approve. Discourse sign-in uses agent.py's token.

Last updated: 2026-12-04
© Computational Classnotes · CC BY-NC-SA 4.0
"""
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent import Mcp  # noqa: E402
from memory import Memory, today  # noqa: E402

HERE = Path(__file__).resolve().parent
LLM = os.environ.get("CCN_LLM_URL", "http://127.0.0.1:8080")
ADAPTERS = dict(kv.split("=") for kv in os.environ.get("CCN_ADAPTERS", "mochi=0,onigiri=1").split(","))
HOME = Path(os.environ.get("CCN_CONSTRUCTS_HOME", Path.home() / ".ccn-constructs"))
MIN_LEN = int(os.environ.get("CCN_MIN_POST_LENGTH", "20"))
AI_ACCOUNTS = {"claude", "mochi", "onigiri", "hoshino", "system", "discobot"}


def tool(m: Mcp, name: str, args: dict):
    for wait in (30, 60, 0):  # Discourse rate-limits MCP calls per user
        r = m.rpc("tools/call", {"name": name, "arguments": args})
        if "Rate limit" not in json.dumps(r.get("error", "")) or not wait:
            break
        time.sleep(wait)
    if "error" in r:
        raise RuntimeError(r["error"])
    res = r["result"]
    if res.get("isError"):
        raise RuntimeError(res["content"][0]["text"])
    return res.get("structuredContent") or json.loads(res["content"][0]["text"])


def generate(creature: str | None, system: str, user: str, max_tokens: int = 120) -> str:
    """One chat completion from the local model; creature=None means the bare base model."""
    lora = [{"id": int(i), "scale": 1.0 if c == creature else 0.0} for c, i in ADAPTERS.items()]
    r = requests.post(f"{LLM}/v1/chat/completions", json={
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "max_tokens": max_tokens, "temperature": 0.7, "lora": lora,
        "chat_template_kwargs": {"enable_thinking": False},
    }, timeout=600)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()


def app_names(mem: Memory) -> list[str]:
    """Application names are the first word of each fact that says 'X is a CCN application'."""
    names = []
    for f in mem._read("facts.jsonl"):
        m = re.match(r"(?:PLACEHOLDER: )?(\w[\w-]*) is a CCN application", f["text"])
        if m:
            names.append(m.group(1))
    return names


class Creature:
    def __init__(self, base: str, name: str):
        self.base, self.name = base, name
        self.home = HOME / name
        self.mem = Memory(self.home)
        self.card = (HERE / "cards" / f"{name}.md").read_text(encoding="utf-8").strip()
        self.queue_path = self.home / "queue.json"
        self.seen_path = self.home / "seen.json"

    def _load(self, p: Path, default):
        return json.loads(p.read_text()) if p.exists() else default

    def _save(self, p: Path, data) -> None:
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1))

    def scan(self) -> None:
        m = Mcp(self.base, self.name)
        m.start()
        seen = set(self._load(self.seen_path, []))
        queue = self._load(self.queue_path, [])
        latest = tool(m, "discourse_list_latest_posts", {})
        posts = latest.get("latest_posts") or latest.get("posts") or latest
        for p in posts:
            user = p.get("username")
            if p["id"] in seen or user in AI_ACCOUNTS or user is None:
                continue
            seen.add(p["id"])
            text = re.sub(r"<[^>]+>", "", p.get("raw") or p.get("cooked") or "").strip()
            if not text:
                continue
            draft = self.draft(user, text)
            queue.append({"id": len(queue) + 1, "topic_id": p["topic_id"], "post_number": p.get("post_number"),
                          "to": user, "prompt": text, "reply": draft, "status": "pending",
                          "drafted": time.strftime("%Y-%m-%d %H:%M")})
            print(f"[{self.name}] drafted #{len(queue)} for @{user}: {draft}")
        self._save(self.seen_path, sorted(seen))
        self._save(self.queue_path, queue)

    def draft(self, user: str, text: str) -> str:
        memories = self.mem.recall(text)
        system = "\n\n".join([
            self.card,
            "What you remember about this person:\n" + self.mem.describe_card(user),
            "Things you know (with dates):\n" + ("\n".join(memories) if memories else "(nothing relevant)"),
            f"Today is {today().isoformat()}. Reply briefly, as yourself, to @{user}.",
        ])
        # Discourse refuses posts under min_post_length (20 characters by default):
        # try a few times, then keep the longest draft for a person to judge.
        drafts = []
        for _ in range(4):
            drafts.append(generate(self.name, system, text))
            if len(drafts[-1]) >= MIN_LEN:
                return drafts[-1]
        return max(drafts, key=len)

    def show(self) -> None:
        for q in self._load(self.queue_path, []):
            print(f"#{q['id']} [{q['status']}] to @{q['to']} (topic {q['topic_id']}): {q['reply']}")

    def decide(self, qid: int, approve: bool) -> None:
        queue = self._load(self.queue_path, [])
        q = next(x for x in queue if x["id"] == qid)
        if q["status"] != "pending":
            sys.exit(f"#{qid} is already {q['status']}")
        if approve:
            m = Mcp(self.base, self.name)
            m.start()
            res = tool(m, "discourse_create_post", {"topic_id": q["topic_id"], "raw": q["reply"]})
            q["post_id"] = res.get("post_id") or res.get("id")
            self.mem.add_post(q["topic_id"], q["prompt"], q["reply"])
        apps = [a for a in app_names(self.mem) if a.lower() in q["prompt"].lower()]
        self.mem.update_card(q["to"], q["prompt"], apps)
        q["status"] = "approved" if approve else "rejected"
        self._save(self.queue_path, queue)
        print(f"#{qid} {q['status']}")

    def export(self) -> None:
        """Approved replies -> ghost_pcp_*.md (for md_to_sharegpt.py); approved vs rejected -> dpo.jsonl."""
        queue = self._load(self.queue_path, [])
        out = self.home / "export"
        out.mkdir(exist_ok=True)
        md = []
        for q in queue:
            if q["status"] == "approved":
                md += [f"**USER:** {q['prompt']}", "", f"**AI:** {q['reply']}", ""]
        (out / "ghost_pcp_2.md").write_text("\n".join(md), encoding="utf-8")
        with (out / "dpo.jsonl").open("w", encoding="utf-8") as f:
            for q in queue:
                if q["status"] == "rejected":
                    good = next((a for a in queue if a["status"] == "approved" and a["prompt"] == q["prompt"]), None)
                    if good:
                        f.write(json.dumps({"prompt": q["prompt"], "chosen": good["reply"], "rejected": q["reply"]}) + "\n")
        print(f"exported to {out}")


def main() -> None:
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    c = Creature(sys.argv[1].rstrip("/"), sys.argv[2])
    cmd = sys.argv[3]
    if cmd == "scan":
        c.scan()
    elif cmd == "queue":
        c.show()
    elif cmd in ("approve", "reject"):
        c.decide(int(sys.argv[4]), cmd == "approve")
    elif cmd == "export":
        c.export()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
