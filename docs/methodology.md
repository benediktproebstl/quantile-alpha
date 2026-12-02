# Methodology on one page

This page summarises the rules and conventions behind the prospectus. The notebook (sections 0, 2 to 4, and 8 to 10) holds the full description. The construction rules are those of the S&P 500 Momentum index (*S&P Momentum Indices Methodology*, S&P Dow Jones Indices, edition of November 2026).

## Target client

The strategy is meant for a U.S. retail investor in USD with a horizon of at least ten years and a very high tolerance for risk, who can hold through a fall of a third in this holding. We offer it as a satellite of at most a fifth of the equity allocation, next to an index-fund core. For most clients the fund on the same index, SPMO, is the simpler and cheaper way to hold the rule. Holding the stocks directly suits a client who wants to see and steer every position.

## Universe

* The universe is the S&P 500 members on each reference date. We reconstruct them by replaying the index change log backwards from today's constituents, and we keep one share class per issuer.
* A stock is eligible if it is a member on the reference date and has a price on that date, a momentum value, at least 150 trading days in the measurement period, and a share count. A stock's price history starts on its first day of regular trading, which is the first day from which Yahoo reports trading volume on each of the next sixty trading days.
* Companies whose history Yahoo no longer carries cannot be included, which is the survivorship limitation. A member whose history on Yahoo is another company's for part of the time (Johnson Controls before September 2016) is not ranked then.

## Momentum score

The reference date is the last trading day of February and August.

1. The momentum value is P(m−1) / P(m−13) − 1, with *m* the reference month and *P* the month-end closing price without dividends. It covers twelve months and leaves out the most recent one. If there is no price thirteen months back, it covers nine months.
2. The momentum value is divided by the standard deviation of the stock's daily price changes over the same period.
3. The result is turned into a z-score across all eligible stocks, capped at ±3.
4. The momentum score is 1 + z if z > 0, and 1 / (1 − z) if z < 0.

## Selection

* We select the best fifth of the eligible stocks by z-score. Ties are broken by the uncapped risk-adjusted value, then alphabetically. The number held is the number of eligible stocks divided by five, rounded, so one eligible stock more or fewer can change it by one.
* The 20% buffer rule applies, with N the number of stocks to hold. The best 0.8 × N are selected. Stocks already held that rank within the best 1.2 × N are kept until N is reached. Remaining places go to the best stocks not yet selected.
* We checked that the buffer belongs to this index. In the methodology of November 2026 (page 7) its paragraph follows the rules for the regional indices, so it can be read as applying to them alone. The holdings that the fund SPMO reports to the U.S. Securities and Exchange Commission show the buffer at work (`tools/check_buffer_rule.py`, notebook section 4.2, decision D1 in `decision_log.md`).
* The quintiles Q1 to Q5, with Q5 the highest scores, are used for analysis only and have no buffer.

## Weights

* The raw weight is proportional to market capitalisation times momentum score, at the reference date.
* Two limits apply on the reference date. A stock gets at most 9%, and at most three times its market-value weight among the selected stocks. Weight above a limit is passed on to the other stocks in proportion to their raw weights.
* The weights drift with prices from the reference date to the trade date, so a weight can already be above 9% when it is bought. In the sample the largest position reached 13.5%.
* Market capitalisation is Yahoo's share count times the price quoted that day. Six rules turn the share counts into market values (notebook, section 2).
  1. Counts are read under the ticker the company had at the time. `TICKER_HISTORY` lists the former symbols of renamed companies.
  2. Counts are converted to today's split units. Spin-off factors, which Yahoo also applies to past prices, are undone on the price side.
  3. Near a real stock split the unit closest to the stock's other counts is used.
  4. The last count before Yahoo's general gap of August 2017 to November 2018 is left out.
  5. A count more than a factor of 1.25 away from the last accepted one is used only when the next count agrees with it.
  6. The count at a month-end is the latest accepted one. A stock's first count is carried back at most 120 days and flagged.

## Timing

The reference date is the last session of February and August. The trade is at the closing price of the last session of March and September, and the first return is that of the month after the trade. The first purchase is on 31 December 2015, with 30 November 2015 as reference date. A stock that has left the index or has no price by the trade date is not bought. Membership changes count from their effective date.

## Portfolio accounting

