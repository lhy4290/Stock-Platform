"""
Streamlit Demo：代幣化美股週末動態估值

  streamlit run app.py

資料與模型在 demo_data.py，畫面在 demo_ui/（HTML、CSS、JavaScript）。
"""
from pathlib import Path

import streamlit as st

import demo_data

UI = Path(__file__).parent / "demo_ui"

st.set_page_config(page_title="Weekend Valuation of Tokenized US Stocks", layout="wide")
st.html("""<style>
  .stApp { background: #0f1b2c; }
  [data-testid="stHeader"] { display: none; }
  [data-testid="stMainBlockContainer"] { padding: 0; max-width: none; }
</style>""")


@st.cache_data
def payload() -> dict:
    return demo_data.build(*demo_data.load())


try:
    data = payload()
except FileNotFoundError:
    st.error("Data not found. Run `python run_all.py` in a terminal, then refresh this page.")
    st.stop()

demo = st.components.v2.component(
    "weekend_demo", **{k: (UI / f"ui.{k}").read_text(encoding="utf-8") for k in ("html", "css", "js")})
demo(data=data, key="demo")
