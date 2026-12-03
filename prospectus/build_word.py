"""Set the text of the investor prospectus as a Word file in a plain layout, so that it can be edited by hand.

    python prospectus/build_prospectus.py        # first: writes the plain page (prospectus/build/investor_prospectus_word.html) and the PDF
    python prospectus/build_word.py              # then: writes investor_prospectus.docx

With --submission it reads the plain page with the student numbers (prospectus/build/investor_prospectus_submission_word.html,
written by build_prospectus.py --submission) and writes submission/investor_prospectus.docx.

How it works. Word cannot carry the design of the PDF, with its tiles and its grid. The Word file is therefore set
from a plain page of paragraphs and tables (word_template.html, word_style.css), and build_prospectus.py checks that
this page shows the same words on the same pages as the PDF. A headless browser lays the plain page out, and a short
script in the page reports every paragraph, table, and picture with its position, size, type, text, and lines. This
script writes the same blocks into a Word file, with the same typefaces and sizes, the same line heights and
distances, tables with the same column widths, and the charts as the PNG files of outputs/prospectus. The two
typefaces are embedded in the file.

Three things keep the Word file like the plain page. Word sets a line of fixed height with four fifths of the height
above the baseline, and build_prospectus.py tells the browser to do the same. Word is given a line length for every
paragraph at which it breaks the lines where the browser broke them (see fit). And the heights of table rows are
passed on the way Word counts the lines between rows (see table_xml). We compared the result with a PDF of the plain
page after converting the Word file with LibreOffice. The file was not opened in Microsoft Word.

Edits made in Word. A number changed in the Word file must also change in the notebook, because the notebook must
reproduce every number. After an edit, check that the file still has a cover and seven pages.

Needs what build_prospectus.py needs, a Chromium-based browser and the packages of requirements-dev.txt.
"""
import argparse, html, json, re, sys, tempfile, uuid, zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from build_prospectus import HERE, ROOT, find_browser, run_browser

SANS, SERIF = "Source Sans 3", "Source Serif 4 SemiBold"       # the family names inside the font files
FONT_FILES = ((SANS, "embedRegular", "SourceSans3-Regular.ttf"), (SANS, "embedBold", "SourceSans3-Bold.ttf"),
              (SANS, "embedItalic", "SourceSans3-Italic.ttf"), (SERIF, "embedRegular", "SourceSerif4-Semibold.ttf"))
NBSPACE, NBHYPHEN = "\u00a0", "\u2011"       # no-break space and no-break hyphen

# ----------------------------------------------------------------------------------------------------------------------
# 1. the layout, as the browser reports it (all lengths in points)

