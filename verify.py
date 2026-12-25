"""Check article integrity, generated local links, image files, RSS and sitemap."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from xml.etree import ElementTree as ET
from projects import PROJECTS
from journal import BLOG_PATHS, ISSUE
from issue_01 import SOURCES, CHAPTERS
import hashlib
import re
import json

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'dist'
class Links(HTMLParser):
    def __init__(self): super().__init__(); self.links=[]
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ('href','src') and v: self.links.append(v)

def verify():
    config=json.loads((ROOT/'site.json').read_text())
    base=config['url'].rstrip('/')
    articles=[ROOT/'content'/slug/'article.json' for slug in config['articles']]
    expected={base+'/articles/'+slug+'/' for slug in config['articles']}
    blog_pages = {base+path for path in BLOG_PATHS}
    issue = (OUT / ISSUE.strip('/') / 'index.html').read_text(encoding='utf-8')
    assert (OUT / 'assets/journal/cover.png').stat().st_size > 0
    assert len({entry[2] for entry in SOURCES}) == len(SOURCES)
    for key, user, post_id, *_ in SOURCES:
        assert f'https://x.com/{user}/status/{post_id}' in issue
        assert f'id="{key}"' in issue
    for key, *_ in CHAPTERS:
        assert f'href="#{key}"' in issue
        assert any(source[0] == key for source in SOURCES)
    pages=expected | {base+'/projects/'+slug+'/' for slug in PROJECTS} | {base+'/'} | blog_pages
    assert {base+'/'+f.parent.relative_to(OUT).as_posix()+'/' for f in (OUT/'articles').rglob('index.html')}==expected
    for url in pages:
        folder=OUT/url[len(base)+1:]
        html=(folder/'index.html').read_text()
        assert f'<link rel="canonical" href="{url}">' in html
        data=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',html).group(1))
        assert data['url'].rstrip('/')==url.rstrip('/')
        note = config['articles'].get(folder.name, {})
        if note.get('role') == '译':
            assert data['author']['name'] == note['original_author'] and data['translator']['name'] == 'Sylan'
        else:
            assert data['author']['name']=='Sylan'
        assert html.count('<h1>')==1 and (folder/'index.txt').stat().st_size>0
        for anchor in re.findall(r'href="#([^"]+)"',html):
            assert f'id="{anchor}"' in html, (url,anchor)
        if url in expected or url==base+'/':
            assert '/projects/' not in html and '精选项目' not in html
    for name in ('index.txt', 'llms.txt'):
        directory=(OUT/name).read_text()
        assert '/projects/' not in directory and all(url in directory for url in expected)
    for f in OUT.rglob('*'):
        if f.suffix in ('.html','.xml','.txt'):
            assert not re.search('粉丝增长|加我微信|扫码入群|阅读人数|各平台主页|Linktree|订阅用户',f.read_text()), f
    if not articles: raise ValueError('Cannot deploy an empty blog')
    for file in articles:
        p=json.loads(file.read_text(encoding='utf-8')); raw=(file.parent/'body.html').read_text(encoding='utf-8').encode('utf-8')
        assert p['status'] in {'published_verified', 'blog_original'} and p['text_preserved']
        if p['status'] == 'blog_original':
            assert p['source_url'] == f"https://ningsiyuan1024.github.io/articles/{p['slug']}/", file
        assert hashlib.sha256(raw).hexdigest()==p['body_sha256'], file
        assert (OUT/'articles'/p['slug']/'index.html').is_file(), file
    checked=0
    for file in OUT.rglob('*.html'):
        parser=Links(); parser.feed(file.read_text(encoding='utf-8'))
        for link in parser.links:
            u=urlsplit(link)
            if u.scheme or u.netloc or not u.path: continue
            target=(OUT/unquote(u.path).lstrip('/')) if u.path.startswith('/') else file.parent/unquote(u.path)
            if target.is_dir(): target=target/'index.html'
            assert target.is_file(), f'Broken link in {file}: {link}'
            checked+=1
    rss=ET.parse(OUT/'feed.xml'); sitemap=ET.parse(OUT/'sitemap.xml')
    assert {node.text for node in rss.findall('./channel/item/link')}==expected
    assert {node.text for node in sitemap.findall('.//{*}loc')}==expected | {base+'/'} | blog_pages
    assert len(rss.findall('./channel/item'))==len(articles)
    assert len(sitemap.getroot())==len(articles)+1+len(blog_pages)
    for slug in PROJECTS:
        for ext in ('html', 'txt'):
            assert (OUT/'projects'/slug/f'index.{ext}').is_file()
    print(json.dumps({'articles_verified':len(articles),'local_links_verified':checked,'rss':'passed','sitemap':'passed'}))

if __name__=='__main__': verify()
