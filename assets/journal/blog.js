'use strict';
const one = (q, root = document) => root.querySelector(q);
const all = (q, root = document) => Array.from(root.querySelectorAll(q));
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const axis = one('#axis');
axis.oninput = () => {
  one('.letters').style.setProperty('--axis', axis.value);
  one('.weight output').value = axis.value;
};
axis.oninput();

let timer;
async function copyText(text, success, fallback) {
  try {
    await navigator.clipboard.writeText(text);
    one('#notice').textContent = success;
    clearTimeout(timer);
    timer = setTimeout(() => { one('#notice').textContent = ''; }, 1700);
  } catch {
    const box = one('#manual');
    one('label', box).firstChild.textContent = fallback;
    one('input', box).value = text;
    box.showModal();
    one('input', box).select();
  }
}

function activeNav(view) {
  for (const link of all('[data-tab]')) {
    if (link.dataset.tab === view) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
}

function archive() {
  const sections = {all:'文章与收藏', saved:'我的收藏', posts:'我的文章', issues:'专题目录'};
  const search = one('#searchbox'), q = one('#query'), filter = one('#filter');
  const rows = all('.entry');
  const chapters = all('#chapters a');
  const idx = rows.map(row => ({
    row, kind:row.dataset.kind, theme:row.dataset.topic,
    text:(row.innerText + ' ' + row.dataset.topic).toLowerCase()
  }));
  let view;
  function read() {
    const key = location.hash.slice(1);
    const next = Object.hasOwn(sections, key) ? key : 'all';
    view = next;
    activeNav(view);
    filter.replaceChildren(new Option('全部主题',''));
    const themes = new Set(idx.filter(e => view==='all' || e.kind===view).map(e=>e.theme));
    for (const t of themes) filter.add(new Option(t,t));
    filter.hidden = view==='issues' || !search.hidden;
    one('#chapters').hidden = view!=='issues';
    one('#rows').hidden = view==='issues';
    one('#lead').hidden = !search.hidden || !['all','issues'].includes(view);
    document.body.classList.toggle('filtered',search.hidden && one('#lead').hidden);
    show();
  }
  function show() {
    const phrase = q.value.trim().toLowerCase().split(/\s+/);
    const match = text => phrase.every(part=>text.includes(part));
    let count = 0;
    if (view==='issues') {
      for (const row of chapters) {
        row.hidden = !match((row.textContent+' 网页设计与排版').toLowerCase());
        if (!row.hidden) count++;
      }
    } else {
      for (const item of idx) {
        item.row.hidden = (view!=='all' && item.kind!==view) ||
          (filter.value && filter.value!==item.theme) || !match(item.text);
        if (!item.row.hidden) count++;
      }
    }
    one('#count').textContent = count + (view==='issues' ? ' 节' : ' 篇');
    one('#empty').hidden = count!==0;
    one('#viewname').textContent = q.value.trim() ? '搜索结果' : sections[view];
    one('#viewname').hidden = !q.value.trim() && (view==='posts' || view==='saved');
    q.placeholder = view==='issues' ? '搜索专题章节' : '搜索标题、主题或作者';
  }
  function searchMode(on) {
    search.hidden = !on;
    one('#find').setAttribute('aria-expanded',String(on));
    if (!on) q.value='';
    read();
    if (on) { window.scrollTo(0,0); q.focus(); }
    else one('#find').focus({preventScroll:true});
  }
  one('#empty button').onclick = () => { q.value=''; filter.value=''; show(); };
  one('#find').onclick = () => searchMode(search.hidden);
  one('#cancel').onclick = () => searchMode(false);
  q.oninput = show;
  filter.onchange = show;
  document.addEventListener('keydown',event=>{
    if (event.key==='Escape' && !search.hidden) searchMode(false);
    if (event.key==='/' && !event.ctrlKey && !event.metaKey && !event.altKey && event.target!==q) {
      event.preventDefault(); searchMode(true);
    }
  });
  window.addEventListener('hashchange', () => {
    if (location.hash==='#top') return;
    read(); window.scrollTo(0,0);
  });
  read();
}

function updateGroup(key, action) {
  const buttons = all('[data-'+key+']');
  for (const item of buttons) item.onclick = () => {
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===item)));
    action(item.dataset[key]);
  };
  buttons.find(b=>b.getAttribute('aria-pressed')==='true').click();
}