REPORT_SCRIPT = r"""
<script>
(function () {
  var PT = 0.75;                                              /* CSS pixels to points */
  function n(x) { return Math.round(x * PT * 1000) / 1000; }
  function hex(c) { var m = c.match(/[\d.]+/g) || [0, 0, 0];
    return m.slice(0, 3).map(function (v) { return ("0" + Math.round(+v).toString(16)).slice(-2); }).join("").toUpperCase(); }
  function face(cs) { return cs.fontFamily.indexOf("Serif") >= 0 ? "serif" : "sans"; }
  function bold(cs) { return parseInt(cs.fontWeight, 10) >= 600 && face(cs) === "sans" ? 1 : 0; }
  function box(el) { var b = el.getBoundingClientRect();
    return { x: n(b.left + window.scrollX), y: n(b.top + window.scrollY), w: n(b.width), h: n(b.height) }; }
  function type(cs) { return { f: face(cs), s: n(parseFloat(cs.fontSize)), b: bold(cs), i: cs.fontStyle === "italic" ? 1 : 0,
                               c: hex(cs.color), nw: cs.whiteSpace === "nowrap" ? 1 : 0 }; }

  function runs(el) {                                         /* the text of a block, piece by piece with its type */
    var out = [];
    function walk(node, ctx) {
      if (node.nodeType === 3) { out.push(Object.assign({ t: node.nodeValue }, ctx)); return; }
      if (node.nodeType !== 1 || node.tagName === "WBR") return;
      var cs = getComputedStyle(node);
      if (cs.display === "none") return;
      var c = Object.assign({}, ctx, type(cs));
      if (node.tagName === "SUP") c.sup = n(-parseFloat(cs.top));
      if (node.tagName === "A" && node.getAttribute("href")) c.href = node.href;
      if (cs.textDecorationLine.indexOf("underline") >= 0) c.u = hex(cs.textDecorationColor);
      for (var k = 0; k < node.childNodes.length; k++) walk(node.childNodes[k], c);
      if (cs.display === "inline-block") out.push({ tab: n(node.getBoundingClientRect().width) });
    }
    var base = type(getComputedStyle(el));
    for (var k = 0; k < el.childNodes.length; k++) walk(el.childNodes[k], base);
    return out;
  }

  function lines(el, left, lh, size) {                        /* the lines of a block as the browser broke them */
    var rows = [], range = document.createRange(), walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), node, first = null, blanks = [];
    while ((node = walker.nextNode())) {
      var text = node.nodeValue;
      for (var i = 0; i < text.length; i++) {
        range.setStart(node, i); range.setEnd(node, i + 1);
        var rects = range.getClientRects();
        if (!rects.length) continue;                          /* white space the browser has collapsed */
        var r = rects[0], blank = /[ \t\r\n\f]/.test(text[i]);
        if (blank && r.width === 0) continue;
        var middle = n((r.top + r.bottom) / 2 + window.scrollY);
        if (first === null) first = middle;
        var row = Math.max(0, Math.round((middle - first) / lh));
        if (blank) blanks.push(n(r.width));
        (rows[row] = rows[row] || []).push({ c: blank ? " " : text[i], l: n(r.left + window.scrollX) - left, r: n(r.right + window.scrollX) - left });
      }
    }
    blanks.sort(function (a, b) { return a - b; });
    var space = blanks.length ? blanks[Math.floor(blanks.length / 2)] : 0.2 * size, out = [];
    rows.forEach(function (chars) {
      while (chars.length && chars[chars.length - 1].c === " ") chars.pop();
      while (chars.length && chars[0].c === " ") chars.shift();
      if (!chars.length) return;
      var end = 0;                                            /* the first piece that could have stood at the end of the line above */
      while (end < chars.length - 1 && chars[end + 1].c !== " " && "-\u2013\u2014/".indexOf(chars[end].c) < 0) end++;
      out.push({ t: chars.map(function (ch) { return ch.c; }).join(""),
                 w: Math.round(Math.max.apply(null, chars.map(function (ch) { return ch.r; })) * 1000) / 1000,
                 first: Math.round((chars[end].r - chars[0].l) * 1000) / 1000, sp: space });
    });
    return out;
  }
  function para(el) {
    var cs = getComputedStyle(el), b = box(el), t = type(cs), lh = n(parseFloat(cs.lineHeight));
    return { k: "p", tag: el.tagName.toLowerCase(), cls: el.className || "", x: b.x, y: b.y, w: b.w, h: b.h,
             f: t.f, s: t.s, lh: lh, c: t.c, al: cs.textAlign,
             bt: n(parseFloat(cs.borderTopWidth)), btc: hex(cs.borderTopColor), pt: n(parseFloat(cs.paddingTop)),
             bb: n(parseFloat(cs.borderBottomWidth)), bbc: hex(cs.borderBottomColor), pb: n(parseFloat(cs.paddingBottom)),
             pr: n(parseFloat(cs.paddingRight)), runs: runs(el), ln: lines(el, b.x, lh, t.s) };
  }
  function picture(el) {
    var b = box(el), img = el.querySelector("img"), svg = el.querySelector("svg"), cs = img ? getComputedStyle(img) : null;
    return { k: "img", png: el.getAttribute("data-png"), alt: img ? img.alt : (svg ? svg.getAttribute("aria-label") : ""),
             x: b.x, y: b.y, w: b.w, h: b.h, line: cs ? n(parseFloat(cs.borderTopWidth)) : 0, linec: cs ? hex(cs.borderTopColor) : "" };
  }
  var TEXT = { P: 1, H1: 1, H2: 1, H3: 1 };
  function blocks(el) {
    var out = [];
    for (var k = 0; k < el.children.length; k++) {
      var ch = el.children[k], tag = ch.tagName;
      if (tag === "TABLE") out.push(table(ch));
      else if (tag === "DIV" && ch.hasAttribute("data-png")) out.push(picture(ch));
      else if (tag === "DIV") out = out.concat(blocks(ch));
      else if (TEXT[tag]) out.push(para(ch));
    }
    return out;
  }
  function holdsBlocks(el) {
    for (var k = 0; k < el.children.length; k++) { var tag = el.children[k].tagName; if (TEXT[tag] || tag === "TABLE" || tag === "DIV") return true; }
    return false;
  }
  function cellText(td, cs, cb) {                             /* a cell that holds text only: one paragraph in the cell's type */
    if (!td.textContent.trim()) return [];
    var t = type(cs), top = cb.y + n(parseFloat(cs.borderTopWidth)) + n(parseFloat(cs.paddingTop)), lh = n(parseFloat(cs.lineHeight));
    var left = cb.x + n(parseFloat(cs.borderLeftWidth)) + n(parseFloat(cs.paddingLeft));
    var width = cb.w - n(parseFloat(cs.borderLeftWidth)) - n(parseFloat(cs.paddingLeft)) - n(parseFloat(cs.borderRightWidth));
    return [{ k: "p", tag: "td", cls: "", x: left, y: top, w: width, h: 0, f: t.f, s: t.s, lh: lh, c: t.c,
              al: cs.textAlign, bt: 0, btc: "", pt: 0, bb: 0, bbc: "", pb: 0, pr: n(parseFloat(cs.paddingRight)),
              runs: runs(td), ln: lines(td, left, lh, t.s) }];
  }
  function table(el) {
    var b = box(el), rows = [];
    for (var r = 0; r < el.rows.length; r++) {
      var tr = el.rows[r], rb = box(tr), cells = [];
      for (var c = 0; c < tr.cells.length; c++) {
        var td = tr.cells[c], cs = getComputedStyle(td), cb = box(td);
        var side = function (s) { return [n(parseFloat(cs["border" + s + "Width"])), hex(cs["border" + s + "Color"])]; };
        cells.push({ x: cb.x, y: cb.y, w: cb.w, h: cb.h, span: td.colSpan,
                     pad: [n(parseFloat(cs.paddingTop)), n(parseFloat(cs.paddingRight)), n(parseFloat(cs.paddingBottom)), n(parseFloat(cs.paddingLeft))],
                     bor: [side("Top"), side("Right"), side("Bottom"), side("Left")], va: cs.verticalAlign,
                     blocks: holdsBlocks(td) ? blocks(td) : cellText(td, cs, cb) });
      }
      rows.push({ y: rb.y, h: rb.h, cells: cells });
    }
    return { k: "t", cls: el.className || "", x: b.x, y: b.y, w: b.w, h: b.h, rows: rows };
  }

  function report() {
    var pages = [];
    Array.prototype.forEach.call(document.querySelectorAll(".page"), function (pg) {
      var body = pg.querySelector(".page-body"), head = pg.querySelector(".page-header"), foot = pg.querySelector(".page-footer");
      var page = { id: pg.getAttribute("data-page"), box: box(pg), body: box(body), blocks: blocks(body) };
      if (head) page.header = para(head);
      if (foot) { var cs = getComputedStyle(foot), parts = foot.children;
        page.footer = { box: box(foot), s: n(parseFloat(cs.fontSize)), lh: n(parseFloat(cs.lineHeight)), c: hex(cs.color),
                        left: runs(parts[0]), right: runs(parts[1]) }; }
      pages.push(page);
    });
    var pre = document.createElement("pre");
    pre.id = "word-layout"; pre.hidden = true;
    pre.textContent = JSON.stringify({ title: document.title, pages: pages });
    document.body.appendChild(pre);
  }
  document.fonts.ready.then(report);
})();
</script>
"""


