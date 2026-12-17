"""Capture the fictional sample dashboard and a deal comparison from a running app."""

import argparse
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "docs/img"
SIZE = {"width": 1600, "height": 1000}
PROPOSAL = "1800000"


def wait_for_dashboard(page: Page) -> None:
    """Wait for the report and all three Plotly charts, including those below the fold."""
    main = page.get_by_test_id("stMain")
    charts = main.get_by_test_id("stPlotlyChart")
    expect(charts).to_have_count(3, timeout=30_000)
    for index in (0, 1):
        charts.nth(index).locator(".scatterlayer path.point").first.wait_for()
    charts.nth(2).locator(".barlayer path").last.wait_for()
    main.get_by_role("button", name="Download Excel report").wait_for()
    page.locator('[data-stale="true"]:visible, [data-testid="stSpinner"]:visible').first.wait_for(
        state="hidden"
    )
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(450)


def apply_proposal(page: Page, *, animate: bool = False) -> None:
    """Enter the illustrative offer and wait for the matching result after the rerun."""
    main = page.get_by_test_id("stMain")
    field = main.get_by_test_id("stNumberInput").locator("input")
    if animate:
        field.press("ControlOrMeta+a")
        field.press_sequentially(PROPOSAL, delay=110)
    else:
        field.fill(PROPOSAL)
    field.press("Enter")
    expect(main.get_by_test_id("stMetricValue").last).to_have_text("A$57,678", timeout=30_000)
    field.blur()
    wait_for_dashboard(page)


def capture(page: Page, url: str) -> None:
    """Keep the charts and the proposed price adjustment in view in separate stills."""
    IMAGES.mkdir(parents=True, exist_ok=True)
    page.goto(url, wait_until="domcontentloaded")
    wait_for_dashboard(page)
    main = page.get_by_test_id("stMain")
    page.mouse.move(0, 0)
    main.evaluate("el => el.scrollTop = 0")
    for name in ("dashboard", "detail"):
        if name == "detail":
            apply_proposal(page)
            heading = main.get_by_role("heading", name="Deal comparison")
            heading.evaluate("""el => {
                const main = el.closest('[data-testid="stMain"]');
                main.scrollBy({top: el.getBoundingClientRect().top - 76, behavior: 'instant'});
            }""")
            page.wait_for_timeout(350)
        path = IMAGES / f"{name}.png"
        page.screenshot(path=path, animations="disabled")
        print(path.relative_to(ROOT))


def main() -> None:
    """Open the supplied Streamlit URL in Chromium."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", help="Running app URL")
    parser.add_argument("--url", dest="app_url", help="Alternative to the positional URL")
    args = parser.parse_args()
    with sync_playwright() as api:
        browser = api.chromium.launch()
        try:
            page = browser.new_page(viewport=SIZE, device_scale_factor=1)
            capture(page, args.app_url or args.url or "http://127.0.0.1:8501")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
