"""確認內附資料能重現簡報的主要數字，以及 Streamlit 三個分頁能正常操作。不會改寫 data/ 或 output/。"""
import json
import re
import shutil
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import analysis
import config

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


def test_site_builds_from_template(tmp_path):
    for f in ("config.py", "build_site.py", "site_template.html"):
        shutil.copy(ROOT / f, tmp_path)
    for d in ("data", "output"):
        shutil.copytree(ROOT / d, tmp_path / d, ignore=shutil.ignore_patterns("_cache_*"))
    import subprocess, sys
    subprocess.run([sys.executable, "-X", "utf8", "build_site.py"], cwd=tmp_path, check=True)
    line = next(x for x in (tmp_path / "index.html").read_text(encoding="utf-8").splitlines() if x.startswith("const D = "))
    data = json.loads(line[len("const D = "):].rstrip(";"))
    assert data["source"] == "REAL" and len(data["cases"]) == 110
    shown = [data["setup"][k] for k in ("訓練集", "測試集", "線性回歸")]
    assert not re.search("[\u3000-\u9fff\uff00-\uffef]", "".join(shown))   # 顯示在英文網頁上的文字


def health(at):
    return [m.value for m in at.metric if m.label.startswith("Health factor")]


def test_app_liquidation_scenario_matches_slides():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not at.exception
    assert health(at) == ["1.07", "0.99", "0.97"]
    assert any("below the liquidation line" in e.value for e in at.error)
    at.slider(key="tok_ret").set_value(0.0).run()
    assert not at.exception and health(at)[:2] == ["1.07", "1.07"]


def test_app_every_ticker_runs():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    for t in config.TICKERS:
        at.selectbox(key="t1").set_value(t)
        at.selectbox(key="t2").set_value(t).run()
        assert not at.exception, t