def read_layout(page, browser):
    """Lay the HTML page out in the browser and return what the script in the page reports."""
    text = page.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / page.name
        copy.write_text(text.replace("</body>", REPORT_SCRIPT + "</body>"), encoding="utf-8")
        dom = run_browser(browser, ["--dump-dom", copy.as_uri()]).stdout
    found = re.search(r'<pre id="word-layout"[^>]*>(.*?)</pre>', dom, flags=re.S)
    if not found:
        raise SystemExit("The browser returned no layout; the page did not finish loading.")
    return json.loads(html.unescape(found.group(1)))


# ----------------------------------------------------------------------------------------------------------------------
# 2. Word's units and small pieces of its XML

def tw(points):                    # twentieths of a point: distances, widths, line heights
    return int(round(points * 20))


def emu(points):                   # English metric units: picture sizes
    return int(round(points * 12700))


def half(points):                  # half points: type sizes
    return int(round(points * 2))


def eighths(points):               # eighths of a point: line widths
    return max(2, int(round(points * 8)))


def tidy(runs):
    """The pieces of text as the browser shows them: white space collapsed, and what must not break kept together."""
    out, space_before = [], True
    for r in runs:
        if "tab" in r:
            out.append(dict(r)); space_before = True
            continue
        text = re.sub(r"[ \t\r\n\f]+", " ", r["t"])
        if space_before and text.startswith(" "):
            text = text[1:]
        if not text:
            continue
        space_before = text.endswith(" ")
        kept = text.replace(" ", NBSPACE).replace("-", NBHYPHEN) if r.get("nw") else text     # letter for letter as long as the text
        key = {k: r.get(k) for k in ("f", "s", "b", "i", "c", "sup", "href", "u")}
        if out and "tab" not in out[-1] and out[-1]["key"] == key:
            out[-1]["t"] += kept; out[-1]["plain"] += text
        else:
            out.append({"t": kept, "plain": text, "key": key})
    while out and "tab" not in out[-1]:
        short = out[-1]["plain"].rstrip(" ")
        out[-1]["t"], out[-1]["plain"] = out[-1]["t"][: len(short)], short
        if short:
            break
        out.pop()
    return out


FIT, PULL = 2.0, 1.0       # points: every line of the browser fits with this much to spare, and no next word comes this close to fitting


