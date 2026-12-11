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

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'dist'
CONFIG = json.loads((ROOT / 'site.json').read_text(encoding='utf-8'))
METRICS = json.loads((ROOT / 'platform-metrics.json').read_text(encoding='utf-8'))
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
        if tag in ('h1','h2','h3','h4','p','div','section','blockquote','pre','li','br'): self.parts.append('\n')
        if tag=='img':
            src=dict(attrs).get('src','')
            if src:self.parts.append('\n[图片] '+(BASE+src if src.startswith('/') else src)+'\n')
    def handle_endtag(self, tag):
        if tag in ('p','div','section','h1','h2','h3','h4','li','blockquote','pre'):self.parts.append('\n')

def shell(title, body, path='/', description=None, article=None):
    description = description or CONFIG['description']
    person = {'@type':'Person','@id':BASE+'/#author','name':'Sylan','url':BASE+'/', 'sameAs':['https://x.com/syunnng2','https://github.com/ningsiyuan1024',CONFIG['linktree']]}
    structured = {'@context':'https://schema.org', '@type':'Blog', '@id':BASE+'/#blog', 'name':'Sylan', 'url':BASE,'inLanguage':'zh-CN','author':person}
    if article:
        original = article['status'] == 'blog_original'
        citations = list(dict.fromkeys([article['source_url']]+article.get('alternate_sources',[])+METRICS.get('additional_sources',{}).get(article['slug'],[])))
        structured.update({'@type':'BlogPosting','@id':BASE+path+'#article','url':BASE+path, 'headline':article['title'], 'description':description,'datePublished':article['published_at'], 'mainEntityOfPage':BASE+path, 'isBasedOn':article['source_url'],'citation':citations,'isPartOf':{'@id':BASE+'/#blog'},'image':BASE+(article.get('cover') or '/assets/avatar.png')})
        if original:
            structured.pop('isBasedOn', None)
            structured.pop('citation', None)
    structured_json = json.dumps(structured,ensure_ascii=False).replace('<','\\u003c')
    social_image = BASE + (article.get('cover') or '/assets/avatar.png') if article else BASE + '/assets/avatar.png'
    text_alternate = f'<link rel="alternate" type="text/plain" href="{path}index.txt">' if path.endswith('/') else ''
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)} · Sylan</title><meta name="description" content="{E(description, quote=True)}">
<meta name="theme-color" content="#faf8f1"><link rel="icon" href="/assets/avatar.png">
<link rel="canonical" href="{BASE}{path}"><link rel="alternate" type="application/rss+xml" title="Sylan" href="/feed.xml">
{text_alternate}<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="{'article' if article else 'website'}"><meta property="og:title" content="{E(title, quote=True)}">
<meta property="og:description" content="{E(description, quote=True)}"><meta property="og:url" content="{BASE}{path}">
<meta property="og:image" content="{social_image}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(title, quote=True)}"><meta name="twitter:description" content="{E(description, quote=True)}"><meta name="twitter:image" content="{social_image}"><link rel="stylesheet" href="/assets/style.css?v=lake2">
<script type="application/ld+json">{structured_json}</script><script>try {{ if(localStorage.getItem('sylan-night')==='1') document.documentElement.classList.add('night') }} catch {{}}</script></head>
<body><a class="skip" href="#main">跳到正文</a>
<header class="masthead" id="top">
  <a class="brand" href="/" aria-label="Sylan 观察日记首页">
    <svg width="39" height="39" viewBox="0 0 44 44" aria-hidden="true" fill="currentColor">
      <path d="M8 38Q5 36 6 30C6 25 11 21 11 16Q7 13 8 9L8 2Q9 1 14 6Q17 5 21 6Q26 1 26 2L26 9Q27 14 22 17C21 23 31 31 26 37C34 39 41 34 38 30Q36 27 34 30C33 33 29 31 31 28C35 22 43 27 42 33C41 40 32 42 22 40Q12 41 8 38Z"/>
    </svg>观察日记
  </a>
  <nav aria-label="主导航"><a href="/#archive-title">文章</a><a href="/#about">关于我</a><a class="links" href="{CONFIG['linktree']}">Linktree ↗</a><a href="/feed.xml">RSS</a><button id="night" aria-label="夜读模式" aria-pressed="false"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M21 14A9.3 9.3 0 0 1 10 3a9.3 9.3 0 1 0 11 11Z"/><g><circle cx="12" cy="12" r="4"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2"/></g></svg></button></nav></header>
{body}<footer class="footer"><a href="/">Sylan</a><div><a href="https://github.com/ningsiyuan1024">GitHub ↗</a><a href="{CONFIG['linktree']}">各平台主页 ↗</a></div><a href="#top" aria-label="回到顶部">↑</a></footer>
<script src="/assets/app.js?v=lake2" defer></script></body></html>'''

def write(path, content):
    dest = OUT / path; dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding='utf-8')

def article_extras(post):
    urls = list(dict.fromkeys([post['source_url']] + post.get('alternate_sources',[]) +
                            METRICS.get('additional_sources',{}).get(post['slug'],[])))
    rows = []
    for url in ([] if post['status'] == 'blog_original' else urls):
        entry = METRICS['sources'].get(url,{})
        platform = entry.get('platform') or ('微信公众号' if 'mp.weixin.qq.com/' in url else
                    'X' if 'x.com/' in url else '知乎' if 'zhihu.com/' in url else
                    'B站' if 'bilibili.com/' in url else '今日头条' if 'toutiao.com/' in url else '原平台')
        values = []
        for metric in entry.get('metrics',[]):
            # Preserve native names and displayed counts, including genuine zeroes.
            if metric.get('display') is not None:
                values.append(f'<span>{E(metric["label"])} <b>{E(str(metric["display"]))}</b></span>')
        timestamp = entry.get('observed_at')
        if values and not timestamp: raise ValueError('Counters require an observation time: '+url)
        if values:
            stamp = datetime.fromisoformat(timestamp).astimezone(timezone(timedelta(hours=8)))
            updated = f'<time datetime="{E(timestamp,quote=True)}">{stamp:%Y.%m.%d %H:%M} UTC+8</time>'
        else:
            values = ['<span class="metrics-unavailable">数据暂未获取</span>']
            updated = ''
        rows.append(f'<li><a href="{E(url,quote=True)}">{E(platform)} ↗</a><div>{"".join(values)}</div>{updated}</li>')
    stats = '<section class="article-metrics" aria-label="本文各平台数据"><ul>'+''.join(rows)+'</ul></section>'
    author = CONFIG['author_footer']
    directions = ''.join(f'<div><h3>{E(item["title"])}</h3><p>{E(item["text"])}</p></div>' for item in author['directions'])
    bio = f'''<aside class="author-note" aria-label="关于 Sylan"><div class="author-note-head"><img src="/assets/avatar.png" width="40" height="40" alt=""><div><h2>Sylan</h2><p>{E(author['intro'])}</p></div></div><div class="author-directions">{directions}</div><div class="author-contact"><span>微信：{E(author['wechat'])}</span><a href="{CONFIG['linktree']}">各平台与联系 ↗</a></div></aside>'''
    newsletter = '''<section class="email-subscription" id="sylan-email-subscription" aria-labelledby="subscription-title">
