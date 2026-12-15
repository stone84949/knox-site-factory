"""Assemble an offline zip. Never changes DNS, source files, or hosting."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

parser = argparse.ArgumentParser()
parser.add_argument('output', type=Path)
parser.add_argument('--release-domain', choices=['tnserviceguide.com'],
                    help='Only after registration, launch approval and release guard.')
args = parser.parse_args()
root = Path(__file__).resolve().parent / 'site'
files = {path.relative_to(root).as_posix():path.read_bytes()
         for path in root.rglob('*') if path.is_file()}
assert set(files) == {'index.html','about/index.html','norris-lake/dock-care/index.html',
                      'lake.svg','guide.css','robots.txt'}
if args.release_domain:
    base = 'https://' + args.release_domain + '/'
    urls = []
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
        files[name] = page.replace('Private preview · ', '').encode()
    entries = ''.join(f'<url><loc>{url}</loc></url>' for url in urls)
    files['sitemap.xml'] = f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>'.encode()
    files['robots.txt'] = f'User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n'.encode()
with ZipFile(args.output, 'x', ZIP_DEFLATED) as archive:
    for name, data in files.items():
        archive.writestr(name,data)
print('Created', args.output)
