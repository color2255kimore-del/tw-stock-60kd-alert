import json
import os
import time
from datetime import datetime, timedelta, timezone
import pandas as pd
import requests
import yfinance as yf

# ================= 監控清單設定區（共 40 檔） =================
# 格式："股票代號.TW/.TWO": "中文名稱"
WATCHLIST = {
    # 半導體 / 電子 / AI / 電信 / 資安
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

    # 台股與海外 ETF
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

    # 金融股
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
    payload = {"chat_id": CHAT_ID, "text": message, "parse_mode": "HTML"}
    try:
    main()
