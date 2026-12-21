import os
import re
from playwright.sync_api import sync_playwright, TimeoutError as BrowserTimeout
import time
import random
import requests
from decimal import Decimal, InvalidOperation
from pypushdeer import PushDeer


CHECKIN_URL = "https://glados.cloud/api/user/checkin"
STATUS_URL = "https://glados.cloud/api/user/status"

HEADERS_BASE = {
    "origin": "https://glados.cloud",
    "referer": "https://glados.cloud/console/checkin",
    "user-agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "content-type": "application/json;charset=UTF-8",
}

def checkin(cookie):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context()
        context.add_cookies([
            {"name": name.strip(), "value": value.strip(), "url": "https://glados.cloud/", "secure": True}
            for part in cookie.split(";")
            for name, sep, value in [part.partition("=")]
            if sep and name.strip()
        ])
        page = context.new_page()
        page.goto(HEADERS_BASE["referer"], wait_until="domcontentloaded")
        button = page.locator("button.ckb")
        try:
            button.wait_for(timeout=20000)
        except BrowserTimeout:
            return {"reason": "login-or-page"}, "-"
        try:
            with page.expect_response(
                lambda r: r.url == CHECKIN_URL and r.request.method == "POST",
                timeout=55000,
            ) as response:
                button.click(timeout=40000)
            r = response.value
            return safe_json(r), r.status
        except BrowserTimeout:
            return {"reason": "verification-or-timeout"}, "-"



TIMEOUT = 10


def push(sckey: str, title: str, text: str):
    if sckey:
        PushDeer(pushkey=sckey).send_text(title, desp=text)


def safe_json(resp):
    try:
        return resp.json()
    except Exception:
        return {}


def pick_value(*values):
    for v in values:
        if v is not None and v != "":
            return v
    return "-"




def to_integer_string(value):
    if value in (None, "", "-"):
        return "-"

    try:
        return str(int(Decimal(str(value))))
    except (InvalidOperation, ValueError):
        return str(value).split(".")[0] or "-"


def extract_balance_from_checkin(data):
    if not isinstance(data, dict):
        return "-"

    records = data.get("list")
    if not isinstance(records, list) or not records:
        return "-"

    latest = records[0]
    if not isinstance(latest, dict):
        return "-"

    return pick_value(latest.get("balance"))


def main():
    sckey = os.getenv("SENDKEY", "")
    cookies_env = os.getenv("COOKIES", "")
    cookies = [c.strip() for c in cookies_env.split("&") if c.strip()]

    if not cookies:
        push(sckey, "GLaDOS 签到", "❌ 未检测到 COOKIES")
        return

    session = requests.Session()
    ok = fail = repeat = 0
    lines = []

    for idx, cookie in enumerate(cookies, 1):
        headers = dict(HEADERS_BASE)
        headers["cookie"] = cookie

        email = "unknown"
        points = "-"
        balance = "-"
        days = "-"

        try:
            j, http_status = checkin(cookie)
            msg = j.get("message", "")
            msg_lower = msg.lower()

            if not j.get("repeated") and (str(j.get("code")) == "0" or "got" in msg_lower):
                ok += 1
                points = pick_value(j.get("points"))
                balance = pick_value(
                    j.get("balance"),
                    extract_balance_from_checkin(j),
                    j.get("points"),
                    balance,
                )
                status = "✅ 成功"
            elif j.get("repeated") or "repeat" in msg_lower or "already" in msg_lower:
                repeat += 1
                points = pick_value(j.get("points"), "0")
                balance = pick_value(
                    j.get("balance"),
                    extract_balance_from_checkin(j),
                    j.get("points"),
                    balance,
                )
                status = "🔁 已签到"
            else:
                fail += 1
                reason = j.get("reason")
                # Only expose known diagnostic words in public workflow logs.
                words = set(re.findall(r"[a-z]+", f"{reason} {msg}".lower()))
                known = set("device mismatch login browser challenge failed verification verify expired invalid cookie turnstile network ip proxy vpn datacenter hosting automation automated blocked request checkin risk security client proof nonce token unsupported version update refresh page app official abnormal retry later limit rate forbidden denied suspicious environment detected web human agent error required javascript signature bot cloudflare busy server".split())
                print("diagnostics:", sorted(words & known))
                if reason not in ("turnstile", "device-mismatch", "login-or-page", "verification-or-timeout"):
                    reason = "unknown"
                code = j.get("code")
                if not isinstance(code, int):
                    code = "-"
                status = f"❌ 失败 HTTP {http_status} code={code} reason={reason}"

            # 状态接口（允许失败）
            s = session.get(STATUS_URL, headers=headers, timeout=TIMEOUT)
            sj = safe_json(s).get("data") or {}
            email = sj.get("email", email)
            if sj.get("leftDays") is not None:
                days = f"{int(float(sj['leftDays']))} 天"
            balance = pick_value(sj.get("balance"), sj.get("points"), balance)
            balance = to_integer_string(balance)

        except Exception as exc:
            print(type(exc).__name__)
            fail += 1
            status = "❌ 异常"

        lines.append(
            f"{idx}. {email} | {status} | P:{points} | 累计:{balance} | 剩余:{days}"
        )
        time.sleep(random.uniform(1, 2))

    title = f"GLaDOS 签到完成 ✅{ok} ❌{fail} 🔁{repeat}"
    content = "\n".join(lines)

    for line in lines:
        print(line.split(" | ", 1)[1])
    push(sckey, title, content)
    if fail:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