function setControl(id, format, change) {
  const input = one('#'+id);
  input.oninput = () => {
    const value=Number(input.value);
    one('output[for="'+id+'"]').value=format(value);
    change(value);
  };
  input.oninput();
}

function typeSize() {
  const families = {
    serif:['Bodoni Moda','Bodoni','normal'],
    sans:['Inter Tight','Tight','normal'],
    italic:['Bodoni Moda Italic','Bodoni','italic']
  };
  const sample = one('#word'), field=one('#trytype');
  function fit() {
    sample.textContent = field.value.trim() || 'Page';
    sample.style.fontSize='29cqw';
    const span = document.createRange();
    span.selectNodeContents(sample);
    const scale = Math.min(1, .88*sample.clientWidth/Math.max(1,span.getBoundingClientRect().width));
    sample.style.fontSize=(29*scale)+'cqw';
  }
  field.oninput=fit;
  updateGroup('face', key=>{
    const [title, font, style]=families[key];
    one('#family').textContent=title;
    sample.style.fontFamily=font+',var(--cn)';
    sample.style.fontStyle=style;
    fit();
    document.fonts.ready.then(fit);
  });
  new ResizeObserver(fit).observe(one('#typeart'));
  function compare() {
    const line = one('#compare');
    const value = +one('#size').value;
    line.style.fontSize=(value*.12)+'cqw';
    line.style.letterSpacing=Number(one('#tracking').value)/100+'em';
  }
  setControl('size', n=>n+'%', compare);
  setControl('tracking', n=>n/100+'em', compare);
  setControl('measure', String, n=>one('.breaks').style.setProperty('--n',n));
}

function palette() {
  const chips=one('.chips');
  const canvas=document.createElement('canvas').getContext('2d');
  function paint(){
    const hue=one('#hue').value, sat=one('#sat').value;
    for (const b of all('button',chips)){
      const light=b.dataset.light;
      canvas.fillStyle='hsl('+hue+','+sat+'%,'+light+'%)';
      const hex=canvas.fillStyle.toUpperCase();
      const linear=hex.slice(1).match(/../g).map(x=>{
        const c=parseInt(x,16)/255;
        return c<=0.04045 ? c/12.92 : ((c+.055)/1.055)**2.4;
      });
      const l=.2126*linear[0]+.7152*linear[1]+.0722*linear[2];
      b.style.backgroundColor=hex;
      b.style.color=l>.179?'#000':'#fff';
      b.setAttribute('aria-label','复制 '+hex);
      b.innerHTML='<span>'+light+'%</span><span>'+hex+'</span>';
      b.onclick=()=>copyText(hex,hex+' 已复制','复制色号');
    }
  }
  for (const light of [20,35,50,70,87]){
    const b = document.createElement('button');
    b.dataset.light=light;
    chips.append(b);
  }
  setControl('hue',n=>n+'°',paint);
  setControl('sat',n=>n+'%',paint);
}

function density(){
  const more=one('#more'),tools=one('#tools'), year=one('#year'), subject=one('#subject');
  function filter(){
    for (const row of all('#examplelist div')) {
      row.hidden=(year.value && year.value!==row.dataset.year) ||
                 (subject.value && subject.value!==row.dataset.subject);
    }
    more.setAttribute('aria-expanded',String(!tools.hidden));
    const active=[year.value, subject.value].filter(Boolean).join(' · ');
    more.textContent=tools.hidden ? (active || '筛选')+' ↓' : '收起筛选 ↑';
  }
  more.onclick=()=>{tools.hidden=!tools.hidden; filter();};
  year.onchange=subject.onchange=filter;
  one('#clear').onclick=()=>{year.value='';subject.value='';filter();};
}

