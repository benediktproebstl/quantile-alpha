"""Check that the S&P 500 Momentum index applies the 20% buffer rule, against the holdings of the fund that tracks it.

    python tools/check_buffer_rule.py

The methodology states the buffer in its section "Constituent Selection" (S&P Dow Jones Indices, 2026a, page 7), in a
paragraph that follows the rules for the regional indices, so the text alone can be read in two ways. This script
settles the question with public data that are independent of our backtest:

* the fund SPMO reports its holdings to the U.S. Securities and Exchange Commission every quarter (form N-PORT).
  The reports for the end of February and August show the index before a rebalance, and those for the end of May
  and November show it after;
* the app snapshot (app_data/) holds our own ranking of every eligible stock on each reference date.

Under a plain "best fifth" rule a stock's place in the ranking decides alone whether it is in the index. Under the
buffer rule a stock that is already held stays while it ranks within 1.2 times the target number, and a stock that is
not held enters only from the top 0.8 times, or when places are left. The script counts, for the stocks between 0.8
and 1.2 times the target number, how many of those already held were kept and how many of the others were added.

The script calculates nothing that the notebook or the prospectus use. It needs internet access to www.sec.gov. The
SEC asks for a contact in the User-Agent of automated requests, so set the environment variable SEC_USER_AGENT to
your name and e-mail address. The downloaded reports are kept in a temporary folder and are not part of the repository.
"""
import difflib
import os
import re
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quantile_alpha import app_data            # noqa: E402
from quantile_alpha.engine import P, select_with_buffer   # noqa: E402

SERIES = "S000050154"                          # Invesco S&P 500 Momentum ETF (SPMO) in the SEC's records
LISTING = f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={SERIES}&type=NPORT-P&dateb=&owner=include&count=40&output=atom"
HEADERS = {"User-Agent": os.environ.get("SEC_USER_AGENT", "quantile-alpha course project (set SEC_USER_AGENT to a contact address)")}
CACHE = Path(tempfile.gettempdir()) / "quantile_alpha_nport"
BUFFER = 0.20

# company names as the fund reports them -> the Yahoo symbol used in our data, where the automatic match fails
# (older company names, abbreviations). Symbols that our data do not hold are listed too, so that nothing is guessed.
BY_HAND = {
    "ABIOMED, Inc.": "ABMD", "ANSYS, Inc.": "ANSS", "Activision Blizzard, Inc.": "ATVI", "Air Products and Chemicals, Inc.": "APD",
    "AmerisourceBergen Corp.": "COR", "Anthem, Inc.": "ELV", "Apartment Investment & Management Co.": "AIV",
    "AvalonBay Communities, Inc.": "AVB", "Bank of New York Mellon Corp. (The)": "BK", "C.H. Robinson Worldwide, Inc.": "CHRW",
    "Capital One Financial Corp.": "COF", "Catalent, Inc.": "CTLT", "Cerner Corp.": "CERN", "Ciena Corp.": "CIEN",
    "Cisco Systems, Inc.": "CSCO", "Citrix Systems, Inc.": "CTXS", "Comerica Inc.": "CMA", "Comerica, Inc.": "CMA",
    "Comfort Systems USA, Inc.": "FIX", "Costco Wholesale Corp.": "COST", "Coterra Energy Inc.": "CTRA",
    "Crown Castle International Corp.": "CCI", "Deckers Outdoor Corp.": "DECK", "Discover Financial Services": "DFS",
    "Domino's Pizza, Inc.": "DPZ", "DuPont de Nemours, Inc.": "DD", "Duke Realty Corp.": "DRE", "Electronic Arts, Inc.": "EA",
    "Eli Lilly and Co.": "LLY", "Equity Residential": "EQR", "F5 Networks, Inc.": "FFIV", "Facebook, Inc.": "META",
    "FactSet Research Systems Inc.": "FDS", "FactSet Research Systems, Inc.": "FDS", "First Republic Bank": "FRC",
    "FleetCor Technologies, Inc.": "CPAY", "General Electric Co.": "GE", "Hartford Financial Services Group, Inc. (The)": "HIG",
    "Hartford Insurance Group, Inc. (The)": "HIG", "Hess Corp.": "HES", "Hologic, Inc.": "HOLX",
    "Honeywell International, Inc.": "HON", "IHS Markit Ltd.": "INFO", "Ingersoll-Rand PLC": "TT",
    "International Business Machines Corp.": "IBM", "Interpublic Group of Cos., Inc. (The)": "IPG",
    "J.B. Hunt Transport Services, Inc.": "JBHT", "Jacobs Engineering Group, Inc.": "J", "Johnson Controls International PLC": "JCI",
    "Juniper Networks, Inc.": "JNPR", "Kansas City Southern": "KSU", "Kellogg Co.": "K", "L Brands, Inc.": "BBWI",
    "L3Harris Technologies, Inc.": "LHX", "MGM Resorts International": "MGM", "Marathon Oil Corp.": "MRO",
    "Mettler-Toledo International, Inc.": "MTD", "Molson Coors Beverage Co.": "TAP", "Newmont Goldcorp Corp.": "NEM",
    "NortonLifeLock, Inc.": "GEN", "Old Dominion Freight Line, Inc.": "ODFL", "Paycom Software, Inc.": "PAYC",
    "PerkinElmer, Inc.": "RVTY", "Pioneer Natural Resources Co.": "PXD", "Qorvo, Inc.": "QRVO",
    "Robert Half International Inc.": "RHI", "Robert Half International, Inc.": "RHI", "SVB Financial Group": "SIVB",
    "Sandisk Corp.": "SNDK", "Sealed Air Corp.": "SEE", "Sempra Energy": "SRE", "Signature Bank": "SBNY",
    "TJX Cos., Inc. (The)": "TJX", "The Bank of New York Mellon Corp.": "BK", "The Interpublic Group of Cos., Inc.": "IPG",
    "Twitter, Inc.": "TWTR", "Uber Technologies, Inc.": "UBER", "Xilinx, Inc.": "XLNX"}
