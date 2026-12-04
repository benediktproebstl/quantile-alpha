# Validation report

Status of every verification step for the notebook run of 3 December 2026, which uses the data downloaded on 2 December 2026. **PASS** means that the step was executed and passed, with the evidence named. **NOT TESTED** means that it was not executed. Nothing is marked as passed on assumption.

## 1. Automated tests (synthetic data)

`pytest` in the repository root runs 69 tests. These are the 46 tests of the engine, which also run inside the notebook (section 11.1), and 23 tests of the app. All runs below were made on 3 December 2026 with the code as submitted.

| Environment | Result |
|---|---|
| Python 3.13.18 with the versions of `requirements-dev.txt` (pandas 2.2.3, numpy 2.4.6, scipy 1.16.3, statsmodels 0.15.0, yfinance 0.2.66) | 69 passed |
| Python 3.11.18 with the same versions | 69 passed |
| Python 3.13.18 with the newest versions, as `requirements.txt` installs them (pandas 3.1.2, numpy 2.5.5, scipy 1.18.1, yfinance 1.8.0) | 69 passed |
| Python 3.12.3 with the same newest versions | 69 passed |

What the tests of the engine cover:

| Area | Tests |
|---|---|
| Dates | trade month, reference month, and measurement months match the example in S&P's methodology |
| Momentum value and volatility | twelve months without the most recent one; nine months when there is no earlier price; later prices do not enter; volatility from daily price changes |
| Momentum score | z-score, cap at ±3, score formula, the variant without risk adjustment |
| Selection | best fifth; the buffer rule with and without holdings, across three rebalances, favouring only stocks actually held; quintiles with equal counts and alphabetical tie-break |
| Weights | market value × score; the 9% limit and the limit of three times the market-value weight; redistribution of excess weight; the second reading of the limit; drift from the reference date to the trade date; a stock that left the index is not bought |
| Share counts | counts follow the ticker a company had at the time, and another company's counts under the same ticker are dropped; real splits told apart from spin-off factors; conversion to today's units, including a split after the sample; unit errors near a split repaired; market value before and after a spin-off equals shares times the quoted price; the count before Yahoo's gap is left out, a stock's own gap is kept; a change needs a second count, and a longer history never alters an earlier decision; latest accepted count, its age, carrying back only within the limit |
| Membership | replay of the change log; no member before its effective date; unmatched entries are reported; two companies that shared a ticker |
| Month-end prices | final scheduled session; no forward fill; stale valuation flagged; an unfinished last month is no month-end |
| Universe | membership dates, listing history, trading days, share count, no price on the reference date; a member whose earlier Yahoo history is another company's; prices from before regular trading starts do not count for the signal, a single day without volume does |
| Costs | exact self-financing solution; cost equals rate times dollars traded; nothing charged twice; zero when already on target |
| Accounting | NAV starts at 1 before costs; costs hit the following month; weights drift; no trading between scheduled dates; returns compound to NAV; turnover per year |
| Delisting | terminal return from the last quote; proceeds become cash, earn the risk-free rate, and are reinvested; an unexplained missing return stops the run |
| Risk-free rate | only yields published before the trade date; annual percent to monthly decimal; a stale yield is not carried forward |
| Price adjustments | a spin-off that Yahoo counts twice is repaired; a real split with a real distribution is left alone; later splits are undone to recover the price actually quoted; a restatement without a listed factor is added by hand |
| Measures | every formula against a hand calculation; alpha doubles with leverage, the Sharpe ratio does not; beta not annualised; undefined ratios are missing, never zero; drawdown measured from the initial value; the mix of the strategy with the index fund |
| Look-ahead | rewriting all prices and all share counts after a cut-off leaves every earlier score, share count, weight, and portfolio value unchanged |
| Backtest function | aligned series, variants, gross run equals a zero-cost run |
| Break-even cost | the reported cost is a root of the net advantage, tested on a case with a crossing and on one without |
| Rank migration, regressions | counts, known relations recovered; the HAC t-statistic against a Newey–West calculation by hand |
| Bootstrap, random portfolios | reproducibility; months stay in order inside a block; random portfolios hold eligible, buyable stocks within the weight limit, as many as the strategy, and their returns are before costs |
| Monte Carlo | transition matrix; the Markov chain reproduces recession length, the coin flip does not; wealth follows the market model |
| Sector weights, retail example | weights add up; positions smaller than one share |

## 2. Checks on the real backtest (notebook section 11.2)

