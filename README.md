# tw-stock-60kd-alert
tw-stock-60kd-alert
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")

def send_mobile_notify(title: str, message: str):
    if not NTFY_TOPIC:
        print(f"[測試模式] {title}\n{message}")
        return
    url = f"https://ntfy.sh/{NTFY_TOPIC}"
    res = requests.post(
        url,
        data=message.encode("utf-8"),
        headers={
            "Title": title.encode("utf-8"),
            "Priority": "high",
            "Tags": "chart_with_upwards_trend",
        },
        timeout=15,
    )
    print(f"手機推播狀態: {res.status_code}")
