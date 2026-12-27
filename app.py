"""
PoC 網頁 Demo：代幣化美股週末動態估值

執行方式：
  1. 先跑過 python run_all.py（或 --demo），產生 data/ 與 output/
  2. streamlit run app.py
  3. 瀏覽器會自動打開 http://localhost:8501
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import analysis
import config

st.set_page_config(page_title="Weekend Valuation of Tokenized US Stocks", page_icon="📈", layout="wide")

# 簡報「週一開盤前，你會不會被清算？」的假設情境：TSLA 2026-12-04 → 12-07
SLIDE_CASE = {"ticker": "TSLA", "fri_close": 410.65, "token_ret": -9.3, "qty": 10.0, "debt": 2880.0, "lt": 0.75}

MODEL_COLORS = {"Frozen price (oracle)": "#9ca3af", "Token move as-is": "#f59e0b",
                "Linear regression": "#2563eb", "Random forest": "#ea580c"}


# ------------------------------------------------------------------
# 載入資料與模型（只算一次）
# ------------------------------------------------------------------
@st.cache_data
def load_data():
    weekend = pd.read_csv(config.OUTPUT_DIR / "weekend_table.csv")
    token = pd.read_csv(config.DATA_DIR / "token_hourly.csv")
    token["time_utc"] = pd.to_datetime(token["time_utc"], utc=True)
    source = (config.DATA_DIR / "SOURCE.txt").read_text(encoding="utf-8").split()[0]
    return weekend, token, source


@st.cache_resource
def load_models(weekend: pd.DataFrame):
    train, test = analysis.split_by_time(weekend)
    lin, rf, resid_std = analysis.fit_models(train)
    return lin, rf, resid_std, train, test


def predict_all(row: dict, lin, rf) -> dict:
    """回傳四種方法預測的跳空幅度。"""
    x_lin = pd.DataFrame([[row["token_ret"]]], columns=["token_ret"])
    x_rf = pd.DataFrame([[row[f] for f in analysis.FEATURES]], columns=analysis.FEATURES)
    return {
        "Frozen price (oracle)": 0.0,
        "Token move as-is": row["token_ret"],
        "Linear regression": float(lin.predict(x_lin)[0]),
        "Random forest": float(rf.predict(x_rf)[0]),
    }


try:
    weekend, token, source = load_data()
except FileNotFoundError:
    st.error("Data not found. Run `python run_all.py` in a terminal, then refresh this page.")
    st.stop()

lin, rf, resid_std, train, test = load_models(weekend)

# ------------------------------------------------------------------
# 頁首
# ------------------------------------------------------------------
st.title("📈 Weekend Valuation of Tokenized US Stocks")
st.caption("While US markets are closed for the weekend, this demo estimates the Monday open from on-chain token prices and AI models instead of freezing at the Friday close.")

with st.sidebar:
    st.header("About the data")
    if source == "SIMULATED":
        st.warning("Using **simulated data** to demonstrate the workflow only. The figures are not research results.")
    else:
        st.success("Using **real data**")
    st.markdown(
        f"""
