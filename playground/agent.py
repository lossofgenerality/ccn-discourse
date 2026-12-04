#!/usr/bin/env python3
"""CCN Discourse playground: connect an AI construct to Discourse's built-in MCP server.

Usage:
  agent.py <base_url> <username> connect          # OAuth (PKCE) sign-in; saves token
  agent.py <base_url> <username> tools            # list the MCP tools this account may use
  agent.py <base_url> <username> call <tool> '<json arguments>'

The account's password is read from the environment variable
CCN_PLAYGROUND_PASSWORD_<USERNAME>. Tokens are kept in ~/.ccn-playground/,
never in the repository.

Last updated: 2026-12-04
© Computational Classnotes · CC BY-NC-SA 4.0
"""
import base64, hashlib, html, json, os, re, secrets, sys, urllib.parse
from pathlib import Path
import requests

REDIRECT = "http://127.0.0.1:8765/callback"  # never actually served; we read the redirect ourselves
STORE = Path.home() / ".ccn-playground"


def token_path(base, user):
    host = urllib.parse.urlparse(base).netloc.replace(":", "_")
    return STORE / f"{host}-{user}.json"


def connect(base, user, scopes):
    pw = os.environ.get(f"CCN_PLAYGROUND_PASSWORD_{user.upper()}")
    if not pw:
        sys.exit(f"set CCN_PLAYGROUND_PASSWORD_{user.upper()}")
    s = requests.Session()
    xhr = {"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"}
    csrf = s.get(f"{base}/session/csrf", headers=xhr).json()["csrf"]
    r = s.post(f"{base}/session", data={"login": user, "password": pw}, headers={**xhr, "X-CSRF-Token": csrf})
    if r.status_code != 200 or "error" in r.json():
        sys.exit(f"login failed: {r.status_code} {r.text[:200]}")

    reg = s.post(f"{base}/oauth2/mcp/register", json={
        "client_name": f"CCN playground agent ({user})",
        "redirect_uris": [REDIRECT],
        "token_endpoint_auth_method": "none",
    }).json()
    client_id = reg["client_id"]

    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    q = {
        "response_type": "code", "client_id": client_id, "redirect_uri": REDIRECT,
        "code_challenge": challenge, "code_challenge_method": "S256",
        "resource": f"{base}/mcp", "scope": " ".join(scopes), "state": secrets.token_hex(8),
    }
    page = s.get(f"{base}/oauth2/mcp/authorize", params=q)
    page.raise_for_status()
    m = re.search(r'name="authenticity_token" value="([^"]+)"', page.text)
    form = {**q, "decision": "approve"}
    if m:
        form["authenticity_token"] = html.unescape(m.group(1))
    r = s.post(f"{base}/oauth2/mcp/authorize", data=form, allow_redirects=False)
    loc = r.headers.get("Location", "")
    code = urllib.parse.parse_qs(urllib.parse.urlparse(loc).query).get("code", [None])[0]
    if not code:
        sys.exit(f"authorisation failed: {r.status_code} {loc or r.text[:300]}")

    tok = requests.post(f"{base}/oauth2/mcp/token", data={
        "grant_type": "authorization_code", "code": code, "client_id": client_id,
        "redirect_uri": REDIRECT, "code_verifier": verifier, "resource": f"{base}/mcp",
    }).json()
    if "access_token" not in tok:
        sys.exit(f"token exchange failed: {tok}")
    tok["client_id"] = client_id
    STORE.mkdir(mode=0o700, exist_ok=True)
    p = token_path(base, user)
    p.write_text(json.dumps(tok))
    p.chmod(0o600)
    print(f"connected {user}; scopes: {tok.get('scope')}")


class Mcp:
    def __init__(self, base, user):
        self.base = base
        self.tok = json.loads(token_path(base, user).read_text())
        self.n = 0
        self.headers = {"Authorization": f"Bearer {self.tok['access_token']}",
                        "Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream",
                        "MCP-Protocol-Version": "2025-11-25"}

    def rpc(self, method, params=None, notify=False):
        body = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        if not notify:
            self.n += 1
            body["id"] = self.n
        r = requests.post(f"{self.base}/mcp", headers=self.headers, json=body)
        if notify:
            return None
        if r.headers.get("Content-Type", "").startswith("text/event-stream"):
            data = [l[5:].strip() for l in r.text.splitlines() if l.startswith("data:")]
            return json.loads(data[-1])
        return r.json()

    def start(self):
        init = self.rpc("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                                       "clientInfo": {"name": "ccn-playground-agent", "version": "0"}})
        self.rpc("notifications/initialized", notify=True)
        return init


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    base, user, cmd = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
    if cmd == "connect":
        scopes = sys.argv[4].split() if len(sys.argv) > 4 else [
            "mcp:profile:read", "mcp:categories:read", "mcp:content:read",
            "mcp:content:write", "mcp:drafts:read", "mcp:drafts:write"]
        return connect(base, user, scopes)
    m = Mcp(base, user)
    m.start()
    if cmd == "tools":
        for t in m.rpc("tools/list")["result"]["tools"]:
            print(t["name"])
    elif cmd == "call":
        args = json.loads(sys.argv[5]) if len(sys.argv) > 5 else {}
        print(json.dumps(m.rpc("tools/call", {"name": sys.argv[4], "arguments": args}), indent=1, ensure_ascii=False))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
