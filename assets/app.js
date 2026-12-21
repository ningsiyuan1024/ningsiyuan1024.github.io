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
