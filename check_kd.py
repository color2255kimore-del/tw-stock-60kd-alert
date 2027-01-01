import json
import os
import time
from datetime import datetime, timedelta, timezone
import pandas as pd
import requests
import yfinance as yf

# ================= 監控清單設定區（共 44 檔） =================
WATCHLIST = {
    # 半導體 / 電子 / AI / 電信 / 資安（13 檔）
    "2330.TW": "台積電",
    "2454.TW": "聯發科",
    "2308.TW": "台達電",
    "3443.TW": "創意",
    "8299.TWO": "群聯",       # 上櫃
    "2412.TW": "中華電",
    "3045.TW": "台灣大",      # 註：3045 為台灣大
    "7765.TW": "中華資安",
    "5274.TWO": "信驊",       # 上櫃
    "2059.TW": "川湖",
    "2345.TW": "智邦",
    "3711.TW": "日月光投控",
    "2327.TW": "國巨",

    # 台股與海外 ETF（18 檔）
    "0050.TW": "元大台灣50",
    "0056.TW": "元大高股息",
    "00927.TW": "群益半導體收益",
    "00929.TW": "復華台灣科技優息",
    "00922.TW": "國泰台灣領袖50",
    "00947.TW": "台新台灣IC設計",
    "00918.TW": "大華優利高填息30",
    "00919.TW": "群益台灣精選高息",
    "00935.TW": "野村台灣新科技50",
    "00881.TW": "國泰台灣科技龍頭",
    "00934.TW": "中信成長高股息",
    "00878.TW": "國泰永續高股息",
    "00891.TW": "中信關鍵半導體",
    "009816.TW": "凱基台灣TOP50",
    "00875.TW": "國泰網路資安",
    "00646.TW": "元大S&P500",
    "00757.TW": "統一FANG+",
    "00662.TW": "富邦NASDAQ",

    # 主動式 ETF（4 檔）
    "00981A.TW": "主動統一台股增長",
    "00992A.TW": "主動群益科技創新",
    "00991A.TW": "主動復華未來50",
    "00985A.TW": "主動野村台灣50",

    # 金融股（9 檔）
    "2881.TW": "富邦金",
    "2882.TW": "國泰金",
    "2885.TW": "元大金",
    "2891.TW": "中信金",
    "2887.TW": "台新新光金",
    "2890.TW": "永豐金",
    "2884.TW": "玉山金",
    "6005.TW": "群益證",
    "2886.TW": "兆豐金",
}

KD_N = 9
STATE_FILE = "notified_state.json"
# ============================================================

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")


def send_telegram(message: str):
    if not BOT_TOKEN or not CHAT_ID:
        print(f"[測試模式] 未設定 Secret，訊息內容：\n{message}\n")
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        res = requests.post(url, json=payload, timeout=15)
        print(f"Telegram 推播狀態: {res.status_code}")
    except Exception as e:
        print(f"Telegram 推播失敗: {e}")


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_state(state: dict):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def calculate_tw_kd(df: pd.DataFrame, n: int = 9) -> pd.DataFrame:
    """台灣券商標準 KD(9, 3, 3) 計算"""
    df = df.copy()
    low_min = df["Low"].rolling(window=n).min()
    high_max = df["High"].rolling(window=n).max()
    rsv = ((df["Close"] - low_min) / (high_max - low_min) * 100).fillna(50)

    k_vals, d_vals = [], []
    prev_k, prev_d = 50.0, 50.0
    for val in rsv:
        curr_k = (2 / 3) * prev_k + (1 / 3) * val
        curr_d = (2 / 3) * prev_d + (1 / 3) * curr_k
        k_vals.append(curr_k)
        d_vals.append(curr_d)
        prev_k, prev_d = curr_k, curr_d

    df["K"] = k_vals
    df["D"] = d_vals
    return df


