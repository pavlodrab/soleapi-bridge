#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SoleAPI: регистрация через GitHub + создание API-ключа.

За каждый GitHub-аккаунт SoleAPI даёт $1 (google — $1, linuxdo — $5).
Капча Tencent (turing.captcha.qcloud.com) нужна только для email-входа;
GitHub OAuth стартует напрямую через /api/auth/oauth/github/start, поэтому
логин, consent и регистрация делаются по HTTP. Создание ключа — fetch'ем
из headless-браузера: Cloudflare режет POST из python-requests/curl.

Запуск:
    python3 main.py                 # все аккаунты из gitaccs.txt
    START=0 COUNT=5 python3 main.py
    URNET_KEY=urn_... python3 main.py   # свежий прокси на аккаунт
    PROXY=http://user:pass@host:port python3 main.py
"""
import base64
import hashlib
import hmac
import html
import json
import os
import re
import struct
import time
from pathlib import Path

import requests
from camoufox.sync_api import Camoufox

ROOT = Path(__file__).resolve().parent
ACCS_FILE = Path(os.environ.get("GH_ACCS", ROOT / "gitaccs.txt"))
OUT = Path(os.environ.get("OUT_FILE", ROOT / "data" / "accounts.jsonl"))
ARCHIVE = ROOT / "data" / "archive.jsonl"
START = int(os.environ.get("START", "0"))
COUNT = int(os.environ.get("COUNT", "999"))
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36")


def log(*a):
    print(*a, flush=True)


def totp_now(secret, period=30, digits=6):
    s = secret.strip().upper().replace(" ", "")
    k = base64.b32decode(s + "=" * ((8 - len(s) % 8) % 8))
    c = int(time.time() // period)
    h = hmac.new(k, struct.pack(">Q", c), hashlib.sha1).digest()
    o = h[-1] & 0x0F
    return str((struct.unpack(">I", h[o:o + 4])[0] & 0x7FFFFFFF) % (10 ** digits)).zfill(digits)


def tok_from(t):
    m = re.search(r'name="authenticity_token"[^>]*value="([^"]+)"', t)
    if not m:
        m = re.search(r'value="([^"]+)"[^>]*name="authenticity_token"', t)
    return html.unescape(m.group(1)) if m else None


def pick_proxy(tag, tries=6):
    if os.environ.get("PROXY"):
        return os.environ["PROXY"], None
    if not os.environ.get("URNET_KEY") and not os.environ.get("USE_PROXY"):
        return None, None
    from urnet import Urnet
    u = Urnet()
    for k in range(tries):
        rec = u.create(f"sl-{tag}-{k}")
        px = {"http": rec["url"], "https": rec["url"]}
        for _ in range(8):
            try:
                r = requests.get("https://api.ipify.org?format=json", proxies=px, timeout=12)
                if r.ok:
                    return rec["url"], rec["client_id"]
            except Exception:
                pass
        u.remove(rec["client_id"])
    return None, None


def oauth(email, pwd, totp, proxy=None):
    px = {"http": proxy, "https": proxy} if proxy else None
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    r = s.get("https://soleapi.com/api/auth/oauth/github/start",
              allow_redirects=False, timeout=40, proxies=px)
    if r.status_code != 302:
        log("  start:", r.status_code)
        return None
    auth_url = r.headers["location"]
    r = s.get(auth_url, allow_redirects=True, timeout=60, proxies=px)
    if "/login" in r.url and "login_field" in r.text:
        r = s.post("https://github.com/session", data={
            "commit": "Sign in", "authenticity_token": tok_from(r.text),
            "login": email, "password": pwd,
            "webauthn-conditional": "undefined", "javascript-support": "true",
            "webauthn-support": "supported", "webauthn-iuvpaa-support": "unsupported",
            "return_to": "https://github.com/login"}, allow_redirects=True,
            timeout=60, proxies=px)
        for _ in range(4):
            if "app_totp" not in r.text and "two-factor" not in r.url:
                break
            r = s.post("https://github.com/sessions/two-factor", data={
                "authenticity_token": tok_from(r.text), "app_otp": totp_now(totp)},
                allow_redirects=True, timeout=60, proxies=px)
    r = s.get(auth_url, allow_redirects=True, timeout=60, proxies=px)
    if "/login/oauth/authorize" in r.url:
        fm = re.search(r'(<form[^>]+action="/login/oauth/authorize"[^>]*>.*?</form>)', r.text, re.S)
        if not fm:
            return None
        data = {}
        for im in re.finditer(r"<input[^>]+>", fm.group(1)):
            tag = im.group(0)
            nm = re.search(r'name="([^"]+)"', tag)
            if not nm:
                continue
            vm = re.search(r'value="([^"]*)"', tag)
            data[nm.group(1)] = html.unescape(vm.group(1)) if vm else ""
        data["authorize"] = "1"
        r = s.post("https://github.com/login/oauth/authorize", data=data,
                   allow_redirects=True, timeout=60, proxies=px)
    tok = next((c.value for c in s.cookies if c.name == "sole_token"), "")
    if not tok:
        log("  no sole_token:", r.url[:90])
        return None
    return {c.name: c.value for c in s.cookies}


def wallet(cookies):
    s = requests.Session()
    s.headers.update({"User-Agent": UA})
    for k, v in cookies.items():
        s.cookies.set(k, v)
    try:
        r = s.get("https://soleapi.com/api/iam/wallet", timeout=30)
        return (r.json().get("data") or {}).get("balanceUsd")
    except Exception:
        return None


def browser_keys(items):
    got = {}
    with Camoufox(headless=True, humanize=True, locale="en-US") as br:
        for email, cookies in items:
            try:
                ctx = br.new_context()
                ctx.add_cookies([{"name": k, "value": v, "domain": ".soleapi.com", "path": "/"}
                                 for k, v in cookies.items()])
                pg = ctx.new_page()
                pg.goto("https://soleapi.com/", wait_until="domcontentloaded", timeout=60000)
                res = pg.evaluate("""async (name) => {
                    const r = await fetch('/api/iam/api-keys', {method:'POST',
                        headers:{'Content-Type':'application/json'},
                        body: JSON.stringify({name})});
                    return {status: r.status, text: await r.text()};
                }""", "default")
                if res["status"] == 200:
                    got[email] = (json.loads(res["text"]).get("data") or {}).get("key")
                else:
                    log("  key:", res["status"], res["text"][:120])
                ctx.close()
            except Exception as e:
                log("  browser:", type(e).__name__, str(e)[:100])
    return got


def main():
    accs = [l.strip() for l in ACCS_FILE.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        for line in OUT.read_text(encoding="utf-8").splitlines():
            try:
                done.add(json.loads(line)["email"])
            except Exception:
                pass

    todo = []
    for i in range(START, min(START + COUNT, len(accs))):
        email, pwd, totp = accs[i].split(":")[:3]
        if email in done:
            log(f"[{i}] {email} — уже есть")
            continue
        log(f"[{i}] {email}: oauth")
        proxy, _ = pick_proxy(f"{i}")
        ck = oauth(email, pwd, totp, proxy=proxy)
        if ck:
            todo.append((email, ck))
            log("  oauth ok")
        else:
            log("  oauth FAIL")
    log(f"oauth готово: {len(todo)}")

    keys = browser_keys(todo)
    for email, ck in todo:
        key = keys.get(email)
        if not key:
            continue
        bal = wallet(ck)
        log(f"  {email}: key={key[:18]}… balance=${bal}")
        rec = {"email": email, "key": key, "base": "https://api.soleapi.com/v1",
               "balance_usd": bal}
        dst = OUT if str(bal) == "1" else ARCHIVE
        with open(dst, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        os.chmod(dst, 0o600)
    log("done")


if __name__ == "__main__":
    main()
