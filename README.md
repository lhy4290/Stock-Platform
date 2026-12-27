# AI-Driven Weekend Valuation of Tokenized US Stocks

Final project for the 2026 Blockchain Application Design course (Group 10), based on reference topic 15, "AI-driven dynamic valuation and risk rating for RWAs" (real-world assets).

US stocks close at 16:00 ET on Friday and do not open again until 09:30 on Monday, so there is no official price in between. Tokenized US stocks (xStocks) keep trading around the clock on Solana. This project uses weekend token prices to estimate the Monday opening gap, and checks how much collateral liquidation risk an oracle would miss if it stayed frozen at the Friday close.

**Project website: https://lhy4290.github.io/Stock-Platform/**

## Key results

Five tickers (TSLA, NVDA, AAPL, SPY, COIN) over 24 weekends, giving 110 real samples (2026-07-01 to 2026-12-18).

- The median gap capture ratio is **83.9%**: more than 80% of the Monday gap is already visible in the token price before the open.
- Using the token move directly as the prediction cuts the error by **77%** compared with freezing at the Friday close.
- **The AI models did not beat the simplest method.**

| Method | How it predicts the Monday gap | Test MAE | Test RMSE | Direction accuracy |
|---|---|---|---|---|
| Frozen at Friday close (traditional oracle) | gap = 0 | 3.03% | 6.22% | – |
| Token move as-is | gap = weekend token move | **0.69%** | **1.25%** | 97.5% |
| Linear regression (AI) | gap = a + b × token move | 0.94% | 1.99% | 95.0% |
| Random forest (AI) | token move, volatility, trading volume, Bitcoin move | 1.97% | 5.28% | 95.0% |

The data is split by time: the first 70% of weekends for training (70 samples) and the last 30% for testing (40 samples). The models never see the test set during training.

RMSE weights large misses more heavily than MAE. The random forest's RMSE is far above its MAE mainly because of one case: NVDA on 2026-11-23, where it predicted a gap of +2.8% and the stock opened 33.1% higher.

The random forest relies mostly on the weekend token move:

| Feature | Importance |
|---|---|
| Weekend token move | 87.1% |
| Weekend token price range (volatility) | 8.3% |
| Weekend trading volume (log) | 3.0% |
| Bitcoin move | 1.7% |

![Prediction error by method](output/fig2_model_mae_en.png)

![Weekend token move vs. Monday gap](output/fig1_scatter_en.png)

## Why industry figures differ so much: the cutoff time

| Source | Cutoff (ET) | Share of Monday gap reflected |
|---|---|---|
| Bitquery | Sunday 18:00, before futures open | 10% |
| Bitquery | Monday 09:00, pre-market | 85% |
| Binance Research (bStocks, 7 weekends) | Monday 09:30, just before the open | 92% |
| **This project (xStocks, 24 weekends)** | Last complete hourly candle before the Monday open | **83.9%** |

Most of the information arrives between the futures open and the Monday pre-market session. We also ran a separate analysis that stops on **Sunday night**. Its median capture ratio is only 33%, which is consistent with this explanation; see [sunday_cutoff/](sunday_cutoff/). The two analyses do not use exactly the same tickers, period and trading pools, so their figures should not be subtracted from each other.

Academic research is more cautious. The World Federation of Exchanges (WFE) finds that price discovery is still led by traditional exchanges. Scharnowski (2026) finds that token trading volume is concentrated in exchange opening hours. Cong et al. (2025) describe the institutional background, such as 1:1 backing and 24/7 trading.

## Case studies

**TSLA, 2026-12-04 → 12-07**: the stock opened 9.70% lower on Monday, and the token had already fallen 9.25% before the open. The token moved little on Saturday and Sunday; most of the drop came early on Monday morning.

**Collateral liquidation (hypothetical scenario)**: 10 TSLA tokens are posted as collateral for a loan of 2,880 USD in stablecoins, with a liquidation threshold of 0.75, a Friday close of 410.65 and a token drop of 9.3%.

Health factor = collateral value × liquidation threshold ÷ loan amount. A position with a health factor below 1 is liquidated.

| Price used | Health factor |
|---|---|
| Frozen at Friday close | 1.07 (looks safe) |
| AI-predicted Monday open | 0.99 (would be liquidated) |
| Worst case (lower bound of the 95% prediction interval) | 0.97 |

## System architecture

