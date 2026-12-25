"""Build a portable static blog from explicitly imported, published articles."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
from xml.etree import ElementTree as ET
import json
import re
import shutil
from projects import PROJECTS, render_projects
from journal import render_blog, BLOG_PATHS

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'dist'
CONFIG = json.loads((ROOT / 'site.json').read_text(encoding='utf-8'))
BASE = CONFIG['url'].rstrip('/')
E = escape

class Text(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts = []
    def handle_data(self, text): self.parts.append(text)

def plain(html):
    p = Text(); p.feed(html)
    return re.sub(r'\s+', ' ', ' '.join(p.parts)).strip()

class ReadableText(Text):
    def handle_starttag(self, tag, attrs):
        if tag in ('h1','h2','h3','h4','p','div','section','blockquote','pre','li','br','label','figcaption','summary','tr','td','th'): self.parts.append('\n')
        if tag=='img':
            src=dict(attrs).get('src','')
            if src:self.parts.append('\n[图片] '+(BASE+src if src.startswith('/') else src)+'\n')
        if tag == 'label': self.parts.append('[ ] ')
        if tag=='span' and dict(attrs).get('class')=='method': self.parts.append('  ')
    def handle_endtag(self, tag):
        if tag in ('p','div','section','h1','h2','h3','h4','li','blockquote','pre'):self.parts.append('\n')

def shell(title, body, path='/', description=None, article=None):
    description = description or CONFIG['description']
    person = {'@type':'Person','@id':BASE+'/#author','name':'Sylan','url':BASE+'/', 'sameAs':['https://github.com/ningsiyuan1024']}
    structured = {'@context':'https://schema.org', '@type':'Blog', '@id':BASE+'/#blog', 'name':'Sylan', 'url':BASE,'inLanguage':'zh-CN','author':person}
    if article:
        original = article['status'] == 'blog_original'
        citations = [article['source_url']]
        structured.update({'@type':'BlogPosting','@id':BASE+path+'#article','url':BASE+path, 'name':title, 'headline':article['title'], 'description':description,'datePublished':article['published_at'], 'mainEntityOfPage':BASE+path, 'isBasedOn':article['source_url'],'citation':citations,'isPartOf':{'@id':BASE+'/#blog'},'image':BASE+(article.get('cover') or '/assets/avatar.png')})
        if original:
            structured.pop('isBasedOn', None)
            structured.pop('citation', None)
        if article.get('original_author'):
            work = {'@type':'Article', 'author':{'@type':'Organization' if article['original_author']=='Anthropic' else 'Person','name':article['original_author']}}
            if article.get('original_date'):
                work['datePublished'] = article['original_date']
            if article.get('original_url'):
                work['url'] = article['original_url']
                structured.setdefault('citation', []).append(work['url'])
            if article['role']=='译':
                structured.update(translationOfWork=work, translator=person, author=work['author'])
            else:
                structured['isBasedOn'] = work
    if path.startswith('/projects/'):
        project = PROJECTS[path.strip('/').split('/')[-1]]
        structured.update({'@type':'WebPage', '@id':BASE+path, 'url':BASE+path, 'name':title,
                           'description':description, 'citation':project[-1][1],
                           'about':{'@type':'SoftwareSourceCode' if project[3]!='agentic-engineering' else 'CreativeWork',
                                    'name':project[1], 'url':'https://github.com/ningsiyuan1024/'+project[3]}})
    robots = 'noindex,follow' if path == '/404.html' else 'index,follow,max-image-preview:large'
    structured_json = json.dumps(structured,ensure_ascii=False).replace('<','\\u003c')
    social_image = BASE + (article.get('cover') or '/assets/avatar.png') if article else BASE + '/assets/avatar.png'
    text_alternate = f'<link rel="alternate" type="text/plain" href="{path}index.txt">' if path.endswith('/') else ''
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)} · Sylan</title><meta name="description" content="{E(description, quote=True)}">
<meta name="theme-color" content="#fcfbf7"><link rel="icon" href="/assets/avatar.png">
<link rel="canonical" href="{BASE}{path}"><link rel="alternate" type="application/rss+xml" title="Sylan" href="/feed.xml">
{text_alternate}<meta name="robots" content="{robots}">
<meta property="og:type" content="{'article' if article else 'website'}"><meta property="og:title" content="{E(title, quote=True)}">
<meta property="og:description" content="{E(description, quote=True)}"><meta property="og:url" content="{BASE}{path}">
<meta property="og:image" content="{social_image}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(title, quote=True)}"><meta name="twitter:description" content="{E(description, quote=True)}"><meta name="twitter:image" content="{social_image}"><link rel="stylesheet" href="/assets/style.css">
<style>.archive-tools{{display:flex;align-items:center;gap:16px}}.archive-tools select{{background:transparent;border:0;border-bottom:1px solid var(--line);color:var(--ink);padding:6px 8px;font:12px inherit}}.topic{{color:var(--accent)}}@media(max-width:700px){{.archive-tools{{gap:5px}}.archive-tools select{{max-width:108px}}}}</style>
<link rel="stylesheet" href="/assets/reading.css">
<script type="application/ld+json">{structured_json}</script></head>
<body><a class="skip" href="#main">跳到正文</a><header class="masthead"><a class="brand" href="/">Sylan<span>.</span></a>
<nav aria-label="主导航"><a href="/#archive-title">文章</a><a href="/blog/">Blog</a><a href="https://github.com/ningsiyuan1024">GitHub ↗</a><a href="/feed.xml">RSS</a></nav></header>
{body}<footer class="footer"><a href="/">Sylan</a><div><a href="https://github.com/ningsiyuan1024">GitHub ↗</a></div><a href="#main" aria-label="回到顶部">↑</a></footer>
<script src="/assets/app.js" defer></script></body></html>'''

def write(path, content):
    dest = OUT / path; dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding='utf-8')

def sections(html):
    headings = []
    def anchor(match):
        key = f'section-{len(headings)+1}'
        headings.append(f'<li><a href="#{key}">{E(plain(match[1]))}</a></li>')
        return f'<h2 id="{key}">{match[1]}</h2>'
    html = re.sub(r'<h1>(.*?)</h1>', r'<h2>\1</h2>', html, flags=re.S)
    html = re.sub(r'<h2>(.*?)</h2>', anchor, html, flags=re.S)
    if not headings:
        return '', html
    return f'<details class="toc"><summary>章节目录 <small>{len(headings):02d}</small></summary><ol>'+''.join(headings)+'</ol></details>', html


def editorial_body(slug, html):
    # Keep the verified X snapshot intact. Apply the excerpt to every rendered format.
    # Keep source files intact. Select balanced blocks using exact editorial boundaries.
    if slug == 'production-agent-runtime':
        heading = html.index('<strong>关于我</strong>')
        end = html.rindex('</p>', 0, heading) + len('</p>')
        return html[:end].replace('https://app.notion.com/p/41abd3d7201c80aa913fef51b3dfa064', 'https://www.langchain.com/blog/runtime-behind-production-deep-agents') + '</section>'
    excerpts = {
        'agents-md-overengineering': ('<div><div><span style="font-weight:bold"><span>Pi · AGENTS.md', '优先采用依赖，而不是自行实现。</span></span></div></div>'),
        'perplexity-work-agent-harness': ('<div><div><span><span>相比于coding Agent', '上线前对其进行审查。</span></span></div></div>'),
        'wechat-2247488939-1': ('<p style="color:rgb(36, 41, 47);text-align:left"><span>本文分析了 OpenClaw', '这个空白格不会空太久。</span></p>'),
        'wechat-2247490714-1': ('<section style="text-align:left"><span><span><span>今天看了Ben Clavié', '真实知识工作的组织方式。</span></span></span></span></section></section>'),
        'wechat-2247490732-1': ('<p style="color:rgb(51, 51, 51)"><span>今天分享的文章是Self-Harness', 'Prompt 灵感更有价值。</span></p>'),
    }
    if slug in excerpts:
        start, end = excerpts[slug]
        first = html.index(start)
        excerpt = html[first:html.index(end, first) + len(end)]
        # The original WeChat wrapper closes after several blank sections.
        if slug == 'wechat-2247490714-1':
            excerpt += '</section>'
        return excerpt
    if slug != 'x-2123056607504498741':
        return html
    body, marker, footer = html.partition('<h2>关于我</h2>')
    credit = '<p>技术案例来源：'
    if not marker or footer.count(credit) != 1:
        raise ValueError('Review the updated X footer before publishing')
    source = credit + footer.split(credit)[1]
    def figure(match):
        label = match[1] or '查看原文配图'
        url = match[2]
        return f'<p><a href="{url}">{E(label)} ↗</a></p>'
    body = re.sub(r'<p>(?:!\[([^]]+)\]\()?<a href="(https://h5cdn\.dewu\.com/[^"]+\.png)">\2</a>\)?</p>', figure, body)
    return source + body


def build():
    # Only remove generated output inside this project.
    if OUT.resolve().parent != ROOT.resolve(): raise ValueError('Unsafe output directory')
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / 'assets', OUT / 'assets')
    posts = []
    for slug, note in CONFIG['articles'].items():
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', slug): raise ValueError(slug)
        path = ROOT / 'content' / slug / 'article.json'
        p = json.loads(path.read_text(encoding='utf-8'))
        if p['slug'] != slug: raise ValueError(slug)
        if p.get('status') not in {'published_verified', 'blog_original'}: raise ValueError(f'Unverified content: {path}')
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', p['slug']): raise ValueError('Invalid slug')
        edition = path.parent / 'reading.html'
        if edition.exists():
            p['html'] = edition.read_text(encoding='utf-8')
            p['cover'] = None
        else:
            p['html'] = editorial_body(slug, (path.parent / 'body.html').read_text(encoding='utf-8'))
        for field in ('title','original_author','original_url','role','original_date','related'):
            if field in note:
                p[field] = note[field]
        p['text'] = plain(p['html'])
        if not p['text'] and '<img' not in p['html']: raise ValueError('Empty article')
        # Text-note platforms sometimes put the whole note into the title field.
        # Use its original first line for navigation; retain all wording in the body.
        if len(p['title']) > 100:
            first = next((line.strip() for line in p['title'].splitlines() if line.strip()),p['title'])
            p['title'] = first[:80] + ('…' if len(first)>80 else '')
        p['description'] = note['summary']
        p['minutes'] = max(1, round(len(p['text']) / 400))
        p['path'] = '/articles/' + p['slug'] + '/'
        p['categories'] = [note['topic']]
        if not isinstance(p['categories'], list) or any(not isinstance(c, str) or not c.strip() for c in p['categories']):
            raise ValueError(f'Invalid categories: {path}')
        posts.append(p)
        assets = path.parent / 'assets'
        if edition.exists():
            # Historical snapshots can contain banners and QR codes outside the reading edition.
            for asset in assets.glob('*'):
                if asset.is_file() and p['path']+'assets/'+asset.name in p['html']:
                    dest = OUT / 'articles' / slug / 'assets'
                    dest.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(asset, dest / asset.name)
        elif assets.exists():
            shutil.copytree(assets, OUT / 'articles' / slug / 'assets')
    posts.sort(key=lambda p:(p['published_at'],p['slug']), reverse=True)
    if len({p['slug'] for p in posts}) != len(posts): raise ValueError('Duplicate slugs')
    cards = []
    categories = sorted({c for p in posts for c in p['categories']})
    for i,p in enumerate(posts):
        cover = ''
        if p.get('cover'):
            cover = f'''<a class="entry-image" href="{p['path']}" tabindex="-1" aria-hidden="true"><img src="{E(p["cover"],quote=True)}" alt="" loading="lazy"></a>'''
        labels = ''.join(f'<span class="topic">{E(c)}</span>' for c in p['categories'])
        cards.append(f'''<article class="entry" data-categories="{E('|'.join(p['categories']),quote=True)}" data-search="{E(p['title']+' '+p['text'],quote=True)}">{cover}<div class="entry-copy"><h2><a href="{p['path']}">{E(p['title'])}</a></h2><div class="meta"><time datetime="{p['published_at']}">{p['published_at'][:10].replace('-','.')} </time><span>{p['minutes']} 分钟</span>{labels}</div><p>{E(p['description'])}</p></div></article>''')
        original = p['status'] == 'blog_original'
        source_link = '<span>博客首发</span>' if original else f'<a href="{E(p["source_url"],quote=True)}">原平台：{E(p.get("platform","原平台"))} ↗</a>'
        source_end = '' if original else f'<a href="{E(p["source_url"],quote=True)}">阅读原平台版本 ↗</a>'
        text_source = '来源：博客首发' if original else f'原平台：{p["source_url"]}'
        credit = 'Sylan'
        attribution = ''
        if p.get('original_author'):
            author = p['original_author']
            credit += ' ' + p['role']
            prefix = '清单' if p['role']=='整理与补充' else '原作'
            detail = prefix + ' · ' + author
            if p.get('original_date'):
                detail += '　' + p['original_date'].replace('-','.')
            url = p.get('original_url')
            attribution = f'<a href="{E(url)}">{E(detail)} ↗</a>' if url else f'<span>{E(detail)}</span>'
            text_source = detail + (' '+url if url else '') + ('' if original else '\n'+text_source)
            source_link = '<span>' + {'译':'译文','译介':'译介','整理与补充':'实用清单'}[p['role']] + '</span>'
        related = ''
        if p.get('related'):
            links = ''.join(f'<li><a href="/articles/{other}/">{E(CONFIG["articles"][other]["title"])} ↗</a></li>' for other in p['related'])
            related = '<aside class="related"><strong>相关阅读</strong><ul>'+links+'</ul></aside>'
        toc, body_html = sections(p['html'])
        content = f'''<main id="main" class="article-page"><a class="back" href="/#archive-title">← 所有文章</a><header class="article-header" id="top"><div class="meta"><time datetime="{p['published_at']}">{p['published_at'][:10].replace('-','.')}</time><span>{p['minutes']} 分钟</span>{labels}{source_link}</div><h1>{E(p['title'])}</h1><div class="byline"><img src="/assets/avatar.png" width="28" height="28" alt=""><span>{E(credit)}</span>{attribution}</div></header><p class="lead">{E(p['description'])}</p>{toc}<div class="prose">{body_html}</div>{related}<div class="article-end">{source_end}<a href="/#archive-title">返回文章列表 →</a></div></main>'''
        write('articles/'+p['slug']+'/index.html',shell(p['title'],content,p['path'],p['description'],p))
        readable=ReadableText();readable.feed(p['html'])
        text_body=re.sub(r'\n[ \t]*\n(?:[ \t]*\n)+','\n\n',''.join(readable.parts)).strip()
        write('articles/'+p['slug']+'/index.txt',f"{p['title']}\n\n{credit}\n发表日期：{p['published_at']}\n博客地址：{BASE}{p['path']}\n{text_source}\n\n{text_body}\n")
    topic_options = ''.join(f'<option value="{E(c,quote=True)}">{E(c)}</option>' for c in categories)
    render_projects(write, shell, plain)
    render_blog(write, posts, BASE)
    body = f'''<main id="main"><section class="intro" id="top"><div><p class="eyebrow">SYLAN NING　 /　 BEIJING</p><h1>Sylan<span>。</span></h1><a class="profile" href="https://github.com/ningsiyuan1024">GitHub ↗</a>　<a class="profile" href="#archive-title">文章 ↓</a></div><img class="portrait" src="/assets/avatar.png" alt="Sylan 的黑猫头像" width="152" height="152"></section><section class="archive" aria-labelledby="archive-title"><div class="archive-head"><h2 id="archive-title">深度文章 <span>{len(posts):02d}</span></h2><div class="archive-tools"><label><span class="sr-only">按主题筛选</span><select id="category"><option value="">全部主题</option>{topic_options}</select></label><label class="search"><span class="sr-only">搜索文章</span><input id="search" type="search" placeholder="搜索文章" autocomplete="off"><span aria-hidden="true">⌕</span></label></div></div><div id="articles">{''.join(cards)}</div><p id="no-results" hidden role="status">没有找到相关文章。</p></section></main>'''
    write('index.html',shell('Sylan 的个人博客',body,description=CONFIG['description']))
    essays = '\n'.join(f"- [{p['title']}]({BASE}{p['path']}) · {p['published_at']} · {p['description']} [文本]({BASE}{p['path']}index.txt)" for p in posts)
    directory = f'''# Sylan

> {CONFIG["description"]}

[GitHub](https://github.com/ningsiyuan1024)

## 深度文章

{essays}

## 订阅与目录

- [Blog 与专题]({BASE}/blog/)
- [RSS]({BASE}/feed.xml)
- [站点地图]({BASE}/sitemap.xml)
'''
    write('index.txt', directory)
    write('llms.txt', directory)
    write('404.html',shell('页面未找到','<main id="main" class="article-page"><h1>页面未找到</h1><a href="/">返回文章列表 →</a></main>','/404.html'))
    write('.nojekyll','')
    write('robots.txt',f'User-agent: OAI-SearchBot\nAllow: /\n\nUser-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n')
    sitemap=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for path in ['/']+[p['path'] for p in posts]+list(BLOG_PATHS):
        ET.SubElement(ET.SubElement(sitemap,'url'),'loc').text=BASE+path
    write('sitemap.xml',ET.tostring(sitemap,encoding='unicode',xml_declaration=True))
    rss=ET.Element('rss',version='2.0'); channel=ET.SubElement(rss,'channel')
    for k,v in {'title':'Sylan','link':BASE,'description':CONFIG['description'],'language':'zh-CN'}.items(): ET.SubElement(channel,k).text=v
    for p in posts:
        item=ET.SubElement(channel,'item')
        date=datetime.fromisoformat(p['published_at'][:10]+'T00:00:00+08:00')
        for k,v in {'title':p['title'],'link':BASE+p['path'],'guid':BASE+p['path'],'description':p['description'],'pubDate':format_datetime(date)}.items(): ET.SubElement(item,k).text=v
    write('feed.xml',ET.tostring(rss,encoding='unicode',xml_declaration=True))
    print(json.dumps({'articles':len(posts),'output':str(OUT),'slugs':[p['slug'] for p in posts]},ensure_ascii=False))

if __name__ == '__main__': build()
