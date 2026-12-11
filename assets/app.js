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
    document.querySelector("#archive-title span").textContent = String(visible).padStart(2, "0");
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

const night = document.querySelector('#night');
const root = document.documentElement;
night.setAttribute('aria-pressed', root.classList.contains('night'));
night.addEventListener('click', () => {
  const enabled = root.classList.toggle('night');
  night.setAttribute('aria-pressed', enabled);
  try { localStorage.setItem('sylan-night', enabled ? '1' : '0'); } catch {}
});

const about = document.querySelector('#about');
if (about) {
  function reveal(hash) {
    if (hash === '#about' || hash === '#research-interests') {
      about.open = true;
      document.querySelector(hash).scrollIntoView();
    }
  }
  window.addEventListener('hashchange', () => reveal(location.hash));
  document.querySelectorAll('a[href$="#about"], a[href="#research-interests"]').forEach(link => {
    link.addEventListener('click', () => reveal(link.hash));
  });
  reveal(location.hash);
}
