# Quantile Alpha

Quantile Alpha is a rules-based U.S. large-cap momentum strategy. It holds the best fifth of the S&P 500 by risk-adjusted momentum, weighted by company size and momentum score, and it follows the published construction rules of the S&P 500 Momentum index.

This repository is the submission of Moodle group BC for the group assignment of **2270 Financial Modeling**, due 4 December 2026. The two files submitted are the investor prospectus, `investor_prospectus.pdf`, and the research notebook, `Financial_Modeling_Quantile_Alpha.ipynb`.

The tracker app runs at <https://quantile-alpha.streamlit.app>. If the page says the app has gone to sleep, click the button, and it restarts in about a minute. The notebook [opens in Google Colab](https://colab.research.google.com/github/benediktproebstl/quantile-alpha/blob/main/Financial_Modeling_Quantile_Alpha.ipynb) without any setup.

## The strategy

Twice a year, at the end of February and August, we score every eligible S&P 500 member by its price change over twelve months, leaving out the most recent month, divided by the volatility of its daily price changes. We select the best fifth, with a 20% buffer that favours stocks already held. Each selected stock is weighted by its market value times its momentum score, with a limit of 9% per stock on the day the weights are set. Prices move the weights afterwards, and the largest position in the sample reached 13.5%. The trades are made at the end of March and September. The portfolio is long-only and fully invested, and every dollar bought or sold is charged 10 basis points.

The benchmark is the index fund (SPY). Two checks stand next to it. These are a cap-weighted portfolio of all eligible stocks, and SPMO, a real fund that tracks the same index.

**Target client.** A U.S. retail investor with a horizon of at least ten years and a very high tolerance for risk, who can hold through a fall of a third in this holding. We offer the strategy as a satellite of at most a fifth of the equity allocation, next to an index-fund core. For most clients the fund SPMO, which charges 0.13% a year, is the simpler and cheaper way to hold the rule. Holding the stocks directly suits a client who wants to see and steer every position.

**Departures from the index.** The first purchase is on 31 December 2015, because Yahoo's share counts start in October 2015. We trade at the last close of March and September, one to two weeks after the index. Market values use total shares in place of free-float shares. The portfolio holds a fifth of the stocks with data, 77 to 98, where the index holds 100. Section 4.5 of the notebook lists every departure.

**The buffer.** The methodology states the buffer in a paragraph that follows the rules for the regional indices, so we checked that it belongs to this index. The holdings that the fund reports to the U.S. Securities and Exchange Commission show it (`tools/check_buffer_rule.py`, run on 2 December 2026, and section 4.2 of the notebook).

## What the backtest shows

The sample runs from January 2016 to December 2025, which gives 120 monthly returns. All figures are after trading costs.

<!-- RESULTS:START -->
| | Average return p.a. | Volatility p.a. | Sharpe ratio | Alpha p.a. | Beta | Information ratio | Max drawdown | Value of 1 invested |
|---|---|---|---|---|---|---|---|---|
| Quantile Alpha | 17.8% | 16.3% | 0.96 | 3.5% | 0.95 | 0.38 | -23.1% | 5.15 |
| Index fund (SPY), benchmark | 14.9% | 15.1% | 0.84 | n/a | 1.00 | n/a | -23.9% | 3.94 |
| Cap-weighted universe | 15.3% | 15.1% | 0.87 | 0.3% | 1.00 | 0.68 | -23.9% | 4.08 |
<!-- RESULTS:END -->

**The strategy finished 2.9 percentage points a year ahead of the index fund.** Four reservations apply to that lead.