def fit(p, runs):
    """How Word is made to break the lines of a paragraph where the browser broke them.

    Word and the browser measure the same letters a few hundredths of a point apart, which is enough to move a word
    to the other line where a line is nearly full. So Word is given a line length that lies clear of both cases: every
    line of the browser fits with room to spare, and the first word of the next line does not fit. The page leaves
    2 points free at the right of every text block for this (word_style.css). Where no such length exists, Word is told
    to break the line with a line break. -> (indent from the right in points, places of the line breaks in the text)
    """
    lines, room = p.get("ln") or [], p.get("pr", 0.0)
    if p["al"] not in ("left", "start") or not lines:
        return room, []
    plain = "".join(r["plain"] for r in runs if "tab" not in r)
    ends, at = [], 0
    for number, line in enumerate(lines):                      # where each line of the browser ends in the text
        if number and plain.startswith(" ", at):
            at += 1
        if not plain.startswith(line["t"], at):
            raise SystemExit(f"The lines the browser reported do not add up to the text of the paragraph: {plain[:60]!r}")
        at += len(line["t"])
        ends.append(at)
    width = p["w"]
    lowest = max(line["w"] for line in lines) + FIT
    pulls = sorted((lines[i]["w"] + lines[i]["sp"] + lines[i + 1]["first"], ends[i]) for i in range(len(lines) - 1))
    breaks = [end for end in ends[:-1] if not plain.startswith(" ", end)]       # the browser broke after a hyphen or a dash
    while pulls and pulls[0][0] - PULL < lowest:
        breaks.append(pulls.pop(0)[1])
    highest = min(width, pulls[0][0] - PULL) if pulls else width
    measure = min(max(width - room, lowest), max(highest, lowest))      # the browser's own line length where that is clear of both
    return max(0.0, width - measure), sorted(set(breaks))


def run_props(key):
    font = SERIF if key["f"] == "serif" else SANS
    x = f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="{font}" w:cs="{font}"/>'
    if key.get("b"):
        x += "<w:b/><w:bCs/>"
    if key.get("i"):
        x += "<w:i/><w:iCs/>"
    if key["c"] != "000000":
        x += f'<w:color w:val="{key["c"]}"/>'
    if key.get("sup"):
        x += f'<w:position w:val="{half(key["sup"])}"/>'
    x += f'<w:sz w:val="{half(key["s"])}"/><w:szCs w:val="{half(key["s"])}"/>'
    if key.get("u"):
        x += f'<w:u w:val="single" w:color="{key["u"]}"/>'
    return f"<w:rPr>{x}</w:rPr>"


def run_xml(text, key):
    inner = "".join("<w:noBreakHyphen/>" if piece == NBHYPHEN else f'<w:t xml:space="preserve">{escape(piece)}</w:t>'
                    for piece in re.split(f"({NBHYPHEN})", text) if piece)
    return f"<w:r>{run_props(key)}{inner}</w:r>"


class Package:
    """The parts of the Word file that are collected while the body is written: pictures and links."""

    def __init__(self, outputs):
        self.outputs, self.rels, self.media, self.next_id, self.line_breaks = outputs, [], {}, 1, 0

    def rel(self, kind, target, external=False):
        rid = f"rId{len(self.rels) + 1}"
        self.rels.append((rid, kind, target, external))
        return rid

    def picture(self, name):
        if name not in self.media:
            path = next((p for p in (self.outputs / "prospectus" / name, HERE / name) if p.exists()), None)
            if path is None:
                raise SystemExit(f"The picture {name} was not found in outputs/prospectus or in prospectus.")
            part = f"media/image{len(self.media) + 1}.png"
            self.media[name] = (part, path.read_bytes(), self.rel("image", part))
        return self.media[name][2]

    def drawing_id(self):
        self.next_id += 1
        return self.next_id


# ----------------------------------------------------------------------------------------------------------------------
# 3. paragraphs, pictures, and tables