<h2 id="subscription-title">订阅 Sylan 的博客</h2>
<p>有新文章时，用邮件收到摘要和原文链接。</p>
<form method="post" action="https://api.follow.it/subscribe" aria-labelledby="subscription-title">
  <label for="subscription-email">邮箱地址</label>
  <div class="subscribe-fields">
    <input id="subscription-email" name="email" type="email" autocomplete="email" placeholder="you@example.com" required aria-describedby="subscription-provider">
    <button type="submit">邮件订阅</button>
  </div>
</form>
<small id="subscription-provider">邮件由 follow.it 发送，可在邮件中退订。</small>
</section>'''
    return newsletter + (stats if rows else '') + bio

def render_entry(p, labels):
    cover = ''
    if p.get('cover'):
        cover = f'''<a class="entry-image" href="{p['path']}" tabindex="-1" aria-hidden="true"><img src="{E(p["cover"],quote=True)}" alt="" loading="lazy"></a>'''
    excerpt = p['text'].removeprefix('摘要').strip()
    if excerpt.startswith(p['title']):
        excerpt = excerpt[len(p['title']):].strip()
    excerpt = excerpt[:130] + ('…' if len(excerpt) > 130 else '')
    return f'''<article class="entry" data-collection="{E(p.get('collection',''),quote=True)}" data-categories="{E('|'.join(p['categories']),quote=True)}" data-search="{E(p['title']+' '+p['text'],quote=True)}">
      <time datetime="{p['published_at']}">{p['published_at'][:10].replace('-','.')}</time>
      <div class="entry-copy"><h3><a href="{p['path']}">{E(p['title'])}</a></h3>
        <div class="meta">{labels}<span>{p['minutes']} 分钟</span></div>
        <p>{E(excerpt)}</p>
      </div>{cover}</article>'''


def prepare_collections(posts):
    """Only link published articles. A withdrawn piece also leaves its reading list."""
    published = {post['slug']:post for post in posts}
    intro = E(CONFIG['description'])
    choices = []
    for shelf in CONFIG.get('collections', []):
        key, name = shelf['id'], E(shelf['name'])
        if not re.fullmatch('[a-z-]+', key):
            raise ValueError('Invalid collection id')
        pieces = [published[slug] for slug in shelf['articles'] if slug in published]
        if not pieces:
            continue
        intro = intro.replace(name, f'<a href="#read-{key}" title="{name}选读">{name}</a>', 1)
        choices.append(f'<option value="read-{key}">{name}选读</option>')
        for i, piece in enumerate(pieces):
            piece['collection'] = key
            if len(pieces) > 1:
                piece['next_slug'] = pieces[(i + 1) % len(pieces)]['slug']
                piece['shelf_name'] = shelf['name']
    return intro, ''.join(choices)


def render_home(posts, intro, choices):
    categories = sorted({c for p in posts for c in p['categories']})
    cards = []
    for p in posts:
        labels = ''.join(f'<span class="topic">{E(c)}</span>' for c in p['categories'])
        cards.append(render_entry(p, labels))
    author = CONFIG['author_footer']
    research_interests = '''<section class="prose" aria-labelledby="research-interests">
