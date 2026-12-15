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
        for selector in ['.hero a', 'header a:last-child', '.brand', '.route:first-child']:
            assert 'noindex' in page.locator('meta[name="robots"]').get_attribute('content')
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.click(selector)
        assert page.locator('article a[href^="https://"]').count() == 7
        assert page.locator('[data-job=monthly]').get_attribute('aria-pressed') == 'true'
        assert page.locator('[data-job=monthly]').bounding_box()['height'] >= 44
        assert page.locator('[data-job=monthly]').evaluate('b=>getComputedStyle(b).backgroundColor') == 'rgb(17, 62, 57)'
        page.select_option('#area','other')
        assert page.locator('article:visible').count()==0
        page.click('#reset')
        assert page.locator('article:visible').count()==3
        if os.getenv('TN_SCREEN'):
            page.screenshot(path=f"{os.environ['TN_SCREEN']}-guide-{width}.png",full_page=True)
        for i, n in enumerate([3, 3, 1, 2, 2]):
            page.locator("button").nth(i).click()
            for area in ['arms','other','union','anderson','claiborne','campbell','grainger','all']:
                page.select_option('#area', area)
                assert page.locator('article:visible').count() == n-int(area=='other' and i in (1,2))
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), (i,area,width)
                if area=='arms' and i in (3,4):
                    assert '0 with stated coverage' in page.inner_text('#count')
                if area in ('union','anderson','claiborne','campbell','grainger'):
                    stated = page.locator('article:visible').filter(has_text='County listed')
                    assert stated.count() == int(i in (0,1,4))
                    if stated.count():
                        assert stated.locator('h2').inner_text() == 'Norris Lake Dock Watchers'
        page.click('.cost-link a')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if os.getenv('TN_SCREEN'):
            page.screenshot(path=f"{os.environ['TN_SCREEN']}-cost-{width}.png",full_page=True)
        for months, visits, expected in [('1','1','visit costs $40 less'),('1','2','plan costs $60 less'),
                                         ('5','7','Same cost'),('0','1','whole numbers'),('3','1.5','whole numbers')]:
            page.fill('#months',months)
            page.fill('#visits',visits)
            assert expected in page.inner_text('#comparison')
        page.click('footer a')
        assert page.locator('article').count()==3
        print(width,'navigation + 40 filters pass')
    # Exercise real URL state against an intercepted test origin, without a server.
    hosted = browser.new_page()
    def fixture(route):
        from urllib.parse import urlsplit
        path = urlsplit(route.request.url).path.strip("/")
        file = root / path
        if file.is_dir():
            file = file / "index.html"
        if not file.resolve().is_relative_to(root) or not file.is_file():
            return route.abort()
        route.fulfill(path=file)
    hosted.route("https://guide.test/**", fixture)
    hosted.goto("https://guide.test/norris-lake/dock-care/?job=monthly&area=arms&utm_source=qa")
    assert hosted.locator("article:visible").count() == 1
    hosted.click('[data-job=clean]')
    hosted.select_option('#area', 'union')
    assert 'area=union' in hosted.url and 'job=clean' in hosted.url
    hosted.reload()
    assert hosted.locator("article:visible").count() == 2
    assert hosted.input_value('#area') == 'union'
    hosted.click('#reset')
    assert hosted.url.endswith('?utm_source=qa')
    hosted.goto("https://guide.test/norris-lake/dock-care/?job=unknown&area=unknown")
    assert hosted.locator("article:visible").count() == 3
    assert hosted.input_value('#area') == 'all'
    print('Share links, reload, invalid filters and campaign preservation passed')
    browser.close()
