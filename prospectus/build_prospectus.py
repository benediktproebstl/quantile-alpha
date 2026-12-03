"""Build investor_prospectus.pdf from what the notebook wrote.

    python prospectus/build_prospectus.py

Reads   outputs/tables/tab_prospectus_key_figures.csv   every number, with its text "as printed" (notebook, section 12.6)
        outputs/prospectus/px_*.svg                      the six figures (notebook, section 12.6)
        prospectus/details.toml                          group name, members, date, app link: filled in by the group
        prospectus/template.html, style.css              text and layout of the PDF
        prospectus/word_template.html, word_style.css    the same text in a plain layout of paragraphs and tables
        static/Inter-*.ttf                               the typeface of the PDF (SIL Open Font License, static/OFL.txt)
        static/SourceSerif4-*.ttf, SourceSans3-*.ttf     the typefaces of the plain layout (static/OFL-Source.txt)
        prospectus/app_screenshot.png                    a picture of the tracker app (tools/app_screenshot.py)
Writes  prospectus/build/investor_prospectus.html        the page that is printed
        prospectus/build/investor_prospectus_word.html   the plain page, from which build_word.py sets the Word file
        investor_prospectus.pdf                          cover + 7 content pages, A4

The two templates must carry the same words on the same pages. This script compares them and stops when they differ.

With --submission the cover also shows the student numbers from prospectus/details.local.toml (a file git ignores,
because this repository is public) and the PDF goes to submission/investor_prospectus.pdf.

This script calculates no result. It prints the notebook's numbers into the template, and it refuses to build when a
sentence of the template no longer fits the numbers (see check_claims) or when a page overflows. The PDF is printed
by a Chromium-based browser in headless mode (Google Chrome, Chromium or Microsoft Edge must be installed).
"""
import argparse, base64, csv, html, json, os, re, shutil, subprocess, sys, tempfile, tomllib
from collections import Counter
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONTENT_PAGES = 7
MINUS = "\u2212"

FIGURES = {"cumulative": "px_cumulative_performance", "years": "px_calendar_years", "groups": "px_score_groups",
           "risk": "px_risk_return", "drawdowns": "px_drawdowns", "montecarlo": "px_monte_carlo"}
FIGURE_TEXT = {"cumulative": "Line chart of the value of one dollar in the strategy, the momentum fund SPMO, the S&P 500 index fund, and the cap-weighted universe",
               "years": "Bar chart of the strategy's return minus the index fund's return for each calendar year",
               "groups": "Bar chart of the average return a year of the five momentum score groups",
               "risk": "Scatter chart of average return against volatility for the strategy, the momentum fund SPMO, the index fund, the cap-weighted universe, and the five score groups, with the Sharpe ratios as lines",
               "drawdowns": "Line chart of the loss from the previous high for the strategy and the index fund",
               "montecarlo": "Fan chart of the simulated value of 100,000 dollars over ten years, with the median if the alpha is zero"}
FONTS = (("Inter-Regular.ttf", "Inter", "normal", 400), ("Inter-Medium.ttf", "Inter", "normal", 500),
         ("Inter-SemiBold.ttf", "Inter", "normal", 600), ("Inter-Bold.ttf", "Inter", "normal", 700))
WORD_FONTS = (("SourceSans3-Regular.ttf", "Source Sans 3", "normal", 400), ("SourceSans3-Italic.ttf", "Source Sans 3", "italic", 400),
              ("SourceSans3-Bold.ttf", "Source Sans 3", "normal", 700), ("SourceSerif4-Semibold.ttf", "Source Serif 4", "normal", 600))

# The plain page only. Where the text sits in its line: Word sets a line of fixed height with four fifths of the height
# above the baseline. With these two values the browser does the same at the line heights of word_style.css (about 1.3
# times the type size), so the plain page and the Word file (build_word.py) carry their text at the same height.
BASELINE = "ascent-override: 104%; descent-override: 16%; line-gap-override: 0%;"

# The notebook draws the figures in Source Sans 3. In the PDF their labels are set in Inter like the rest of the page,
# about half a point smaller because Inter runs wider. The figures themselves are not changed.
FIGURE_TYPE_SIZES = {"8.5": "8", "8": "7.5", "7": "6.6"}

