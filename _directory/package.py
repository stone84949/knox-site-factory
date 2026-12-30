"""Assemble an offline zip. Never changes DNS, source files, or hosting."""
import argparse
import json
import re
from datetime import datetime
from html import escape, unescape
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED


def text(fragment):
    return unescape(re.sub(r'<[^>]+>', '', fragment)).strip()


def checked_date(page):
    """Only the visible small-print 'checked' line may date a page (used as last verified)."""
    found = re.search(r'<small>[^<]*\b[Cc]hecked ([A-Z][a-z]+ \d{1,2}, \d{4})', page)
    return datetime.strptime(found.group(1), '%B %d, %Y').date().isoformat() if found else None


def listings(page):
    """Only articles marked data-listing are operator listings; they must name and link the operator."""
    found = []
    for attrs, article in re.findall(r'<article\b([^>]*\bdata-listing\b[^>]*)>(.*?)</article>', page, re.S):
        name = re.search(r'<h2\b[^>]*>(.*?)</h2>', article, re.S)
        links = [link for link in re.findall(r'href="(https://[^"]+)"', article)
                 if not link.startswith('https://www.google.com/maps')]
        if not name or not links:
            raise ValueError('data-listing needs an h2 name and an operator link')
        business = {'@type': 'Organization', 'name': text(name.group(1)), 'url': unescape(links[0])}
        address = re.search(r'class="address">(.*?)</p>', article, re.S)
        if address:
            # "336 Lakeview Lane, Andersonville, TN" -> street, town, state
            street, town, state = [part.strip() for part in text(address.group(1)).rsplit(',', 2)]
            business['@type'] = 'LocalBusiness'
            business['address'] = {'@type': 'PostalAddress', 'streetAddress': street,
                                   'addressLocality': town, 'addressRegion': state, 'addressCountry': 'US'}
        found.append(business)
    return found


def release_metadata(page, url, base):
    title = text(re.search(r'<title>(.*?)</title>', page, re.S).group(1))
    description = re.search(r'<meta name="description" content="([^"]*)"', page)
    crumbs = [('TN Service Guide', base)]
    for slug, lake in [('norris-lake/', 'Norris Lake'), ('douglas-lake/', 'Douglas Lake')]:
        if url.startswith(base + slug) and url != base + slug:
            crumbs.append((lake, base + slug))
    if url != base:
        crumbs.append((text(re.search(r'<h1>(.*?)</h1>', page, re.S).group(1)), url))
    webpage = {'@type': 'WebPage', '@id': url, 'url': url, 'name': title,
               'isPartOf': {'@id': base + '#website'}, 'breadcrumb': {'@id': url + '#breadcrumb'}}
    if description:
        webpage['description'] = unescape(description.group(1))
    if checked_date(page):
        webpage['dateModified'] = checked_date(page)
    graph = [{'@type': 'WebSite', '@id': base + '#website', 'url': base, 'name': 'TN Service Guide',
              'sameAs': ['https://www.facebook.com/TNServiceGuide/'],
              'publisher': {'@type': 'Organization', 'name': 'Knox Site Factory'}},
             webpage,
             {'@type': 'BreadcrumbList', '@id': url + '#breadcrumb', 'itemListElement': [
                 {'@type': 'ListItem', 'position': i, 'name': name, 'item': link}
                 for i, (name, link) in enumerate(crumbs, 1)]}]
    businesses = listings(page)
    if businesses:
        webpage['mainEntity'] = {'@id': url + '#listings'}
        graph.append({'@type': 'ItemList', '@id': url + '#listings', 'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'item': business}
            for i, business in enumerate(businesses, 1)]})
    data = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False)
    card = {'norris-lake': 'norris', 'douglas-lake': 'douglas'}.get(url.removeprefix(base).split('/')[0], 'guide')
    image = base + card + '.png'
    alt = {'norris': 'Norris Lake', 'douglas': 'Douglas Lake', 'guide': 'East Tennessee lakes'}[card]
    tags = [f'<meta property="og:type" content="website">',
            f'<meta property="og:site_name" content="TN Service Guide">',
            f'<meta property="og:title" content="{escape(title)}">',
            f'<meta property="og:url" content="{url}">',
            f'<meta property="og:image" content="{image}">',
            f'<meta property="og:image:alt" content="TN Service Guide · {alt}">',
            '<meta property="og:image:width" content="1200">',
            '<meta property="og:image:height" content="630">',
            f'<meta name="twitter:image" content="{image}">',
            f'<meta name="twitter:image:alt" content="TN Service Guide · {alt}">',
            '<meta name="twitter:card" content="summary_large_image">']
    if description:
        tags.insert(3, f'<meta property="og:description" content="{description.group(1)}">')
    tags.append('<script type="application/ld+json">' + data.replace('</', '<\\/') + '</script>')
    return page.replace('</head>', '\n'.join(tags) + '\n</head>', 1)

