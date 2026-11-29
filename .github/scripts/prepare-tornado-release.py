from pathlib import Path
import hashlib, io, re, shutil, zipfile, xml.etree.ElementTree as ET
root=Path('new-site')
staging=Path('.release/tornado')
parts=sorted(staging.glob('part-*'))
assert len(parts)==15
archive=b''.join(p.read_bytes() for p in parts)
assert len(archive)==5819135
assert hashlib.sha256(archive).hexdigest()=='1ac91f7f4ee8cbf35465a2c13a1505fb9bb7ae1dc5c4985322d32994689f8a5d'
expected={'index.html','assets/hero.webp','assets/og.jpg','assets/pair.webp','assets/reel-poster.webp','assets/reel-web.mp4','assets/story.webp','assets/team.webp','assets/technique.webp'}
target=root/'directions/mma/tornado'
assert not target.exists(), 'Target already exists; review before changing it.'
with zipfile.ZipFile(io.BytesIO(archive)) as z:
    assert set(z.namelist())==expected and len(z.namelist())==len(expected)
    assert z.testzip() is None
    for name in sorted(expected):
        p=target/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(z.read(name))
        print('EXTRACTED',name, len(z.read(name)),hashlib.sha256(z.read(name)).hexdigest())
def replace_once(s, old, new):
    assert s.count(old)==1, 'Expected exactly one occurrence of '+old[:100]
    return s.replace(old,new,1)
home=root/'index.html'
s=home.read_text()
old='<a class="direction-row" href="/directions/mma/"><span class="index">04</span><div><h3>ММА и единоборства</h3><p>Героев Сталинграда, 6Д · 1-й Конной Армии, 25А</p>'
new='<a class="direction-row" href="/directions/mma/tornado/"><span class="index">04</span><div><h3>ММА и единоборства</h3><p>Торнадо WEST · детские единоборства · Героев Сталинграда, 6Д</p>'
home.write_text(replace_once(s,old,new))
parent=root/'directions/mma/index.html'
s=parent.read_text()
needle='<div class="hero-actions"><a class="button button-primary" href="/#clubs" >'
replacement='<div class="hero-actions"><a class="button button-primary" href="/directions/mma/tornado/">Торнадо WEST — детские единоборства<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M12 5l7 7-7 7"/></svg></a><a class="button button-secondary" href="/#clubs" >'
parent.write_text(replace_once(s,needle,replacement))
# Use the exact already approved network analytics block and favicon links.
counter=re.search(r'<!-- Yandex\.Metrika counter -->.*?<!-- /Yandex\.Metrika counter -->',s,re.S)
noscript=re.search(r'<noscript><div><img src="https://mc\.yandex\.ru/watch/99482953".*?</noscript>',s,re.S)
favicons=re.search(r'<link rel="icon" href="/assets/favicons/v1/favicon.ico".*?<link rel="apple-touch-icon" href="/assets/favicons/v1/apple-touch-icon.png" sizes="180x180">',s,re.S)
assert counter and noscript and favicons
page=target/'index.html'
p=page.read_text()
assert '99482953' not in p
assert 'https://liniyasporta.ru/directions/mma/tornado/' in p
p=replace_once(p,'</head>',favicons.group(0)+'\n'+counter.group(0)+'\n<script defer src="/assets/ls-analytics.js?v=20261124"></script>\n</head>')
p=replace_once(p,'<body>','<body>\n'+noscript.group(0))
page.write_text(p)
# Add one sitemap entry, preserve every existing entry.
sitemap=root/'sitemap.xml'
x=sitemap.read_text()
url='https://liniyasporta.ru/directions/mma/tornado/'
assert url not in x
entry='  <url>\n    <loc>'+url+'</loc><lastmod>2026-11-29</lastmod>\n  </url>\n'
x=replace_once(x,'</urlset>',entry+'</urlset>')
ET.fromstring(x)
sitemap.write_text(x)
for name in expected:
    assert (target/name).is_file()
assert '/directions/mma/tornado/' in home.read_text()
assert '/directions/mma/tornado/' in parent.read_text()
shutil.rmtree(staging)
print('Prepared verified release: nine files plus three integration files, and existing analytics.')
