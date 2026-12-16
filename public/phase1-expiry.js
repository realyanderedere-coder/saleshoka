(() => {
  const sync = () => {
    for (const el of document.querySelectorAll("[data-promo-end]")) {
      el.hidden = !(Date.now() < Date.parse(el.dataset.promoEnd));
    }
  };
  sync();
  window.addEventListener("pageshow", sync);
  document.addEventListener("visibilitychange", sync);
  setInterval(sync, 1000);
})();