23 of 23 checks pass. They include the following. The momentum value and volatility of the first purchase are recomputed from the daily closes. The selection and weights of the first purchase are recomputed without the engine's functions. The gross returns of the strategy and of the universe are recomputed from the target weights without the accounting engine, with a largest difference below 1e-12. The NAV identities hold. No weight is above either limit on a reference date. The cost equals 10 basis points times the dollars traded at every rebalance. Trades happen only on scheduled dates, and every input is dated before the trade. Only index members are ranked and bought. Every share count used is rebuilt from the counts reported by the reference date (9,367 stock-dates), where carried-back first counts are flagged and excluded. No held position was delisted or valued at a stale price. The cap-weighted universe and the strategy move with the two real funds.

Section 6.2 of the notebook also recomputes the six required measures in plain pandas from the saved monthly returns, without the engine.

## 3. Notebook execution

| Run | Result |
|---|---|
| The saved run of 3 December 2026. Fresh kernel, Python 3.13.18 with the versions of `requirements-dev.txt`, and the downloads the notebook made on 2 December 2026 between 11:38 and 12:21 UTC | PASS. 107 cells, 58 of them code, 0 errors. 46 of 46 tests, 23 of 23 checks, and 352 of 352 key figures as printed |
| The same downloads with Python 3.11.18 and the same package versions | PASS. 0 errors, and all 352 key figures are the same |
| The same downloads with the newest package versions (Python 3.13.18, pandas 3.1.2, numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, yfinance 1.8.0) | PASS. 0 errors, and all 352 key figures are the same |
| Inside Google Colab | CONFIRMED. We ran the notebook from start to finish in Google Colab. The saved run was made outside Colab, as the notebook states in section 11.4. Section 12.6 compares any later run with the 352 printed figures, so a run in Colab shows at its end whether it reproduces them |
| The earlier run of 25 November 2026, with live downloads of that day | Between the runs of 25 November and 2 December 2026 the six performance measures changed by less than 0.001 |

`python tools/export_engine.py --check` confirms that `quantile_alpha/engine.py` and `tests/test_engine.py` are identical to the notebook's engine and test cells.

## 4. App entry point

`prepare_data` followed by `run_backtest` reproduces the notebook's monthly returns and the six required measures exactly (notebook section 11.3). PASS.

## 5. Data quality gates and checks against real funds

`data_feasibility.md`, sections 7 and 8, holds the details. 6 gates pass. 3 fail, which are the coverage and the share counts at the first purchase, and the deviation is documented. The cap-weighted universe has a correlation of 0.9994 with the index fund (SPY). The strategy before costs has a correlation of 0.986 with the fund SPMO and differs from it by +0.15 percentage points a year.

## 6. Index rules and figures quoted from other sources

We read the construction rules from S&P Dow Jones Indices' *S&P Momentum Indices Methodology*, edition of November 2026. The parts used are the constituent selection, the constituent weightings, the rebalancing, appendices A and B, and the list of methodology changes. According to that list the rules for the S&P 500 Momentum index did not change during the sample. One change took effect in September 2015 (the treatment of spin-offs) and one in September 2026 (the 9% limit now applies to the company where it applied to each share class before, and the notebook applies it per company throughout). One rule can be read in two ways, which is the second weight limit, and both readings are run (notebook sections 4.3 and 8.1).

**The buffer rule.** In the edition of November 2026 (page 7) the paragraph on the 20% buffer follows the rules for the regional indices. `tools/check_buffer_rule.py`, run on 2 December 2026, compares the rule with the holdings that the fund SPMO reports to the U.S. Securities and Exchange Commission. Over the twelve rebalances from March 2020 to September 2025 the fund kept 44 of the 62 stocks it already held that we rank between 1.0 and 1.2 times the target number, and it added 16 of the 160 it did not hold. The buffer rule reproduces 94.0% of the fund's 1,131 holdings from our ranking, and a plain best fifth 92.0%.

**Quoted figures.** Twelve figures in the prospectus come from other sources. Section 12.6 of the notebook lists each with its source, the place in the source, and a link. They were read at these sources on 2 December 2026. S&P's announcement of 7 May 2026 on the weight limit, which the prospectus cites on page 2, was read on 3 December 2026. The fund fees are 0.13% for SPMO (Invesco, summary prospectus of 19 December 2025) and 0.0945% for SPY (State Street, fund page). S&P's long-run figures of the index come from *Momentum: A Practitioner's Guide* (Exhibit 2), the sector weight after the rebalance of September 2026 from S&P's article of 2 October 2026, and the trading-cost figures from Frazzini, Israel, and Moskowitz (2018).