FILLER = r"\b(inc|incorporated|corp|corporation|co|company|companies|plc|ltd|limited|the|class|cl|a|b|c|holdings|holding|group|nv|sa|ag|se|lp|trust|and|com)\b"


def get(url):
    for attempt in range(4):
        r = requests.get(url, headers=HEADERS, timeout=60)
        if r.status_code == 200:
            return r
        time.sleep(3 * (attempt + 1))
    raise SystemExit(f"www.sec.gov answered {r.status_code} for {url}. Set SEC_USER_AGENT to your name and e-mail address and try again.")


def fund_holdings():
    """{report date: set of company names} from every N-PORT report of the fund."""
    CACHE.mkdir(exist_ok=True)
    listing = get(LISTING).text
    held = {}
    for entry in re.findall(r"<entry>(.*?)</entry>", listing, flags=re.S):
        accession = re.search(r"<accession-number>(.*?)</accession-number>", entry).group(1)
        folder = re.search(r"<filing-href>(.*?)</filing-href>", entry).group(1).rsplit("/", 1)[0]
        path = CACHE / f"{accession}.xml"
        if not path.exists():
            path.write_bytes(get(folder + "/primary_doc.xml").content)
            time.sleep(0.4)                                    # the SEC allows ten requests a second; this stays far below
        root = ET.parse(path).getroot()
        ns = {"n": root.tag.split("}")[0].strip("{")}
        date = root.find(".//n:repPdDate", ns).text
        held[date] = {inv.find("n:name", ns).text for inv in root.findall(".//n:invstOrSec", ns)
                      if inv.find("n:assetCat", ns) is not None and inv.find("n:assetCat", ns).text == "EC"}
    return held


def simple(name):
    name = name.lower().replace("&", " and ").replace(".com", " ")
    name = re.sub(FILLER, " ", re.sub(r"[^a-z0-9 ]", " ", name))
    return re.sub(r"\s+", " ", name).strip()


