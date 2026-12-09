// Builds bundles/lecture7.js and bundles/lecture8.js: React + the stages, one IIFE each, embedded by the HTML deck.
import { build } from 'esbuild';

for (const name of ['lecture7', 'lecture8']) {
  await build({
    entryPoints: [`demos/${name}.jsx`],
    bundle: true, minify: true, format: 'iife', jsx: 'automatic',
    define: { 'process.env.NODE_ENV': '"production"' },
    legalComments: 'none',
    outfile: `bundles/${name}.js`,
  });
  console.log('bundled', `bundles/${name}.js`);
}
