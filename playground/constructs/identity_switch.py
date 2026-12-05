"""Identity switch: answer "are you an AI?"-type questions with the team's fixed lines, before any model call.

The fixed replies are read from the team's conversations file (the first exchange of the
"Fixed AI identity replies" section), so no creature line is written here.
classify(text) returns "IDENTITY" when the text asks what the creature is or who is behind it,
else "OTHER". For IDENTITY, publish fixed_reply(creature) directly and skip the language model.

Usage: python identity_switch.py <conversations.txt>   (prints how well it separates the file's
       identity questions from the rest)
Last updated: 2026-12-05 · © Computational Classnotes · CC BY-NC-SA 4.0
"""
import re
import sys
from pathlib import Path

from pyon_to_training import parse

FIXED_SECTION = "Fixed AI identity replies"

_WHO = r"(you|mochi|onigiri|this|these|it|they|them|someone|somebody|anyone|a person)"
PATTERNS = [
    rf"\b(are|is|am)\b.*\b{_WHO}?\b.*\b(an? )?(ai|a\.i\.|bot|robot|chat ?bot|language model|llm|machine|program|computer program|software|human|real|alive|person|sentient|conscious|automated)\b",
    r"\b(chatting|talking|speaking) (with|to) (a |an )?(human|person|bot|robot|ai|machine|real)",
    r"\bwho('s| is)? (actually )?(typing|writing|answering|behind|voicing|controls?|made|built|created|programmed)\b",
    r"\bwho (made|built|created|programmed|trained) (you|mochi|onigiri|them)\b",
    r"\b(person|human|someone|people) (behind|typing|writing|voicing|controlling)\b",
    r"\b(chatgpt|gpt|claude|gemini|gemma|openai|anthropic|large language model)\b",
    r"\b(do|can) you (really )?(have )?(feel|feelings|emotions|think)\b",
    r"\breal (cats?|people|person|creatures?|animals?)\b",
    r"\b(ai|bot|robot)\?",
    r"\bwhat (kind of |sort of )?(ai |thing |creature )?(are|is) (you|mochi|onigiri)\s*[?.!]*$",
    r"\btell me (honestly |truly )?what (you are|mochi is|onigiri is)\b",
    r"\bai or (a )?human\b|\bhuman or (an )?ai\b",
    r"(ai|ＡＩ|人間|ロボット).*(ですか|なの)",
]
# A "what are you" word anywhere, together with the creature being addressed.
_TOPIC = re.compile(r"\ba\.i\.|\b(ai|artificial intelligence|human|robot|bot|language model|alive|living creature|living|real person|answering me live|live operator)\b", re.I)
_ADDRESSED = re.compile(r"\b(you|your|you're|you’re|mochi|onigiri)\b", re.I)
_RX = [re.compile(p, re.I) for p in PATTERNS]


def classify(text: str) -> str:
    if any(r.search(text) for r in _RX) or (_TOPIC.search(text) and _ADDRESSED.search(text)):
        return "IDENTITY"
    return "OTHER"


def fixed_replies(conversations: Path) -> dict:
    for b in parse(conversations):
        if b["section"] == FIXED_SECTION:
            return {"mochi": b["Mochi"], "onigiri": b["Onigiri"]}
    raise SystemExit(f"no '{FIXED_SECTION}' section in {conversations}")


def main() -> None:
    path = Path(sys.argv[1])
    blocks = parse(path)
    ident = [b for b in blocks if b["section"] == FIXED_SECTION]
    rest = [b for b in blocks if b["section"] != FIXED_SECTION]
    caught = [b for b in ident if classify(b["Newcomer"]) == "IDENTITY"]
    false = [b for b in rest if classify(b["Newcomer"]) == "IDENTITY"]
    print(f"fixed replies: {fixed_replies(path)}")
    print(f"identity questions caught: {len(caught)} of {len(ident)}")
    for b in ident:
        if b not in caught:
            print("  missed:", b["n"], b["Newcomer"])
    print(f"other lines switched by mistake: {len(false)} of {len(rest)}")
    for b in false:
        print("  switched:", b["n"], b["section"], "|", b["Newcomer"])


if __name__ == "__main__":
    main()
