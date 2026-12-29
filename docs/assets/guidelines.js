'use strict';
for (const button of document.querySelectorAll('[data-fit]')) {
  button.addEventListener('click', () => {
    const frame = document.getElementById(button.dataset.fit);
    const fit = frame.classList.toggle('fit');
    button.setAttribute('aria-pressed', String(fit));
    button.textContent = fit ? 'Actual size' : 'Fit to width';
  });
}
const input = document.getElementById('search-input');
if (input) {
  const form = input.closest('form');
  const entries = [...document.querySelectorAll('[data-search]')];
  const normalise = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const index = entries.map(el => [el, normalise(el.dataset.search)]);
  function filter() {
    const words = normalise(input.value.trim()).split(/\s+/).filter(Boolean);
    let count = 0;
    for (const [el, text] of index) {
      const show = words.every(word => text.includes(word));
      el.hidden = !show;
      if (show) count++;
    }
    document.getElementById('search-count').textContent = `${count} of ${entries.length} construction and inventory entries`;
    document.getElementById('no-results').hidden = count > 0;
  }
  input.value = new URLSearchParams(location.search).get('q') || '';
  input.addEventListener('input', filter);
  input.addEventListener('keydown', event => { if (event.key === 'Escape') { input.value = ''; filter(); } });
  form.addEventListener('submit', event => event.preventDefault());
  form.addEventListener('reset', () => { input.value = ''; filter(); input.focus(); });
  filter();
}
