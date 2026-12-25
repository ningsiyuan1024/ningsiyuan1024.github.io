"""Render the independent Blog index and its interactive reading issue."""
from html import escape as esc
from pathlib import Path
import json
from issue_01 import CHAPTERS, SOURCES, WECHAT

HOME = '/blog/'
ISSUE = '/blog/web-typography/'
BLOG_PATHS = (HOME, ISSUE)
HERE = Path(__file__).resolve().parent
TITLE = '网页设计与排版'
LABEL = {slug: title for slug, title, *_ in CHAPTERS}
GLYPHS = {'face': 'Ag', 'space': 'Aa', 'breaks': '字', 'color': '◐', 'focus': '±', 'motion': '↗'}
ICONS = {
    'arrow': 'M4 12h16m-7-7 7 7-7 7', 'out': 'M5 19 19 5M5 5h14v14',
    'search': 'M18 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0M16 16l5 5',
    'close': 'M5 5l14 14M19 5 5 19', 'down': 'M12 3v18m7-7-7 7-7-7',
    'link': 'M10 14a5 5 0 0 0 7 .6l3-3.1a5 5 0 0 0-7-7L11.5 6M14 10a5 5 0 0 0-7-.6L4 12.5a5 5 0 0 0 7 7l1.5-1.5',
}


def svg(name):
    return f'<svg aria-hidden="true" viewBox="0 0 24 24" width="19" height="19"><path d="{ICONS[name]}"/></svg>'


def ext(url, text):
    return f'<a class="ext" href="{esc(url)}" target="_blank" rel="noopener noreferrer">{text} {svg("out")}</a>'


def mark():
    rays = ''.join(f'<path transform="rotate({i*30} 50 50)" d="M44 0h12l-1 48H45Z"/>' for i in range(12))
    return f'<svg class="star" viewBox="0 0 100 100" aria-hidden="true">{rays}<circle cx="50" cy="50" r="10"/></svg>'


def header(detail):
    links = [('all', '全部'), ('posts', '我的文章'), ('saved', '我的收藏'), ('issues', '专题')]
    menu = ''.join(f'<a data-tab="{key}" href="{HOME}#{key}">{label}</a>' for key, label in links)
    tool = (f'<button class="share" data-share="">{svg("link")}<span>复制链接</span></button>' if detail else
            f'<button id="find" aria-expanded="false" aria-controls="searchbox">{svg("search")} 搜索</button>')
    return f'''<a class="skip" href="#main">跳到正文</a>
<header class="wrapper mast">
 <div class="name"><a class="brand" href="/">Sylan{mark()}</a><a class="blog" href="{HOME}">Blog</a></div>
 <nav aria-label="Blog 栏目">{menu}</nav>{tool}
</header>'''


def cover(detail):
    action = (f'<a class="read" href="#face">开始阅读 {svg("down")}</a>' if detail else
              f'<a class="read" href="{ISSUE}#face">阅读专题 {svg("arrow")}</a>')
    title = '网页设计<br>与排版'
    if not detail:
        title = f'<a href="{ISSUE}">{title}</a>'
    return f'''<section class="lead" id="lead">
<div class="cover-title">
 <p class="issue-no"><span>专题</span> 01</p>
 <h1>{title}</h1>
 <div class="stats">{len(SOURCES)} 篇收藏<em>·</em>{len(CHAPTERS)} 个互动实验</div>
 {action}
</div>
<div class="plate">
 <div class="specimen" aria-hidden="true">
  <div class="platehead"><span>Bodoni Moda</span><span>01 / 06</span></div>
  <svg viewBox="0 0 720 455" class="letters" focusable="false">
    <path class="rule" d="M0 86H720M0 182H720M0 364H720M54 0V455M660 0V455"/>
    <text x="47" y="364" id="roman" font-size="382">A</text>
    <text x="367" y="364" id="italic" font-size="399">a</text>
    <path class="ticks" d="M8 86h17m-17 96h17m-17 182h17M696 86h16m-16 96h16m-16 182h16"/>
  </svg>
  <span class="printgrain"></span>
 </div>
 <label class="weight">字重<input id="axis" type="range" min="400" max="900" step="10" value="620"><output for="axis">620</output></label>
</div></section>'''