def paragraph_xml(p, pkg, before=0.0, page_break=False, second=False):
    runs = tidy(p["runs"])
    ppr = '<w:pageBreakBefore/>' if page_break else ""
    ppr += '<w:widowControl w:val="0"/>'
    sides = ""
    if p["bt"] > 0:
        # Word joins paragraphs that follow each other with the same line above them and then draws the line once only.
        # The second of two such paragraphs gets a colour one step away, which the eye cannot tell, and keeps its line.
        colour = p["btc"][:-1] + ("E" if p["btc"][-1] == "F" else "F") if second else p["btc"]
        sides += f'<w:top w:val="single" w:sz="{eighths(p["bt"])}" w:space="{int(round(p["pt"]))}" w:color="{colour}"/>'
    if p["bb"] > 0:
        sides += f'<w:bottom w:val="single" w:sz="{eighths(p["bb"])}" w:space="{int(round(p["pb"]))}" w:color="{p["bbc"]}"/>'
    if sides:
        ppr += f"<w:pBdr>{sides}</w:pBdr>"
    stops = [r["tab"] for r in runs if "tab" in r]
    if stops:
        ppr += "<w:tabs>" + "".join(f'<w:tab w:val="left" w:pos="{tw(sum(stops[: i + 1]))}"/>' for i in range(len(stops))) + "</w:tabs>"
    ppr += f'<w:spacing w:before="{tw(before)}" w:after="0" w:line="{tw(p["lh"])}" w:lineRule="exact"/>'
    indent, breaks = fit(p, runs)
    if tw(indent) > 0:
        ppr += f'<w:ind w:right="{tw(indent)}"/>'
    if p["al"] in ("right", "end"):
        ppr += '<w:jc w:val="right"/>'
    elif p["al"] == "center":
        ppr += '<w:jc w:val="center"/>'
    mark = {"f": p["f"], "s": p["s"], "c": p["c"]}
    ppr += run_props(mark)
    body, at = "", 0
    for r in runs:
        if "tab" in r:
            body += f"<w:r>{run_props(mark)}<w:tab/></w:r>"
            continue
        pieces, start = [], 0
        for cut in (b - at for b in breaks if at <= b < at + len(r["t"])):
            pieces.append(r["t"][start:cut])
            start = cut + 1 if r["plain"][cut] == " " else cut       # the line break stands for the space
        pieces.append(r["t"][start:])
        line_break = f"<w:r>{run_props(r['key'])}<w:br/></w:r>"
        inner = line_break.join(run_xml(piece, r["key"]) if piece else "" for piece in pieces)
        if r["key"].get("href"):
            rid = pkg.rel("hyperlink", r["key"]["href"], external=True)
            inner = f'<w:hyperlink r:id="{rid}" w:history="1">{inner}</w:hyperlink>'
        body += inner
        at += len(r["t"])
    pkg.line_breaks += len(breaks)
    return f"<w:p><w:pPr>{ppr}</w:pPr>{body}</w:p>"


def spacer_xml(height=1.0):
    """An empty paragraph of a given height: the distance above a table, and the paragraph Word needs after one."""
    return (f'<w:p><w:pPr><w:widowControl w:val="0"/><w:spacing w:before="0" w:after="0" w:line="{max(20, tw(height))}" '
            f'w:lineRule="exact"/><w:rPr><w:sz w:val="2"/><w:szCs w:val="2"/></w:rPr></w:pPr></w:p>')


def picture_xml(b, pkg, before=0.0):
    rid, number = pkg.picture(b["png"]), pkg.drawing_id()
    cx, cy = emu(b["w"]), emu(b["h"])
    line = (f'<a:ln w="{emu(b["line"])}"><a:solidFill><a:srgbClr val="{b["linec"]}"/></a:solidFill></a:ln>' if b.get("line") else "")
    return (f'<w:p><w:pPr><w:widowControl w:val="0"/><w:spacing w:before="{tw(before)}" w:after="0" w:line="240" w:lineRule="auto"/>'
            '<w:rPr><w:sz w:val="2"/><w:szCs w:val="2"/></w:rPr></w:pPr><w:r><w:rPr><w:sz w:val="2"/><w:szCs w:val="2"/></w:rPr>'
            f'<w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:docPr id="{number}" name="Picture {number}" descr={quoteattr(b.get("alt") or "")}/>'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
            f'<pic:nvPicPr><pic:cNvPr id="{number}" name={quoteattr(b["png"])}/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{line}</pic:spPr>'
            '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')


def flow_xml(blocks, top, pkg, page_break=False):
    """Blocks below each other, each at the distance from the block above that the browser measured."""
    out, bottom, last, lined = [], top, None, 0
    for number, b in enumerate(blocks):
        gap = max(0.0, b["y"] - bottom)
        lined = lined + 1 if b["k"] == "p" and b["bt"] > 0 else 0          # how many paragraphs with a line above follow each other
        if b["k"] == "p":
            out.append(paragraph_xml(b, pkg, before=gap, page_break=page_break and number == 0, second=lined % 2 == 0 and lined > 0))
        elif b["k"] == "img":
            out.append(picture_xml(b, pkg, before=gap))
        else:
            if gap >= 0.5 or last == "t":                      # a table has no distance of its own, and two tables would merge
                out.append(spacer_xml(gap))
            out.append(table_xml(b, pkg))
        if b["k"] != "p" or b["h"] > 0:
            bottom = b["y"] + b["h"]
        last = b["k"]
    return out, last