<h2 id="research-interests">我关注的方向</h2>
<h3>算法方向</h3>
<ol>
<li><strong>Harness Self‑Evolution</strong>：研究 Harness 闭环自进化机制，自主迭代工具集、执行架构与多智能体协作范式，适配模型能力与业务场景演进。</li>
<li><strong>Context Engineering</strong>：探索复杂场景下的上下文组织与编排，在模型窗口和 token efficiency 约束下引导模型聚焦关键信息，提升 Agent 任务表现。</li>
<li><strong>Multi‑Agent Coordination</strong>：研究大规模分布式智能体协作，构建 Agent 集群化协作能力。</li>
<li><strong>Long‑term Memory</strong>：研究 Agent 长期记忆、经验内化与自我迭代机制，形成稳定的行为模式与长期决策准则。</li>
<li><strong>Long‑Horizon</strong>：研究长链路、稀疏反馈任务下的持续决策机制，降低长周期执行中的能力衰减。</li>
</ol>
<h3>工程方向</h3>
<ol>
<li><strong>Harness Self‑Evolution</strong>：搭建 Agent 自进化 SDK 与平台，实现智能体自主迭代与持续能力升级。</li>
<li><strong>Context Engineering</strong>：优化 Agent 上下文与提示工程，提升复杂场景下的适配能力与任务表现。</li>
<li><strong>Evaluation</strong>：建设 Agent 多维度评测体系、数据集与基准，支撑 Agent 效果迭代和自进化。</li>
</ol>
</section>'''
    home_sections = []
    for item in author['directions']:
        details = research_interests if item['title'] == '工作与研究' else ''
        home_sections.append(f'<div><h2>{E(item["title"])}</h2><p>{E(item["text"])}</p>{details}</div>')
    home_directions = ''.join(home_sections)
    about = f'''<section id="about" aria-labelledby="about-title"><div class="about-head"><img src="/assets/avatar.png" alt="" width="54" height="54"><div><h2 id="about-title">关于我</h2><p>{E(author['intro'])}</p></div><a href="#archive-title" aria-label="收起关于我，回到文章">×</a></div><section class="home-about" aria-label="作者介绍"><div class="author-directions">{home_directions}</div><div class="author-contact"><span>微信：{E(author['wechat'])}</span><a href="{CONFIG['linktree']}">各平台与联系 ↗</a></div></section></section>'''
    featured = ''
    if featured_slug := CONFIG.get('featured_article'):
        post = next((p for p in posts if p['slug'] == featured_slug), None)
        if not post: raise ValueError(f'Unknown featured article: {featured_slug}')
        featured = f'''<section class="home-featured" aria-labelledby="featured-title"><p class="eyebrow">精选作品 · 源码对比</p><h2 id="featured-title"><a href="{post['path']}">{E(post['title'])} <span aria-hidden="true">↗</span></a></h2></section>'''
    topic_options = ''.join(f'<option value="{E(c,quote=True)}">{E(c)}</option>' for c in categories)
    body = f"""<main id="main" class="journal">
<section class="intro">
  <div><h1>Sylan<span aria-hidden="true">觀</span></h1>
  <p>{intro}</p></div>
  <svg class="palette" aria-hidden="true" width="0" height="0">
    <filter id="moonlight" color-interpolation-filters="sRGB">
      <feColorMatrix values="1.26 -1.34 .24 0 .005
                              1.12 -1.45 .68 0 .02
                              .82 -1.2 .88 0 .04
                              0 0 0 1 0"/>
    </filter>
  </svg>
</section>
{about}{featured}
<section class="archive" aria-labelledby="archive-title">
 <div class="archive-head">
  <div class="section-title">
   <h2 id="archive-title" tabindex="-1">文章<span aria-live="polite">{len(posts)}</span></h2>
   <button id="shuffle" hidden><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h2c6 0 8 12 13 12h3m-3-3 3 3-3 3M3 18h2q2 0 4-3m6-7q1-2 3-2h3m-3-3 3 3-3 3"/></svg>随手翻一篇</button>
  </div>
  <div class="archive-tools">
   <label><span class="sr-only">按主题筛选</span><select id="category"><option value="">全部文章</option><optgroup label="选读">{choices}</optgroup><optgroup label="原文标签">{topic_options}</optgroup></select></label>
   <label class="search"><svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg><input id="search" type="search" placeholder="搜索文章" autocomplete="off" aria-label="搜索文章"></label>
   <button id="view" hidden title="显示摘要" aria-label="显示摘要" aria-pressed="false">
    <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 5h18M3 15h18"/><path d="M3 9h12M3 19h12"/></svg>
   </button>
  </div>
 </div>
 <div id="articles">{''.join(cards)}</div>
 <div id="no-results" hidden><p role="status">没有找到相关文章。</p><button id="clear">清除筛选</button></div>
</section></main>"""
    write('index.html',shell('观察日记',body))


def build():
    # Only remove generated output inside this project.
    if OUT.resolve().parent != ROOT.resolve(): raise ValueError('Unsafe output directory')
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / 'assets', OUT / 'assets')
    posts = []
    for path in sorted((ROOT / 'content').glob('*/article.json')):
        p = json.loads(path.read_text(encoding='utf-8'))
        if p.get('status') not in {'published_verified', 'blog_original'}: raise ValueError(f'Unverified content: {path}')
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', p['slug']): raise ValueError('Invalid slug')
        p['html'] = (path.parent / 'body.html').read_text(encoding='utf-8')
        p['text'] = plain(p['html'])
        if not p['text'] and '<img' not in p['html']: raise ValueError('Empty article')
        # Text-note platforms sometimes put the whole note into the title field.
        # Use its original first line for navigation; retain all wording in the body.
        if len(p['title']) > 100:
            first = next((line.strip() for line in p['title'].splitlines() if line.strip()),p['title'])
            p['title'] = first[:80] + ('…' if len(first)>80 else '')
        p['description'] = p['text'][:130] or p['title']
        p['minutes'] = max(1, round(len(p['text']) / 400))
        p['path'] = '/articles/' + p['slug'] + '/'
        p['categories'] = p.get('categories', [])
        if not isinstance(p['categories'], list) or any(not isinstance(c, str) or not c.strip() for c in p['categories']):
            raise ValueError(f'Invalid categories: {path}')
        posts.append(p)
        if (path.parent / 'assets').exists(): shutil.copytree(path.parent / 'assets', OUT / 'articles' / p['slug'] / 'assets')
    posts.sort(key=lambda p:(p['published_at'],p['slug']), reverse=True)
    if len({p['slug'] for p in posts}) != len(posts): raise ValueError('Duplicate slugs')
    intro, choices = prepare_collections(posts)
    by_slug = {p['slug']:p for p in posts}
    for i,p in enumerate(posts):
        labels = ''.join(f'<span class="topic">{E(c)}</span>' for c in p['categories'])
        original = p['status'] == 'blog_original'
        source_link = '<span>博客首发</span>' if original else f'<a href="{E(p["source_url"],quote=True)}">原平台：{E(p.get("platform","原平台"))} ↗</a>'
        source_end = '' if original else f'<a href="{E(p["source_url"],quote=True)}">阅读原平台版本 ↗</a>'
        text_source = '来源：博客首发' if original else f'原平台：{p["source_url"]}'
        more = by_slug.get(p.get('next_slug'))
        if more:
            label = E(p['shelf_name']) + '选读'
        else:
            # Follow the archive toward older posts, then wrap to the newest.
            topics = set(p['categories'])
            following = posts[i+1:] + posts[:i]
            related = next((q for q in following if topics.intersection(q['categories'])), None) if topics else None
            more = related or next(iter(following), None)
            label = '同主题阅读' if related else '接着读'
        onward = ''
        if more:
            onward = f"""<a class="onward" href="{more['path']}"><small>{label}</small><strong>{E(more['title'])}</strong><span aria-hidden="true">→</span></a>"""
        content = f'''<main id="main" class="article-page"><a class="back" href="/#archive-title">← 所有文章</a><header class="article-header"><div class="meta"><time datetime="{p['published_at']}">{p['published_at'][:10].replace('-','.')}</time><span>{p['minutes']} 分钟</span>{labels}{source_link}</div><h1>{E(p['title'])}</h1><div class="byline"><img src="/assets/avatar.png" width="28" height="28" alt="">Sylan</div></header><div class="reading" hidden><details class="contents"><summary>本文目录</summary><ol></ol></details><div class="progress" aria-hidden="true"></div></div><div class="prose">{p['html']}</div>{onward}{article_extras(p)}<div class="article-end">{source_end}<a href="/#archive-title">返回文章列表 →</a></div></main>'''
        write('articles/'+p['slug']+'/index.html',shell(p['title'],content,p['path'],p['description'],p))
        readable=ReadableText();readable.feed(p['html'])
        text_body=re.sub(r'\n[ \t]*\n(?:[ \t]*\n)+','\n\n',''.join(readable.parts)).strip()
        write('articles/'+p['slug']+'/index.txt',f"{p['title']}\n\n作者：Sylan\n原发表日期：{p['published_at']}\n博客地址：{BASE}{p['path']}\n{text_source}\n\n{text_body}\n")
    render_home(posts, intro, choices)
    author = CONFIG['author_footer']
    def listing_source(post):
        return '博客首发' if post['status']=='blog_original' else '原平台 '+post['source_url']
    listing='\n'.join(f"- [{p['title']}]({BASE}{p['path']}): {p['published_at']} · {listing_source(p)} · [全文文本]({BASE}{p['path']}index.txt)" for p in posts)
    author_text = author['intro']+'\n\n'+'\n\n'.join(item['title']+'\n'+item['text'] for item in author['directions'])+'\n\n微信：'+author['wechat']
    write('index.txt',f'Sylan\n\n{CONFIG["description"]}\n\n{author_text}\n\n{listing}\n')
    write('llms.txt',f'# Sylan\n\n> Sylan 已公开发表文章的个人博客。\n\n## 作者与来源\n\n- [X](https://x.com/syunnng2)\n- [GitHub](https://github.com/ningsiyuan1024)\n- [Linktree]({CONFIG["linktree"]})\n\n文章保留原发表日期与原平台来源。译文、节选和引用的原始作者信息见各篇正文。\n\n## 文章\n\n{listing}\n\n## 订阅与目录\n\n- [RSS]({BASE}/feed.xml)\n- [站点地图]({BASE}/sitemap.xml)\n')
    write('404.html',shell('页面未找到','<main id="main" class="article-page"><h1>页面未找到</h1><a href="/#archive-title">返回文章列表 →</a></main>','/404.html'))
    write('.nojekyll','')
    write('robots.txt',f'User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n')
    sitemap=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for path in ['/']+[p['path'] for p in posts]:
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