## 7. References

The 22 journal articles, working papers, and books with a Crossref record in section 12.4 of the notebook were compared with the Crossref database (authors, title, journal, volume, issue, pages, and DOI), most of them on 24 November 2026 and those added later on 2 December 2026. Grinold and Kahn (2000) is not listed in Crossref and was checked in the Open Library catalogue. PASS.

Two references considered during drafting had no Crossref record and were not used. These are Grinblatt, Titman, and Wermers (1995, *American Economic Review*) and Politis and Romano (1992, a book chapter on the circular bootstrap).

A Crossref check confirms that a paper exists and is cited correctly. It does not confirm that every sentence about a paper in the notebook is a fair summary.

## 8. Figures

All 19 figures of the notebook and the six figures of the prospectus were rendered and looked at. The series colours (blue, teal, orange) and the five-step blue ramp for the quintiles passed an automated colour-blind separation check. The teal series is below a contrast of 3:1 on white and is therefore always labelled directly.

## 9. Two reviews by separate AI instances

On 24 November 2026 the engine, the tests, and the executed notebook were given to a second instance of the AI assistant, the same model started without the author's reasoning, with the task of finding errors. This is no review by a person. Our own checks are named in section 12.5 of the notebook and on page 7 of the prospectus.

**Examined and found correct.** The momentum inputs, the classification of the universe and the formation tables (rebuilt as of each date and found identical), the market values of the largest companies, the accounting engine (simulation, rebalance solution, turnover), the performance statistics, the market model, the block bootstrap, the break-even cost, the rank migration, the stock-level tests, the Monte Carlo functions, the risk-free rate, and the timing of index membership.

**Findings and what was done about each.**

| Finding of the review | Action |
|---|---|
| For seven companies the share counts under a ticker belonged to an earlier user of that ticker | The cause was found. Yahoo files counts under the ticker of the time. Counts are now read under former tickers (46 renamed companies, 50 former symbols), which also brought back companies that had no share count for years. |
| The last count before Yahoo's gap of 2017 and 2018 carries a later value for many stocks | Left out by rule. The evidence is shown in the notebook, section 3.2. |
| Spin-off factors were applied to share counts older than the spin-off | The factors are now undone on the price side. A test values month-ends before and after a spin-off. |
| Old and one-off wrong counts passed the 180-day median then in use | Replaced by the latest count, with a second count required for a change above 25%. The age of the counts is reported per rebalance. |
| The unit of a count near a split is chosen with the help of later counts, which was not stated | Stated, together with the two other places where later information enters (notebook, section 2). |
| Prices and the list of later splits could come from different days when the cache was reused | Both are taken in one download, and the cache is stamped with the day. |
| The random-portfolio comparison was made after costs, although random portfolios trade more | Now made before costs. |
| Departures from the index rules that were not listed, which were the number of holdings, the population of the z-scores, the counting of trading days, and the buffer rule applied to selected stocks where it should apply to held stocks | Listed in the notebook, section 4.5. The buffer rule now uses the stocks held, trading days are counted by volume, and a variant with 100 holdings was added. |
| Sentences that said more than the numbers showed | Reworded, or generated from the computed figures. |
| Tests that were too weak. The look-ahead test rewrote prices only, the synthetic market had one share count per stock, and little covered random portfolios, the bootstrap, and the HAC t-statistic | 45 tests where there had been 38. The look-ahead test now also rewrites share counts. |

**Effect on the results.** The reviewer measured that the share-count errors it had identified moved the strategy's return by less than 0.01 percentage points a year. Reading counts under former tickers changed more, because companies that had been missing came back. The stocks that can be ranked at the first purchase rose from 364 to 386. The cap-weighted universe followed the index fund more closely, with a tracking error of 0.52% a year where it had been 0.66% and a correlation of 0.9994 where it had been 0.9990. The strategy's net return became 17.96% a year where it had been 17.73%, and its alpha 3.58% (t = 1.39) where it had been 3.31% (t = 1.28). The conclusions were unchanged. The lead over the index fund is not statistically significant, most of it was earned in 2024 and 2025, and it depends on a few very large companies.

