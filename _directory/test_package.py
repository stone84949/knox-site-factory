"""Check release metadata without a browser: python -B test_package.py"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit
from zipfile import ZipFile

here = Path(__file__).resolve().parent
base = 'https://tnserviceguide.com/'
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / 'launch.zip'
    subprocess.run([sys.executable, '-B', str(here / 'package.py'), str(out),
                    '--release-domain', 'tnserviceguide.com'], check=True, capture_output=True)
    files = {name: ZipFile(out).read(name).decode() for name in ZipFile(out).namelist() if not name.endswith('.png')}
    with ZipFile(out) as archive:
        for card in ('guide.png','norris.png','douglas.png'):
            image = archive.read(card)
            assert image.startswith(b'\x89PNG') and image[16:24] == bytes.fromhex('000004b000000276')
    assert all('goatcounter.com' not in body for body in files.values())
    measured = Path(tmp) / 'measured.zip'
    command = [sys.executable, '-B', str(here / 'package.py'), str(measured), '--goatcounter']
    for flags in (['example'], ['example.invalid', '--release-domain', 'tnserviceguide.com']):
        assert subprocess.run(command + flags, capture_output=True).returncode != 0
    subprocess.run(command + ['example', '--release-domain', 'tnserviceguide.com'], check=True, capture_output=True)
    with ZipFile(measured) as archive:
        for name in files:
            if name.endswith('.html'):
                body = archive.read(name).decode()
                assert body.count('https://example.goatcounter.com/count') == 1
                assert "set('p', '/" + name.removesuffix('index.html') + "')" in body
                assert 'location.search' not in body.split('const target = new URL')[-1]
        assert 'GoatCounter counts' in archive.read('about/index.html').decode()
    preview = Path(tmp) / 'preview.zip'
    subprocess.run([sys.executable, '-B', str(here / 'package.py'), str(preview)],
                   check=True, capture_output=True)
    for name in ZipFile(preview).namelist():
        if name.endswith('.html'):
            page = ZipFile(preview).read(name).decode()
            for leak in ('ld+json', 'og:', 'twitter:', 'canonical'):
                assert leak not in page, f'preview leaked {leak}: {name}'

pages = {name: page for name, page in files.items() if name.endswith('index.html')}
assert len(pages) == 33
# A fixed page label survives email forwarding without attaching visitor data.
inquiries = {'home-watch': 'Home watch', 'home-watch-cost': 'Home watch cost',
             'rental-turnover': 'Rental turnover'}
assert {name for name, html in pages.items() if 'mailto:' in html} == {
    'about/index.html', *(f'norris-lake/{slug}/index.html' for slug in inquiries)}
for slug, label in inquiries.items():
    html = pages[f'norris-lake/{slug}/index.html']
    link, = re.findall(r'href="(mailto:[^"]+)"', html)
    mail = urlsplit(link)
    assert mail.path == 'hello@knoxsitefactory.com' and not mail.fragment
    assert parse_qs(mail.query, keep_blank_values=True, strict_parsing=True) == {
        'subject': ['TN Guide - Homeowners - Norris Lake - ' + label]}
    assert 'ask before sharing' in html and 'access codes' in html
graphs = {}
for name, page in pages.items():
    url = base + name.removesuffix('index.html')
    for link in re.findall(r'(?:href|src)="([^"]+)"', page):
        dest = urlsplit(urljoin(url, link))
        if dest.hostname != 'tnserviceguide.com':
            continue
        target = dest.path.lstrip('/') + ('index.html' if dest.path.endswith('/') else '')
        assert target in files, (name, link)
        if dest.fragment:
            assert f'id="{dest.fragment}"' in files[target], (name, link)
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
    assert len(blocks) == 1, name
    graph = {node['@type']: node for node in json.loads(blocks[0])['@graph']}
    graphs[name] = graph
    assert graph['WebPage']['url'] == url and graph['WebPage']['@id'] == url, name
    assert graph['WebSite']['url'] == base
    assert f'<meta property="og:url" content="{url}">' in page, name
    assert page.count('<meta property="og:title"') == 1 and '<meta name="twitter:card" content="summary_large_image">' in page
    card = 'norris' if name.startswith('norris-lake/') else 'douglas' if name.startswith('douglas-lake/') else 'guide'
    assert f'property="og:image" content="{base}{card}.png"' in page
    assert f'name="twitter:image" content="{base}{card}.png"' in page
    assert 'rewardlawn.com' not in page and 'Reward Landscaping' not in page
    assert graph['WebSite']['sameAs'][0] in pages['about/index.html']
    assert page.index('ld+json') < page.index('</head>'), name
    crumbs = graph['BreadcrumbList']['itemListElement']
    assert [c['position'] for c in crumbs] == list(range(1, len(crumbs) + 1))
    assert crumbs[0]['item'] == base and crumbs[-1]['item'] == url, name

# Only operator listings become businesses; questions and map links never do.
def businesses(name):
    items = graphs[name].get('ItemList', {}).get('itemListElement', [])
    return [i['item'] for i in items]

for slug, first in {
    'andersonville': 'Sequoyah Marina', 'lafollette': 'Shanghai Resort',
    'maynardville': 'Hickory Star Marina', 'sharps-chapel': 'Sunset Bay Property Owners Association',
    'speedwell': 'Flat Hollow Marina', 'jacksboro': 'Indian River Marina',
    'rocky-top': 'Mountain Lake Marina', 'new-tazewell': 'Straight Creek Marina',
    'norris': 'Norris Dam Marina', 'caryville': 'Twin Cove Resort & Marina',
    'clinton': 'Weekend RV Center', 'harrogate': 'Lenz Cleaning', 'tazewell': 'Tazewell Storage LLC',
}.items():
    name = f'norris-lake/{slug}/index.html'
    assert f'href="{slug}/"' in pages['norris-lake/index.html']
    assert businesses(name)[0]['name'] == first
    assert graphs[name]['WebPage']['dateModified'] == '2026-12-15'
    assert f'<loc>{base}norris-lake/{slug}/</loc>' in files['sitemap.xml']
    assert all(b['url'].startswith('https://') and '.pdf' not in b['url'] for b in businesses(name))
    assert 'index.html' not in pages[name]
assert 'reserved' in pages['norris-lake/sharps-chapel/index.html'] or 'reserves' in pages['norris-lake/sharps-chapel/index.html']
assert 'different annual launch prices' in pages['norris-lake/maynardville/index.html']
for town, providers in {
    'dandridge': ['Lighthouse Pointe Marina'],
    'newport': ['Funny Farm RV & Tiny Home Park', 'USA Storage Solutions'],
    'sevierville': ['Lakeside RV Resort & Marina', 'Sevierville Boat and RV Storage'],
    'white-pine': ['White Pine Storage'],
}.items():
    path = f'douglas-lake/{town}/index.html'
    assert [b['name'] for b in businesses(path)] == providers
    crumbs = graphs[path]['BreadcrumbList']['itemListElement']
    assert crumbs[1]['item'] == base + 'douglas-lake/'
    assert f'href="{town}/"' in pages['douglas-lake/index.html']
    assert f'<loc>{base}douglas-lake/{town}/</loc>' in files['sitemap.xml']
marinas = businesses('norris-lake/marinas/index.html')
assert [m['name'] for m in marinas] == ['Sequoyah Marina', 'Waterside Marina', 'Shanghai Resort',
    'Springs Dock & Resort', 'Whitman Hollow Marina', 'Hickory Star Marina', 'Straight Creek Marina',
    'Norris Dam Marina', 'Mountain Lake Marina', 'Flat Hollow Marina', 'Indian River Marina', 'Twin Cove Resort & Marina']
assert marinas[8]['address']['addressLocality'] == 'Rocky Top'
assert marinas[0]['address'] == {'@type': 'PostalAddress', 'streetAddress': '336 Lakeview Lane',
                                 'addressLocality': 'Andersonville', 'addressRegion': 'TN', 'addressCountry': 'US'}
assert all(m['@type'] == 'LocalBusiness' for m in marinas)
assert all('google.com' not in m['url'] for m in marinas)
assert marinas[0]['url'] == 'https://sequoyahmarina.com/amenities/'
assert [b['name'] for b in businesses('norris-lake/boat-service/index.html')] == ['No Wake Marine', 'Aquaknox Marine']
assert [b['name'] for b in businesses('norris-lake/dock-care/index.html')] == [
    'TriStar Renovations & Boat Docks', 'Norris Lake Dock Adjustments', 'Norris Lake Dock Watchers']
assert [b['name'] for b in businesses('norris-lake/boat-lifts/index.html')] == [
    'TriStar Renovations & Boat Docks', 'Volunteer Marine & Salvage', 'Lifetime Docks']
# Listings without an address are organizations, not addressable places.
assert all(b['@type'] == 'Organization' and 'address' not in b for b in businesses('norris-lake/boat-lifts/index.html'))
# Provider names exclude editorial labels. The price explainer is not a second provider.
for slug, names in {
    'storm-checks': ['Lenz Cleaning'],
    'boat-detailing': ['Norris Lake Pressure Washing', 'Knoxville Boat Detail LLC'],
    'boat-storage': ['Anchor Outdoors', 'Water’s Edge Boat & RV Storage'],
    'home-watch': ['True-Grit Services', 'Lenz Cleaning'],
    'rental-turnover': ['Lenz Cleaning', 'True-Grit Services', 'Rent Norris Lake House', 'Norris Lake Villas'],
    'home-watch-cost': ['True-Grit Services'],
}.items():
    entries = businesses(f'norris-lake/{slug}/index.html')
    assert [item['name'] for item in entries] == names, slug
    assert all(item['@type'] == 'Organization' and 'address' not in item for item in entries)
    assert all(item['url'].startswith('https://') and not item['url'].startswith(base) for item in entries)
    assert graphs[f'norris-lake/{slug}/index.html']['WebPage']['dateModified'] == '2026-12-15'
# Unmarked articles (questions, policies, price notes) never become businesses.
for unmarked in ('norris-lake/landscaping/index.html', 'about/index.html', 'norris-lake/dock-adjustment-cost/index.html'):
    assert businesses(unmarked) == [], unmarked
assert all('price' not in json.dumps(b).lower() for name in pages for b in businesses(name))

# Dates come only from the visible "checked" line, never invented.
assert graphs['norris-lake/marinas/index.html']['WebPage']['dateModified'] == '2026-12-15'
assert graphs['norris-lake/dock-care/index.html']['WebPage']['dateModified'] == '2026-12-14'
assert graphs['norris-lake/dock-adjustment-cost/index.html']['WebPage']['dateModified'] == '2026-12-15'
assert 'dateModified' not in graphs['about/index.html']['WebPage']
sitemap = files['sitemap.xml']
assert sitemap.count('<url>') == 33
assert '<loc>https://tnserviceguide.com/norris-lake/marinas/</loc><lastmod>2026-12-15</lastmod>' in sitemap
assert '<loc>https://tnserviceguide.com/about/</loc></url>' in sitemap
print('Release metadata: 33 pages, structured data, previews and sitemap dates pass')
