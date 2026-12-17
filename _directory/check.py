"""Run with the existing BEAST Playwright installation and Edge."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os

root = Path(__file__).resolve().parent / 'site'
assert 'Disallow: /' in (root / 'robots.txt').read_text()
with sync_playwright() as p:
    browser = p.chromium.launch(channel=os.getenv('TN_BROWSER','msedge'))
    for width in (360, 768, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 900})
        page.goto((root / 'index.html').as_uri())
        assert page.locator(".hero img").evaluate("im=>im.naturalWidth") > 0
        if os.getenv('TN_SCREEN'):
            page.screenshot(path=f"{os.environ['TN_SCREEN']}-{width}.png",full_page=True)
        assert page.locator('.feature img').evaluate('im=>im.naturalWidth')>0
        page.click('.feature a')
        assert page.locator('article h2').all_text_contents()==['True-Grit Services','Lenz Cleaning']
        assert 'dated photos' in page.input_value('#draft')
        page.select_option('#schedule', index=2)
        page.get_by_label('Contractor access').check()
        assert 'a single visit' in page.input_value('#draft') and 'meet a contractor' in page.input_value('#draft')
        page.click('button[type=reset]')
        page.wait_for_function("!document.querySelector('#draft').value.includes('meet a contractor')")
        page.emulate_media(media='print')
        assert page.locator('.sheet').is_visible() and not page.locator('.plan').is_visible()
        page.emulate_media(media='screen')
        if os.getenv('TN_SCREEN'):
            page.screenshot(path=f"{os.environ['TN_SCREEN']}-owner-{width}.png",full_page=True)
        page.locator('.choices a').nth(1).click()
        assert '$586' in page.inner_text('#total')
        page.uncheck('#baseline')
        assert '$387' in page.inner_text('#total')
        for regular, detail, result in [('0','1','$175'), ('12','4','$2,248'), ('13','0','whole numbers'), ('1','5','whole numbers'), ('','1','whole numbers'), ('0.1','0','whole numbers')]:
            page.fill('#regular',regular)
            page.fill('#detail',detail)
            assert result in page.inner_text('#total')
        page.click('.brand')
        page.get_by_role('link', name='Explore Douglas Lake').click()
        assert page.locator('.towns a').count() == 4
        for town in ('Dandridge','Newport','Sevierville','White Pine'):
            page.locator('.towns').get_by_text(town, exact=True).click()
            assert town in page.inner_text('h1'), town
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert page.locator('article a[href^="https://"]').count()==2
            if os.getenv('TN_SCREEN'):
                page.screenshot(path=f"{os.environ['TN_SCREEN']}-{town}-{width}.png")
            page.click('.lake-home')
            assert 'Douglas Lake' in page.inner_text('h1')
        page.click('.brand')
        page.get_by_role('link', name='Explore Norris Lake').click()
        assert page.locator('.lakepaths a').count()==12
        assert page.locator('.towns a').count()==13
        if os.getenv('TN_SCREEN'):
            page.screenshot(path=f"{os.environ['TN_SCREEN']}-hub-{width}.png",full_page=True)
        for link in page.locator('.lakepaths a').evaluate_all('links=>links.map(a=>a.href)'):
            page.goto(link)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert page.locator('h1').count()==1
            assert page.locator('.lake-home').count()==1
        page.click('.lake-home')
        for town in ('Andersonville','LaFollette','Maynardville','Sharps Chapel','Speedwell','Rocky Top','Norris','Jacksboro','New Tazewell',
                     'Caryville','Clinton','Harrogate','Tazewell'):
            page.locator('.towns').get_by_text(town, exact=True).click()
            assert town in page.inner_text('h1'), town
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert page.locator('article[data-listing]').count() >= 2
            if os.getenv('TN_SCREEN'):
                page.screenshot(path=f"{os.environ['TN_SCREEN']}-{town}-{width}.png")
            page.locator('main a[href^="../marinas/"]').click()
            assert page.input_value('#town') == ('' if town in ('Sharps Chapel','Clinton','Harrogate','Tazewell') else town)
            assert page.locator('[data-town]:visible').count() > 0
            page.click('.lake-home')
        page.locator('.towns a').filter(has_text='New Tazewell').click()
        page.locator('main a[href^="../marinas/"]').click()
        assert page.locator('[data-town]:visible').count()==1
        assert page.input_value('#town')=='New Tazewell'
        page.click('button[type=reset]')
        page.locator('[data-town]:visible').nth(4).wait_for()
        hickory = page.locator('[data-town=Maynardville]')
        assert 'Confirm launch rate' in hickory.inner_text()
        assert '$150' not in hickory.inner_text() and '$75' not in hickory.inner_text()
        assert hickory.locator('a[href$=".pdf"]').count() == 1
        page.check('input[value=launch]')
        page.check('input[value=fuel]')
        assert page.locator('[data-town]:visible h2').all_text_contents()==['Shanghai Resort','Springs Dock & Resort','Flat Hollow Marina']
        if os.getenv('TN_SCREEN'):
            page.screenshot(path=f"{os.environ['TN_SCREEN']}-marinas-{width}.png",full_page=True)
        page.select_option('#town','Maynardville')
        assert page.locator('[data-town]:visible').count()==0 and 'No confirmed' in page.inner_text('#matches')
        page.click('.brand')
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
        for slug in ('home-watch', 'home-watch-cost', 'rental-turnover'):
            page.goto((root / 'norris-lake' / slug / 'index.html').as_uri() + '?note=private')
            link = page.locator('aside[data-inquiry] a')
            assert link.is_visible() and 'private' not in link.get_attribute('href')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert page.locator('article[data-listing] a').count() > 0
        print(width,'navigation, 40 filters and three inquiry links pass')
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
    hosted.goto('https://guide.test/norris-lake/marinas/?need=fuel&need=launch&utm_source=qa')
    hosted.select_option('#town','Speedwell')
    hosted.reload()
    assert hosted.locator('[data-town]:visible h2').all_text_contents()==['Flat Hollow Marina']
    hosted.click('button[type=reset]')
    hosted.locator('[data-town]:visible').nth(4).wait_for()
    assert hosted.url.endswith('?utm_source=qa')
    print('Marina filters, shared URLs, location links and empty states passed')
    hosted.goto('https://guide.test/norris-lake/home-watch/')
    hosted.wait_for_load_state('networkidle')
    requests=[]
    hosted.on('request', lambda request: requests.append(request.url))
    hosted.evaluate('''Object.defineProperty(navigator, "clipboard", {value:{writeText: async text=>{window.copiedText=text}}})''')
    hosted.get_by_label('Weather follow-up').check()
    hosted.click('#copy')
    assert hosted.evaluate('window.copiedText')==hosted.input_value('#draft')
    assert 'storm' in hosted.input_value('#draft')
    assert not requests, requests
    hosted.evaluate("() => {navigator.clipboard.writeText=async()=>{throw Error('denied')}}")
    hosted.click('#copy')
    hosted.get_by_text('Text selected.',exact=False).wait_for()
    assert not requests
    print('Owner request, print, cost and clipboard checks passed')
    browser.close()
