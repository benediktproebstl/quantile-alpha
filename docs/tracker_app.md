# The tracker app

`tracker_app.py` is the optional part of the assignment, a Streamlit app around the same strategy. The brief asks for three things. The user can change a meaningful assumption, the user sees the resulting performance and benchmark comparison, and the calculations stay consistent with the notebook. The app runs at <https://quantile-alpha.streamlit.app>. If the page says the app has gone to sleep, click the button, and it restarts in about a minute.

## What the user can do

| Control | What it changes | Values |
|---|---|---|
| Compare with | The series of the comparison and of alpha, beta, and the information ratio | The index fund (SPY) as the benchmark, and two checks, which are the cap-weighted universe and the momentum fund (SPMO), which tracks the same index |
| Amount invested | The scale of the dollar figures only | Any amount from USD 100 |
| Weights follow | `Config.weighting` | Market value times score (the prospectus), market value only, or equal weights |
| Rebalanced | `Config.rebalance_months` | March and September (the prospectus), every quarter, or once a year in March |
| Trading cost | `Config.cost_rate` | 0 to 200 basis points per dollar traded (the prospectus uses 10) |
| Largest weight per stock | `Config.max_weight`. "No limit" also switches off the limit of three times the market-value weight | 3% to 20%, or no limit (the prospectus uses 9%) |
| Stocks held | `Config.target_count` | The best fifth of the eligible stocks (the prospectus), or a fixed number from 25 to 150 |
| Buffer rule | `Config.buffer` | 20% (the prospectus) or none |
| Period and years measured | The calendar years shown and measured | The last 1, 3, or 5 years, the whole sample, or any range of calendar years |
| Share held in Quantile Alpha | The mix with the index fund in the section "How much to hold" | 0% to 100% (the prospectus offers at most a fifth) |

The page then shows the value of the amount invested against the comparison, four headline figures, and the table of measures the brief asks for. These are the average return, volatility, Sharpe ratio, alpha, beta, and information ratio, plus the largest loss. Below follow the mix of the strategy with the index fund, the lead by calendar year, the loss from the previous high, the holdings at any trade date, a comparison of holding the stocks with holding the fund SPMO, and downloads of the monthly returns and the holdings as CSV files. When an assumption differs from the prospectus, a line says by how much the average return changed, and the table gains a column with the prospectus settings.

For windows shorter than three years the app shows the compounded return and adds a line that alpha, beta, and the information ratio mean little over so few months.

Some combinations cannot work, for example 25 stocks with a limit of 3% each, because the weights could not add up to 100%. The engine refuses them, and the app says so and offers a button that restores the prospectus settings.

**Scenario links.** The page address holds every setting that differs from the prospectus, so a copied link opens the same scenario. <https://quantile-alpha.streamlit.app/?weighting=equal> opens the app with equal weights, which is the example on page 7 of the prospectus.

## Why its numbers are the notebook's

* Every change of an assumption calls `run_backtest(data, config)` from `quantile_alpha/engine.py`. That file is exported from the notebook cells marked `# [engine]` and is never edited by hand (`python tools/export_engine.py --check`).
* The measures of the table come from the engine's `performance_stats`, the function behind the notebook's tables. For a shorter period and for the two checks, the app passes the same function the returns of that period and that series.
* The satellite mix comes from the engine's `satellite_mix`, the function behind the notebook's table in section 9.2.
* The app itself only multiplies returns into a dollar value, compounds them by calendar year, and formats numbers.
* Section 11.3 of the notebook runs the same two calls the app makes and compares them with the reported results.

## The data

A backtest reads three things from the engine's data bundle. These are the monthly returns, the risk-free rate, and the formation tables, which hold the score, market value, rank, and tradability of every eligible stock at every month-end. `quantile_alpha/app_data.py` keeps exactly that part and drops the rest, in particular the daily prices and the share counts.

* **With a snapshot.** If the folder `app_data/` exists, the app starts from it at once. `python tools/make_app_snapshot.py` writes the folder. It downloads through the engine or reuses the notebook's downloads of the same day, saves three Parquet files and `meta.json`, and checks that a backtest on the snapshot gives the same monthly returns as a backtest on the full data. Market values are stored as shares of the eligible universe, because the engine uses only their proportions. `meta.json` records when the data were retrieved, the configuration, and the headline figures. The app compares them with what the engine returns and says so at the bottom of the page. The snapshot in the repository was written from the downloads of 2 December 2026.
* **Without a snapshot.** The app calls the engine's `prepare_data`, which retrieves everything from Yahoo Finance, FRED, and Wikipedia. That takes five to fifteen minutes and is repeated whenever the server restarts.

The snapshot cannot change the settings of the momentum score, which are the look-back, the risk adjustment, and the share of the index held. Those need the daily prices, and the notebook covers them in section 8.1.

The snapshot contains figures derived from Yahoo Finance data, and Yahoo's terms restrict redistributing its data. It holds no prices and no share counts, only monthly returns, scores, and weights. We decided to publish it, because without it a visitor would wait through the long first start described above.

## Running and testing

```bash
pip install -r requirements.txt
```

```bash
streamlit run tracker_app.py
```

```bash
pytest tests/test_app_data.py tests/test_tracker_app.py
```

`tests/test_app_data.py` builds a small synthetic market, writes it as a snapshot, reads it back, and checks that the backtest is unchanged. `tests/test_tracker_app.py` runs the app without a browser. The first page must show the engine's figures, every control must run, and an impossible combination must be explained. The reset must restore the prospectus settings, and a change of the comparison after the reset must work. Further tests cover the years measured, the satellite mix, the scenario links, and the absence of any link to the repository. The second file needs the snapshot and is skipped without it.

The app reads five environment variables. `QA_APP_DATA` names another snapshot folder, `QA_APP_LIVE=1` ignores the snapshot and downloads, `QA_CACHE_DIR` and `QA_CACHE_STAMP` say where downloads are kept, as in the notebook, and `FRED_API_KEY` is optional and is also read from Streamlit's secrets.

## Design

The app and the prospectus share one design. It is a white page with light-grey tiles, a hairline border, rounded corners, and the typeface Inter, with green for gains and progress and orange for losses. The light theme is fixed in `.streamlit/config.toml`, the layout is one column of at most 900 pixels, and Streamlit's own menu is hidden. Inter is served from `static/` (SIL Open Font License, `static/OFL.txt`).

## Deployment

The app is deployed on Streamlit Community Cloud from the branch `main` of the repository, with `tracker_app.py` as the main file, and every push to `main` redeploys it. Streamlit installs `requirements.txt`, which gives lower bounds, so the server runs the newest package versions. `validation_report.md` records the tests with those versions.

Streamlit pulls a new commit into the server that is already running. That server reads `tracker_app.py` again, but it can keep the engine it imported earlier and the results it has cached. The first lines of the app therefore note when the files of `quantile_alpha/` and of the snapshot were last written. When that time has changed, the app imports the engine again and empties its caches, so the next visitor after a push gets the engine and the snapshot of that commit.
