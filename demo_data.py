"""把分析結果整理成 Demo 介面要用的資料。畫面上的數字都從這裡來，不另外手寫。"""
import pandas as pd

import analysis
import config

# 簡報「週一開盤前，你會不會被清算？」的假設部位（TSLA 2026-12-04 週末）
SLIDE_LOAN = {"ticker": "TSLA", "fri": "2026-12-04", "qty": 10, "debt": 2880, "lt": 0.75}


def load():
    weekend = pd.read_csv(config.OUTPUT_DIR / "weekend_table.csv")
    token = pd.read_csv(config.DATA_DIR / "token_hourly.csv")
    token["time_utc"] = pd.to_datetime(token["time_utc"], utc=True)
    source = (config.DATA_DIR / "SOURCE.txt").read_text(encoding="utf-8").split()[0]
    return weekend, token, source


def _r(v):
    """去掉浮點運算最末幾位的雜訊，讓每次產生的網頁都相同。"""
    return round(float(v), 10)


def _path(row, bars):
    """休市期間的代幣走勢：[美東時間毫秒, 換算成週五收盤股價水準的價格]。"""
    t0 = analysis._ny_time(row.fri_date, "13:00" if row.fri_date in config.EARLY_CLOSE_DATES else "16:00")
    t1 = analysis._ny_time(row.mon_date, "09:30")
    done = bars["time_utc"] + pd.Timedelta(hours=1)  # K 線收完的時間
    wk = bars[(done > t0) & (done <= t1)]
    scale = row.stock_fri_close / row.token_fri_close

    def ms(t):
        return int((t.tz_convert("America/New_York").tz_localize(None) - pd.Timestamp(0)) / pd.Timedelta(milliseconds=1))

    points = [[ms(t0), round(row.stock_fri_close, 2)]]
    points += [[ms(t), round(c * scale, 2)] for t, c in zip(done[wk.index], wk["close"])]
    return points, ms(t1)


def build(weekend, token, source) -> dict:
    train, test = analysis.split_by_time(weekend)
    lin, rf, resid_std = analysis.fit_models(train)
    bars = {s: g.sort_values("time_utc") for s, g in token.groupby("symbol")}

    cases = []
    for r in weekend.itertuples():
        path, open_ms = _path(r, bars[r.symbol])
        cases.append({"ticker": r.ticker, "fri": r.fri_date, "mon": r.mon_date,
                      "close": r.stock_fri_close, "open": r.stock_mon_open,
                      "gap": r.stock_gap, "ret": r.token_ret, "path": path, "openMs": open_ms})

    preds = {"Token price": test["token_ret"].to_numpy(),
             "Linear regression": lin.predict(test[["token_ret"]]),
             "Random forest": rf.predict(test[analysis.FEATURES]),
             "Friday close": 0.0}
    methods = []
    for name, p in preds.items():
        err = (p - test["stock_gap"]).abs()
        methods.append({"name": name, "mae": _r(err.mean()), "errors": [_r(e) for e in err]})
    methods.sort(key=lambda m: m["mae"])

    return {
        "simulated": source != "REAL",
        "tickers": list(config.TICKERS),
        "cases": cases,
        "testIndex": [int(i) for i in test.index],
        "methods": methods,
        "capture": analysis.descriptive_stats(weekend)["跳空反映率中位數（|跳空|>0.5%）"],
        "model": {"a": _r(lin.intercept_), "b": _r(lin.coef_[0]), "sd": _r(resid_std)},
        "loan": SLIDE_LOAN,
    }