parser = argparse.ArgumentParser()
parser.add_argument('output', type=Path)
parser.add_argument('--release-domain', choices=['tnserviceguide.com'],
                    help='Only after registration, launch approval and release guard.')
parser.add_argument('--goatcounter', help='Verified account name for an approved release only')
args = parser.parse_args()
if args.goatcounter is not None and (not args.release_domain or
        not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', args.goatcounter)):
    parser.error('A release and a valid GoatCounter site name are required')
root = Path(__file__).resolve().parent / 'site'
files = {path.relative_to(root).as_posix():path.read_bytes()
         for path in root.rglob('*') if path.is_file()}
if set(files) != {'index.html','about/index.html','norris-lake/dock-care/index.html',
                      'norris-lake/index.html','norris-lake/marinas/index.html',
                      'douglas-lake/index.html','douglas-lake/dandridge/index.html',
                      'douglas-lake/newport/index.html','douglas-lake/white-pine/index.html',
                      'douglas-lake/sevierville/index.html',
                      'norris-lake/andersonville/index.html','norris-lake/lafollette/index.html',
                      'norris-lake/maynardville/index.html','norris-lake/sharps-chapel/index.html',
                      'norris-lake/speedwell/index.html','norris-lake/jacksboro/index.html',
                      'norris-lake/new-tazewell/index.html','norris-lake/norris/index.html',
                      'norris-lake/rocky-top/index.html','norris-lake/caryville/index.html',
                      'norris-lake/clinton/index.html','norris-lake/harrogate/index.html',
                      'norris-lake/tazewell/index.html',
                      'norris-lake/boat-service/index.html','norris-lake/boat-lifts/index.html',
                      'norris-lake/home-watch/index.html','norris-lake/home-watch-cost/index.html',
                      'norris-lake/storm-checks/index.html','norris-lake/landscaping/index.html',
                      'norris-lake/boat-detailing/index.html','norris-lake/boat-storage/index.html',
                      'norris-lake/rental-turnover/index.html','guide.png','norris.png','douglas.png','cabin.svg','icon.svg','lake.svg','guide.css','robots.txt','norris-lake/dock-adjustment-cost/index.html'}:
    raise ValueError('Unexpected site file set')
if args.release_domain:
    base = 'https://' + args.release_domain + '/'
    urls = []
    lastmod = {}
    for name in sorted(files):
        if not name.endswith('index.html'):
            continue
        url = base + name.removesuffix('index.html')
        urls.append(url)
        page = files[name].decode()
        marker = '<meta name="robots" content="noindex,nofollow">'
        if page.count(marker) != 1 or 'Private preview · ' not in page:
            raise ValueError('Review template before packaging')
        page = page.replace(marker, f'<link rel="canonical" href="{url}">')
        # Publish the same clean paths we advertise in the sitemap.
        page = page.replace('Private preview · ', '').replace('href="index.html"', 'href="/"')
        page = page.replace('/index.html"', '/"').replace('/index.html?', '/?').replace('/index.html#', '/#')
        lastmod[url] = checked_date(page)
        page = release_metadata(page, url, base)
        if args.goatcounter:
            # Use only the known sitemap path. Never read the visit URL or form values.
            path = '/' + name.removesuffix('index.html')
            counter = '''<script>
(() => {
  if (navigator.doNotTrack === '1' || navigator.globalPrivacyControl) return
  const target = new URL('https://ACCOUNT.goatcounter.com/count')
  target.searchParams.set('p', 'PAGE_PATH')
  target.searchParams.set('rnd', Math.random())
  if (document.referrer) {
    const source = new URL(document.referrer)
    if (['http:', 'https:'].includes(source.protocol) && source.hostname !== location.hostname)
      target.searchParams.set('r', source.protocol + '//' + source.hostname + '/')
  }
  const pixel = new Image()
  pixel.referrerPolicy = 'no-referrer'
  pixel.src = target.href
})()
</script>'''.replace('ACCOUNT', args.goatcounter).replace('PAGE_PATH', path)
            page = page.replace('</body>', counter + '</body>')
            if name == 'about/index.html':
                page = page.replace('Filters run on your device.', 'GoatCounter counts page views and referring sites when available. We send the page path and referring hostname without search terms or form entries. Filters run on your device.')
        files[name] = page.encode()
    entries = ''.join(f'<url><loc>{url}</loc>' + (f'<lastmod>{lastmod[url]}</lastmod>' if lastmod[url] else '')
                      + '</url>' for url in urls)
    files['sitemap.xml'] = f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>'.encode()
    files['robots.txt'] = f'User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n'.encode()
with ZipFile(args.output, 'x', ZIP_DEFLATED) as archive:
    for name, data in files.items():
        archive.writestr(name,data)
print('Created', args.output)
