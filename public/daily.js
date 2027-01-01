(() => {
  const grid = document.querySelector('[data-daily]');
  if (!grid) return;
  const empty = document.querySelector('[data-empty]');
  function sync() {
    const now = Date.now();
    for (const slot of grid.querySelectorAll('template[data-until]')) {
      if (now < Date.parse(slot.dataset.until)) {
        slot.content.querySelector('article').dataset.until = slot.dataset.until;
        grid.append(slot.content);
      }
      slot.remove();
    }
    const cards = [...grid.querySelectorAll('article')];
    empty.hidden = cards.length > 0;
    if (!cards.length) empty.textContent = '現在、掲載条件を確認できたセールはありません。最新の価格は販売元でご確認ください。';
  }
  sync();
  function expire() {
    let changed = false;
    for (const card of grid.querySelectorAll('article')) {
      if (!(Date.now() < Date.parse(card.dataset.until))) {
        card.remove();
        changed = true;
      }
    }
    if (changed) {
      grid.dispatchEvent(new Event('daily-expired'));
      sync();
    }
  }
  window.addEventListener('pageshow', expire);
  document.addEventListener('visibilitychange', expire);
  const timer = setInterval(() => {
    expire();
    if (!grid.querySelector('article')) clearInterval(timer);
  }, 1000);
})();
