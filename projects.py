"""Public project notes. Slugs are permanent résumé links."""
from html import escape

GITHUB = 'https://github.com/ningsiyuan1024/'
PROJECTS = {
    'pi-loop': (
        'Agent Runtime', 'Learn Agent Loops', '复现 Pi 的执行循环，追踪一次多出来的模型请求。',
        'learn-agent-loops',
        [('同一个任务，两种执行轨迹', '我用 Python 和 TypeScript 复现 Pi 的循环，把原版固定在提交 6e2222a。先让三者读取 hello.txt。第一次请求触发 read，工具返回 hello from fixture，第二次请求带上这段结果。这个用例里，三者在已记录的字段上吻合。'),
         ('追加消息时，差异出现了', '在 followup_all_mode 用例里，初始任务是 task，队列中还有 follow-1 和 follow-2。下方按请求顺序列出每次携带的用户消息。'),
         ('下一步验证', '我会先检查一轮结束时从队列取出了几条消息，再对比下一次请求组装前的消息列表。只检查最终答案会漏掉这次额外调用。当前报告还记录了工具参数截断时的差异，完整的一致性验收尚未通过。')],
        [('原版 Pi · 2 次', 'task → task + follow-1 + follow-2'),
         ('两份复现 · 3 次', 'task → task + follow-1 → task + follow-1 + follow-2')],
        ('对照原始报告', GITHUB+'learn-agent-loops/blob/main/reports/fidelity-pi-probe.json')),
    'pi-bridge': (
        'Browser Automation', 'Pi Bridge', '让多个 Pi 会话共用 Chrome，并在点击前重新核对目标。',
        'pi-browser-bridge',
        [('共享浏览器连接', '我把接入分成两层。每个 Pi 会话启动自己的 stdio MCP 服务。同一个 Pi Agent 目录下的服务向共享的 broker 认证，Chrome 扩展通过本机 WebSocket 与它连接。新开会话时可以复用浏览器连接。'),
         ('从观察到点击', '假设页面里有两条同名订单。模型选中第二条后，列表恰好刷新。这时直接复用屏幕坐标，点击就可能落到另一条订单上。'),
         ('能力边界', '按角色和名称定位依赖 Chrome 无障碍树，事件通过浏览器发送。这套定位方式借用了 Playwright 的接口习惯。执行页面脚本需要单独启用，并逐次确认。')],
        [('观察', 'get_visible_dom 只返回可交互元素，节点 ID 限于当前快照。'),
         ('执行', '点击前重新校验页面和节点，再发送指针事件。')],
        ('查看浏览器配置', GITHUB+'pi-browser-bridge/blob/main/docs/playwright-agent.md')),
    'agentic-engineering': (
        'Empirical Research', 'Agentic Engineering', '沿着 7,175 条 PR 评审轨迹，研究修改要求之后的合并行为。',
        'agentic-engineering',
        [('从最后一条修改要求开始', '我从 AIDev-pop 的 361,296 条 Agent PR 中，筛出 2,367 个仓库中合并前收到正式修改要求的 7,175 条记录。以最后一次要求修改为起点，检查后续批准记录，再比对评审与合并账号。'),
         ('容易误判的 1,594 条记录', '这组 PR 没有后续 User 批准记录。其中 1,355 条由最后提出修改要求的账号合并。仅凭批准字段，很容易把这些记录都归入无人复核。'),
         ('解释范围', '同一账号合并也无法证明评审人实际验证过修复。这个分组涉及 722 个仓库，其中只有 9 个同时贡献了 Copilot 与其他标签的样本。仓库构成变化足以影响解读，不能据此给不同 Agent 排名。')],
        [('全部样本 · 85.01%', '无后续 User 批准记录时，原评审账号合并的占比。'),
         ('排除 Copilot · 62.34%', '沿用同一统计口径，改变样本构成。')],
        ('查看研究设计', GITHUB+'agentic-engineering/tree/main/studies/01-review')),
    'talent': (
        'Product Design', 'Talent2Business', '从一段真实经历出发，把访谈里的能力判断做成一项可报价的服务。',
        'ai-talent-demo',
        [('从一句话开始追问', '「朋友办活动，总来找我帮忙。」在团队做 AI 生涯咨询产品时，我负责产品设计和 AI 应用开发。我会沿着这件事继续追问，用户具体做了哪些决定，现场出了什么状况，朋友后来怎么评价。报告里的每个判断都应该让人想起一段经历。'),
         ('把判断变成一次试算', '在后续的公开 Demo 里，我用阿禾筹办一场 30 人分享会的例子，演示同一份经验如何形成两种交付。'),
         ('产品与样例的边界', '我参与了原团队从访谈原型到小程序和 App 上线的过程。公开 Demo 用本地规则匹配人物，示例和个人草稿分开保存。改一条回答，可以检查「组织」对应的访谈原话和人物匹配是否同步变化。报价按 12 小时、每小时 150 元试算，共 1,800 元。把预算改成 1,200 元，最多覆盖 8 小时。')],
        [('按服务报价', '把筹备、协调和现场执行拆成工时，给出一场活动的报价。'),
         ('按产品交付', '将重复使用的筹备表格整理成模板，供组织者自行使用。')],
        ('试用分享会案例', 'https://talent2product.asymmetry1024.chatgpt.site/apps/talent-reader/index.html?example=event')),
}


def render_projects(write, shell, plain):
    rows = []
    for number, (slug, project) in enumerate(PROJECTS.items(), 1):
        field, title, summary, repo, paragraphs, evidence, link = project
        path = f'/projects/{slug}/'
        label = f'{number:02} / {field}'
        rows.append(f'<li><a href="{path}"><small>{label}</small><strong>{title}</strong>'
                    f'<span>{summary}</span><b aria-hidden="true">↗</b></a></li>')
        blocks = []
        for i, (heading, text) in enumerate(paragraphs):
            blocks.append(f'<h2 id="part-{i+1}">{heading}</h2><p>{text}</p>')
            if i == 1:
                pairs = ''.join(f'<dt>{key}</dt><dd>{value}</dd>' for key, value in evidence)
                blocks.append(f'<dl class="evidence">{pairs}</dl>')
        links = f'<div class="sources"><a href="{escape(link[1])}">{link[0]} ↗</a><a href="{GITHUB}{repo}">GitHub ↗</a></div>'
        reading = {'pi-loop': ('pi-agent-beginners-notes','Pi 的会话与工具调用'),
                   'pi-bridge': ('agent-runtime-mcp-plugin-skill','MCP、Plugin 与 Skill 的运行时机制')}.get(slug)
        more = f'<p><a class="profile" href="/articles/{reading[0]}/">延伸阅读 · {reading[1]} →</a></p>' if reading else ''
        body = f"""<main id="main" class="study"><a class="back" href="/#archive-title">← 返回文章列表</a>
        <p class="eyebrow">Sylan · {label}</p><h1>{title}</h1><p class="dek">{summary}</p>
        {links}{''.join(blocks)}{more}<a class="back" href="/#archive-title">← 返回文章列表</a></main>"""
        write(path.strip('/')+'/index.html', shell(title, body, path, summary))
        write(path.strip('/')+'/index.txt', '\n\n'.join([title, "Sylan", summary, *map(plain, blocks), link[1], GITHUB+repo]))
    return '<section class="works" id="projects"><h2>精选项目</h2><ol>'+''.join(rows)+'</ol></section>'