**Second review.** The corrected code was then given to a further instance with the same task. It reproduced the result independently, rebuilt every share count used from the counts dated up to each reference date in code of its own (9,414 stock-dates, no difference), examined every entry of the ticker table and the 150 largest companies at four dates, and ran the tests against 29 copies of the engine, each with one planted bug.

| Finding of the second review | Action |
|---|---|
| Johnson Controls was ranked before September 2016 on prices that are Tyco's, because Yahoo shows Tyco's history under `JCI` before the two merged | Not ranked before that date (`FOREIGN_PRICES_BEFORE`). |
| Yahoo restates Howmet's prices before April 2020 without listing a factor, and its market value was about 23% too low | The factor is entered by hand, with the evidence from Yahoo's dividend history (`UNLISTED_PRICE_FACTORS`). |
| Counting only days with trading volume excluded Crown Castle at one rebalance because of a single faulty row in Yahoo's data, and still let thinly traded pre-listing prices of Amcor count | Replaced by a first day of regular trading for each stock. |
| A former symbol's own series kept counts that belong to the renamed company | Removed from it. |
| 12 of the 29 planted bugs were not caught by the tests | Tests extended to 46. All 27 planted bugs that still apply to the code are caught now, and two concerned code that was replaced. |
| Texts. The 25% band of rule 5 is a factor of 1.25, rule 4 also affects the August 2017 reference date, one change of ticker (Under Armour) was explained wrongly, and "the cleaning rules do not drive the result" rested on variants that left out the ticker table | Reworded, and a variant without the ticker table was added. |
| The dating of Yahoo's very first counts cannot be verified, because four of the five that can be tested are in post-split units | Stated in the notebook, sections 2 and 3.2. The quality gate now says "dated" where it said "reported". |
| Wrong counts that Yahoo repeats pass the second-count rule (Host Hotels 2024, UDR 2022 to 2023, Charter 2017 to 2018), and the counts for Interactive Brokers and Blackstone cover more than the listed class | Left as they are and stated as limits of the data (`data_feasibility.md`, section 5). The reviewer put the effect of correcting them, together with the Johnson Controls and Howmet cases and the rule interactions it found, at under 0.02 percentage points a year. |

**Effect on the results.** The reviewer measured the three stated uses of later information (notebook, section 2) at 0.07 percentage points a year together. One of its corrections changed the result visibly, and by chance. Amcor can no longer be ranked in March 2020, so one stock fewer is eligible, the strategy holds 90 stocks at that rebalance where it had held 91, and the stock that drops out is Nvidia, which doubled over the following six months. The strategy's net return is therefore 17.80% a year where it had been 17.96%, and its alpha 3.46% (t = 1.35). The notebook shows this sensitivity directly. With one stock fewer or one more at every rebalance the return is 17.76% or 17.50% (section 8.1).

**Not reviewed again.** The corrections made after the second review and the additions of 2 and 3 December 2026 were tested (section 1) and compared with the run before them, but they were not given to a third review of this kind.

## 10. Prospectus and tracker app

**Prospectus.** `python prospectus/build_prospectus.py` was run on the outputs of the saved notebook run. The script

* prints key figures from `outputs/tables/tab_prospectus_key_figures.csv`, which holds 352 of them, and calculates none itself,
* checks 51 statements of the text against those figures, for example "the strategy returned more than the index fund", "alpha is positive but not statistically significant", and "equal weights trail the index fund", and stops if one no longer holds,
* asks the browser, page by page, whether the content fits, and stops if a page overflows,
* counts the pages of the PDF, which are a cover and 7 content pages.

Every page was then looked at as an image. The PDF is A4, its text can be selected, and the typeface Inter is embedded. Read with the library `pypdf`, its text layer holds the numbers, minus signs, and brackets of every table, and the page titles read with their spaces. The PDF is 0.4 MB.

The PDF has the design of the app (`prospectus/template.html`). Its text is that of the plain page (`prospectus/word_template.html`), which was the prospectus until the evening of 3 December 2026. The build script compares the two pages and stops when they do not show the same words on the same pages. The text layers of the two PDFs hold the same 4,911 words, page by page.

On 4 December 2026 the group rewrote the paragraph on the purpose of the AI use. The same text stands on page 7 of the prospectus, in section 12.5 of the notebook, and in the README. In the notebook only this text cell changed, so the notebook was not run again and its outputs are those of the run of 3 December 2026. Compared with the PDF of 3 December 2026, the cover and pages 1 to 6 are the same, pixel for pixel. On page 7 the paragraph is longer and runs over into the right column, where the rest of the disclosure follows it, and the references stand one line lower. No word above the disclosure moved.

