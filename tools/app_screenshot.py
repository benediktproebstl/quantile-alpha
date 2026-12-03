"""Take the picture of the tracker app that the prospectus shows (prospectus/app_screenshot.png).

    streamlit run tracker_app.py                       # in one terminal
    python tools/app_screenshot.py http://localhost:8501

The picture shows one changed assumption, equal weights, which the app opens from the scenario link
<app address>/?weighting=equal. So that the numbers can be read at the size of the prospectus, the app is opened in a
narrow window and two parts of the page are cut out and set below each other: the headline value and the app's own
summary of the change. Nothing in the picture is edited.

Needs the packages `playwright` and `pillow` and an installed Google Chrome; none of them is needed to run the app or
the notebook.
"""
import io
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SCENARIO = "?weighting=equal"
WIDTH, SCALE, GAP = 430, 3, 6                      # window width in CSS pixels, device pixels per CSS pixel, gap between the parts


def main(url, out=ROOT / "prospectus" / "app_screenshot.png"):
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": WIDTH, "height": 2400}, device_scale_factor=SCALE)
        page.goto(url.rstrip("/") + "/" + SCENARIO, wait_until="networkidle")
        page.wait_for_selector(".qa-value", timeout=120_000)                 # the headline value is on the page
        page.wait_for_selector(".js-plotly-plot .main-svg", timeout=60_000)   # and the first chart is drawn
        page.wait_for_timeout(1500)
        block = 'div[data-testid="stElementContainer"]'
        parts = [page.locator(block, has=page.locator(".qa-hero")).first,
                 page.locator(block, has=page.locator(".qa-chip")).first]
        shots = [Image.open(io.BytesIO(part.screenshot())).convert("RGB") for part in parts]
        text = " ".join(page.inner_text(".qa-hero").split())[:90] + " | " + " ".join(parts[1].inner_text().split())
        browser.close()
    width = max(s.width for s in shots)
    canvas = Image.new("RGB", (width, sum(s.height for s in shots) + GAP * SCALE * (len(shots) + 1)), "#FFFFFF")
    y = GAP * SCALE
    for s in shots:
        canvas.paste(s, (0, y))
        y += s.height + GAP * SCALE
    canvas.save(out, optimize=True)
    print(f"written: {out} ({canvas.width} x {canvas.height} pixels) | the page shows: {text}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8501")