* **It is within the range of chance.** The alpha of 3.5% a year has a t-statistic of 1.35, and the 95% bootstrap interval for the lead runs from -2.4 to +8.5 percentage points a year.
* **Most of it was earned in 2024 and 2025.** At the end of 2023 one dollar in the strategy was worth 2% more than one dollar in the index fund, and at the end of 2025 it was worth 31% more. The strategy was ahead of the index fund in 6 of 10 calendar years.
* **It rests on size weighting, and the portfolio is concentrated.** The same selected stocks in equal weights earned 13.9% a year, 1.0 percentage points less than the index fund. The ten largest positions hold 53% of the portfolio on average, which makes it as concentrated as 26 equal positions. A single stock at the cut-off can matter. With one stock fewer or one more at every rebalance the return is 17.8% or 17.5% a year.
* **It is an in-sample result.** We chose this rule set after seeing that the index had beaten the S&P 500 over these years. In a four-factor regression the alpha falls to 1.2% a year (t = 0.65), and the loading on the momentum factor is 0.41. Past performance is not a reliable guide to future performance.

A real fund on the same index (SPMO) earned 17.9% a year over the same decade, and the backtest gives 18.0% before trading costs, with a correlation of 0.99. From January to November 2026, after the sample, the frozen rule returned 6.1%, the real fund 6.6%, and the index fund 8.3%.

One limit of the data matters more than the others. Yahoo Finance no longer carries most companies that were acquired or went bankrupt, and its share counts start in October 2015, so between 2% and 23% of the index's companies cannot be ranked. A comparison with the index fund puts the resulting overstatement of stock returns at about 0.3 percentage points a year.

## Run it