**Word file.** `python prospectus/build_word.py` sets the plain page as a Word file (`investor_prospectus.docx`). The Word file has the text of the prospectus and not its design. We converted the file to PDF with LibreOffice 24.2 and compared the result with a PDF of the plain page. It has the same cover and 7 pages. Outside the charts, all 705 lines of text break at the same word, and each line stands within about 1 point of its place on the plain page, where the browser sets text on a grid of 0.75 points (the one superscript, on page 3, stands 1.8 points higher). The rules, boxes, and pictures stand within half a point. In the Word file the charts are pictures, so their labels are no text. Word is told to break a line by hand in 12 places, where it could otherwise move a word to the other line. The comparison was made with LibreOffice. The file was not opened in Microsoft Word.

**App.**

| Check | Result |
|---|---|
| A backtest on the app's data files gives the same monthly returns as a backtest on the full data | PASS. Largest difference 4.4e-16 (`tools/make_app_snapshot.py`) |
| The same on a synthetic market, including a round trip through the files and every assumption the app changes | PASS (`tests/test_app_data.py`) |
| The first page shows the engine's figures. Every control reruns the engine, for all three comparisons and all four periods. An impossible combination is explained, the reset restores the prospectus settings, and a change of the comparison after the reset works. The years measured, the satellite mix, and the scenario links give the engine's figures | PASS (`tests/test_tracker_app.py`, run without a browser) |
| With the prospectus settings the app shows the figures of the saved notebook run | PASS. 17.80% a year is stored with the data, and the notebook gives 17.80% |
| The route without a snapshot, which downloads through the engine | PASS on the downloads of the saved notebook run. The first page shows the same value of USD 10,000 as with the snapshot |
| The tests of the app in the four environments of section 1 | PASS |
| The app in a browser on a local server, with the layout, typeface, colours, charts, and the scenario link with equal weights | Looked at on 3 December 2026. The picture on page 7 of the prospectus was taken there with `tools/app_screenshot.py` |
| A new commit that reaches a server already running, tried on a local server on 3 December 2026 | PASS. Streamlit's server keeps the engine it has imported when a commit arrives while no visitor is connected. After the first push of 3 December the deployed app stopped with an import error. The new app file asked the engine of the previous commit for a function that engine did not have. `tracker_app.py` now notes on every run when the files of the engine and of the snapshot were last written, and it imports the engine again and empties its caches when that time has changed. With this check the next visitor after the commit sees the new page. After a further change to the engine and to the snapshot the next visitor sees both, whether or not another visitor is connected at that moment. With the app file of the commit before, the same steps end in the import error |
| The deployed app, <https://quantile-alpha.streamlit.app>, opened in a headless browser on 3 December 2026 after the final code of the app was pushed | PASS. The first page shows the figures of the notebook (USD 51,451 against USD 39,426 for the index fund, 17.8% a year, Sharpe ratio 0.96) and the labels Index fund (SPY) and Momentum fund (SPMO). The link with equal weights opens that scenario and shows 13.9% a year, as in the notebook's sensitivity table. The sequence of an impossible combination, the reset, and a change of the comparison to the momentum fund ends without an error. The page holds no link to the repository |

## 11. Not tested

| Item | Why | How it can be tested |
|---|---|---|
| Official FRED API route with a key | The saved run used the route without a key | With a `FRED_API_KEY` secret in Colab or in the environment, the notebook prints the route it used |
| Free-float weights | No data source | Compare the strategy's largest weights at one rebalance with the fund's published holdings of that date |
| Yahoo's share counts company by company | Checked in aggregate, for the largest companies, and for the renamed companies only | Compare the market values in `outputs/tables/tab_holdings.csv` for one rebalance with the companies' reported share counts |
| The app's download route on Streamlit's servers | Tested on a local computer only, and Yahoo may limit requests from shared servers | Delete `app_data/` in a test deployment and watch the first start |
| The prospectus on paper | Checked as page images and through its text layer | Print one page |
| The Word file in Microsoft Word | Converted and compared with LibreOffice only | Open it in Word and check that it has a cover and seven pages and the same line breaks as the plain page (`prospectus/build/investor_prospectus_word.html`) |
| Wikipedia's change log against an independent membership source | It would need a further data source | Compare a few past quarter-ends with S&P's own announcements |
