"""The tracker app, run without a browser: its figures must be the engine's, and every control must work.

Written by hand (not exported from the notebook). Needs streamlit and the data snapshot in app_data/ (or in the
folder named by QA_APP_DATA); skipped otherwise, because the alternative is a download of several minutes.
"""
import os
import re
from dataclasses import replace
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
pytest.importorskip("pyarrow")

from streamlit.testing.v1 import AppTest                 # noqa: E402

from quantile_alpha import app_data                      # noqa: E402
from quantile_alpha.engine import P, market_model, performance_stats, run_backtest, satellite_mix   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FOLDER = Path(os.environ.get("QA_APP_DATA", ROOT / "app_data"))
pytestmark = pytest.mark.skipif(not app_data.has_bundle(FOLDER), reason="no data snapshot for the app")
MINUS = "−"


def start():
    at = AppTest.from_file(str(ROOT / "tracker_app.py"), default_timeout=180)
    at.run()
    assert not at.exception, at.exception
    return at


def page_text(at):
    blocks = [re.sub(r"<style.*?</style>|<[^>]+>", " ", getattr(h, "body", "") or "", flags=re.S) for h in at.get("html")]
    return re.sub(r"\s+", " ", " ".join(blocks).replace("&nbsp;", " ").replace("&amp;", "&"))


def pct(x, digits=1):
    return f"{round(x * 100, digits) + 0.0:.{digits}f}%".replace("-", MINUS)       # zero is shown without a minus sign


def num(x):
    return f"{round(x, 2) + 0.0:.2f}".replace("-", MINUS)


@pytest.fixture(scope="module")
def bundle():
    return app_data.load_bundle(FOLDER)[0]


def test_first_page_shows_the_engines_figures(bundle):
    bt = run_backtest(bundle, bundle["cfg"])
    m = bt["metrics"]
    text = page_text(start())
    value = 10_000 * float((1 + bt["returns"]["Strategy"]).prod())
    assert f"${value:,.0f}" in text
    for field in ("ann_return", "ann_vol", "alpha", "max_drawdown"):
        assert pct(m.loc["Strategy", field]) in text, field
    for field in ("sharpe", "beta", "info_ratio"):
        assert num(m.loc["Strategy", field]) in text, field
    assert pct(m.loc["SPY", "ann_return"]) in text and "120 monthly returns" in text


def test_changing_an_assumption_reruns_the_engine(bundle):
    at = start()
    at.slider(key="cost").set_value(50).run()
    assert not at.exception, at.exception
    expected = run_backtest(bundle, replace(bundle["cfg"], cost_rate=0.005))["metrics"].loc["Strategy", "ann_return"]
    base = run_backtest(bundle, bundle["cfg"])["metrics"].loc["Strategy", "ann_return"]
    text = page_text(at)
    assert pct(expected) in text and f"instead of {pct(base)}" in text and "Trading cost 50 bp" in text


@pytest.mark.parametrize("kind, key, value", [
    ("button_group", "weighting", "equal"), ("button_group", "weighting", "cap"),
    ("button_group", "calendar", "Quarterly"), ("button_group", "calendar", "Yearly"),
    ("select_slider", "limit", 0.05), ("select_slider", "limit", 1.0), ("select_slider", "count", 50),
    ("toggle", "buffer", False), ("slider", "cost", 0)])
def test_every_assumption_can_be_changed(kind, key, value):
    at = start()
    getattr(at, kind)(key=key).set_value(value).run()
    assert not at.exception, at.exception
    assert "instead of" in page_text(at)


def test_benchmarks_and_periods(bundle):
    bt = run_backtest(bundle, bundle["cfg"])
    at = start()
    for bench in ("Universe", "SPMO"):
        at.button_group(key="bench").set_value(bench).run()
        assert not at.exception, at.exception
        r = bt["returns"][["Strategy", bench]].dropna()
        stats = performance_stats(r["Strategy"], bt["rf"].reindex(r.index), r[bench])
        text = page_text(at)
        assert num(stats["info_ratio"]) in text and pct(stats["alpha"]) in text, bench
    at.button_group(key="bench").set_value("SPY").run()
    for period, months in (("1Y", 12), ("3Y", 36), ("5Y", 60)):
        at.button_group(key="range").set_value(period).run()
        assert not at.exception, at.exception
        r = bt["returns"]["Strategy"].iloc[-months:]
        text = page_text(at)
        assert f"{months} monthly returns" in text and f"${10_000 * float((1 + r).prod()):,.0f}" in text, period


def test_an_impossible_combination_is_explained_and_reset_restores_the_prospectus(bundle):
    at = start()
    at.select_slider(key="count").set_value(25).run()
    at.select_slider(key="limit").set_value(0.03).run()
    assert not at.exception, at.exception
    assert "cannot be combined" in page_text(at)
    at.button[0].click().run()
    assert not at.exception, at.exception
    value = 10_000 * float((1 + run_backtest(bundle, bundle["cfg"])["returns"]["Strategy"]).prod())
    assert f"${value:,.0f}" in page_text(at)
    at.button_group(key="bench").set_value("SPMO").run()            # the click that used to end in a KeyError
    assert not at.exception, at.exception
    assert "Momentum fund (SPMO)" in page_text(at)