**Google Colab.** [Open the notebook in Colab](https://colab.research.google.com/github/benediktproebstl/quantile-alpha/blob/main/Financial_Modeling_Quantile_Alpha.ipynb) and choose *Runtime*, then *Run all*. No key, no data file, and no installation are needed. A full run takes about ten to twenty minutes, and most of that time goes into the Yahoo downloads. The run saved in the repository was made on 3 December 2026 outside Colab, on the data downloaded on 2 December 2026 and with the package versions of `requirements-dev.txt`. Section 12.6 of the notebook ends with a check that compares a later run with the 352 key figures of that run.

**Your own computer.**

```bash
pip install -r requirements-dev.txt
```

```bash
pytest
```

```bash
jupyter notebook Financial_Modeling_Quantile_Alpha.ipynb
```

`requirements.txt` lists what the engine and the app need, with the notebook's versions as lower bounds. Streamlit installs this file on whatever Python its servers run. `requirements-dev.txt` pins the exact versions of the saved notebook run and adds what the notebook, the tests, and the prospectus build need. It needs Python 3.11, 3.12, or 3.13.

Downloads are cached in `~/.cache/quantile_alpha` and reused until the end of the day (UTC). Set the environment variable `QA_USE_CACHE=0` to download again at once.

A FRED API key is optional. With `FRED_API_KEY` set as an environment variable or a Colab secret, the notebook uses the official FRED API. Without it, the notebook uses FRED's official key-less CSV endpoint. It prints which route it took.

## The investor prospectus

`investor_prospectus.pdf` has a cover and seven pages. It is built from what the notebook writes. These are the six figures in `outputs/prospectus/` and the table `outputs/tables/tab_prospectus_key_figures.csv`. The table holds 352 key figures, each with the notebook section or the outside source it comes from, and they cover every number the prospectus prints. The build script calculates nothing. It stops if one of 51 statements in the text no longer fits the numbers, or if a page overflows.

```bash
python prospectus/build_prospectus.py
```

The script needs Google Chrome, Chromium, or Microsoft Edge to print the PDF. The group's name, its members, the submission date, and the two links of page 7 are entered in `prospectus/details.toml`. The prospectus has the look of the app. It is set in Inter on a white page with light-grey tiles, with green for gains and orange for risk. The notebook draws the figures in Source Sans 3, and the build script sets their labels in Inter.

**Word file.** `investor_prospectus.docx` holds the same text in a plain layout of paragraphs and tables, for edits by hand. Word cannot carry the design of the PDF, so the text is kept a second time in `prospectus/word_template.html`, and the build script stops when the two templates do not show the same words on the same pages. `python prospectus/build_word.py` sets the Word file from that plain page, with the same line breaks and the same pages, in Source Serif 4 and Source Sans 3, which are embedded in the file. We compared the two after converting the Word file with LibreOffice. A number changed in the Word file must also change in the notebook.

```bash
python prospectus/build_word.py
```

**Student numbers.** This repository is public, so the notebook and the prospectus in it name the group members without their student numbers. The numbers are kept in `prospectus/details.local.toml`, which git ignores. `python tools/make_submission.py` writes the two files for Moodle, with the numbers, into `submission/`, which git ignores as well, and the Word file next to them.

## The tracker app

`tracker_app.py` is a Streamlit app around the same strategy. The user chooses what the strategy is compared with and changes an assumption. The assumptions are the trading cost, the weighting, the weight limit per stock, the number of stocks held, the rebalancing months, and the buffer rule. Every change runs `run_backtest` from `quantile_alpha/engine.py` again, which is the code exported from the notebook, so the app's figures are the notebook's. With the prospectus settings it shows 17.8% a year against 14.9% for the index fund.

The page also lets the user pick the years measured, mix the strategy with the index fund as a satellite, see the holdings at every trade date, compare holding the stocks with holding the fund, and download the monthly returns and the holdings. The page address holds the current settings, so a copied link opens the same scenario. <https://quantile-alpha.streamlit.app/?weighting=equal>, for example, opens the app with equal weights.

```bash
pip install -r requirements.txt
```

```bash
streamlit run tracker_app.py
```

**Data.** The app starts from the snapshot in `app_data/`, which `python tools/make_app_snapshot.py` wrote from the downloads of 2 December 2026. It holds the monthly returns, momentum scores, and index weights of the S&P 500 stocks, which is what a backtest reads. Daily prices and share counts are not stored. Without that folder the app retrieves everything from Yahoo Finance, FRED, and Wikipedia through the engine, which takes five to fifteen minutes at the first start.

**Deployment.** The app is deployed on Streamlit Community Cloud from the branch `main` of this repository, with `tracker_app.py` as the main file. Every push to `main` redeploys it. A FRED key is not needed.

More is in `docs/tracker_app.md`.

## What is in the repository

| Path | Content |
|---|---|
| `Financial_Modeling_Quantile_Alpha.ipynb` | The research notebook with all outputs. It is the single source of truth for the code. |
| `investor_prospectus.pdf`, `investor_prospectus.docx` | The investor prospectus, a cover and seven pages, and its text in a plain layout as a Word file. |
| `quantile_alpha/engine.py` | The calculation engine, exported from the notebook cells marked `# [engine]`. The tests and the app use it. It is never edited by hand. |
| `prospectus/` | Text and layout of the prospectus (`template.html`, `style.css`), the same text in a plain layout for the Word file (`word_template.html`, `word_style.css`), the group's details (`details.toml`), the picture of the app, and the two build scripts (`build_prospectus.py` for the PDF, `build_word.py` for the Word file). |
| `tracker_app.py`, `.streamlit/config.toml` | The Streamlit app and its theme. |
| `quantile_alpha/app_data.py`, `tools/make_app_snapshot.py`, `app_data/` | The app's data, which are the download through the engine, the part a backtest reads, and the stored snapshot. |
| `static/` | The typefaces, all under the SIL Open Font License. Inter is used by the prospectus and the app. Source Serif 4 and Source Sans 3 are used by the Word file and by the figures the notebook draws. |
| `tests/test_engine.py` | 46 tests on small made-up data sets, exported from the notebook cell marked `# [tests]`. |
| `tests/test_app_data.py`, `tests/test_tracker_app.py` | 23 tests of the app. Its data files give the same backtest as the full data, its first page shows the engine's figures, and every control runs. |
| `tools/export_engine.py` | Exports the engine and its tests again after the notebook was changed. |
| `tools/check_buffer_rule.py` | Compares the buffer rule with the holdings the fund SPMO reports to the U.S. Securities and Exchange Commission. |
| `tools/app_screenshot.py` | Takes the picture of the app that page 7 of the prospectus shows. |
| `tools/make_submission.py` | Writes the two files for Moodle, with the student numbers, into `submission/`, and the Word file of the prospectus. |
| `outputs/figures`, `outputs/tables` | Every figure (PNG, 200 dpi) and table (CSV, full precision) of the notebook. |
| `outputs/prospectus` | The six figures of the prospectus, as the notebook draws them (SVG and PNG). |
| `docs/methodology.md` | The rules and conventions on one page. |
| `docs/data_feasibility.md` | What Yahoo Finance, FRED, and Wikipedia can and cannot deliver, with the ticker mapping, the share counts, the coverage, and the estimate of the bias. |
| `docs/assignment_compliance.md` | Where each requirement of the brief is met. |
| `docs/validation_report.md` | What was tested, in which environment, and what was not tested. |
| `docs/tracker_app.md` | How the app works, how it is tested, and what it cannot do. |

## Changing the notebook

Edit the notebook, run it from top to bottom, and then export the engine and run the tests.

```bash
python tools/export_engine.py
```

```bash
pytest
```

`python tools/export_engine.py --check` tells whether the exported files still match the notebook.

## Data sources

* **Yahoo Finance** through the open-source `yfinance` package. We use daily prices and the history of shares outstanding of the index members, for renamed companies also under their former ticker symbols, and the prices of SPY, SPMO, and the S&P 500 total-return index. Returns use the adjusted close.
* **FRED** (Federal Reserve Bank of St. Louis). `DGS3MO` is the 3-month Treasury yield, which we use as the risk-free proxy. `USREC` is the NBER recession indicator, which we use in the Monte Carlo section.
* **Wikipedia**, through its API at two pinned page revisions, for the dates on which companies entered and left the S&P 500. It supplies ticker lists and no prices. Its text is licensed CC BY-SA 4.0.
* **Kenneth R. French Data Library**, for the monthly returns of the market, size, value, and momentum factors in the four-factor regression.
* **Index rules.** *S&P Momentum Indices Methodology*, S&P Dow Jones Indices, edition of November 2026. It supplies rules and no data. This project is not sponsored or endorsed by S&P Dow Jones Indices or by Invesco.

The only market data stored in this repository are in `app_data/`. They are monthly returns, momentum scores, and index weights derived from the downloads, for the app. The notebook does not read them and retrieves everything through the APIs.

## Use of generative AI

**Tools.** Claude Code (Anthropic), model Claude Fable 5.2, Codex (OpenAI), and Claude (Anthropic) on claude.ai, including model Claude Opus 5.5.

**Role.** The AI was used as an assistant. Every decision was made by the group, including the strategy, the target client, the benchmark, the cost assumption, the data sources, the index rules, and the sample.

**Purpose.** Supporting the group's work by discussing possible data sources, summarising the lecture material, assisting the group with the data pipeline and the Python code of the notebook and the app, including their automated tests, to the group's specification. Preparing a first draft of the text and layout of this prospectus, then reviewing the draft against the brief. The group brainstormed, discussed, and formulated the strategy. The group made every decision in the work listed above, including which data sources to use and how the pipeline, code and prospectus should look. The group then revised every text in its own words.

**How the output was checked.** The group ran the notebook from start to finish in Google Colab, checked the fund fees quoted, and checked the code and results itself, for example by recomputing SPY's 2022 return from adjusted prices. Further checks were carried out with the AI's assistance. These are 46 automated tests on small made-up data sets with known correct results; a second, independent calculation of the first purchase and of all returns; the comparison with the real fund; every reference checked against Crossref; and two reviews by separate AI instances asked to find errors.

The group remains responsible for the code, the strategy, and the conclusions.
