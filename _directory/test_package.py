"""Check release metadata without a browser: python -B test_package.py"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

here = Path(__file__).resolve().parent
base = 'https://tnserviceguide.com/'
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / 'launch.zip'
    subprocess.run([sys.executable, '-B', str(here / 'package.py'), str(out),
                    '--release-domain', 'tnserviceguide.com'], check=True, capture_output=True)
    files = {name: ZipFile(out).read(name).decode() for name in ZipFile(out).namelist()}
    preview = Path(tmp) / 'preview.zip'
    subprocess.run([sys.executable, '-B', str(here / 'package.py'), str(preview)],
                   check=True, capture_output=True)
    for name in ZipFile(preview).namelist():
        if name.endswith('.html'):
            page = ZipFile(preview).read(name).decode()
            assert 'ld+json' not in page and 'og:url' not in page, f'preview leaked metadata: {name}'

pages = {name: page for name, page in files.items() if name.endswith('index.html')}
assert len(pages) == 8
graphs = {}
for name, page in pages.items():
    url = base + name.removesuffix('index.html')
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
    assert len(blocks) == 1, name
    graph = {node['@type']: node for node in json.loads(blocks[0])['@graph']}
    graphs[name] = graph
    assert graph['WebPage']['url'] == url and graph['WebPage']['@id'] == url, name
    assert graph['WebSite']['url'] == base
    assert f'<meta property="og:url" content="{url}">' in page, name
    assert page.count('<meta property="og:title"') == 1 and '<meta name="twitter:card" content="summary">' in page
    assert page.index('ld+json') < page.index('</head>'), name
    crumbs = graph['BreadcrumbList']['itemListElement']
    assert [c['position'] for c in crumbs] == list(range(1, len(crumbs) + 1))
    assert crumbs[0]['item'] == base and crumbs[-1]['item'] == url, name

# Only operator listings become businesses; questions and map links never do.
def businesses(name):
    items = graphs[name].get('ItemList', {}).get('itemListElement', [])
    return [i['item'] for i in items]

marinas = businesses('norris-lake/marinas/index.html')
assert [m['name'] for m in marinas] == ['Sequoyah Marina', 'Shanghai Resort', 'Hickory Star Marina',
                                        'Straight Creek Marina', 'Flat Hollow Marina']
assert marinas[0]['address'] == '336 Lakeview Lane, Andersonville, TN'
assert all('google.com' not in m['url'] for m in marinas)
assert marinas[0]['url'] == 'https://sequoyahmarina.com/amenities/'
assert [b['name'] for b in businesses('norris-lake/boat-service/index.html')] == ['No Wake Marine', 'Aquaknox Marine']
assert [b['name'] for b in businesses('norris-lake/dock-care/index.html')] == [
    'TriStar Renovations & Boat Docks', 'Norris Lake Dock Adjustments', 'Norris Lake Dock Watchers']
assert businesses('norris-lake/dock-adjustment-cost/index.html') == []
assert all('price' not in json.dumps(b).lower() for name in pages for b in businesses(name))

# Dates come only from the visible "checked" line, never invented.
assert graphs['norris-lake/marinas/index.html']['WebPage']['dateModified'] == '2026-12-15'
assert graphs['norris-lake/dock-care/index.html']['WebPage']['dateModified'] == '2026-12-14'
assert graphs['norris-lake/dock-adjustment-cost/index.html']['WebPage']['dateModified'] == '2026-12-15'
assert 'dateModified' not in graphs['about/index.html']['WebPage']
sitemap = files['sitemap.xml']
assert sitemap.count('<url>') == 8
assert '<loc>https://tnserviceguide.com/norris-lake/marinas/</loc><lastmod>2026-12-15</lastmod>' in sitemap
assert '<loc>https://tnserviceguide.com/about/</loc></url>' in sitemap
print('Release metadata: 8 pages, structured data, previews and sitemap dates pass')