function motion(){
  const box=one('#lightbox'), large=one('button',box);
  let mode, start, anim;
  updateGroup('anim',value=>{mode=value;});
  if (reduced.matches) {
    one('[data-anim=jump]').click();
  }
  function transition(reverse){
    if(anim) anim.cancel();
    const done=()=>{if(reverse) box.close();};
    if(mode==='jump' || !large.animate){done();return;}
    const a=start.getBoundingClientRect(), b=large.getBoundingClientRect();
    const x=a.x+a.width/2-b.x-b.width/2, y=a.y+a.height/2-b.y-b.height/2;
    const first='translate('+x+'px,'+y+'px) scale('+(a.width/b.width)+')';
    anim=large.animate([{transform:first},{transform:'none'}], {
      duration:reverse?300:440, easing:'cubic-bezier(.25,.7,.2,1)',direction:reverse?'reverse':'normal'
    });
    anim.onfinish=done;
  }
  for(const b of all('.panels button')) b.onclick=()=>{
    start=b;
    large.replaceChildren(b.firstElementChild.cloneNode(true));
    box.showModal();
    transition(false);
  };
  box.onclick=()=>transition(true);
  box.oncancel=e=>{e.preventDefault();transition(true);};
}

function reader(){
  activeNav('issues');
  for (const b of all('[data-share]')){
    b.onclick=()=>copyText(location.origin+location.pathname+(b.dataset.share?'#'+b.dataset.share:''),
                           '链接已复制','复制链接');
  }
  for (const reset of all('[data-reset]')) reset.onclick=()=>{
    for(const id of reset.dataset.reset.split(',')){
      const input=one('#'+id);
      input.value=input.defaultValue;
      input.oninput();
    }
  };
  typeSize();palette();density();motion();
  const nav=one('aside nav'), links=all('a',nav), chapters=all('.chapter');
  let active=-1;
  function highlight(){
    let index=0;
    chapters.forEach((el,i)=>{if(el.getBoundingClientRect().top<innerHeight*.36)index=i;});
    if(active===index)return;
    active=index;
    links.forEach((a,i)=>{if(index===i)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');});
    const next=links[index];
    if (nav.scrollWidth>nav.clientWidth) nav.scrollLeft=next.offsetLeft-nav.clientWidth/2+next.clientWidth/2;
  }
  addEventListener('scroll',highlight,{passive:true});
  highlight();
}
if(document.body.classList.contains('index')) archive();
else reader();

// Only contact X when the visitor explicitly asks to view a post.
let widgetAPI;
function getWidgets() {
  if (!widgetAPI) {
    widgetAPI=new Promise((resolve,reject)=>{
      const sdk=document.createElement('script');
      sdk.src='https://platform.twitter.com/widgets.js';
      sdk.async=true;
      sdk.referrerPolicy='no-referrer';
      sdk.onerror=reject;
      sdk.onload=()=>window.twttr?.ready(api=>resolve(api.widgets));
      document.head.appendChild(sdk);
    }).catch(error=>{ widgetAPI=null; throw error; });
  }
  return widgetAPI;
}
for (const button of all('[data-post]')) {
  const panel=document.getElementById(button.getAttribute('aria-controls'));
  button.onclick=async()=>{
    const opening=panel.hidden;
    panel.hidden=!opening;
    button.setAttribute('aria-expanded',String(opening));
    button.textContent=opening?'收起原帖':'展开原帖';
    if (!opening || panel.dataset.ready) return;
    panel.dataset.ready='pending';
    const status=one('[role=status]',panel);
    status.textContent='加载中…';
    const widget=one('.widget',panel);
    const render=getWidgets().then(api=>api.createTweet(button.dataset.post,widget,
      {conversation:'none',dnt:true,lang:'zh-cn',align:'center'}));
    let timeout;
    try {
      const limit=new Promise((_,reject)=>{timeout=setTimeout(reject,12000);});
      const post=await Promise.race([render,limit]);
      if (!post) throw new Error('Unavailable');
      panel.dataset.ready='yes';
      status.textContent='';
    } catch {
      widget.replaceWith(Object.assign(document.createElement('div'),{className:'widget'}));
      const direct=one('a',button.parentElement).cloneNode(true);
      direct.textContent='在 X 阅读原帖 ↗';
      status.replaceChildren(direct);
      delete panel.dataset.ready;
    } finally {
      clearTimeout(timeout);
    }
  };
}