def saved_row(source):
    slug, user, post_id, date, title, note, _ = source
    url = f'https://x.com/{user}/status/{post_id}'
    return f'''<article class="entry" data-kind="saved" data-topic="{LABEL[slug]}">
 <a class="entrybody" href="{ISSUE}#{slug}">
  <span class="tile tile-{slug}" aria-hidden="true">{GLYPHS[slug]}</span>
  <div><p class="by"><b>收藏</b> @{user} <i>·</i> {LABEL[slug]}</p><h3>{esc(title)}</h3><p class="excerpt">{esc(note)}</p></div>
 </a><div class="end"><time datetime="{date}">{date.replace('-', '.')}</time>{ext(url,'原帖')}</div>
</article>'''


def post_row(title, path, topic, summary, by, date=''):
    stamp = f'<time datetime="{date}">{date.replace("-", ".")}</time>' if date else ''
    outside = path.startswith('https://')
    target = ' target="_blank" rel="noopener noreferrer"' if outside else ''
    return f'''<article class="entry" data-kind="posts" data-topic="{esc(topic)}">
 <a class="entrybody" href="{esc(path)}"{target}>
  <span class="tile written" aria-hidden="true">S{mark()}</span>
  <div><p class="by"><b>{esc(by)}</b> {esc(topic)}</p><h3>{esc(title)}</h3><p class="excerpt">{esc(summary)}</p></div>
 </a><div class="end">{stamp}<a href="{esc(path)}"{target} aria-label="阅读{esc(title)}">{"公众号" if outside else "阅读"} {svg('out' if outside else 'arrow')}</a></div>
</article>'''


def archive(posts):
    articles = [post_row(t, 'https://mp.weixin.qq.com/s/'+key, kind, desc, 'Sylan') for t, key, kind, desc in WECHAT]
    for p in posts:
        by = 'Sylan'
        if p.get('role'):
            by = (p.get('original_author', '')+' · ' if p.get('original_author') else '')+'Sylan '+p['role']
        articles.append(post_row(p['title'], p['path'], p['categories'][0], p['description'], by, p['published_at'][:10]))
    rows = []
    for i, source in enumerate(SOURCES):
        rows.append(saved_row(source))
        if i in (0, 3):
            rows.append(articles.pop(0))
    rows.extend(articles)
    chapters = ''.join(f'<a href="{ISSUE}#{slug}"><span>0{i}</span><strong>{esc(title)}</strong>{svg("arrow")}</a>'
                       for i, (slug, _, title, _) in enumerate(CHAPTERS, 1))
    return f'''<div id="searchbox" hidden><label>{svg('search')}<input type="search" id="query" placeholder="搜索文章、作者和专题" aria-label="搜索文章、作者和专题" autocomplete="off"></label>
 <button id="cancel">取消</button></div>
 <section class="archive" id="journal"><div class="bar"><h2 id="viewname">文章与收藏</h2><small id="count" aria-live="polite"></small>
 <select aria-label="按主题筛选" hidden id="filter"><option value="">全部主题</option></select></div>
 <div id="rows">{''.join(rows)}</div>
 <div class="chapters" id="chapters" hidden>{chapters}</div>
 <p id="empty" hidden>没有匹配的内容。<button>清除筛选</button></p>
 </section>'''


