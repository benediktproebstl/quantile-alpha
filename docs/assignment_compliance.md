# Compliance matrix

Where each requirement of the brief is met. **PASS** means that the requirement is met and the evidence is named. **CONFIRMED** means that the step lies outside the saved notebook run and that we carried it out ourselves.

## Assignment brief (2270 Financial Modeling, group assignment)

| Requirement | Status | Evidence |
|---|---|---|
| Target clientele with objectives, horizon, and attitude to risk | PASS | Notebook section 0, prospectus page 1 |
| Underlying assets and why they suit those clients | PASS | Section 0, and the suitability verdict in 12.2 |
| Allocation rule with how capital is divided, how weights are set, and when holdings are rebalanced, motivated | PASS | Sections 0 and 4.1 to 4.6, the worked example in 4.7, and the economic rationale in section 0 |
| Backtest with historical data obtained through an API | PASS | Section 2. Nothing is read from files |
| Source, sample period, frequency, and data adjustments documented | PASS | Table and rules in section 2, provenance log in 11.4 |
| Portfolio returns calculated from the stated holdings and rule | PASS | Sections 4 and 5, and the recalculations without the engine in 11.2 |
| Decisions use only information available at the time | PASS, with stated exceptions for share counts | Timing table in 4.4, look-ahead test in 11.1, and the timing checks and the rebuild of every share count in 11.2. The exceptions are stated in section 2. The unit of a count near a stock split is read with the help of the stock's other counts, the count before Yahoo's gap is left out, and a stock's first count is carried back up to 120 days (variants in 8.1) |
| Cumulative performance against at least one benchmark, both starting at 1 | PASS | Figure in 6.1 with the index fund (SPY) and the cap-weighted universe |
| Annualised average return, volatility, Sharpe ratio, alpha, information ratio, and beta (not annualised) | PASS | Table in 6.2, the same measures in plain pandas in 6.2, and the formula tests in 11.1 |
| Calculation assumptions stated | PASS | Section 4.8 |
| Every reported measure interpreted, with its meaning for the target client | PASS | Text after each table in sections 6 to 10, and 12.2 |
| Implementation with rebalancing and transaction costs | PASS | Sections 4.6, 6.4, 8.1, 8.2, and 9.2 |
| Risks and limitations with concentration, look-ahead bias, and survivorship bias | PASS | Sections 3.3, 5.2, 6.4, 8.3, 9.1, 9.3, and 12.3 |
| Start and end dates set explicitly in the code | PASS | `Config` in section 1 |
| Notebook reproduces every number, table, and figure | PASS | The notebook writes all figures and tables to `outputs/` (19 figures, 53 tables, and the six figures of the prospectus). Section 12.6 compares a run with the 352 key figures printed in the prospectus and in the notebook's texts |
| Notebook runs start to finish in a fresh Google Colab session | CONFIRMED | We ran the notebook from start to finish in Google Colab. The run saved in the repository was made outside Colab with the same package versions (`requirements-dev.txt`), as `validation_report.md` records |
| Setup instructions, data through an API, and no separate data files | PASS | Section 1 |
| Generative-AI use disclosed with tools, purpose, and how outputs were checked | PASS | Section 12.5 of the notebook, page 7 of the prospectus, and the README hold the same text. It names the tools, their role and purpose, and how the output was checked |
| Moodle group name and all members named | PASS | Group BC and its 6 members stand at the top of the notebook and on the cover of the prospectus. Student numbers appear only in the copies for Moodle (`tools/make_submission.py`) and stay out of this public repository |
| Prospectus as a PDF with at most 7 content pages plus an optional cover, with references and app evidence inside | PASS | `investor_prospectus.pdf` has a cover and 7 content pages. The build script counts them and stops if a page overflows. The references, the AI disclosure, and the picture and links of the app are on page 7 |
| Prospectus in which every number, table, and figure is reproduced by the notebook | PASS | Notebook section 12.6 writes the six figures and `tab_prospectus_key_figures.csv` with 352 key figures and their sources. `prospectus/build_prospectus.py` prints them and calculates nothing. Figures quoted from other sources are listed with their source in section 12.6. The picture of the app is the one exhibit that does not come from the notebook |
| Two files, under 50 MB in total | PASS | Notebook 2.9 MB, prospectus 0.4 MB |
| Optional app that lets the user change a meaningful assumption and see performance and the benchmark comparison, with calculations consistent with the notebook | PASS | `tracker_app.py` offers six assumptions and three comparisons. Every change calls the notebook's `run_backtest`, and `tests/test_tracker_app.py` compares its figures with the engine's |
| Optional app deployed on Streamlit, source on GitHub, and both URLs in prospectus and notebook | PASS | Source, dependencies (`requirements.txt`), and run instructions (`README.md`) are in the repository. The app is deployed at <https://quantile-alpha.streamlit.app> (`validation_report.md`, section 10) |

Lecture 5 adds one expectation that is not in the brief. The Monte Carlo section must state and justify its simulation design, which is an independent coin flip or a Markov chain. PASS. Notebook section 10 states nine design decisions with reasons, runs both designs, and shows how the choice changes the risk figures.

## Good practice beyond the brief

| Item | Status | Where |
|---|---|---|
| No invented approval or verification | PASS | `validation_report.md` names what was tested and what was not. The use of generative AI is disclosed in notebook 12.5 and on page 7 of the prospectus |
| Economic motivation with verified references | PASS | Section 0, references in 12.4 |
| Historical constituents at each reference date, ticker mappings, reused tickers, and share classes | PASS | Section 3, `data_feasibility.md` |
| Data-quality gates, with failures reported | PASS | Section 3.4, and `data_feasibility.md`, section 7 |
| Yahoo retrieval with explicit `auto_adjust`, an end-date check, month-ends on the final session, no forward fill, and no winsorising of returns | PASS | Sections 2 and 3, tests |
| Exact self-financing costs, both turnover definitions, gross returns as a separate run, and a net asset value that starts at 1 | PASS | Section 4.6, tests |
| Checks against real funds (SPY for the universe, SPMO for the strategy) | PASS | Section 5.2 |
| Quintile portfolios, Q5 minus Q1, stock-level regressions, and rank correlations | PASS | Section 7 |
| One-at-a-time sensitivities, break-even cost, rank migration, rolling measures, block bootstrap, and random-portfolio baseline | PASS | Sections 8.1 to 8.7 |
| The months after the sample and a four-factor regression | PASS | Sections 8.8 and 8.9 |
| Statement that the result is in-sample | PASS | Sections 2, 8, 9.3, and 12.3, and prospectus pages 2 and 7 |
| Sector exposure with today's labels, clearly restricted | PASS | Section 9.1 |
| Risk and bias audit, a retail example with USD 100,000, and the size of the satellite | PASS | Sections 9.2 and 9.3 |
| Central configuration, calculation separate from plotting, and a reusable backtest function for the app | PASS | `Config`, the engine cells, `run_backtest`, and `tracker_app.md` |
| Automated tests, including one that rewrites future data | PASS | 46 tests of the engine and 23 tests of the app |
