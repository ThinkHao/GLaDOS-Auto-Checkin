import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import requests
from pypushdeer import PushDeer


PAGE = "https://glados.cloud/console/checkin"
BEIJING = timezone(timedelta(hours=8))
LABELS = {"system:checkin", "checkin", "check-in", "check_in"}


def read_api(cookie, endpoint):
    response = requests.get(
        f"https://glados.cloud/api/user/{endpoint}",
        headers={"Cookie": cookie, "Referer": PAGE},
        timeout=15,
        allow_redirects=False,
    )
    if response.status_code in (401, 403):
        raise PermissionError
    response.raise_for_status()
    data = response.json()
    if str(data.get("code")) != "0":
        raise ValueError
    return data


def check_account(cookie, today):
    points = read_api(cookie, "points")
    history = points["history"]
    if not isinstance(history, list):
        raise ValueError
    for entry in history:
        if entry["business"].strip().lower() not in LABELS:
            continue
        day = datetime.fromtimestamp(int(entry["time"]) / 1000, BEIJING).date()
        if day == today and Decimal(str(entry["change"])) > 0:
            return "今日已签到", True

    days = "未知"
    try:
        status = read_api(cookie, "status")["data"]
        days = f'{int(Decimal(str(status["leftDays"])))} 天'
    except (requests.RequestException, PermissionError, KeyError, ValueError, TypeError, ArithmeticError):
        pass
    balance = int(Decimal(str(points["points"])))
    return f"未查到今日签到奖励，剩余 {days}，累计 {balance} 积分", False


def main():
    key = os.getenv("SENDKEY")
    if not key:
        raise SystemExit("缺少 SENDKEY")
    test = os.getenv("TEST_PUSH") == "true"
    cookies = [c.strip() for c in os.getenv("COOKIES", "").split("&") if c.strip()]
    today = datetime.now(BEIJING).date()
    lines = []
    failed = not cookies
    if not cookies:
        lines.append("请配置 COOKIES")
    for index, cookie in enumerate(cookies, 1):
        try:
            message, done = check_account(cookie, today)
            print(f"账号 {index}：" + ("今日已签到" if done else "未查到今日签到奖励"))
            if done and not test:
                continue
        except PermissionError:
            message = "访问被拒绝，请检查登录状态和 COOKIES"
            failed = True
        except Exception as exc:
            print(f"账号 {index} 查询异常：{type(exc).__name__}")
            message = "无法确认签到状态，请检查 COOKIES 或稍后重试"
            failed = True
        lines.append(f"账号 {index}：{message}")

    if not lines:
        return
    title = "GLaDOS 签到状态异常" if failed else "GLaDOS 今日待签到"
    if test:
        title = "【测试】GLaDOS 签到链接"
    body = f"[点击前往签到]({PAGE})\n\n" + "\n\n".join(lines)
    try:
        sent = PushDeer(pushkey=key).send_markdown(title, desp=body)
    except Exception:
        raise SystemExit("PushDeer 请求异常") from None
    if not sent:
        raise SystemExit("PushDeer 未确认发送成功")
    print("PushDeer 已确认发送" + ("（测试）" if test else ""))
    if failed:
        raise SystemExit("签到状态查询失败")


if __name__ == "__main__":
    main()
