from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from metrics import BINANCE, FLAT, add_metrics, summarize

INK, RED, MUTE = "#402C2C", "#7E0000", "#9C8F86"
st.set_page_config(page_title="代幣化美股週末價格偏離觀察工具", page_icon="🕯️", layout="wide")
df = add_metrics(pd.read_csv(Path(__file__).parent / "data" / "weekends.csv"))
TICKERS = ["TSLA", "NVDA", "AAPL"]

with st.sidebar:
    who = st.multiselect("股票", TICKERS, default=TICKERS)
    st.markdown(f"**資料**：{df.open_date.nunique()} 個週末 × {df.ticker.nunique()} 檔 = {len(df)} 筆\n\n"
                f"{df.ref_date.min()} ～ {df.open_date.max()}")
    st.markdown("**區塊鏈的角色**\n\n代幣價格來自 xStocks 代幣在 **Solana 鏈上交易所（Raydium）** 的成交紀錄，"
                "每筆都公開記在區塊鏈上，經 GeckoTerminal 整理成每小時價格。股票價格來自 Yahoo Finance。\n\n"
                "本工具只讀取資料，不寫智能合約。")
    st.caption("僅供研究展示，非投資建議")

st.title("補充分析：只量到週日晚上")
st.caption("美股週末休市，代幣照常在鏈上交易。週末代幣的漲跌，反映了週一跳空的幾成？"
           "（這裡量到美東週日晚上；簡報主結果量到週一開盤前，反映率 83.9%）")

v = df[df.ticker.isin(who)]
if v.empty:
    st.info("請在左側至少選一檔股票。")
    st.stop()
s = summarize(v)

# ---------- 1. 主要結果 ----------
c1, c2, c3 = st.columns(3)
c1.metric("反映比例中位數", f"{s['反映比例中位數']:.0%}",
          help="週末代幣漲跌 ÷ 週一跳空，取中位數。只計週一跳空 ≥ 0.5% 的週末")
c2.metric("方向正確率", f"{s['方向正確率']:.0%}",
          help="週末代幣和週一跳空同方向的比例。要比「每次猜漲」高才算有用")
c3.metric("預測誤差中位數", f"{s['代幣誤差']:.2%}",
          help="把週末代幣漲跌當成週一跳空來猜，差了多少。要比「假設不動」小才算有用")
c1.caption(f"對照：業界公布 {BINANCE:.0%}")
c2.caption(f"對照：每次猜漲 {s['每次猜漲']:.0%}")
c3.caption(f"對照：假設週一開盤＝週五收盤 {s['假設不動誤差']:.2%}")
st.caption(f"有效樣本 {s['有效樣本']} 筆（共 {s['週末數']} 筆，週一跳空 < 0.5% 的不計反映比例與方向）")

# ---------- 2. 每個週末：代幣漲跌 vs 週一跳空 ----------
st.subheader("每個週末：週末代幣漲跌 vs 週一實際跳空")
one = st.selectbox("看哪一檔", who)
w = df[df.ticker == one].sort_values("open_date")
long = pd.concat([w.assign(項目="週末代幣漲跌", 漲跌=w.token_move), w.assign(項目="週一實際跳空", 漲跌=w.gap)])
long["週一"] = pd.to_datetime(long.open_date).dt.strftime("%m/%d")
bars = alt.Chart(long).mark_bar().encode(
    x=alt.X("週一:N", sort=None, title="週一開盤日", axis=alt.Axis(labelAngle=-45)),
    xOffset=alt.XOffset("項目:N", sort=["週末代幣漲跌", "週一實際跳空"]),
    y=alt.Y("漲跌:Q", axis=alt.Axis(format="%", title=None)),
    color=alt.Color("項目:N", sort=["週末代幣漲跌", "週一實際跳空"], scale=alt.Scale(range=[RED, MUTE]),
                    legend=alt.Legend(title=None, orient="top")),
    tooltip=["週一", "項目", alt.Tooltip("漲跌:Q", format="+.2%")])
zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=INK).encode(y="y")
st.altair_chart((bars + zero).properties(height=380), width="stretch")
ws = summarize(add_metrics(w))
st.caption(f"{one}：兩根柱子越接近，代表週末代幣越準。這檔的反映比例中位數 {ws['反映比例中位數']:.0%}，"
           f"方向正確率 {ws['方向正確率']:.0%}。")