def symbol_of(names, forms):
    """Company name in the fund's reports -> Yahoo symbol in our data, and the names matched by similarity only."""
    ours = {}
    for table in forms.values():
        for symbol, name in table["name"].items():
            ours.setdefault(simple(str(name)), symbol)
    keys, out, similar = list(ours), {}, []
    for name in names:
        key = simple(name)
        if name in BY_HAND:
            out[name] = BY_HAND[name]
        elif key in ours:
            out[name] = ours[key]
        else:
            close = difflib.get_close_matches(key, keys, n=3, cutoff=0.75)
            if not close or (len(close) > 1 and difflib.SequenceMatcher(None, key, close[0]).ratio() <= 0.9):
                raise SystemExit(f"No symbol found for {name!r}: add it to BY_HAND.")
            out[name] = ours[close[0]]
            similar.append(f"{name} -> {out[name]}")
    return out, similar


def main():
    bundle, _ = app_data.load_bundle(ROOT / "app_data")
    forms = bundle["forms"]
    reports = fund_holdings()
    report = lambda year, month: next((d for d in sorted(reports) if d.startswith(f"{year}-{month:02d}")), None)
    cases = [(P(f"{year}-{trade:02d}"), report(year, before), report(year, after))
             for year in range(2016, 2040) for trade, before, after in ((3, 2, 5), (9, 8, 11))]
    cases = [(month, before, after) for month, before, after in cases if month in forms and before and after]
    if not cases:
        raise SystemExit("No rebalance is covered by both the fund's reports and the snapshot.")
    symbol, similar = symbol_of(sorted(set().union(*[reports[d] for _, before, after in cases for d in (before, after)])), forms)
    held = {d: {symbol[name] for name in reports[d]} for _, before, after in cases for d in (before, after)}

    rows, fits = [], []
    for month, before, after in cases:
        ranking = forms[month]["rank"].sort_values()
        ranked, target = list(ranking.index), int(len(ranking) / 5 + 0.5)
        was, now = held[before], held[after] & set(ranked)
        for s, rank in ranking.items():
            rows.append({"rebalance": str(month), "place": rank / target, "held before": s in was, "held after": s in now})
        fits.append({"rebalance": str(month), "stocks ranked": len(ranked), "fund holdings among them": len(now),
                     "best fifth": len(set(select_with_buffer(ranked, was, target, 0.0)) & now),
                     "with the buffer": len(set(select_with_buffer(ranked, was, target, BUFFER)) & now)})
    table, fits = pd.DataFrame(rows), pd.DataFrame(fits).set_index("rebalance")

    print(f"{len(fits)} rebalances from {fits.index[0]} to {fits.index[-1]}, the fund's reports from {cases[0][1]} to {cases[-1][2]}\n")
    print("Stocks by their place in our ranking, as a multiple of the target number of stocks:\n")
    lines = []
    for low, high in ((0.0, 0.8), (0.8, 1.0), (1.0, 1.2), (1.2, 1.5)):
        part = table[(table["place"] > low) & (table["place"] <= high)]
        kept, new = part[part["held before"]], part[~part["held before"]]
        lines.append({"place in the ranking": f"{low:.1f} to {high:.1f} times the target", "held before: kept": int(kept["held after"].sum()),
                      "of": len(kept), "not held before: added": int(new["held after"].sum()), "of ": len(new),
                      "share kept": kept["held after"].mean(), "share added": new["held after"].mean()})
    print(pd.DataFrame(lines).set_index("place in the ranking").to_string(formatters={"share kept": "{:.0%}".format, "share added": "{:.0%}".format}))
    print("\nA plain best-fifth rule would give the same share in both columns of a row. Between 0.8 and 1.2 times the target the "
          "fund keeps a stock that it already holds far more often than it adds one that it does not hold, which is what the "
          "buffer rule prescribes.\n")
    print("Fund holdings after each rebalance that the two rules reproduce from our ranking:\n")
    print(fits.to_string())
    total = fits.sum()
    print(f"\nall rebalances: best fifth {total['best fifth'] / total['fund holdings among them']:.1%}, "
          f"with the buffer {total['with the buffer'] / total['fund holdings among them']:.1%} of {int(total['fund holdings among them'])} holdings")
    if similar:
        print("\nCompany names matched by similarity only, listed so that they can be checked:\n  " + "\n  ".join(similar))


if __name__ == "__main__":
    main()