* The portfolio is long-only and fully invested, and it holds fractional shares.
* Nothing is traded between rebalance dates, so the dollar holdings drift with prices.
* The trading cost is c = 10 basis points per dollar bought or sold, paid from the portfolio, so that V* = V − c Σ |wᵢ V* − Hᵢ|.
* The net asset value starts at 1 before the cost of the first purchase. The cost of a trade lowers the following month's return.
* Gross returns come from a separate run with c = 0.
* Turnover, cost, and orders per year are the average per scheduled rebalance times the scheduled rebalances per year. The first purchase is shown separately.
* A delisted holding is valued at its last quote, and the proceeds are held in cash at the risk-free proxy until the next rebalance.
* Returns use Yahoo's adjusted close, with one correction. On a day where Yahoo records a spin-off both as a split factor and as a dividend, the close return is used if it is nearer to the market's return than the adjusted return.

## Where the backtest departs from the index

The prospectus names four departures. The first purchase is on 31 December 2015, because Yahoo's share counts start in October 2015. Trades are at the last close of March and September, where the index rebalances after the third Friday. Market values use total shares per company, where the index uses free-float shares per share class. The portfolio holds one fifth of the eligible stocks, 77 to 98, where the index holds one fifth of its whole universe, which is 100 stocks.

Further departures follow from these or from the data. Only companies that Yahoo still carries can be ranked, z-scores are computed across the eligible stocks, the buffer rule favours the stocks actually held, a stock that leaves the S&P 500 is held until the next rebalance, and every trade costs 10 basis points. The notebook lists all departures in section 4.5 and measures their effect against the real fund on the index (SPMO) in section 5.2.

## Benchmark and checks

* The benchmark is the index fund (SPY), bought once with the cost of 10 basis points and held. Alpha, beta, the information ratio, and the tracking error are measured against it.
* The cap-weighted universe holds all eligible stocks by market value, on the same schedule and with the same costs.
* SPMO (Invesco S&P 500 Momentum ETF) is the real fund against which we check the backtest.

## Performance measures

All measures use monthly simple net returns in decimals and sample standard deviations. We use simple returns because a portfolio's return is the weighted sum of its holdings' simple returns.

| Measure | Formula |
|---|---|
| Average return p.a. | 12 × mean(r) |
| Volatility p.a. | √12 × SD(r) |
| Sharpe ratio | √12 × mean(r − RF) / SD(r − RF) |
| Alpha, beta | OLS of r − RF on r_SPY − RF with intercept, alpha × 12, beta not annualised, Newey–West standard errors |
| Information ratio | 12 × mean(r − r_SPY) / (√12 × SD(r − r_SPY)) |
| Appraisal ratio | alpha p.a. / (√12 × SD of the regression residual) |
| CAGR | (final NAV / initial NAV)^(12/N) − 1 |
| Maximum drawdown | lowest value of NAV / running peak − 1, with the peak including the initial value |
| Risk-free rate | RF(m) = (1 + y/100)^(1/12) − 1, with y the last DGS3MO value published before the trade date |

## Statistical tests

* For Q5 minus Q1 we report the mean of the monthly difference with a Newey–West t-statistic.
* At stock level we run, every month, a regression of the next month's return on the standardised risk-adjusted momentum and the Spearman rank correlation, and we average both over the months (Fama–MacBeth).
* The block bootstrap is circular, with 6-month blocks, 2,000 resamples, seed 2270, and percentile intervals. All series are resampled with the same months.
* The random-portfolio baseline draws 1,000 portfolios with the strategy's calendar, number of positions, and weight limits. Stocks are drawn at random and weighted by market value. The comparison with the strategy is before costs, because random portfolios trade more.
* The four-factor regression sets the strategy's return above Treasury bills against the market, size, value, and momentum factors of the Kenneth R. French Data Library, with Newey–West standard errors (notebook section 8.9).

## Satellite mix and the months after the sample

* The satellite mix holds a stated share in Quantile Alpha and the rest in the index fund. The two are set back to these weights at every month-end, and no trading cost is charged for that (notebook section 9.2).
* The sample ends in December 2025. We run the frozen rule from January to November 2026 with the same engine and settings and report the result as a cumulative return after the sample (notebook section 8.8). We chose the rule set in November 2026, so these months are no test on unseen data.

## Monte Carlo

* The economy has two states, expansion and recession (FRED `USREC`), and moves between them every month as a **Markov chain** with transition probabilities from 1947 to 2025. An independent coin flip with the same recession share is run for comparison.
* The market excess return in each state is resampled from the actual months of the S&P 500 total-return index in that state, 1988 to 2025.
* The strategy return is the risk-free rate plus alpha plus beta times the market excess return plus a resampled regression residual. Alpha is set at its historical estimate and at zero.
* The simulation runs 10,000 paths of 120 months for USD 100,000, with seed 2270.
