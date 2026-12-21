const search = document.querySelector('#search');
if (search) {
  const category = document.querySelector('#category');
  const entries = [...document.querySelectorAll('.entry')];
  const filter = () => {
    const terms = search.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
    let visible = 0;
    for (const entry of entries) {
      const matchesCategory = !category.value || entry.dataset.categories.split('|').includes(category.value);
      entry.hidden = !matchesCategory || !terms.every(term => entry.dataset.search.toLocaleLowerCase().includes(term));
      if (!entry.hidden) visible++;
    }
    document.querySelector('#no-results').hidden = visible > 0;
  };
  search.addEventListener('input', filter);
  category.addEventListener('change', filter);
}

for (const link of document.querySelectorAll('.entry-image')) {
  const image = link.querySelector('img');
  if (!image || !image.getAttribute('src')?.trim()) {
    link.remove();
    continue;
  }

  const finish = () => {
    if (image.naturalWidth <= 1 || image.naturalHeight <= 1) {
      link.remove();
    } else {
      link.classList.remove('cover-pending');
    }
  };

  link.classList.add('cover-pending');
  image.addEventListener('load', finish, { once: true });
  image.addEventListener('error', () => link.remove(), { once: true });
  if (image.complete) finish();
}

const prose = document.querySelector('.article-page .prose');
if (prose) {
  const toc = document.querySelector('.toc');
  const items = [...document.querySelectorAll('.toc a')];
  const chapters = items.map(a => document.getElementById(a.hash.slice(1)));
  const wide = matchMedia('(min-width:1200px)');
  if (toc) {
    toc.open = wide.matches;
    wide.addEventListener('change', e => { toc.open = e.matches; });
  }
  const bar = document.createElement('div');
  bar.className = 'reading-progress';
  document.body.append(bar);
  let current = -1;
  const trackPosition = () => {
    const rect = prose.getBoundingClientRect();
    const ratio = (innerHeight - rect.top) / Math.max(1, rect.height);
    bar.style.transform = 'scaleX(' + Math.min(1, Math.max(0, ratio)) + ')';
    const index = chapters.findLastIndex(h => h.getBoundingClientRect().top <= 110);
    if (index === current) return;
    items[current]?.removeAttribute('aria-current');
    items[index]?.setAttribute('aria-current', 'location');
    current = index;
  };
  addEventListener('scroll', trackPosition, {passive:true});
  addEventListener('resize', trackPosition);
  new ResizeObserver(trackPosition).observe(prose);
  trackPosition();
}

const toolbar = document.querySelector('.check-tools');
if (toolbar) {
  const key = 'sylan:launch-checklist:v1';
  const boxes = [...document.querySelectorAll('.task input')];
  let saved = [];
  let persistent = true;
  try {
    saved = JSON.parse(localStorage.getItem(key) || '[]');
    if (!Array.isArray(saved)) saved = [];
  } catch { persistent = false; }
  const refresh = () => {
    const done = boxes.filter(b => b.checked).map(b => b.id);
    try { localStorage.setItem(key, JSON.stringify(done)); } catch { persistent = false; }
    toolbar.querySelector('output').textContent = '已核对 ' + done.length + ' / ' + boxes.length + (persistent ? '' : '（仅本页）');
    toolbar.querySelector('progress').value = done.length;
    toolbar.querySelector('button').disabled = !done.length;
  };
  for (const box of boxes) {
    box.checked = saved.includes(box.id);
    box.addEventListener('change', refresh);
  }
  toolbar.querySelector('button').addEventListener('click', () => {
    if (!confirm('清除这份清单在当前浏览器中的全部勾选记录？')) return;
    for (const box of boxes) box.checked = false;
    refresh();
  });
  toolbar.hidden = false;
  refresh();
}

const demo = document.querySelector('[data-bisection]');
if (demo) {
  const controls = demo.querySelector('select');
  const steps = demo.querySelector('ol');
  const conclusion = demo.querySelector('output');
  const run = () => {
    const scenario = controls.value;
    const test = n => {
      if (scenario === 'timeout' && n === 3072) return '超时';
      if (scenario === 'isolated' && n === 1536) return '失败';
      return n < 2717 ? '通过' : '失败';
    };
    steps.replaceChildren();
    let left = 1;
    let right = 4096;
    while (left < right) {
      const mid = Math.floor((left + right) / 2);
      const result = test(mid);
      const item = document.createElement('li');
      item.dataset.result = result;
      item.textContent = mid + ' · ' + result;
      steps.append(item);
      if (result === '超时') {
        conclusion.textContent = '第 2 次检查超时。还不能确定 3072 的状态，保留 2049 至 4096 整段，等待重试。';
        return;
      }
      if (result === '通过') left = mid + 1;
      else right = mid;
    }
    let actual = 1;
    while (actual < 4096 && test(actual) === '通过') actual++;
    conclusion.textContent = '二分查找返回 ' + left + '，逐项扫描返回 ' + actual + '。' +
      (left === actual ? '两种方法一致。' : '第一次检查时 2048 通过，程序随即排除了 1 至 2048，漏掉了 1536。');
  };
  controls.addEventListener('change', run);
  run();
  demo.hidden = false;
}

function replaySkills(version) {
  const cases = [
    {id:101, name:'例行周报', title:'修复导出空白页', status:'待审', expected:'#101 修复导出空白页 · 待审'},
    {id:102, name:'标题缺失', title:'', status:'已合并', expected:'#102 标题待核 · 已合并'},
    {id:103, name:'外发简报', title:'内部项目代号', status:'待审', hide:true, expected:'#103 · 待审'},
    {id:104, name:'精简模式', title:'更新依赖', status:'已关闭', compact:true, expected:'#104 · 已关闭'}
  ];
  return cases.map(c => {
    const include = version === 'always' || (version === 'bounded' && !c.hide && !c.compact);
    const actual = '#' + c.id + (include ? ' ' + (c.title || '标题待核') : '') + ' · ' + c.status;
    return {...c, actual, pass: actual === c.expected};
  });
}

const replay = document.querySelector('[data-skill-replay]');
if (replay) {
  const selector = replay.querySelector('select');
  const panel = replay.querySelector('.replay-results');
  const baseline = replaySkills('base');
  const compare = () => {
    const rows = replaySkills(selector.value);
    const passed = rows.filter(item => item.pass).length;
    const lost = rows.filter((item,i) => baseline[i].pass && !item.pass).length;
    const fixed = rows.filter((item,i) => !baseline[i].pass && item.pass).length;
    replay.querySelector('output').textContent = '通过 ' + passed + ' / 4　·　修复 ' + fixed + ' 项　·　退步 ' + lost + ' 项';
    panel.replaceChildren();
    rows.forEach((item,i) => {
      const row = document.createElement('div');
      const title = document.createElement('b');
      const change = baseline[i].pass === item.pass ? (item.pass ? '通过' : '未通过') : (item.pass ? '已修复' : '有退步');
      title.textContent = item.name + '　' + change;
      const result = document.createElement('span');
      result.textContent = item.actual;
      row.dataset.verdict = item.pass ? 'pass' : 'fail';
      row.append(title, result);
      if (!item.pass) {
        const note = document.createElement('small');
        note.textContent = '预期　' + item.expected;
        row.append(note);
      }
      panel.append(row);
    });
  };
  selector.addEventListener('change', compare);
  compare();
  replay.hidden = false;
}