def table_xml(t, pkg):
    edges = sorted({round(c["x"], 1) for row in t["rows"] for c in row["cells"]} | {round(c["x"] + c["w"], 1) for row in t["rows"] for c in row["cells"]})
    merged = [edges[0]]
    for e in edges[1:]:
        if e - merged[-1] > 0.3:
            merged.append(e)
    edges = merged
    marks = [tw(e - edges[0]) for e in edges]                  # the column lines, in twentieths of a point from the left
    nearest = lambda x: min(range(len(edges)), key=lambda i: abs(edges[i] - x))
    grid = "".join(f'<w:gridCol w:w="{marks[i + 1] - marks[i]}"/>' for i in range(len(marks) - 1))
    rows, line_above = "", 0.0
    for row in t["rows"]:
        cells = ""
        for c in row["cells"]:
            first, last = nearest(c["x"]), nearest(c["x"] + c["w"])
            (bt, btc), (br, brc), (bb, bbc), (bl, blc) = c["bor"]
            pad_top, pad_right, pad_bottom, pad_left = c["pad"]
            sides = "".join(f'<w:{name} w:val="single" w:sz="{eighths(width)}" w:space="0" w:color="{colour}"/>' if width > 0 else f'<w:{name} w:val="nil"/>'
                            for name, width, colour in (("top", bt, btc), ("left", bl, blc), ("bottom", bb, bbc), ("right", br, brc)))
            inner, last_kind = flow_xml(c["blocks"], c["y"] + bt + pad_top, pkg)
            if len(c["blocks"]) == 1 and c["blocks"][0].get("tag") == "td":
                pad_right -= c["blocks"][0]["pr"]                  # the paragraph carries this room as its own indent
            if not inner:
                inner = [spacer_xml()]
            elif last_kind == "t":
                inner.append(spacer_xml())                        # Word needs a paragraph after a table: one point high,
                pad_bottom -= 1.0                                 # taken from the cell's margin below
            # Sideways Word measures a cell's margins from the cell's edge, on which the border is centred; the browser measures
            # from inside the border. So the border's width is added to the margin left and right.
            margins = (f'<w:top w:w="{tw(pad_top)}" w:type="dxa"/><w:left w:w="{tw(pad_left + bl)}" w:type="dxa"/>'
                       f'<w:bottom w:w="{tw(max(0.0, pad_bottom))}" w:type="dxa"/><w:right w:w="{tw(pad_right + br)}" w:type="dxa"/>')
            cells += (f'<w:tc><w:tcPr><w:tcW w:w="{marks[last] - marks[first]}" w:type="dxa"/>'
                      + (f'<w:gridSpan w:val="{last - first}"/>' if last - first > 1 else "")
                      + f'<w:tcBorders>{sides}</w:tcBorders><w:tcMar>{margins}</w:tcMar>'
                      + f'<w:vAlign w:val="{"bottom" if c["va"] == "bottom" else "top"}"/></w:tcPr>{"".join(inner)}</w:tc>')
        # Downwards Word counts the line above a row as part of that row, and the line below the last row as part of no
        # row. The browser counts the line below a row as part of it. The row heights are passed on accordingly.
        line_below = max(c["bor"][2][0] for c in row["cells"])
        rows += f'<w:tr><w:trPr><w:cantSplit/><w:trHeight w:val="{tw(row["h"] - line_below + line_above)}" w:hRule="atLeast"/></w:trPr>{cells}</w:tr>'
        line_above = line_below
    zero = '<w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/>'
    return (f'<w:tbl><w:tblPr><w:tblW w:w="{marks[-1]}" w:type="dxa"/><w:tblInd w:w="0" w:type="dxa"/><w:tblLayout w:type="fixed"/>'
            f'<w:tblCellMar>{zero}</w:tblCellMar><w:tblLook w:val="0000" w:firstRow="0" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="1" w:noVBand="1"/>'
            f'</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{rows}</w:tbl>')


# ----------------------------------------------------------------------------------------------------------------------
# 4. the parts of the file

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
EXTERNAL = ' TargetMode="External"'


def document_xml(layout, pkg):
    pages = layout["pages"]
    body = []
    for number, page in enumerate(pages):
        blocks, _ = flow_xml(page["blocks"], page["body"]["y"], pkg, page_break=number > 0)
        body += blocks
    body.append(spacer_xml())                                   # a Word file ends with a paragraph, not with a table
    first, inner = pages[0], pages[1]
    width, height = first["box"]["w"], first["box"]["h"]
    left = inner["body"]["x"] - inner["box"]["x"]
    top = inner["body"]["y"] - inner["box"]["y"]
    right = width - left - inner["body"]["w"]
    head = inner["header"]["y"] - inner["box"]["y"]
    foot = height - (inner["footer"]["box"]["y"] - inner["box"]["y"]) - inner["footer"]["box"]["h"]
    bottom = height - top - inner["body"]["h"] - 4 * 72 / 25.4     # the browser's page ends 4 mm earlier: room for Word's own rounding
    section = ('<w:sectPr><w:headerReference w:type="default" r:id="{h}"/><w:headerReference w:type="first" r:id="{hf}"/>'
               '<w:footerReference w:type="default" r:id="{f}"/><w:footerReference w:type="first" r:id="{ff}"/>'
               f'<w:pgSz w:w="{tw(width)}" w:h="{tw(height)}"/>'
               f'<w:pgMar w:top="{tw(top)}" w:right="{tw(right)}" w:bottom="{tw(bottom)}" w:left="{tw(left)}" w:header="{tw(head)}" w:footer="{tw(foot)}" w:gutter="0"/>'
               '<w:pgNumType w:start="0"/><w:titlePg/></w:sectPr>')
    return f'{HEAD}<w:document {NS}><w:body>{"".join(body)}{section}</w:body></w:document>', body


