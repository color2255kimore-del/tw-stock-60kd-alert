import json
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

    state = load_state()
    state_changed = False
    triggered_messages = []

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
                item_msg = (
                    f"📈 <b>{name} ({symbol})</b>\n"
                    f"   🕒 {bar_time} ｜ 💰 <b>{curr['Close']:.2f}</b>\n"
                    f"   📊 K/D：{prev['K']:.1f}/{prev['D']:.1f} ➔ <b>{curr['K']:.1f}/{curr['D']:.1f}</b>"
                )
                triggered_messages.append(item_msg)
                state[symbol] = bar_time
                state_changed = True

            time.sleep(0.3)  # 稍微間隔，避免 Yahoo 請求過快

        except Exception as e:
            print(f"[{symbol} {name}] 發生錯誤: {e}")

    # 合併成一則訊息推播，避免同時多檔觸發時手機一直連響
    if triggered_messages:
        header = (
            f"🚀 <b>台股 60 分 K【KD 黃金交叉】</b>\n"
            f"共 <b>{len(triggered_messages)}</b> 檔觸發訊號：\n"
            f"━━━━━━━━━━━━━━\n"
        )
        full_msg = header + "\n\n".join(triggered_messages)
        send_telegram(full_msg)

    if state_changed:
        save_state(state)

    print("=== 掃描完成 ===")


if __name__ == "__main__":
    main()
