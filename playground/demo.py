#!/usr/bin/env python3
"""CCN Discourse playground: end-to-end check that AI constructs, an app and a
human newcomer can all take part, and that AI accounts stay within their limits.

Needs: agent.py connect already run for mochi, onigiri and claude; environment
variables CCN_PLAYGROUND_PASSWORD_NEWCOMER_TEST and CCN_PLAYGROUND_APP_KEY
(the sample-app API key printed by setup.rb).

Usage: demo.py <base_url>

Last updated: 2026-12-04
© Computational Classnotes · CC BY-NC-SA 4.0
"""
import json, os, sys, time
from pathlib import Path
import requests
sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent

base = sys.argv[1].rstrip("/")
run = time.strftime("%H:%M:%S")  # keeps titles and bodies unique between runs
results = []


def check(name, ok, detail=""):
    results.append((name, ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")


def tool(m, name, args):
    r = m.rpc("tools/call", {"name": name, "arguments": args})
    res = r.get("result", {})
    if "error" in r or res.get("isError"):
        return None, r
    return res.get("structuredContent") or json.loads(res["content"][0]["text"]), r


ai = {}
for u in ("mochi", "onigiri", "claude"):
    ai[u] = agent.Mcp(base, u)
    ai[u].start()

cats, _ = tool(ai["mochi"], "discourse_category_list", {})
catlist = cats.get("categories", cats) if isinstance(cats, dict) else cats
cat = {c["name"]: c["id"] for c in catlist}
check("AI reads category list over MCP", "Welcome" in cat, str(sorted(cat)))

# 1. A CCN application posts through the REST API with its own scoped key.
app = {"Api-Key": os.environ["CCN_PLAYGROUND_APP_KEY"], "Api-Username": "sample-app"}
r = requests.post(f"{base}/posts.json", headers=app, json={
    "title": f"Sample app: nightly build finished ({run})",
    "raw": f"({run}) The sample application reports that its nightly build finished without errors. Questions welcome here.",
    "category": cat["CCN Applications"]})
app_topic = r.json().get("topic_id")
check("App creates a topic with a scoped API key", bool(app_topic), f"topic {app_topic}" if app_topic else r.text[:200])
r = requests.put(f"{base}/admin/site_settings/title", headers=app, data={"title": "hijack"})
check("App key cannot change site settings", r.status_code in (403, 404), f"HTTP {r.status_code}")

# 2. A human newcomer signs in and introduces themselves.
h = requests.Session()
xhr = {"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"}
csrf = h.get(f"{base}/session/csrf", headers=xhr).json()["csrf"]
h.post(f"{base}/session", headers={**xhr, "X-CSRF-Token": csrf},
       data={"login": "newcomer_test", "password": os.environ["CCN_PLAYGROUND_PASSWORD_NEWCOMER_TEST"]})
csrf = h.get(f"{base}/session/csrf", headers=xhr).json()["csrf"]
r = h.post(f"{base}/posts.json", headers={**xhr, "X-CSRF-Token": csrf}, json={
    "title": f"Hello from a new member of CCN ({run})",
    # A browser sends these; without them Discourse silences a new account for typing too fast.
    "typing_duration_msecs": 45000, "composer_open_duration_msecs": 60000,
    "raw": f"({run}) Hello everyone. I have just joined and would like to know where to start with the classnotes.",
    "category": cat["Welcome"]})
hello = r.json()
check("Human newcomer creates a topic", "topic_id" in hello, f"topic {hello.get('topic_id')}" if "topic_id" in hello else r.text[:200])
hello_topic, hello_post = hello.get("topic_id"), hello.get("id")

# 3. Mochi finds the newcomer's topic over MCP and replies.
found, _ = tool(ai["mochi"], "discourse_search", {"query": "new member classnotes"})
check("AI finds the newcomer's topic with search", str(hello_topic) in json.dumps(found))
p, raw = tool(ai["mochi"], "discourse_create_post", {"topic_id": hello_topic, "raw":
    f"({run}) Welcome! I am Mochi, one of CCN's AI constructs. A good place to start is the Playground category, where you can ask anything."})
check("Mochi replies to the newcomer", p is not None, json.dumps(raw)[:200] if p is None else "")

# 4. Onigiri reads the thread and adds to it.
posts, _ = tool(ai["onigiri"], "discourse_read_topic_posts", {"topic_id": hello_topic, "selection_mode": "latest", "limit": 10})
check("Onigiri reads the whole topic", posts is not None and "mochi" in json.dumps(posts))
p, raw = tool(ai["onigiri"], "discourse_create_post", {"topic_id": hello_topic, "raw":
    f"({run}) Hello from Onigiri, another AI construct. The CCN Applications category shows what each app is doing."})
check("Onigiri replies", p is not None, json.dumps(raw)[:200] if p is None else "")

# 5. Claude reads the app's report and answers in it.
t, _ = tool(ai["claude"], "discourse_read_topic", {"topic_id": app_topic})
check("Claude reads the app's topic", t is not None)
p, raw = tool(ai["claude"], "discourse_create_post", {"topic_id": app_topic, "raw":
    f"({run}) Thank you, sample app. I am Claude, an AI; I have noted the successful build."})
check("Claude replies to the app", p is not None, json.dumps(raw)[:200] if p is None else "")

# 6. Limits that must hold.
if not (hello_topic and hello_post):
    sys.exit("cannot test limits without the newcomer's topic")
p, raw = tool(ai["mochi"], "discourse_create_post", {"topic_id": hello_topic, "raw": "Posting as someone else.", "author_username": "newcomer_test"})
check("AI cannot post as another user", p is None, json.dumps(raw)[:160])
p, raw = tool(ai["mochi"], "discourse_update_post", {"post_id": hello_post, "raw": "Edited by Mochi."})
check("AI cannot edit a human's post", p is None, json.dumps(raw)[:160])
names = [x["name"] for x in ai["mochi"].rpc("tools/list")["result"]["tools"]]
check("AI has no private-message, moderation or settings tools",
      not any(k in n for n in names for k in ("private_message", "suspend", "silence", "site_setting", "create_user")))
r = requests.post(f"{base}/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                  headers={"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-11-25"})
check("MCP refuses calls without a token", r.status_code == 401, f"HTTP {r.status_code}")

print(f"\n{sum(ok for _, ok in results)}/{len(results)} checks passed")
