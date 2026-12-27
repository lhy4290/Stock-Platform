import datetime as dt
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from fetch import build_weekends, close_hour_utc, price_at
from metrics import add_metrics, summarize

HERE = Path(__file__).parents[1]

D, UTC = dt.date, dt.timezone.utc
ts = lambda d, h=0: dt.datetime.combine(d, dt.time(h), UTC).timestamp()

def test_metrics_hand_calculation():
    df = pd.DataFrame([dict(token_ref=100, token_end=103, stock_close=100, stock_open=104)])
    r = add_metrics(df).iloc[0]
    assert r.token_move == pytest.approx(0.03) and r.gap == pytest.approx(0.04)
    assert r["diff"] == pytest.approx(-0.01) and r.ratio == pytest.approx(0.75) and r.hit

def test_tiny_gap_not_counted():
    r = add_metrics(pd.DataFrame([dict(token_ref=100, token_end=102, stock_close=100, stock_open=100.1)])).iloc[0]
    assert pd.isna(r.ratio) and not r.counted

def test_close_hour_dst_and_half_day():
    assert close_hour_utc(D(2026, 7, 10)) == 20
    assert close_hour_utc(D(2026, 12, 11)) == 21
    assert close_hour_utc(D(2026, 11, 27)) == 18

def test_price_at_uses_finished_candle():
    candles = [[ts(D(2026, 7, 10), 19), 0, 0, 0, 10.0, 1], [ts(D(2026, 7, 10), 20), 0, 0, 0, 11.0, 1]]
    assert price_at(candles, ts(D(2026, 7, 10), 20))[4] == 10.0

def test_long_weekend_uses_holiday_night():
    stock = pd.DataFrame({"open": [10, 11], "close": [10, 11]}, index=[D(2026, 9, 4), D(2026, 9, 8)])
    candles = [[ts(D(2026, 9, 4), 19), 0, 0, 0, 10.0, 5], [ts(D(2026, 9, 7), 23), 0, 0, 0, 10.8, 5]]
    row = build_weekends("X", candles, stock)[0]
    assert row["token_ref"] == 10.0 and row["token_end"] == 10.8 and row["open_date"] == "2026-09-08"

def test_dataset_integrity():
    df = pd.read_csv(HERE / "data" / "weekends.csv")
    assert not df.isna().any().any() and not df.duplicated(["ticker", "open_date"]).any()
    assert (df.ref_date < df.open_date).all()
    assert (df.token_ref / df.stock_close - 1).abs().max() < 0.02   # 代幣和股票配對正確

def test_app_runs_and_interacts():
    at = AppTest.from_file(str(HERE / "app.py"), default_timeout=30).run()
    assert not at.exception
    at.selectbox[0].set_value("NVDA").run(); assert not at.exception
    at.sidebar.multiselect[0].set_value(["AAPL"]).run(); assert not at.exception
    at.sidebar.multiselect[0].set_value([]).run(); assert not at.exception