def issue_body():
    experiments = (HERE/'experiments.html').read_text(encoding='utf-8').strip().split('<!-- next -->')
    assert len(experiments) == len(CHAPTERS)
    nav, body = [], []
    for i, ((slug, label, title, intro), html) in enumerate(zip(CHAPTERS, experiments), 1):
        nav.append(f'<a href="#{slug}"><span>0{i}</span> {label}</a>')
        notes = []
        for key, user, post_id, date, name, note, link in SOURCES:
            if key != slug:
                continue
            post = ext(f'https://x.com/{user}/status/{post_id}', '@'+user)
            more = ext(link, '作者长文') if link else ''
            notes.append(f'''<div class="note"><div>{post}<time datetime="{date}">{date.replace('-', '.')}</time>{more}</div>
<h4>{esc(name)}</h4><p>{esc(note)}</p></div>''')
        body.append(f'''<section class="chapter" id="{slug}">
 <div class="subhead">0{i}　{label}<button class="share" data-share="{slug}" aria-label="复制{label}这一节的链接">{svg("link")}</button></div>
 <h2>{esc(title)}</h2><p class="intro">{esc(intro)}</p>
 <div class="example">{html}</div>
 <h3 class="margin-title">原帖与导读</h3>{''.join(notes)}
 </section>''')
    return f'''<div class="reader">
 <aside><nav aria-label="专题目录">{''.join(nav)}</nav><a class="back" href="{HOME}#saved">全部收藏 {svg("arrow")}</a></aside>
 <article>{''.join(body)}
 <div class="related"><h2>延伸阅读</h2>
 {''.join(ext('https://mp.weixin.qq.com/s/'+key,esc(t)) for t,key,*_ in WECHAT)}
 <a href="{HOME}#posts">Sylan 的文章 {svg("arrow")}</a></div></article></div>'''


def render_blog(write, posts, base):
    refs = '\n'.join(f'- {name} · @{user} https://x.com/{user}/status/{key}\n  {note}' for _,user,key,_,name,note,_ in SOURCES)
    chapters = '\n\n'.join(f'{i}. {title}\n{intro}\n{base}{ISSUE}#{slug}' for i,(slug,_,title,intro) in enumerate(CHAPTERS,1))
    article_list = '\n'.join(f"- {p['title']} {base}{p['path']}" for p in posts)
    for path in BLOG_PATHS:
        detail = path == ISSUE
        url = base+path
        title = '网页设计与排版 · Sylan Blog' if detail else 'Sylan Blog · 文章与收藏'
        desc = '从九篇设计收藏出发，试试改变字体、字距、中文断行、配色、界面布局和动效。' if detail else 'Sylan 的文章、译作、收藏与互动专题。第一期，网页设计与排版。'
        data = {'@context':'https://schema.org','@type':'Article' if detail else 'CollectionPage',
                'url':url,'name':title,'author':{'@type':'Person','name':'Sylan'},'inLanguage':'zh-CN','description':desc}
        main = issue_body() if detail else archive(posts)
        write(path.strip('/')+'/index.html',f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title><meta name="description" content="{desc}">
<link rel="canonical" href="{url}"><link rel="icon" href="/assets/journal/s.svg">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{base}/assets/journal/cover.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" crossorigin href="/assets/journal/noto-serif-sc-700.woff2" as="font" type="font/woff2">
<link rel="preload" crossorigin href="/assets/journal/bodoni-moda-n.woff2" as="font" type="font/woff2">
<link rel="stylesheet" href="/assets/journal/blog.css">
<link rel="stylesheet" href="/assets/journal/experiments.css">
<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>
<script defer src="/assets/journal/blog.js"></script></head>
<body id="top" class="{'detail' if detail else 'index'}">
{header(detail)}
<main class="wrapper" id="main">{cover(detail)}{main}</main>
<footer class="wrapper"><a href="/">© Sylan</a><a href="#top">返回顶部 ↑</a></footer>
<div id="notice" role="status"></div>
<dialog id="manual"><form method="dialog"><label>复制链接<input readonly></label><button>关闭</button></form></dialog>
</body></html>''')
        write(path.strip('/')+'/index.txt',f'{title}\n{url}\n\n{chapters}\n\n{refs}\n\n'+('' if detail else article_list))
