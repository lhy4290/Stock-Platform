"""重新下載真實資料並重建 sunday_cutoff/data/weekends.csv。用法：python sunday_cutoff/fetch.py（約 3 分鐘）

代幣：xStocks 在 Solana 鏈上交易所（Raydium）的每小時成交價，經 GeckoTerminal 公開 API 取得
股票：Yahoo Finance 日資料
注意：GeckoTerminal 免費版只提供約半年的歷史，且每分鐘有次數限制。"""
import datetime as dt
import time
from pathlib import Path

import pandas as pd
import requests

CSV = Path(__file__).parent / "data" / "weekends.csv"

POOLS = {  # Solana 上流動性最大的 xStocks/USDC 交易池
    "TSLA": "8aDaBQkTrS6HVMjyc6EZebgdiaXhLYGriDWKWWp1NpFF",
    "NVDA": "49iMatQtoyabsYAQc8GafVq6aeBFVDxSRH44oiatyyw6",
    "AAPL": "CKwJZwm7oj3nu4653N1EpDrqXbXAYXoPFiPeEnLouF8y",
}
START = dt.date(2026, 6, 18)
GT = "https://api.geckoterminal.com/api/v2/networks/solana/pools/{}/ohlcv/hour"
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/"
UTC = dt.timezone.utc

def token_hourly(pool: str) -> list:
    candles, before = {}, int(time.time())
    stop = dt.datetime.combine(START - dt.timedelta(2), dt.time(), UTC).timestamp()
    while before > stop:
        r = requests.get(GT.format(pool), timeout=30, params={"aggregate": 1, "limit": 1000, "currency": "usd",
                                                               "token": "base", "before_timestamp": before})
        if r.status_code == 429:
            time.sleep(20); continue
        if r.status_code == 401:
            print("  已到免費版歷史上限"); break
        r.raise_for_status()
        rows = r.json()["data"]["attributes"]["ohlcv_list"]
        if not rows:
            break
        candles.update({c[0]: c for c in rows})
        before = min(candles)
        time.sleep(15)
    return sorted(candles.values())

def stock_daily(ticker: str) -> pd.DataFrame:
    r = requests.get(YAHOO + ticker, timeout=20, headers={"User-Agent": "Mozilla/5.0"},
                     params={"interval": "1d", "period1": int(dt.datetime(2026, 6, 1, tzinfo=UTC).timestamp()),
                             "period2": int(time.time())})
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    idx = [dt.datetime.fromtimestamp(t, UTC).date() for t in res["timestamp"]]
    return pd.DataFrame({"open": q["open"], "close": q["close"]}, index=idx).dropna()

def close_hour_utc(day: dt.date) -> int:
    """美股收盤的 UTC 時間：夏令 20 點、冬令 21 點；感恩節隔天提早收盤"""
    if day.month == 11 and day.weekday() == 4 and 22 <= day.day - 1 <= 28:
        return 18
    return 20 if dt.date(2026, 3, 8) <= day < dt.date(2026, 11, 1) else 21

def price_at(candles: list, ts: float):
    """在 ts 之前最後一根已收完的小時 K 線收盤價"""
    best = None
    for c in candles:
        if c[0] + 3600 <= ts:
            best = c
        else:
            break
    return best

def build_weekends(ticker: str, candles: list, stock: pd.DataFrame) -> list:
    """每個跨週六的休市區間（含連假）一列。
    token_ref = 美股收盤當下的代幣價；token_end = 開盤日前一晚 UTC 0 點（美東週日晚上）的代幣價"""
    rows, days = [], sorted(d for d in stock.index if d >= START)
    for last, nxt in zip(days, days[1:]):
        if not any((last + dt.timedelta(n)).weekday() == 5 for n in range(1, (nxt - last).days)):
            continue
        t_ref = dt.datetime.combine(last, dt.time(close_hour_utc(last)), UTC).timestamp()
        t_end = dt.datetime.combine(nxt, dt.time(), UTC).timestamp()
        a, b = price_at(candles, t_ref), price_at(candles, t_end)
        if not a or not b or t_end > time.time():
            continue
        vol = sum(c[5] for c in candles if t_ref <= c[0] < t_end)
        rows.append(dict(ticker=ticker, ref_date=str(last), open_date=str(nxt),
                         stock_close=round(float(stock.close[last]), 2), stock_open=round(float(stock.open[nxt]), 2),
                         token_ref=round(a[4], 2), token_end=round(b[4], 2), weekend_volume_usd=round(vol)))
    return rows

def main():
    rows = []
    for t, pool in POOLS.items():
        print("下載", t)
        rows += build_weekends(t, token_hourly(pool), stock_daily(t))
    new = pd.DataFrame(rows)
    old = pd.read_csv(CSV)
    m = old.merge(new, on=["ticker", "open_date"], suffixes=("_old", "_new"))
    print(f"重新下載 {len(new)} 列，與原檔重疊 {len(m)} 列")
    for c in ["token_ref", "token_end", "stock_close", "stock_open"]:
        bad = m[(m[c + "_old"] - m[c + "_new"]).abs() > 0.011]
        print(f"  {c}：不一致 {len(bad)} 列")
    new.to_csv(CSV, index=False)

if __name__ == "__main__":
    main()
