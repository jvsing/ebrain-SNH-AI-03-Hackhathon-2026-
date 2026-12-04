"""Anonymous checks of the hosted sign-in callback. It never follows the redirect to the sign-in provider.

python tests/local/live_signin_checks.py [https://host]
"""

import sys
from urllib.parse import parse_qs, urlparse

import httpx

B = sys.argv[1] if len(sys.argv) > 1 else "https://ebrain-uplb.onrender.com"
RECORD = "00000000-0000-0000-0000-0000000000ab"
bad = 0


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f" -> {detail}"))


def client():
    return httpx.Client(base_url=B, timeout=120, follow_redirects=False)


def begin(query=""):
    r = client().get("/ebrain-auth/start" + query)
    target = parse_qs(urlparse(r.headers["location"]).query)["redirect_to"][0]
    flow = parse_qs(urlparse(target).query)["flow"][0]
    name, value = r.headers["set-cookie"].split(";")[0].split("=", 1)
    return flow, name, value, r


def callback(flow, cookie=None, code="synthetic-fake-code"):
    c = client()
    headers = {"Cookie": f"{cookie[0]}={cookie[1]}"} if cookie else {}
    r = c.get(f"/ebrain-auth/callback?flow={flow}&code={code}", headers=headers)
    return r.status_code, r.headers.get("location", ""), r.headers.get("set-cookie", "")


for query in ("", f"?memory={RECORD}"):
    flow, name, value, start = begin(query)
    label = "record link" if query else "plain"
    check(
        f"{label}: record id is not sent to the auth provider or the cookie",
        RECORD not in start.headers["location"] + start.headers["set-cookie"],
    )
    other = begin()
    for who, cookie in (
        ("no cookie", None),
        ("another browser's cookie", (other[1], other[2])),
        ("forged cookie", (name, "A" * 43)),
    ):
        s, loc, set_cookie = callback(flow, cookie)
        check(
            f"{label}: copied callback with {who} refused",
            s == 303 and loc == f"{B}/?signin=failed" and "ebhandoff" not in set_cookie,
            (s, loc),
        )
    s, loc, set_cookie = callback(flow, (name, value))
    check(
        f"{label}: own browser with a fake code gets no session and no record redirect",
        loc == f"{B}/?signin=failed" and "__Host-ebhandoff=" not in set_cookie,
        (s, loc),
    )
    s, loc, _ = callback(flow, (name, value))
    check(f"{label}: flow cannot be used again", loc == f"{B}/?signin=failed", (s, loc))
print("failed:", bad)
sys.exit(1 if bad else 0)