- Token prices: GeckoTerminal (Solana DEXs)
- US stocks / BTC: Yahoo Finance
- Stocks: {', '.join(config.TICKERS)}
- Samples: {len(weekend)} ({weekend['fri_date'].nunique()} weekends)
- Training set: {train['fri_date'].min()} ~ {train['fri_date'].max()}
- Test set: {test['fri_date'].min()} ~ {test['fri_date'].max()}
"""
    )
    st.caption("This is a classroom PoC, not investment advice.")

tab1, tab2, tab3 = st.tabs(["① Weekend case replay", "② Live estimate + collateral risk", "③ Overall validation"])

# ------------------------------------------------------------------
# ① 週末案例回放
# ------------------------------------------------------------------
with tab1:
    st.subheader("Pick a past weekend to see how the token moved and how accurate each method was")
    c1, c2 = st.columns([1, 2])
    ticker = c1.selectbox("Stock", list(config.TICKERS), key="t1")
    w = weekend[weekend["ticker"] == ticker].copy()
    w["label"] = w.apply(
        lambda r: f"{r['fri_date']} → {r['mon_date']} (gap {r['stock_gap'] * 100:+.2f}%)"
        + (" [test set]" if r["fri_date"] >= test["fri_date"].min() else ""), axis=1)
    default_idx = int(w["stock_gap"].abs().values.argmax())
    label = c2.selectbox("Weekend ([test set] = not seen by the models during training)", w["label"].tolist(), index=default_idx)
    row = w[w["label"] == label].iloc[0]

    preds = predict_all(row, lin, rf)
    fri_close, mon_open = row["stock_fri_close"], row["stock_mon_open"]

    # 走勢圖
    t0 = pd.Timestamp(f"{row['fri_date']} 16:00", tz="America/New_York")
    t1 = pd.Timestamp(f"{row['mon_date']} 09:30", tz="America/New_York")
    tk = token[(token["symbol"] == row["symbol"])
               & (token["time_utc"] >= t0 - pd.Timedelta(hours=6))
               & (token["time_utc"] <= t1 + pd.Timedelta(hours=3))].copy()
    # 代幣價格換算成「相對週五收盤的股價」：去除代幣與股價的水準差（例如股利再投資）
    scale = fri_close / row["token_fri_close"]
    tk["adj"] = tk["close"] * scale
    tk["time_ny"] = tk["time_utc"].dt.tz_convert("America/New_York").dt.tz_localize(None)

    fig = go.Figure()
    fig.add_vrect(x0=t0.tz_localize(None), x1=t1.tz_localize(None), fillcolor="#fef3c7",
                  opacity=0.6, line_width=0, layer="below", annotation_text="US market closed", annotation_position="top left")
    fig.add_trace(go.Scatter(x=tk["time_ny"], y=tk["adj"], name=f"{row['symbol']} on-chain token",
                             line=dict(color="#2563eb", width=2)))
    fig.add_trace(go.Scatter(x=[t0.tz_localize(None)], y=[fri_close], mode="markers+text",
                             name="Friday close", marker=dict(color="black", size=10),
                             text=[f"Friday close {fri_close:.2f}"], textposition="bottom right"))
    fig.add_trace(go.Scatter(x=[t1.tz_localize(None)], y=[mon_open], mode="markers+text",
                             name="Actual Monday open", marker=dict(color="#dc2626", size=12, symbol="star"),
                             text=[f"Actual open {mon_open:.2f}"], textposition="top left"))
    for name, gap in preds.items():
        fig.add_trace(go.Scatter(x=[t1.tz_localize(None)], y=[fri_close * (1 + gap)], mode="markers",
                                 name=f"Predicted: {name}",
                                 marker=dict(color=MODEL_COLORS[name], size=10, symbol="diamond")))
    fig.update_layout(height=430, margin=dict(t=30, b=10), yaxis_title="Price (USD)",
                      legend=dict(orientation="h", y=-0.15), hovermode="x unified")
    st.plotly_chart(fig, width="stretch")

    # 預測比較表
    m1, m2, m3 = st.columns(3)
    m1.metric("Actual stock gap", f"{row['stock_gap'] * 100:+.2f}%")
    m2.metric("Weekend token move", f"{row['token_ret'] * 100:+.2f}%")
    m3.metric("Weekend token volume", f"${np.expm1(row['log_volume']):,.0f}")

    tbl = pd.DataFrame([{
        "Method": n,
        "Predicted open": round(fri_close * (1 + g), 2),
        "Predicted gap (%)": round(g * 100, 2),
        "Error (%)": round((g - row["stock_gap"]) * 100, 2),
    } for n, g in preds.items()])
    best = tbl["Error (%)"].abs().idxmin()
    st.dataframe(tbl.style.apply(lambda r: ["background-color: #dcfce7" if r.name == best else "" for _ in r],
                                 axis=1), hide_index=True, width="stretch")
    st.caption(f"Green = the method with the smallest error this weekend: {tbl.loc[best, 'Method']}")

# ------------------------------------------------------------------
# ② 即時試算＋抵押風險
# ------------------------------------------------------------------
with tab2:
    st.subheader("It is the weekend: enter the current token move to predict the Monday open")
    left, right = st.columns(2)

    with left:
        st.markdown("**1. Market inputs**")
        ticker2 = st.selectbox("Stock", list(config.TICKERS), key="t2")
        last = weekend[weekend["ticker"] == ticker2].iloc[-1]
        is_slide = ticker2 == SLIDE_CASE["ticker"]
        fri = st.number_input("Friday close (USD)", step=1.0, key=f"fri_{ticker2}",
                              value=SLIDE_CASE["fri_close"] if is_slide else float(round(last["stock_mon_open"], 2)))
        tok_ret = st.slider("Weekend token move so far (%)", -15.0, 15.0, SLIDE_CASE["token_ret"], 0.1, key="tok_ret") / 100
        if is_slide:
            st.caption("The defaults are the hypothetical scenario from the presentation (TSLA, weekend of 2026-12-04). Move the token slider back to 0% and the position looks safe with either price.")
        btc_ret = st.slider("Bitcoin move over the same period (%)", -15.0, 15.0, 0.0, 0.1) / 100
        with st.expander("Advanced features (random forest only)"):
            rng_pct = st.slider("Weekend token high-low range (%)", 0.0, 20.0,
                                float(round(weekend["token_range"].median() * 100, 1)), 0.1) / 100
            vol_usd = st.number_input("Weekend token volume (USD)",
                                      value=float(round(np.expm1(weekend["log_volume"].median()), -2)), step=1000.0)

    feat = {"token_ret": tok_ret, "token_range": rng_pct, "log_volume": np.log1p(vol_usd), "btc_ret": btc_ret}
    p = predict_all(feat, lin, rf)
    pred_lin = fri * (1 + p["Linear regression"])
    lo, hi = fri * (1 + p["Linear regression"] - 1.96 * resid_std), fri * (1 + p["Linear regression"] + 1.96 * resid_std)

    with right:
        st.markdown("**2. Prediction**")
        a, b = st.columns(2)
        a.metric("Traditional oracle (frozen)", f"${fri:,.2f}", "0.00%", delta_color="off")
        b.metric("AI-predicted Monday open (linear)", f"${pred_lin:,.2f}", f"{p['Linear regression'] * 100:+.2f}%")
        st.markdown(f"95% prediction interval: **\\${lo:,.2f} to \\${hi:,.2f}**")
        st.caption(f"Random forest prediction: ${fri * (1 + p['Random forest']):,.2f} ({p['Random forest'] * 100:+.2f}%)")

    st.divider()
    st.markdown("**3. Collateral risk check**: if you borrow stablecoins against this token in DeFi, will you be liquidated at the Monday open?")
    c1, c2, c3 = st.columns(3)
    qty = c1.number_input("Collateral (tokens)", value=SLIDE_CASE["qty"], step=1.0, key="qty")
    debt = c2.number_input("Loan amount (USDC)", step=100.0, key=f"debt_{ticker2}",
                           value=SLIDE_CASE["debt"] if is_slide else float(round(fri * 10 * 0.7, -1)))
    lt = c3.slider("Liquidation threshold", 0.5, 0.95, SLIDE_CASE["lt"], 0.01, key="lt")
    st.caption("Health factor = collateral value × liquidation threshold ÷ loan amount. Below 1, the position is liquidated. The position is hypothetical, not a real trade.")

    def health(price):  # 健康係數 < 1 會被清算
        return qty * price * lt / debt if debt > 0 else float("inf")

    hf_frozen, hf_pred, hf_lo = health(fri), health(pred_lin), health(lo)
    h1, h2, h3 = st.columns(3)
    h1.metric("Health factor: frozen price", f"{hf_frozen:.2f}")
    h2.metric("Health factor: AI-predicted open", f"{hf_pred:.2f}", f"{hf_pred - hf_frozen:+.2f}")
    h3.metric("Health factor: worst case", f"{hf_lo:.2f}", f"{hf_lo - hf_frozen:+.2f}")

    if hf_frozen >= 1 and hf_pred < 1:
        st.error("⚠ The frozen oracle looks safe, but the AI-predicted Monday open falls below the liquidation line. Consider adding collateral or repaying part of the loan over the weekend.")
    elif hf_frozen >= 1 and hf_lo < 1:
        st.warning("⚠ The prediction is still safe, but the worst case would be liquidated. Watch weekend price moves.")
    elif hf_frozen < 1:
        st.error("The position is already below the liquidation line.")
    else:
        st.success("Even in the worst case, the position would not be liquidated at the Monday open.")

# ------------------------------------------------------------------
# ③ 整體驗證結果
# ------------------------------------------------------------------
with tab3:
    st.subheader("Validation: which method is most accurate on the unseen test set?")

    rows = []
    for _, r in test.iterrows():
        for n, g in predict_all(r, lin, rf).items():
            rows.append({"Method": n, "error": g - r["stock_gap"], "hit": np.sign(g) == np.sign(r["stock_gap"])})
    ev = pd.DataFrame(rows)
    res = ev.groupby("Method", sort=False).agg(MAE=("error", lambda e: e.abs().mean() * 100),
                                            direction=("hit", "mean")).reset_index()
    base = res.loc[res["Method"] == "Frozen price (oracle)", "MAE"].iloc[0]
    res["MAE reduction vs. frozen (%)"] = (base - res["MAE"]) / base * 100
    res.loc[res["Method"] == "Frozen price (oracle)", "direction"] = np.nan

    best = res.iloc[1:]["MAE"].idxmin()
    k1, k2, k3 = st.columns(3)
    k1.metric("Frozen baseline MAE", f"{base:.2f}%")
    k2.metric(f"Best MAE ({res.loc[best, 'Method']})", f"{res.loc[best, 'MAE']:.2f}%")
    k3.metric("Error reduction", f"{res.loc[best, 'MAE reduction vs. frozen (%)']:.1f}%")

    c1, c2 = st.columns(2)
    with c1:
        bar = go.Figure(go.Bar(x=res["MAE"], y=res["Method"], orientation="h",
                               marker_color=[MODEL_COLORS[m] for m in res["Method"]],
                               text=[f"{v:.2f}%" for v in res["MAE"]], textposition="outside"))
        bar.update_layout(title="Prediction error, MAE (lower is better)", height=360, margin=dict(t=40, l=10),
                          yaxis=dict(autorange="reversed"),
                          xaxis=dict(title="MAE (%)", range=[0, res["MAE"].max() * 1.15]))
        st.plotly_chart(bar, width="stretch")
    with c2:
        sc = go.Figure()
        for t, g in weekend.groupby("ticker"):
            sc.add_trace(go.Scatter(x=g["token_ret"] * 100, y=g["stock_gap"] * 100, mode="markers", name=t,
                                    text=g["fri_date"], hovertemplate="%{text}<br>Token %{x:.2f}%<br>Gap %{y:.2f}%"))
        lim = float(max(weekend["token_ret"].abs().max(), weekend["stock_gap"].abs().max()) * 110)
        sc.add_trace(go.Scatter(x=[-lim, lim], y=[-lim, lim], mode="lines", name="Fully reflected",
                                line=dict(dash="dash", color="gray")))
        sc.update_layout(title="Weekend token move vs. Monday gap (all samples)", height=360, margin=dict(t=40),
                         xaxis_title="Weekend token move (%)", yaxis_title="Monday opening gap (%)")
        st.plotly_chart(sc, width="stretch")

    stats = analysis.descriptive_stats(weekend)
    s1, s2, s3 = st.columns(3)
    s1.metric("Gap capture ratio (median)", f"{stats['跳空反映率中位數（|跳空|>0.5%）'] * 100:.0f}%",
              help="Weekend token move ÷ Monday gap, counting only weekends with |gap| > 0.5%. Industry reference: Binance Research, 92%")
    s2.metric("Direction agreement", f"{stats['方向一致率'] * 100:.0f}%")
    s3.metric("Deviation at the open (mean absolute)", f"{stats['殘餘偏離平均絕對值(%)']:.2f}%")

    st.dataframe(res.rename(columns={"MAE": "MAE (%)", "direction": "Direction accuracy"}).round(3), hide_index=True, width="stretch")
