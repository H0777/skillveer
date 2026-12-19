'use strict';
const controls = document.querySelector('.switch');
const passport = document.querySelector('.pass');
controls.hidden = false;
controls.addEventListener('click', event => {
  const selected = event.target.closest('button[data-mode]');
  if (!selected) return;
  passport.dataset.view = selected.dataset.mode;
  for (const button of controls.querySelectorAll('button')) {
    button.setAttribute('aria-pressed', String(button === selected));
  }
  for (const panel of passport.querySelectorAll('[data-panel]')) {
    panel.hidden = panel.dataset.panel !== selected.dataset.mode;
  }
});
