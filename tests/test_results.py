"""確認內附資料能重現簡報的主要數字，以及 Demo 能正常啟動、數字正確。不會改寫 data/ 或 output/。"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import analysis
import config
import demo_data

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="module")
def weekend(tmp_path_factory):
    """從原始小時資料重建樣本，輸出寫到暫存資料夾。"""
    mp = pytest.MonkeyPatch()
    mp.setattr(config, "OUTPUT_DIR", tmp_path_factory.mktemp("output"))
    yield analysis.build_weekend_table()
    mp.undo()


def test_data_is_real():
    assert (ROOT / "data" / "SOURCE.txt").read_text(encoding="utf-8").startswith("REAL")


def test_descriptive_stats_match_slides(weekend):
    s = analysis.descriptive_stats(weekend)
    assert s["樣本數（股票×週末）"] == 110 and s["週末數"] == 24
    assert s["跳空反映率中位數（|跳空|>0.5%）"] == pytest.approx(0.839, abs=0.001)
    assert s["方向一致率"] == pytest.approx(0.909, abs=0.001)


def test_model_mae_matches_slides(weekend):
    res, _, test = analysis.run_models(weekend)
    assert len(test) == 40
    # 凍結、直接用代幣、線性回歸、隨機森林
    assert list(res["MAE(%)"]) == pytest.approx([3.033, 0.695, 0.944, 1.967], abs=0.02)


def test_saved_output_matches_rebuild(weekend):
    saved = pd.read_csv(ROOT / "output" / "weekend_table.csv")
    pd.testing.assert_frame_equal(saved, weekend, check_dtype=False)


@pytest.mark.parametrize("ticker, fri, gap, token", [("TSLA", "2026-12-04", -9.70, -9.25), ("NVDA", "2026-11-20", 33.07, 27.10)])
def test_slide_cases(weekend, ticker, fri, gap, token):
    r = weekend[(weekend.ticker == ticker) & (weekend.fri_date == fri)].iloc[0]
    assert r.stock_gap * 100 == pytest.approx(gap, abs=0.01)
    assert r.token_ret * 100 == pytest.approx(token, abs=0.01)


@pytest.fixture(scope="module")
def demo():
    return demo_data.build(*demo_data.load())


def test_site_builds_from_template(tmp_path, demo):
    for f in ("config.py", "analysis.py", "demo_data.py", "build_site.py", "site_template.html"):
        shutil.copy(ROOT / f, tmp_path)
    for d in ("data", "output", "demo_ui"):
        shutil.copytree(ROOT / d, tmp_path / d, ignore=shutil.ignore_patterns("_cache_*"))
    subprocess.run([sys.executable, "-X", "utf8", "build_site.py"], cwd=tmp_path, check=True)
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    line = next(x for x in html.splitlines() if x.startswith("const D = "))
    assert json.loads(line[len("const D = "):].rstrip(";")) == json.loads(json.dumps(demo))  # 網站和 Demo 用同一份數字
    assert "__" not in re.sub(r"const D = .*", "", html)                  # 沒有漏換的標記
    assert not re.search(r"<script[^>]*\bsrc=|<link\b|^\s*import\b", html, re.M)  # 離線也能開
    assert html == (ROOT / "index.html").read_text(encoding="utf-8")      # 根目錄的網頁是最新的


def test_demo_liquidation_scenario_matches_slides(demo):
    loan, m = demo["loan"], demo["model"]
    c = next(c for c in demo["cases"] if (c["ticker"], c["fri"]) == (loan["ticker"], loan["fri"]))
    gap = m["a"] + m["b"] * c["ret"]
    health = [loan["qty"] * c["close"] * (1 + g) * loan["lt"] / loan["debt"] for g in (0, gap, gap - 1.96 * m["sd"])]
    assert [f"{h:.2f}" for h in health] == ["1.07", "0.99", "0.97"]


def test_demo_uses_real_results(demo):
    assert not demo["simulated"] and len(demo["cases"]) == 110
    assert [m["name"] for m in demo["methods"]] == ["Token price", "Linear regression", "Random forest", "Friday close"]
    assert [m["mae"] * 100 for m in demo["methods"]] == pytest.approx([0.695, 0.944, 1.967, 3.033], abs=0.02)
    for c in demo["cases"]:  # 走勢從週五收盤開始，結束在開盤前最後一根 K 線
        assert c["path"][0][1] == pytest.approx(c["close"], abs=0.01)
        assert c["path"][-1][1] == pytest.approx(c["close"] * (1 + c["ret"]), abs=0.01)
        assert c["path"][-1][0] <= c["openMs"]


def test_app_runs():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not at.exception and not at.error