def header_xml(page, pkg):
    return f'{HEAD}<w:hdr {NS}>{paragraph_xml(page["header"], pkg)}</w:hdr>'


def footer_xml(page, pkg):
    f = page["footer"]
    mark = {"f": "sans", "s": f["s"], "c": f["c"]}
    left = "".join(run_xml(r["t"], r["key"]) for r in tidy(f["left"]))
    right = "".join(r["t"] for r in tidy(f["right"]))
    found = re.fullmatch(r"(\d+)(\D.*)", right)                # "3 / 7": the page number is Word's own, the rest is text
    field = (f'<w:r>{run_props(mark)}<w:fldChar w:fldCharType="begin"/></w:r><w:r>{run_props(mark)}<w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
             f'<w:r>{run_props(mark)}<w:fldChar w:fldCharType="separate"/></w:r><w:r>{run_props(mark)}<w:t>{found.group(1)}</w:t></w:r>'
             f'<w:r>{run_props(mark)}<w:fldChar w:fldCharType="end"/></w:r>{run_xml(found.group(2), mark)}')
    ppr = (f'<w:widowControl w:val="0"/><w:tabs><w:tab w:val="right" w:pos="{tw(f["box"]["w"])}"/></w:tabs>'
           f'<w:spacing w:before="0" w:after="0" w:line="{tw(f["lh"])}" w:lineRule="exact"/>{run_props(mark)}')
    return f'{HEAD}<w:ftr {NS}><w:p><w:pPr>{ppr}</w:pPr>{left}<w:r>{run_props(mark)}<w:tab/></w:r>{field}</w:p></w:ftr>'


def empty_part(tag):
    return f'{HEAD}<w:{tag} {NS}>{spacer_xml()}</w:{tag}>'


def styles_xml(body_size, body_line):
    return (f'{HEAD}<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr>'
            f'<w:rFonts w:ascii="{SANS}" w:hAnsi="{SANS}" w:eastAsia="{SANS}" w:cs="{SANS}"/><w:sz w:val="{half(body_size)}"/><w:szCs w:val="{half(body_size)}"/>'
            '<w:lang w:val="en-GB" w:eastAsia="en-GB" w:bidi="ar-SA"/></w:rPr></w:rPrDefault>'
            f'<w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="{tw(body_line)}" w:lineRule="exact"/></w:pPr></w:pPrDefault></w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
            '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:uiPriority w:val="99"/><w:semiHidden/>'
            '<w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/>'
            '<w:bottom w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style></w:styles>')


SETTINGS = (f'{HEAD}<w:settings {NS}><w:embedTrueTypeFonts/><w:defaultTabStop w:val="720"/><w:characterSpacingControl w:val="doNotCompress"/>'
            '<w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat>'
            '</w:settings>')


def obfuscated(font_bytes, key):
    """A font as Word stores it in a file: the first 32 bytes are combined with the key (ECMA-376, part 4, 2.8.1)."""
    mask = bytes.fromhex(key.strip("{}").replace("-", ""))[::-1]
    data = bytearray(font_bytes)
    for i in range(32):
        data[i] ^= mask[i % 16]
    return bytes(data)


def font_parts():
    """-> (fontTable.xml, its relationships, the font files)."""
    files, rels, by_family = {}, "", {}
    for number, (family, slot, name) in enumerate(FONT_FILES, start=1):
        key = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "quantile-alpha/" + name)).upper() + "}"     # the same key on every build
        files[f"word/fonts/font{number}.odttf"] = obfuscated((ROOT / "static" / name).read_bytes(), key)
        rels += f'<Relationship Id="rId{number}" Type="{REL}font" Target="fonts/font{number}.odttf"/>'
        by_family.setdefault(family, "")
        by_family[family] += f'<w:{slot} r:id="rId{number}" w:fontKey="{key}"/>'
    order = {"embedRegular": 0, "embedBold": 1, "embedItalic": 2}
    table = ""
    for family, slots in by_family.items():
        parts = sorted(re.findall(r"<w:embed\w+ [^>]*/>", slots), key=lambda s: order[re.match(r"<w:(\w+)", s).group(1)])
        kind = "roman" if family == SERIF else "swiss"
        table += f'<w:font w:name="{family}"><w:charset w:val="00"/><w:family w:val="{kind}"/><w:pitch w:val="variable"/>{"".join(parts)}</w:font>'
    return (f'{HEAD}<w:fonts {NS}>{table}</w:fonts>',
            f'{HEAD}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>', files)


