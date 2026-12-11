const root = document.documentElement;
const night = document.querySelector('#night');
function theme() {
  const enabled = root.classList.contains('night');
  night.setAttribute('aria-pressed', enabled);
  document.querySelector('meta[name="theme-color"]').content = enabled ? '#10202a' : '#faf8f1';
}
night.addEventListener('click', () => {
  const enabled = root.classList.toggle('night');
  theme();
  try { localStorage.setItem('sylan-night', enabled ? '1' : '0'); } catch {}
});
theme();

const search = document.querySelector('#search');
if (search) {
  const category = document.querySelector('#category');
  const archive = document.querySelector('#articles');
  const view = document.querySelector('#view');
  const shuffle = document.querySelector('#shuffle');
  const entries = [...archive.querySelectorAll('.entry')];
  let visible = entries;
  const filter = () => {
    const terms = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    visible = entries.filter(entry => {
      const matches = category.value.startsWith('read-')
        ? entry.dataset.collection === category.value.slice(5)
        : !category.value || entry.dataset.categories.split('|').includes(category.value);
      const text = matches && terms.length ? entry.dataset.search.toLowerCase() : '';
      entry.hidden = !matches || !terms.every(term => text.includes(term));
      return !entry.hidden;
    });
    document.querySelector('#archive-title span').textContent = visible.length;
    document.querySelector('#no-results').hidden = visible.length > 0;
    shuffle.disabled = !visible.length;
  };
  function summaries(on) {
    archive.classList.toggle('summaries', on);
    view.setAttribute('aria-pressed', on);
    view.title = on ? '收起摘要' : '显示摘要';
  }
  view.hidden = shuffle.hidden = false;
  try { summaries(localStorage.getItem('sylan-summaries') === '1'); } catch {}
  view.addEventListener('click', () => {
    const on = !archive.classList.contains('summaries');
    summaries(on);
    try { localStorage.setItem('sylan-summaries', on ? '1' : '0'); } catch {}
  });
  shuffle.addEventListener('click', () => {
    const target = visible[Math.floor(Math.random() * visible.length)];
    if (target) target.querySelector('h3 a').click();
  });
  const shelfLinks = [...document.querySelectorAll('.intro a')];
  function applyCollection() {
    const selected = shelfLinks.find(a => a.hash === location.hash);
    if (selected) {
      category.value = selected.hash.slice(1);
      search.value = '';
    } else if (category.value.startsWith('read-')) {
      category.value = '';
    }
    for (const a of shelfLinks) {
      if (selected === a) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    }
    filter();
    if (selected) {
      const title = document.querySelector('#archive-title');
      title.focus({preventScroll:true});
      title.scrollIntoView();
    }
  }
  function changeCategory() {
    if (category.value.startsWith('read-')) {
      location.hash = category.value;
    } else {
      if (location.hash.startsWith('#read-')) history.replaceState(null, '', '#archive-title');
      shelfLinks.forEach(a => a.removeAttribute('aria-current'));
      filter();
    }
  }
  for (const link of shelfLinks) {
    link.addEventListener('click', () => {
      if (link.hash === location.hash) applyCollection();
    });
  }
  window.addEventListener('hashchange', applyCollection);
  applyCollection();
  document.querySelector('#clear').addEventListener('click', () => {
    search.value = category.value = '';
    changeCategory();
    search.focus();
  });
  search.addEventListener('input', filter);
  category.addEventListener('change', changeCategory);
  window.addEventListener('pageshow', filter);
  document.addEventListener('keydown', event => {
    if (event.key === '/' && !event.metaKey && !event.ctrlKey && !event.altKey &&
        !event.target.matches('input,select,textarea,[contenteditable]')) {
      event.preventDefault();
      search.focus();
    }
  });

  for (const link of document.querySelectorAll('.entry-image')) {
    const image = link.querySelector('img');
    if (!image?.getAttribute('src')?.trim()) { link.remove(); continue; }
    const finish = () => {
      if (image.naturalWidth <= 1 || image.naturalHeight <= 1) link.remove();
      else link.classList.remove('cover-pending');
    };
    link.classList.add('cover-pending');
    image.addEventListener('load', finish, { once: true });
    image.addEventListener('error', () => link.remove(), { once: true });
    if (image.complete) finish();
  }
}

// Keep original published markup intact. Use existing heading anchors when present.
const reading = document.querySelector('.reading');
if (reading) {
  const prose = document.querySelector('.article-page > .prose');
  const contents = reading.querySelector('details');
  const bar = reading.querySelector('.progress');
  let headings = [];
  for (const selector of ['h1', 'h2', 'h3', 'p[style*="font-size:24px"],p[style*="font-size:21px"]']) {
    headings = [...prose.querySelectorAll(selector)].filter(h => h.textContent.trim());
    if (headings.length >= 3) break;
  }
  if (headings.length >= 3) {
    const list = contents.querySelector('ol');
    headings.forEach((h, index) => {
      let id = 'sylan-section-' + (index + 1);
      while (document.getElementById(id)) id += '-section';
      if (!h.id) h.id = id;
      const item = document.createElement('li');
      const link = document.createElement('a');
      link.textContent = h.textContent.trim();
      link.href = '#' + encodeURIComponent(h.id);
      item.append(link);
      list.append(item);
    });
    list.addEventListener('click', e => { if (e.target.closest('a')) contents.open = false; });
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape' && contents.open) {
        contents.open = false;
        contents.querySelector('summary').focus();
      }
    });
    document.addEventListener('click', e => {
      if (!contents.contains(e.target)) contents.open = false;
    });
  } else contents.hidden = true;
  reading.hidden = false;
  function drawProgress() {
    const bounds = prose.getBoundingClientRect();
    const ratio = (innerHeight - bounds.top) / Math.max(1, bounds.height);
    bar.style.transform = 'scaleX(' + Math.min(1, Math.max(0, ratio)) + ')';
  }
  window.addEventListener('scroll', drawProgress, { passive: true });
  window.addEventListener('resize', drawProgress);
  window.addEventListener('load', drawProgress);
  drawProgress();
}
