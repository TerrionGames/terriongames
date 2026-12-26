'use strict';

// Use the existing production measurement ID and event names. Preview stays local.
function analytics() {
  if (!['terriongames.com', 'www.terriongames.com'].includes(location.hostname)) return;
  const id = 'G-CR1631KVER';
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  const script = document.createElement('script');
  script.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
  script.async = true;
  document.head.append(script);
  gtag('js', new Date());
  gtag('config', id);
  const lang = document.documentElement.lang;
  const placement = { home: 'index_page', game: 'detail_page', guide: 'guide_page' };
  const params = {
    app_name: document.body.dataset.game,
    button_location: placement[document.body.className],
    page_language: lang
  };
  // A referrer or an explicit tag is a traffic signal, not evidence of an install.
  const sources = new Map([
    ['chatgpt.com', 'chatgpt'], ['chat.openai.com', 'chatgpt'], ['perplexity.ai', 'perplexity'],
    ['claude.ai', 'claude'], ['gemini.google.com', 'gemini'], ['copilot.microsoft.com', 'copilot']
  ]);
  const referrer = document.referrer ? new URL(document.referrer).hostname.replace(/^www\./, '') : '';
  const query = new URLSearchParams(location.search);
  const source = (query.get('utm_source') || '').toLowerCase();
  const ai = sources.get(source) || (!source && sources.get(referrer));
  if (ai && !/^(paid.*|cpc|ppc|cpm|display)$/i.test(query.get('utm_medium') || '')) {
    gtag('event','ai_referral',{ ...params, ai_source: ai });
  }
  document.addEventListener('click', event => {
    const link = event.target.closest('[data-store]');
    if (link) {
      gtag('event',link.dataset.store === 'ios' ? 'click_appstore' : 'click_googleplay',
        { ...params, app_name: link.dataset.game, link_placement: link.dataset.slot, transport_type: 'beacon' });
    }
    if (event.target.closest('[data-draw]')) gtag('event', 'draw_question', params);
    const screens = event.target.closest('[data-screens]');
    if (screens) gtag('event', 'game_preview_click', { ...params, link_placement: screens.dataset.screens });
  });
}

const menus = [...document.querySelectorAll('header details')];
function closeMenus(outside, leaving = false) {
  for (const menu of menus) {
    if (menu.open && (!menu.contains(outside) || (leaving && outside.closest('a')))) menu.open = false;
  }
}
document.addEventListener('click', e => closeMenus(e.target, true));
document.addEventListener('focusin', e => closeMenus(e.target));
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  for (const menu of menus) {
    if (menu.open) {
      menu.open = false;
      menu.querySelector('summary').focus();
    }
  }
});

for (const dialog of document.querySelectorAll('dialog')) {
  dialog.querySelector('[data-close]').onclick = () => dialog.close();
  dialog.addEventListener('click', e => {
    if (e.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom) dialog.close();
  });
}

const deck = document.querySelector('.deck');
if (deck && deck.showModal) {
  const questions = JSON.parse(deck.querySelector('script').textContent);
  const draw = deck.closest('.draw');
  const text = deck.querySelector('p');
  let pool = [];
  const next = () => {
    if (!pool.length) {
      pool = questions.slice();
      for (let i = pool.length - 1; i > 0; --i) {
        const j = Math.floor(Math.random() * (i + 1));
        [pool[i], pool[j]] = [pool[j], pool[i]];
      }
      if (pool.at(-1) === text.textContent) pool.unshift(pool.pop());
    }
    text.textContent = pool.pop();
    if (!deck.open) deck.showModal();
  };
  draw.querySelectorAll('[data-draw]').forEach(button => button.onclick = next);
  deck.querySelector('a').onclick = () => deck.close();
  draw.hidden = false;
}

const gallery = document.querySelector('.slides');
if (gallery) {
  const shots = [...gallery.children];
  const box = document.querySelector('.lightbox');
  const controls = document.querySelector('.controls');
  let current = 0;
  function show(index) {
    current = (index + shots.length) % shots.length;
    const img = box.querySelector('img');
    img.src = shots[current].href;
    img.alt = shots[current].querySelector('img').alt;
    if (!box.open) box.showModal();
  }
  if (box.showModal) {
    shots.forEach((a,i) => a.addEventListener('click', e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      show(i);
    }));
    box.addEventListener('keydown', e => {
      if (e.key === 'ArrowLeft') show(current - 1);
      if (e.key === 'ArrowRight') show(current + 1);
    });
  }
  function sync() {
    controls.querySelector('[data-slide="prev"]').disabled = gallery.scrollLeft < 2;
    controls.querySelector('[data-slide="next"]').disabled = gallery.scrollLeft + gallery.clientWidth >= gallery.scrollWidth - 2;
  }
  document.querySelectorAll('[data-slide]').forEach(button => {
    const step = button.dataset.slide === 'prev' ? -1 : 1;
    button.onclick = () => {
      if (box.open) show(current+step);
      else gallery.scrollBy({ left: step * (shots[1].offsetLeft - shots[0].offsetLeft) });
    };
  });
  controls.hidden = shots.length < 2;
  gallery.addEventListener('scroll',sync,{passive:true});
  window.addEventListener('resize',sync);
  sync();
}
analytics();
