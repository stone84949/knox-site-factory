"""Run with the existing BEAST Playwright installation and Edge."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os

root = Path(__file__).resolve().parent / 'site'
assert 'Disallow: /' in (root / 'robots.txt').read_text()
with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge')
    for width in (360, 768, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 900})
        page.goto((root / 'index.html').as_uri())
        assert page.locator("img").evaluate("im=>im.naturalWidth") > 0
        if os.getenv('TN_SCREEN'):
            page.screenshot(path=f"{os.environ['TN_SCREEN']}-{width}.png",full_page=True)
        for selector in ['.hero a', 'header a:last-child', '.brand', '.route']:
            assert 'noindex' in page.locator('meta[name="robots"]').get_attribute('content')
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.click(selector)
        assert page.locator('article a[href^="https://"]').count() == 7
        for i, n in enumerate([3, 3, 1, 2, 2]):
            page.locator("button").nth(i).click()
            for area in ['arms','other','union','anderson','claiborne','campbell','grainger','all']:
                page.select_option('#area', area)
                assert page.locator('article:visible').count() == n-int(area=='other' and i in (1,2))
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), (i,area,width)
                if area=='arms' and i in (3,4):
                    assert '0 with stated coverage' in page.inner_text('#count')
        print(width,'navigation + 40 filters pass')
    browser.close()
