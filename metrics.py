"""指標計算（純函式，不依賴 Streamlit）"""
import numpy as np
import pandas as pd

FLAT = 0.005          # 週一跳空 < 0.5% 視為幾乎沒動，不計方向與反映比例
BINANCE = 0.92        # Binance Research 公布的反映比例中位數

def add_metrics(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["token_move"] = out.token_end / out.token_ref - 1      # 週末代幣漲跌
    out["gap"] = out.stock_open / out.stock_close - 1          # 週一跳空
    out["diff"] = out.token_move - out.gap                     # 差多少
    out["premium"] = out.token_ref / out.stock_close - 1       # 週五收盤時代幣與股價差
    big = out.gap.abs() >= FLAT
    out["counted"] = big
    out["ratio"] = (out.token_move / out.gap).where(big)       # 反映比例
    out["hit"] = (np.sign(out.token_move) == np.sign(out.gap)).where(big)
    return out

def summarize(m: pd.DataFrame) -> dict:
    b = m[m.counted]
    return {
        "週末數": len(m),
        "有效樣本": len(b),
        "反映比例中位數": b.ratio.median(),
        "方向正確率": b.hit.mean(),
        "每次猜漲": (b.gap > 0).mean() if len(b) else np.nan,
        "代幣誤差": m["diff"].abs().median(),
        "假設不動誤差": m.gap.abs().median(),
    }
