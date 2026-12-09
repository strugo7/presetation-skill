// Entry for the deck's live demos: mounts each stage into <div data-rx-mount="id">.
import { createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { lecture7 as stages } from './registry';

const roots = new Map();
function mount(el) {
  const id = el.getAttribute('data-rx-mount');
  const C = stages[id];
  if (!C) { el.textContent = 'unknown stage ' + id; return; }
  if (roots.has(el)) roots.get(el).unmount();
  const root = createRoot(el);
  roots.set(el, root);
  root.render(createElement(C));
}
window.ReactDeck = { mount, ids: Object.keys(stages) };
document.querySelectorAll('[data-rx-mount]').forEach(mount);
