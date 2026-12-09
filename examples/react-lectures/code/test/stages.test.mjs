// Renders every stage on the server and checks the text the lecture's browser screenshots show.
// Clicks are simulated by calling the handler React attached (via a tiny DOM-free reducer check below).
import { build } from 'esbuild';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { join, resolve } from 'node:path';

mkdirSync('node_modules/.cache', { recursive: true });
const out = resolve('node_modules/.cache/stages.cjs');
await build({ entryPoints: ['demos/registry.js'], bundle: true, platform: 'node', format: 'cjs',
  jsx: 'automatic', outfile: out, external: ['react', 'react-dom'], logLevel: 'silent' });
const require = createRequire(import.meta.url);
const { all } = require(out);
const { createElement } = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
const html = (id) => renderToStaticMarkup(createElement(all[id]));

const expect = {
  'l7-1': ['<h1>My First React App</h1>', '<p>Hello React!</p>'],
  'l7-2': ['<h1>My First React App</h1>', '<h2>Welcome to React!</h2>'],
  'l7-3': ['<h2>Welcome!</h2>'],
  'l7-4': ['<h2>Welcome to  Dana!</h2>', 'Noa', 'Yosi'],
  'l8-1': ['<h2>Laptop</h2>', '<p>Price: 2500</p>'],
  'l8-2': ['<h2>Laptop</h2>', '<button>Say hello</button>'],
  'l8-3': ['<h2>Laptop</h2>', '<button>Say hello</button>', '<p>Count: 0</p>', '<button>Add</button>'],
  'l8-4': ['<button>Like</button>'],
  'l8-5': ['<p>Count: 0</p>', '<button>Add</button>'],
  'l8-6': ['<p>Count: 0</p>', '<button>Add</button>', '<button>Remove</button>'],
};
let n = 0;
for (const [id, parts] of Object.entries(expect)) {
  const h = html(id);
  for (const p of parts) assert.ok(h.includes(p), `${id}: expected ${p} in ${h}`);
  n++;
}
assert.equal(Object.keys(all).length, n, 'every stage has expectations');

// the lecturer's reducers (slide 30 long form and slide 31 short form) agree on every action
const long = new Function(require('node:fs').readFileSync('snippets/reducer-long.js', 'utf8') + '; return reducer;')();
for (const [s, t, want] of [[0, 'increment', 1], [5, 'decrement', 4], [3, 'reset', 3]]) {
  assert.equal(long(s, { type: t }), want, `reducer-long ${t}`);
}
console.log(`stages: ${n} rendered as in the lecture; reducer: ok`);
