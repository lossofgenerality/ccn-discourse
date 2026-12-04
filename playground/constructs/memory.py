"""Dated memory for one creature: CCN facts, its own approved posts, newcomer cards.

Everything is plain JSON in a folder outside the repository (default
~/.ccn-constructs/<creature>/), so it can be read, corrected or deleted by hand.
  facts.jsonl       {"date", "text", "source"}        written by people
  posts.jsonl       {"date", "topic_id", "prompt", "reply"}   approved posts only
  newcomers/<username>.json   one card per person the creature has met
Retrieval is a small BM25 written here (no third-party code). Each retrieved item
carries its date and how long ago it was, so old facts are not presented as new.
"""
import datetime as dt
import json
import math
import re
from collections import Counter
from pathlib import Path

WORD = re.compile(r"[a-z0-9]+")


def today() -> dt.date:
    return dt.date.today()


def when(date_str: str, now: dt.date | None = None) -> str:
    """'Yesterday · 2026-12-03', '5 days ago · 2026-11-29'."""
    d = dt.date.fromisoformat(date_str[:10])
    n = ((now or today()) - d).days
    label = "Today" if n == 0 else "Yesterday" if n == 1 else f"{n} days ago" if n < 14 else f"{n // 7} weeks ago"
    return f"{label} · {d.isoformat()}"


def _tokens(s: str) -> list[str]:
    return WORD.findall(s.lower())


def bm25(query: str, docs: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    toks = [_tokens(d) for d in docs]
    if not toks:
        return []
    avg = sum(map(len, toks)) / len(toks) or 1
    df = Counter(t for d in toks for t in set(d))
    n = len(toks)
    out = []
    for d in toks:
        tf = Counter(d)
        s = 0.0
        for q in set(_tokens(query)):
            if q in tf:
                idf = math.log(1 + (n - df[q] + 0.5) / (df[q] + 0.5))
                s += idf * tf[q] * (k1 + 1) / (tf[q] + k1 * (1 - b + b * len(d) / avg))
        out.append(s)
    return out


class Memory:
    def __init__(self, root: Path):
        self.root = root
        (root / "newcomers").mkdir(parents=True, exist_ok=True)

    def _read(self, name: str) -> list[dict]:
        p = self.root / name
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []

    def _append(self, name: str, row: dict) -> None:
        with (self.root / name).open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def add_fact(self, text: str, source: str, date: str | None = None) -> None:
        self._append("facts.jsonl", {"date": date or today().isoformat(), "text": text, "source": source})

    def add_post(self, topic_id: int, prompt: str, reply: str) -> None:
        self._append("posts.jsonl", {"date": today().isoformat(), "topic_id": topic_id, "prompt": prompt, "reply": reply})

    def recall(self, query: str, k: int = 3) -> list[str]:
        items = [("fact", r["date"], r["text"]) for r in self._read("facts.jsonl")]
        items += [("my earlier post", r["date"], r["reply"]) for r in self._read("posts.jsonl")]
        scores = bm25(query, [t for _, _, t in items])
        ranked = sorted(zip(scores, items), key=lambda x: -x[0])
        return [f"[{kind}, {when(date)}] {text}" for s, (kind, date, text) in ranked[:k] if s > 0]

    # Newcomer cards
    def card(self, username: str) -> dict | None:
        p = self.root / "newcomers" / f"{username}.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def update_card(self, username: str, asked: str, apps: list[str], summary: str = "") -> dict:
        c = self.card(username) or {"username": username, "first_met": today().isoformat(), "meetings": []}
        c["meetings"].append({"date": today().isoformat(), "asked": asked[:300], "apps": apps, "summary": summary})
        c["apps_liked"] = sorted(set(c.get("apps_liked", [])) | set(apps))
        (self.root / "newcomers" / f"{username}.json").write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
        return c

    def describe_card(self, username: str) -> str:
        c = self.card(username)
        if not c:
            return f"You have not met @{username} before."
        lines = [f"You first met @{username} {when(c['first_met'])}."]
        for m in c["meetings"][-3:]:
            lines.append(f"- {when(m['date'])}: they asked: {m['asked'][:120]}" + (f" (apps: {', '.join(m['apps'])})" if m["apps"] else ""))
        return "\n".join(lines)