# ---------- 3. 對照業界 92% ----------
st.subheader("對照業界：週末代幣反映了週一跳空的幾成")
comp = [{"對象": t, "反映比例": summarize(df[df.ticker == t])["反映比例中位數"], "類別": "本工具"} for t in who]
comp.append({"對象": "三檔合計" if len(who) > 1 else who[0] + "（合計）", "反映比例": s["反映比例中位數"], "類別": "本工具"})
comp.append({"對象": "業界（幣安）", "反映比例": BINANCE, "類別": "業界"})
cdf = pd.DataFrame(comp).drop_duplicates("對象")
base = alt.Chart(cdf).encode(
    y=alt.Y("對象:N", sort=None, title=None, axis=alt.Axis(labelFontSize=14)),
    x=alt.X("反映比例:Q", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%", title=None)),
    color=alt.Color("類別:N", scale=alt.Scale(domain=["本工具", "業界"], range=[RED, MUTE]), legend=None))
st.altair_chart((base.mark_bar(height=26) + base.mark_text(align="left", dx=6, fontSize=14).encode(
    text=alt.Text("反映比例:Q", format=".0%"))).properties(height=60 * len(cdf)), width="stretch")
st.caption("業界數字來自 Binance Research（bStocks 上線後 7 個週末，自家產品）。本工具用的是另一個代幣（xStocks）與另一段期間，"
           "而且幣安量到週一開盤前、這裡只量到週日晚上，所以是對照，不是逐字複製。")

# ---------- 4. 明細與資料檢查 ----------
st.subheader("逐週明細")
show = v.sort_values(["open_date", "ticker"], ascending=[False, True])[
    ["ticker", "ref_date", "open_date", "stock_close", "token_ref", "token_end", "stock_open", "token_move", "gap", "diff", "ratio"]]
st.dataframe(show.rename(columns={"ticker": "股票", "ref_date": "休市前交易日", "open_date": "開盤日", "stock_close": "股票收盤",
                                  "token_ref": "代幣（收盤當下）", "token_end": "代幣（週日晚上）", "stock_open": "股票開盤",
                                  "token_move": "週末代幣漲跌", "gap": "週一跳空", "diff": "差多少", "ratio": "反映比例"}),
             hide_index=True, column_config={k: st.column_config.NumberColumn(format="percent")
                                             for k in ["週末代幣漲跌", "週一跳空", "差多少", "反映比例"]})
st.download_button("下載 CSV", v.to_csv(index=False).encode("utf-8-sig"), "weekend_results.csv")

with st.expander("資料檢查：配對完整嗎？計算對嗎？"):
    cnt = df.groupby("ticker").size()
    st.markdown("**配對筆數**：" + "、".join(f"{t} {cnt.get(t, 0)} 個週末" for t in TICKERS))
    st.markdown(f"**週五收盤當下，代幣價格和股價差多少**：中位數 {df.premium.abs().median():.2%}，"
                f"最大 {df.premium.abs().max():.2%}（差距很小，代表代幣和股票配對正確）")
    long_we = df[pd.to_datetime(df.open_date).dt.weekday != 0].ref_date.unique()
    st.markdown("**連假週末**（週一放假，改用假日當晚的代幣價）：" + ("、".join(sorted(long_we)) or "無"))
    r = df[df.ticker == one].sort_values("open_date").iloc[-1]
    st.markdown(f"**手算範例（{one}，{r.ref_date} 那個週末）**\n\n"
                f"- 週末代幣漲跌 = {r.token_end} ÷ {r.token_ref} − 1 = {r.token_move:+.2%}\n"
                f"- 週一跳空 = {r.stock_open} ÷ {r.stock_close} − 1 = {r.gap:+.2%}\n"
                f"- 差多少 = {r.token_move:+.2%} − ({r.gap:+.2%}) = {r['diff']:+.2%}" +
                (f"\n- 反映比例 = {r.token_move:+.2%} ÷ {r.gap:+.2%} = {r.ratio:.0%}" if r.counted else
                 "\n- 週一跳空小於 0.5%，不計反映比例"))
