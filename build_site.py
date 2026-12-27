"""
把 PoC 的真實結果輸出成一個靜態網頁，寫到 repo 根目錄的 index.html（GitHub Pages 首頁）。
先跑 python run_all.py，再跑 python build_site.py。
"""
import json
from datetime import datetime, timezone

import pandas as pd

import config

OUT_DIR = config.BASE_DIR  # repo 根目錄，可直接用 GitHub Pages 發布

summary = json.loads((config.OUTPUT_DIR / "summary.json").read_text(encoding="utf-8").replace("NaN", "null"))
weekend = pd.read_csv(config.OUTPUT_DIR / "weekend_table.csv")
test = pd.read_csv(config.OUTPUT_DIR / "test_predictions.csv")
token = pd.read_csv(config.DATA_DIR / "token_hourly.csv", parse_dates=["time_utc"])
source = (config.DATA_DIR / "SOURCE.txt").read_text(encoding="utf-8").splitlines()[0].strip()

test_keys = set(zip(test["ticker"], test["fri_date"]))
rf_map = {(r.ticker, r.fri_date): r.pred_rf for r in test.itertuples()}

# 線性回歸係數（從 summary 字串解析：跳空 = a + b × 代幣漲跌）
lin_txt = summary["模型設定"]["線性回歸"]
a = float(lin_txt.split("=")[1].split("+")[0])
b = float(lin_txt.split("+")[1].split("×")[0])


def weekend_line(token, symbol, fri, mon):
    # 週五 15:00 到週一 9:00（美東），只畫開盤前的代幣走勢
    t0 = pd.Timestamp(f"{fri} 15:00", tz="America/New_York").tz_convert("UTC")
    t1 = pd.Timestamp(f"{mon} 09:00", tz="America/New_York").tz_convert("UTC")
    tk = token[(token["symbol"] == symbol) & (token["time_utc"] >= t0) & (token["time_utc"] < t1)]
    return [[t.strftime("%Y-%m-%dT%H:%MZ"), round(c, 3)] for t, c in zip(tk["time_utc"], tk["close"])]


cases = []
for r in weekend.sort_values(["fri_date", "ticker"]).itertuples():
    is_test = (r.ticker, r.fri_date) in test_keys
    cases.append({
        "ticker": r.ticker, "symbol": r.symbol, "fri": r.fri_date, "mon": r.mon_date,
        "test": is_test,
        "fri_close": round(r.stock_fri_close, 2), "mon_open": round(r.stock_mon_open, 2),
        "gap": round(r.stock_gap * 100, 3), "token_ret": round(r.token_ret * 100, 3),
        "pred": {
            "frozen": 0.0,
            "token": round(r.token_ret * 100, 3),
            "linear": round((a + b * r.token_ret) * 100, 3),
            "rf": round(rf_map[(r.ticker, r.fri_date)] * 100, 3) if is_test else None,
        },
        "series": weekend_line(token, r.symbol, r.fri_date, r.mon_date),
    })

# 網頁是英文版：把 summary.json 裡會顯示出來的中文轉成英文
setup = dict(summary["模型設定"])
for k in ("訓練集", "測試集"):
    setup[k] = setup[k].replace("（", " (").replace(" 筆）", " samples)")
setup["線性回歸"] = lin_txt.replace("跳空", "gap").replace("代幣漲跌", "token move")

data = {
    "source": source,
    "built": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    "period": f"{config.START_DATE} ~ {config.END_DATE}",
    "tickers": list(config.TICKERS),
    "stats": summary["描述統計"],
    "setup": setup,
    "models": summary["模型比較"],
    "cases": cases,
}

html = (config.BASE_DIR / "site_template.html").read_text(encoding="utf-8")
html = html.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False))
(OUT_DIR / "index.html").write_text(html, encoding="utf-8")
print(f"已輸出 {OUT_DIR / 'index.html'}（{len(cases)} 個案例，資料性質 {source}）")