def main():
    tw_tz = timezone(timedelta(hours=8))
    now_tw = datetime.now(tw_tz)
    print(f"=== 執行時間（台灣時間）: {now_tw.strftime('%Y-%m-%d %H:%M:%S')} ===")
    send_telegram(
    '🚀 <b>60 分 K｜KD 黃金交叉（共 2 檔）</b>\n'
    '🕒 掃描時間：<code>12:55</code>\n'
    '────────────────\n'
    '🟢 元大金 (2885.TW)\n'
    '💰 <b>59.20</b> ｜ K/D <code>27.2/29.8</code> ➔ <b><code>31.5/30.4</code></b>\n\n'
    '🟡 中信成長高股息 (00934.TW)\n'
    '💰 <b>26.58</b> ｜ K/D <code>73.6/77.1</code> ➔ <b><code>82.4/78.9</code></b>'
)
    state = load_state()
    state_changed = False
    triggered_messages = []

    # 每天早上第一次執行時發送「早安報到」通知（一天只發一次）
    today_str = now_tw.strftime("%Y-%m-%d")
    if now_tw.hour >= 9 and state.get("last_checkin_date") != today_str:
        send_telegram(
            f"☀️ <b>早安！台股 60 分 KD 監控機器人已開工</b>\n"
            f"📅 {now_tw.strftime('%Y-%m-%d %H:%M')}\n"
            f"📊 監控清單：共 {len(WATCHLIST)} 檔（有黃金交叉會立即通知）"
        )
        state["last_checkin_date"] = today_str
        state_changed = True

    for symbol, name in WATCHLIST.items():
        try:
            df = yf.Ticker(symbol).history(period="1mo", interval="60m")
            if df.empty or len(df) < 20:
                print(f"[{symbol} {name}] 資料不足或暫無資料，略過。")
                continue

            df = calculate_tw_kd(df, n=KD_N)
            prev = df.iloc[-2]
            curr = df.iloc[-1]

            bar_time = df.index[-1].tz_convert(tw_tz).strftime("%Y-%m-%d %H:%M")
            is_golden_cross = (prev["K"] <= prev["D"]) and (curr["K"] > curr["D"])

            print(
                f"[{symbol} {name}] {bar_time} | 價: {curr['Close']:.2f} | "
                f"前K/D: {prev['K']:.1f}/{prev['D']:.1f} -> 現K/D: {curr['K']:.1f}/{curr['D']:.1f}"
            )

            # 若黃金交叉且該根 K 棒尚未通知過
            if is_golden_cross and state.get(symbol) != bar_time:
                if curr["K"] < 40:
                    zone = "🟢 低檔"
                elif curr["K"] < 75:
                    zone = "🟡 中檔"
                else:
                    zone = "🔴 高檔"

                stock_url = f"https://tw.stock.yahoo.com/quote/{symbol}"
                item_msg = (
                    f'{zone} <a href="{stock_url}"><b>{name} ({symbol})</b></a>\n'
                    f"💰 <b>{curr['Close']:.2f}</b> ｜ K/D <code>{prev['K']:.1f}/{prev['D']:.1f}</code> ➔ <b><code>{curr['K']:.1f}/{curr['D']:.1f}</code></b>"
                )
                triggered_messages.append(item_msg)
                state[symbol] = bar_time
                state_changed = True

            time.sleep(0.3)

        except Exception as e:
            print(f"[{symbol} {name}] 發生錯誤: {e}")

    if triggered_messages:
        header = (
            f"🚀 <b>60 分 K｜KD 黃金交叉（共 {len(triggered_messages)} 檔）</b>\n"
            f"🕒 掃描時間：<code>{now_tw.strftime('%H:%M')}</code>\n"
            f"────────────────\n"
        )
        full_msg = header + "\n\n".join(triggered_messages)
        send_telegram(full_msg)

    if state_changed:
        save_state(state)

    print("=== 掃描完成 ===")


if __name__ == "__main__":
    main()