def test_a_control_that_lost_its_value_falls_back_to_what_was_shown(bundle):
    at = start()
    at.button_group(key="range").set_value("3Y").run()
    assert "36 monthly returns" in page_text(at)
    at.select_slider(key="count").set_value(25).run()
    at.select_slider(key="limit").set_value(0.03).run()             # the page stops before the period controls are drawn
    assert "cannot be combined" in page_text(at)
    at.session_state["range"] = None                                 # what the browser sends back for a control it did not show
    at.button[0].click().run()
    assert not at.exception, at.exception
    assert "36 monthly returns" in page_text(at)                     # the three years chosen before are still chosen
    at.button_group(key="range").set_value("Max").run()
    assert not at.exception and "120 monthly returns" in page_text(at)


def test_short_windows_show_one_return_figure_and_a_warning(bundle):
    bt = run_backtest(bundle, bundle["cfg"])
    at = start()
    at.button_group(key="range").set_value("1Y").run()
    assert not at.exception, at.exception
    r = bt["returns"][["Strategy", "SPY"]].iloc[-12:]
    year = float((1 + r["Strategy"]).prod()) - 1                    # the compounded return of the last twelve months
    text = page_text(at)
    assert f"+{pct(year)}" in text and f"Return a year, compounded {pct(year)}" in text
    assert "mean little over so few months" in text
    at.button_group(key="range").set_value("5Y").run()
    text = page_text(at)
    assert "mean little" not in text and "Return a year, compounded" in text and f"Return a year {pct(12 * bt['returns']['Strategy'].iloc[-60:].mean())}" in text


def test_the_years_measured_recalculate_every_figure(bundle):
    bt = run_backtest(bundle, bundle["cfg"])
    at = start()
    at.select_slider(key="years").set_value((2016, 2023)).run()
    assert not at.exception, at.exception
    r = bt["returns"][["Strategy", "SPY"]].loc[P("2016-01"):P("2023-12")]
    rf = bt["rf"].reindex(r.index)
    stats, mm = performance_stats(r["Strategy"], rf, r["SPY"]), market_model(r["Strategy"], r["SPY"], rf)
    text = page_text(at)
    assert "96 monthly returns" in text and pct(stats["ann_return"]) in text and num(stats["info_ratio"]) in text
    assert f"95% interval {pct(mm['alpha_ci_low'])} to {pct(mm['alpha_ci_high'])}, t = {num(mm['alpha_t'])}" in text
    assert f"${10_000 * float((1 + r['Strategy']).prod()):,.0f}" in text
    assert at.button_group(key="range").value is None                 # no period button stands for these years
    at.select_slider(key="years").set_value((2023, 2025)).run()
    assert at.button_group(key="range").value == "3Y"


def test_the_satellite_mix_is_the_engines(bundle):
    bt = run_backtest(bundle, bundle["cfg"])
    r, rf = bt["returns"], bt["rf"]
    at = start()
    for share in (20, 50):
        if share != 20:
            at.slider(key="share").set_value(share).run()
        assert not at.exception, at.exception
        stats = performance_stats(satellite_mix(r["Strategy"], r["SPY"], share / 100), rf, r["SPY"])
        text = page_text(at)
        assert f"{share}% in Quantile Alpha" in text and pct(stats["tracking_error"]) in text and pct(stats["ann_vol"]) in text
        assert f"${10_000 * float((1 + satellite_mix(r['Strategy'], r['SPY'], share / 100)).prod()):,.0f}" in text


def test_a_link_opens_its_scenario_and_the_address_follows_the_settings(bundle):
    at = AppTest.from_file(str(ROOT / "tracker_app.py"), default_timeout=180)
    at.query_params["weighting"] = "equal"
    at.query_params["from"], at.query_params["to"] = "2018", "2023"
    at.query_params["cost"] = "7"                                    # not a setting the slider offers: ignored
    at.run()
    assert not at.exception, at.exception
    cfg = bundle["cfg"]
    equal = run_backtest(bundle, replace(cfg, weighting="equal"))["returns"]["Strategy"].loc[P("2018-01"):P("2023-12")]
    text = page_text(at)
    assert "72 monthly returns" in text and "Weights: equal" in text and pct(12 * equal.mean()) in text
    assert dict(at.query_params) == {"weighting": "equal", "from": "2018", "to": "2023"}
    at.slider(key="cost").set_value(150).run()
    at.select_slider(key="limit").set_value(1.0).run()
    assert dict(at.query_params) == {"weighting": "equal", "from": "2018", "to": "2023", "cost": "150", "limit": "none"}


def test_zero_has_no_minus_sign_the_fund_route_is_shown_and_nothing_links_to_the_repository(bundle):
    at = start()
    at.button_group(key="bench").set_value("SPMO").run()
    text = page_text(at)
    assert f"{MINUS}0.0%" not in text and f"{MINUS}0.00" not in text
    fee = bundle["cfg"].momentum_fund_fee
    assert "The stocks or the fund" in text and f"${fee * 10_000:,.0f} in fund fees" in text
    assert len(at.get("download_button")) == 2
    pages = " ".join(getattr(h, "body", "") or "" for h in at.get("html"))
    assert "github" not in pages.lower() and "href=" not in pages