def write_docx(layout, outputs, target):
    pkg = Package(outputs)
    h, hf, f, ff = (pkg.rel("header", "header1.xml"), pkg.rel("header", "header2.xml"), pkg.rel("footer", "footer1.xml"), pkg.rel("footer", "footer2.xml"))
    pkg.rel("styles", "styles.xml"); pkg.rel("settings", "settings.xml"); pkg.rel("fontTable", "fontTable.xml")
    inner = layout["pages"][1]
    plain = Package(outputs)                                    # header and footer hold text only
    header, footer = header_xml(inner, plain), footer_xml(inner, plain)
    if plain.rels:
        raise SystemExit("The running header holds a link or a picture, which this script does not write.")
    document, blocks = document_xml(layout, pkg)
    document = document.replace("{h}", h).replace("{hf}", hf).replace("{f}", f).replace("{ff}", ff)
    body_text = next(p for p in inner["blocks"] if p["k"] == "p" and p["tag"] == "p")
    fonts, font_rels, font_files = font_parts()
    rels = "".join(f'<Relationship Id="{rid}" Type="{REL}{kind}" Target={quoteattr(to)}{EXTERNAL if external else ""}/>'
                   for rid, kind, to, external in pkg.rels)
    types = ('<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
             '<Default Extension="odttf" ContentType="application/vnd.openxmlformats-officedocument.obfuscatedFont"/>'
             + "".join(f'<Override PartName="/word/{name}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{kind}+xml"/>'
                       for name, kind in (("document", "document.main"), ("styles", "styles"), ("settings", "settings"), ("fontTable", "fontTable"),
                                          ("header1", "header"), ("header2", "header"), ("footer1", "footer"), ("footer2", "footer")))
             + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>')
    core = (f'{HEAD}<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            f'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{escape(layout["title"])}</dc:title></cp:coreProperties>')
    parts = {
        "[Content_Types].xml": f'{HEAD}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">{types}</Types>',
        "_rels/.rels": (f'{HEAD}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                        f'<Relationship Id="rId1" Type="{REL}officeDocument" Target="word/document.xml"/>'
                        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
                        '</Relationships>'),
        "docProps/core.xml": core,
        "word/document.xml": document,
        "word/_rels/document.xml.rels": f'{HEAD}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>',
        "word/styles.xml": styles_xml(body_text["s"], body_text["lh"]),
        "word/settings.xml": SETTINGS,
        "word/fontTable.xml": fonts,
        "word/_rels/fontTable.xml.rels": font_rels,
        "word/header1.xml": header, "word/header2.xml": empty_part("hdr"),
        "word/footer1.xml": footer, "word/footer2.xml": empty_part("ftr"),
    }
    target.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in parts.items():
            archive.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), text.encode("utf-8"), zipfile.ZIP_DEFLATED)
        for name, data in font_files.items():
            archive.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
        for part, data, _ in pkg.media.values():
            archive.writestr(zipfile.ZipInfo("word/" + part, date_time=(2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_STORED)
    return len(layout["pages"]), len(blocks), len(pkg.media), pkg.line_breaks


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--outputs", default=str(ROOT / "outputs"), help="the notebook's output folder, for the charts (default: outputs)")
    ap.add_argument("--docx", default=None, help="where to write the Word file")
    ap.add_argument("--chrome", default=None, help="path of a Chromium-based browser")
    ap.add_argument("--submission", action="store_true", help="the copy with the student numbers, written to submission/")
    ap.add_argument("--layout-json", default=None, help="also write the layout the browser reported to this file")
    args = ap.parse_args()

    page = HERE / "build" / ("investor_prospectus_submission_word.html" if args.submission else "investor_prospectus_word.html")
    if not page.exists():
        raise SystemExit(f"{page.relative_to(ROOT)} is missing: run prospectus/build_prospectus.py{' --submission' if args.submission else ''} first.")
    target = Path(args.docx) if args.docx else ROOT / ("submission" if args.submission else "") / "investor_prospectus.docx"
    layout = read_layout(page, find_browser(args.chrome))
    if args.layout_json:
        Path(args.layout_json).write_text(json.dumps(layout, indent=1), encoding="utf-8")
    pages, blocks, pictures, line_breaks = write_docx(layout, Path(args.outputs), target)
    print(f"written: {target.relative_to(ROOT) if target.is_relative_to(ROOT) else target} | {pages} pages, {blocks} blocks, {pictures} pictures, "
          f"{line_breaks} line breaks set by hand | {target.stat().st_size / 1e6:.2f} MB | typefaces embedded: {SERIF}, {SANS}")


if __name__ == "__main__":
    sys.exit(main())