# the sensitivity table of page 6: label, key of the variant in the key-figure table
SENSITIVITIES = (("Base case", None), ("Equal weights", "sens_equal"), ("Market value only, no score", "sens_cap"),
                 ("No weight limits", "sens_nolimit"), ("Best tenth, not best fifth", "sens_top10"),
                 ("No buffer rule", "sens_nobuffer"), ("No risk adjustment", "sens_norisk"),
                 ("One stock fewer each time", "sens_fewer"), ("One stock more each time", "sens_more"),
                 ("Rebalanced every quarter", "sens_quarterly"), ("Rebalanced once a year", "sens_yearly"),
                 ("Trading cost of 50 basis points", "sens_cost50"))


def typographic(text):
    """A real minus sign in front of numbers; nothing else is changed."""
    return re.sub(r"(?<![\w.])-(?=[\d$.])", MINUS, text)


def load_key_figures(path):
    """-> (k, v): the text of every key figure as printed, and its value as a number where it is one."""
    k, v = {}, {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            k[row["key"]] = typographic(row["as printed"])
            try:
                v[row["key"]] = float(row["value"])
            except ValueError:
                v[row["key"]] = row["value"]
    return k, v


def check_claims(k, v):
    """Every statement the template makes in words must hold in the numbers. A failure means: rewrite the sentence."""
    claims = [
        ("the strategy returned more than the index fund", v["ret_s"] > v["ret_spy"] and v["lead_pp"] > 0 and v["value_s"] > v["value_spy"]),
        ("volatility is a little higher than the index fund's, and similar", 0 < v["vol_s"] - v["vol_spy"] < 0.03),
        ("the Sharpe ratio is above the index fund's", v["sharpe_s"] > v["sharpe_spy"]),
        ("alpha is positive but not statistically significant", v["alpha_s"] > 0 and abs(v["alpha_t"]) < 1.96 and v["alpha_ci_low"] < 0 < v["alpha_ci_high"]),
        ("beta is close to one", 0.85 < v["beta_s"] < 1.05),
        ("the worst loss is about the index fund's", abs(v["mdd_s"] - v["mdd_spy"]) < 0.03),
        ("the deepest drawdown has been recovered", k["dd_recovered"] != "not yet"),
        ("ahead in more calendar years than behind", v["years_ahead"] > v["years_behind"] and v["years_ahead"] + v["years_behind"] == v["n_years"]),
        ("the sample is ten calendar years ending in December 2025", v["n_years"] == 10 and v["sample_last"] == "2025-12"),
        ("most of the lead was earned in 2024 and 2025", v["late_share"] > 0.5 and 0 < v["lead_2023"] < v["lead_end"]),
        ("equal weights trail the index fund", v["sens_equal_vs_spy"] < 0),
        ("every other variant stays ahead of the index fund", all(v[key + "_vs_spy"] > 0 for _, key in SENSITIVITIES if key and key != "sens_equal")),
        ("only the top score group stands out", v["q5_ret"] == max(v[f"q{i}_ret"] for i in range(1, 6)) and abs(v["spread_t"]) < 1.96),
        ("the bootstrap interval of the lead includes zero", v["boot_low"] < 0 < v["boot_high"]),
        ("the strategy beats random selection", v["random_pctile"] >= 0.95),
        ("backtest and momentum fund agree", abs(v["spmo_backtest"] - v["spmo_fund"]) < 0.01 and v["spmo_corr"] > 0.95),
        ("the simulated median is above the index fund's", v["mc_median_s"] > v["mc_median_b"] > v["mc_start"]),
        ("clustered recessions make deep losses more likely", v["mc_dd30"] > v["mc_dd30_coin"]),
        ("without alpha the strategy is more likely to end behind", v["mc_behind"] < v["mc_behind0"]),
        ("coverage improves over the sample, and three of the nine data-quality thresholds are missed, each below its target",
         v["coverage_first"] < v["coverage_last"] and v["gates_missed"] == 3 and v["gates_total"] == 9
         and v["gates_passed"] + v["gates_missed"] == v["gates_total"] and v["gate_names_min"] < v["gate_names_target"]
         and v["gate_coverage_min"] < v["gate_target"] and v["gate_shares_first"] < v["gate_target"]),
        ("the strategy lagged in all five worst months for high scores", v["worst_rel_count"] == 5),
        ("some positions are smaller than one share", v["retail_below_one"] > 0),
        ("the rule is the one described in words", v["rule_lookback"] == 12 and v["rule_skip"] == 1 and k["rule_fraction"] == "fifth"
         and k["rule_trades_per_year"] == "twice" and abs(v["rule_buffer"] - 0.20) < 1e-12),
        ("the ten largest holdings are listed in order, and none of the target weights is above the limit",
         all(v[f"top{i}_weight"] >= v[f"top{i + 1}_weight"] for i in range(1, 10)) and v["top1_weight"] <= v["weight_limit"] + 1e-9),
        ("the ten target weights add up to the total printed, which is close to the share after the trade",
         abs(sum(v[f"top{i}_weight"] for i in range(1, 11)) - v["top10_set"]) < 1e-9 and abs(v["top10_set"] - v["top10_last"]) < 0.03),
        ("between trades the largest position rose above the limit", v["max_weight_reached"] > v["weight_limit"]),
        ("the five largest sectors are listed in order", all(v[f"sector_last{i}_weight"] >= v[f"sector_last{i + 1}_weight"] for i in range(1, 5))),
        ("the deepest fall of the sample lies within a third", abs(v["mdd_s"]) < 1 / 3),
        ("the satellite is a fifth, and in the fall quoted from S&P it deepens the loss of the whole by its share of the extra fall",
         abs(v["sat_share"] - 0.2) < 1e-12
         and abs(v["sat_extra_pts"] - v["sat_share"] * (abs(v["ext_index_fall"]) - abs(v["ext_sp500_fall"]))) < 1e-9),
        ("the weights are more concentrated than the universe's", v["holdings_eff"] < v["holdings_eff_uni"] < v["holdings_avg"]),
        ("the Sharpe difference is within chance", v["sharpe_boot_low"] < 0 < v["sharpe_boot_high"] and v["sharpe_diff"] > 0),
        ("the interval of beta includes one", v["beta_ci_low"] < 1 < v["beta_ci_high"]),
        ("alpha is above the lead because beta is below one", v["alpha_s"] > v["lead_pp"] and v["beta_s"] < 1),
        ("the universe's information ratio is above the strategy's", v["ir_uni"] > v["ir_s"] and v["te_uni"] < v["te_s"]),
        ("returns do not rise from Q1 to Q4, and Q1 carries more market risk", not (v["q1_ret"] < v["q2_ret"] < v["q3_ret"] < v["q4_ret"])
         and v["q1_beta"] > v["q5_beta"] and abs(v["slope_t"]) < 1.96),
        ("size alone leads the index fund and the score adds to it", v["sens_cap_vs_spy"] > 0 and v["score_adds_pp"] > 0),
        ("random portfolios earned less than the index fund", v["random_mean"] < v["ret_spy"]),
        ("the four-factor alpha is smaller and not significant, the momentum loading is", abs(v["ff_alpha_t"]) < 1.96 and v["ff_mom_t"] > 1.96
         and 0 < v["ff_alpha"] < v["alpha_s"]),
        ("the break-even cost is above the assumed cost, which is above the measured market impact", v["break_even_bp"] > v["cost_bp"] > v["ext_cost_bp"]),
        ("the fund costs less a year than trading the stocks", v["ext_fee_fund"] < v["cost_pa"]),
        ("the index holds more in Information Technology today than the portfolio ever did", k["sector_max_name"] == "Information Technology"
         and v["ext_it_weight"] > v["sector_max"]),
        ("S&P's long history shows a higher return, higher volatility and a deeper fall than the S&P 500", v["ext_index_return"] > v["ext_sp500_return"]
         and v["ext_index_vol"] > v["ext_sp500_vol"] and abs(v["ext_index_fall"]) > abs(v["ext_sp500_fall"])),
        ("the median without alpha is below the index fund's", v["mc_median_s0"] < v["mc_median_b"]),
        ("the engine has the 46 tests that the AI disclosure names", v["tests"] == 46),
        ("average and compounded return of the strategy print the same, so 'also' holds", k["cagr_s"] == k["ret_s"] and v["cagr_spy"] < v["ret_spy"]),
        ("with an alpha of zero a deep fall is more likely than for the index fund, and losses are more likely than with the historical alpha",
         v["mc_dd30_zero"] > v["mc_dd30_index"] and v["mc_dd30_zero"] > v["mc_dd30"] and v["mc_loss1_zero"] > v["mc_loss1"]
         and v["mc_loss3_zero"] > v["mc_loss3"] and v["mc_loss10_zero"] > v["mc_loss10"]),
        ("equal weights cost about the same to trade as weights by size", abs(v["sens_equal_cost"] - v["cost_pa"]) < 0.0005),
        ("one of the eleven changes shown turns the excess return negative, and it is equal weights",
         v["sens_shown"] == len(SENSITIVITIES) - 1 and v["sens_negative"] == 1
         and sum(v[key + "_vs_spy"] < 0 for _, key in SENSITIVITIES if key) == 1 and abs(v["sens_equal_gap"] + v["sens_equal_vs_spy"]) < 1e-12),
        ("the share counts left out before the reporting gap move the return by less than the bound printed", abs(v["sens_edge_bound"]) < 0.01),
        ("the running header names the last day of the sample", str(v["sample_last_day"]).startswith(str(v["sample_last"]))),
        ("the three largest contributors of 2024 are named with their returns", k["y2024_top_names"].count(",") == 2 and 0 < v["y2024_top_share"] < 1),
    ]
    failed = [text for text, holds in claims if not holds]
    if failed:
        raise SystemExit("The prospectus text no longer fits the notebook's numbers:\n  - " + "\n  - ".join(failed))
    return len(claims)


def inline_svg(path, prefix, label, typeface=None):
    """A matplotlib SVG as inline markup: no prolog, no fixed size, ids made unique within the document."""
    svg = path.read_text(encoding="utf-8")
    svg = svg[svg.index("<svg"):]
    svg = re.sub(r"<metadata>.*?</metadata>", "", svg, flags=re.S)
    if typeface:
        svg = re.sub(r"font-family: '[^']*'", f"font-family: '{typeface}'", svg)
        svg = re.sub(r"font-size: ([\d.]+)px", lambda m: f"font-size: {FIGURE_TYPE_SIZES.get(m.group(1), m.group(1))}px", svg)
    svg = re.sub(r'\b(id|clip-path|xlink:href|href)="(url\(#|#)?([^")]+)(\))?"',
                 lambda m: f'{m.group(1)}="{m.group(2) or ""}{prefix}-{m.group(3)}{m.group(4) or ""}"'
                 if (m.group(1) == "id" or m.group(2)) else m.group(0), svg)
    svg = re.sub(r'<svg ([^>]*?)width="[^"]*" height="[^"]*"', r"<svg \1", svg, count=1)
    return Markup(svg.replace("<svg ", f'<svg role="img" aria-label="{label}" ', 1))


def fonts_css(fonts, metrics=""):
    rules = []
    for name, family, style, weight in fonts:
        data = base64.b64encode((ROOT / "static" / name).read_bytes()).decode("ascii")
        rules.append(f'@font-face {{ font-family: "{family}"; font-style: {style}; font-weight: {weight}; {metrics} '
                     f'src: url("data:font/ttf;base64,{data}") format("truetype"); }}')
    return Markup("\n".join(rules))


def page_words(page):
    """The words each page of a rendered template shows, without its charts, styles and scripts."""
    page = re.sub(r"<!--.*?-->|<(style|script|svg)\b.*?</\1>", " ", page, flags=re.S)
    return [Counter(html.unescape(re.sub(r"<[^>]+>", " ", part)).split()) for part in page.split('<section class="page')[1:]]


def check_same_words(designed, plain):
    """The designed page and the plain page (for the Word file) must show the same words on the same pages."""
    a, b = page_words(designed), page_words(plain)
    if len(a) != len(b):
        raise SystemExit(f"template.html has {len(a)} pages and word_template.html has {len(b)}.")
    for number, (x, y) in enumerate(zip(a, b)):
        if x != y:
            only_x, only_y = " ".join((x - y).elements()), " ".join((y - x).elements())
            raise SystemExit(f"The two templates differ on page {number} (0 is the cover).\n"
                             f"  only in template.html: {only_x[:400]}\n  only in word_template.html: {only_y[:400]}")


def load_details(with_student_numbers=False):
    """The group's details. Student numbers are kept out of the public repository: they are read from
    details.local.toml (ignored by git) only for the copy that is submitted."""
    with open(HERE / "details.toml", "rb") as handle:
        d = tomllib.load(handle)
    numbers = {}
    if with_student_numbers:
        local = HERE / "details.local.toml"
        if not local.exists():
            raise SystemExit("prospectus/details.local.toml is missing: it holds the student numbers for the submitted copy.")
        with open(local, "rb") as handle:
            numbers = tomllib.load(handle).get("student_numbers", {})
    people = []                                   # a member is a name, or a table with a name and a student number
    for m in d.get("members", []):
        m = {"name": m} if isinstance(m, str) else dict(m)
        name = str(m.get("name", "")).strip()
        number = str(numbers.get(name, m.get("number", "") if with_student_numbers else "")).strip()
        if name:
            people.append({"name": name, "number": number})
    d["members"] = people
    for field in ("course", "moodle_group", "submission_date", "app_url", "repository_url"):
        d[field] = str(d.get(field, "")).strip()
    for field in ("app_url", "repository_url"):                  # printed without the scheme; may break after a slash
        d[field + "_text"] = Markup("/<wbr>").join(re.sub(r"^https?://", "", d[field]).rstrip("/").split("/"))
    missing = [text for text, empty in (("group name", not d["moodle_group"]), ("members", not d["members"]),
                                        ("submission date", not d["submission_date"]), ("app link", not d["app_url"])) if empty]
    return d, missing


def sensitivity_rows(k, v):
    return [{"label": label, "base": key is None, "ret": k["ret_s" if key is None else key],
             "diff": ("+" + k["lead_pp"]) if key is None else k[key + "_vs_spy"],
             "negative": key is not None and v[key + "_vs_spy"] < 0} for label, key in SENSITIVITIES]


def calendar_years(k):
    """The rows of the calendar-year table: every year the notebook reports, in order."""
    found = sorted(int(m.group(1)) for key in k if (m := re.fullmatch(r"yr(\d{4})_s", key)))
    return [{"year": y, "s": k[f"yr{y}_s"], "spy": k[f"yr{y}_spy"]} for y in found]


def find_browser(explicit=None):
    candidates = [explicit, os.environ.get("CHROME_PATH"),
                  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  "/Applications/Chromium.app/Contents/MacOS/Chromium",
                  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                  shutil.which("google-chrome"), shutil.which("google-chrome-stable"), shutil.which("chromium"),
                  shutil.which("chromium-browser"), shutil.which("chrome"), shutil.which("msedge"),
                  r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                  r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
    for c in candidates:
        if c and Path(c).exists():
            return str(c)
    raise SystemExit("No Chromium-based browser found. Install Google Chrome, or pass --chrome /path/to/browser. "
                     "The HTML page was written and can also be printed to PDF by hand (A4, no margins, background graphics on).")


def run_browser(browser, args, timeout=180):
    with tempfile.TemporaryDirectory() as profile:
        cmd = [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars", f"--user-data-dir={profile}",
               "--virtual-time-budget=6000"] + args
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def page_count(pdf):
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(pdf)).pages)
    except ImportError:
        data = pdf.read_bytes()
        return len(re.findall(rb"/Type\s*/Page(?![s\w])", data))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--outputs", default=str(ROOT / "outputs"), help="the notebook's output folder (default: outputs)")
    ap.add_argument("--pdf", default=str(ROOT / "investor_prospectus.pdf"), help="where to write the PDF")
    ap.add_argument("--chrome", default=None, help="path of a Chromium-based browser")
    ap.add_argument("--html-only", action="store_true", help="write the HTML page and stop")
    ap.add_argument("--submission", action="store_true",
                    help="the copy for Moodle: with the student numbers of details.local.toml, written to submission/")
    ap.add_argument("--layout-work", action="store_true", help="print the PDF even if a page overflows (never for the final file)")
    args = ap.parse_args()
    outputs = Path(args.outputs)

    k, v = load_key_figures(outputs / "tables" / "tab_prospectus_key_figures.csv")
    n_claims = check_claims(k, v)
    d, missing = load_details(with_student_numbers=args.submission)
    if args.submission and args.pdf == str(ROOT / "investor_prospectus.pdf"):
        args.pdf = str(ROOT / "submission" / "investor_prospectus.pdf")       # never over the public copy
        Path(args.pdf).parent.mkdir(exist_ok=True)
    top10 = [{"name": k[f"top{i}_name"], "weight": k[f"top{i}_weight"],                  # width: the length of the bar
              "width": round(100 * v[f"top{i}_weight"] / v["top1_weight"], 1)} for i in range(1, 11)]
    sectors = [{"name": k[f"sector_last{i}_name"], "weight": k[f"sector_last{i}_weight"]} for i in range(1, 6)]
    shot = HERE / "app_screenshot.png"
    screenshot = ("data:image/png;base64," + base64.b64encode(shot.read_bytes()).decode("ascii")) if shot.exists() else ""

    sens = sensitivity_rows(k, v)
    half = (len(sens) + 1) // 2
    env = Environment(loader=FileSystemLoader(str(HERE)), undefined=StrictUndefined, autoescape=True,
                      trim_blocks=True, lstrip_blocks=True)

    def render(template, stylesheet, fonts, metrics="", typeface=None):
        return env.get_template(template).render(
            k=k, d=d, draft=bool(missing), missing=missing, top10=top10, sectors=sectors, sens_halves=(sens[:half], sens[half:]),
            years=calendar_years(k), screenshot=screenshot, members_columns=(d["members"][0::2], d["members"][1::2]),
            png={name: stem + ".png" for name, stem in FIGURES.items()},
            fig={name: inline_svg(outputs / "prospectus" / f"{stem}.svg", name, FIGURE_TEXT[name], typeface) for name, stem in FIGURES.items()},
            css=Markup((HERE / stylesheet).read_text(encoding="utf-8")), fonts_css=fonts_css(fonts, metrics))

    designed = render("template.html", "style.css", FONTS, typeface="Inter")
    plain = render("word_template.html", "word_style.css", WORD_FONTS, BASELINE)
    check_same_words(designed, plain)
    build = HERE / "build"
    build.mkdir(exist_ok=True)
    stem = "investor_prospectus_submission" if args.submission else "investor_prospectus"
    page, word_page = build / f"{stem}.html", build / f"{stem}_word.html"
    page.write_text(designed, encoding="utf-8")
    word_page.write_text(plain, encoding="utf-8")
    print(f"key figures: {len(k)} | statements checked against them: {n_claims} | pages written: {page.relative_to(ROOT)}, "
          f"{word_page.name} (the same words in a plain layout)")
    if args.html_only:
        return

    browser = find_browser(args.chrome)

    def layout(of, name, typefaces):
        """What the browser reports about a page: which of its pages overflow. Stops when a typeface is missing."""
        dom = run_browser(browser, ["--dump-dom", of.as_uri()]).stdout
        found = re.search(r'<pre id="layout-report"[^>]*>(.*?)</pre>', dom, flags=re.S)
        if not found:
            raise SystemExit(f"The browser returned no layout report for {name}; the page did not finish loading.")
        report = json.loads(found.group(1).replace("&quot;", '"'))
        if not report["fonts"]:
            raise SystemExit(f"{typefaces} not loaded by the browser.")
        return report["pages"]

    pages = layout(page, "the page", "The typeface Inter was")
    for p in pages:
        print(f"  page {p['page']}: {'OVERFLOW' if p['overflow'] else 'fits'}, {p['free_mm']:.1f} mm free below the last block")
    over = [p["page"] for p in pages if p["overflow"]]
    if over and not args.layout_work:
        raise SystemExit(f"Content does not fit on page(s) {', '.join(over)}: shorten the text or the layout. No PDF written.")
    over = [p["page"] for p in layout(word_page, "the plain page", "The typefaces Source Serif 4 and Source Sans 3 were") if p["overflow"]]
    if over and not args.layout_work:
        raise SystemExit(f"In the plain layout the content does not fit on page(s) {', '.join(over)}. No PDF written.")

    pdf = Path(args.pdf)
    result = run_browser(browser, ["--no-pdf-header-footer", f"--print-to-pdf={pdf}", page.as_uri()])
    if not pdf.exists():
        raise SystemExit("The browser did not write a PDF:\n" + result.stderr[-2000:])
    pages = page_count(pdf)
    if pages != CONTENT_PAGES + 1:
        raise SystemExit(f"The PDF has {pages} pages; expected a cover and {CONTENT_PAGES} content pages.")
    print(f"written: {pdf.relative_to(ROOT) if pdf.is_relative_to(ROOT) else pdf} | cover + {CONTENT_PAGES} content pages | {pdf.stat().st_size / 1e6:.2f} MB")
    print("status: " + ("DRAFT, still to be completed in prospectus/details.toml: " + ", ".join(missing) if missing else "complete"))


if __name__ == "__main__":
    sys.exit(main())