```
On-chain   GeckoTerminal API                      ─┐
           hourly xStocks price and volume         │   Python                    ┌─ Website: index.html
           on Solana DEXs                          ├─  align weekends,          ─┤
Off-chain  Yahoo Finance                           │   train and compare models  └─ Streamlit demo: app.py
           Friday close, Monday open, hourly BTC  ─┘
```

Role of the blockchain: token trades are recorded on-chain, which makes them a public and verifiable price source while the stock market is closed. This PoC only reads data and does not include any smart contracts.

## Getting started

Requires Python 3.11 or later.

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt

streamlit run app.py              # one page in English or Chinese: weekend replay, loan risk, track record
python -m pytest -q               # checks that the included data reproduces the figures above
```

To recompute the results from the included data:

```bash
python analysis.py                # weekend samples and model comparison → output/
python plots.py                   # four charts (Chinese labels, used in the slides)
python plots_en.py                # English versions of the two charts in this README
python build_site.py              # website: index.html (rerun after changing demo_ui/ or output/)
```

You can open `index.html` directly in a browser; it works offline. It shows the same page as the Streamlit demo.

> `python run_all.py` downloads stock and Bitcoin prices again and overwrites `data/` and `output/`. Token prices are reused from `data/_cache_*.csv`; delete the cache to download them again, but note that the free GeckoTerminal tier has limited history, so earlier weekends may no longer be available. `python run_all.py --demo` overwrites the real data with **simulated data**, so run it in a separate copy.

## Files

| Path | Contents |
|---|---|
| `app.py`, `demo_data.py`, `demo_ui/` | Streamlit demo: entry point, data and interface (the website uses the same data and interface) |
| `index.html` | Website, generated by `build_site.py` from `site_template.html` and `demo_ui/` |
| `config.py` | Tickers, date range, early-close days and model settings |
| `fetch_data.py`, `analysis.py` | Data download; sample preparation and models |
| `plots.py`, `plots_en.py` | Charts in Chinese and English |
| `data/`, `output/` | Real data; results and charts |
| `tests/` | Automated tests for the main figures and the demo |
| `sunday_cutoff/` | Supplementary analysis that stops on Sunday night |

## Metric definitions

- **Monday gap** = Monday open ÷ Friday close − 1 (the next trading day after a long weekend)
- **Weekend token move** = token price before the Monday open ÷ token price at the Friday close − 1
- **Gap capture ratio** = weekend token move ÷ Monday gap; we report the median over samples where the absolute gap is above 0.5%
- **MAE** = mean absolute error between the predicted and actual gap
- **RMSE** = square root of the mean squared error between the predicted and actual gap
- **Feature importance** = share of the random forest's total impurity reduction that comes from each feature (values may not add up to exactly 100% because of rounding)

## Limitations and future work

- The sample is small: 24 weekends, 5 tickers and 40 test samples. Treat the results as a classroom PoC only.
- The test period includes large NVDA and TSLA gaps, which affect the 77% improvement.
- Major events are mostly priced in during the Monday pre-market session. On 2026-11-23, NVDA opened 33% higher, while the token had risen 27% before the open.
- Prices come from hourly candles and may be distorted when DEX liquidity is low.
- The view that AI adds value through prediction intervals and risk alerts is our own and has not been tested separately.
- Future work: add prices after the futures open as a feature, and write the estimate to an oracle contract as an additional reference source.

## Scope and use of AI

| Feature | Status |
|---|---|
| On-chain and stock data collection, weekend alignment, metrics | Done |
| Comparison of four methods, website | Done |
| Interactive single-page demo | Done (on the website, or locally with Streamlit) |
| Collateral liquidation calculator | Hypothetical scenario |
| Oracle contract, on-chain lending contract | Future work |

We used Claude to help with topic selection and literature search, and to write the code for data collection, models, charts, the website and the demo. We checked the work by comparing the direction with the reference topic, testing the pipeline on simulated data before switching to real data, going through every tab and correcting the charts, and spot-checking weekend prices by hand.

## Sources

The code and data for the main pipeline come from a group member's repository, [HuangLingWei/tokenized-stock-weekend](https://github.com/HuangLingWei/tokenized-stock-weekend). This repository reorganizes and modifies them to match the final presentation.

- Token prices: GeckoTerminal (hourly candles from Solana DEXs). Stock and Bitcoin prices: Yahoo Finance
- Binance Research (2026-07-29); Bitquery (2026-10-05, updated 2026-11-03)
- Scharnowski (2026), JIFMIM 110:102355; Cong, Landsman, Rabetti, Zhang & Zhao (2025), SSRN 5937314; WFE study (data from 2025-07 to 2026-05)

This is a course project and does not constitute investment advice.
