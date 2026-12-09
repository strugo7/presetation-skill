# Web programming, lectures 7 and 8: React and component thinking

Two Hebrew HTML decks based on lectures 7 and 8 by Dr. Orly Barzilai. They are rebuilt so that **the code on
the slides is the lecturer's own code, it is walked through line by line, and it runs on the slide**.

```
code/                     a Vite + React 19 project holding every snippet
  stages/l7-*, l8-*       one folder per stage of the lectures: the lecturer's code, file by file
  snippets/               code from slides that are not part of a runnable app (reducer, callback, HTML+JS)
  demos/                  registry of the stages the decks run live, and the deck entry points
  bundles/lecture7.js …   the live-demo bundles the HTML embeds (committed, rebuilt by build.sh)
  test/stages.test.mjs    renders every stage and checks the text the lecture shows
generators/bp_l7.py …     write the two blueprints (edit these, not the JSON)
figures/trees.py          draws the component-tree diagrams in assets/
figures/photo-assets.json licences and credits of the background photos
lecture7-he.blueprint.json   47 slides · lecture8-he.blueprint.json   44 slides
build.sh                  tests → bundles → validate → HTML into build/
```

## Run it
```bash
./build.sh                       # python3 only; with code/node_modules it also tests and rebundles
cd code && npm install && npm run dev   # then http://localhost:5173/?stage=l8-3 runs any stage
```
Open `build/lecture7/index.html` or `build/lecture8/index.html`. Keys: arrows / space, `M` back to the
map, `O` overview, `P` presenter window. Each code slide advances one step per click: the lines light up
and an explanation appears under the code; dashed tokens show a tooltip on hover.

## Non-linear learning
Each deck opens on a map (hub) of its sections, each with a one-line summary. Every section ends with
"back to map", and deeper material sits in detail slides nested beside their parent (zoom in, then back):
React's history, OOD, the Vite folder, props as one object, the two-parameter mistake, callbacks, the
LikeButton and arrow-function demos, what happens behind `dispatch`. Opening questions link forward to the
slide that answers them, and the live counter links back to the opening question.

## How the code stays the lecturer's
- Stages hold her code verbatim. The only normalisation is joining lines that the narrow slides broke
  (e.g. `export default function ProductCard` / `({ name, price })`) and dropping a stray `</` on slide 8-20.
- Where her slide shows a fragment (`...`), the deck shows the full runnable file and the steps highlight
  her lines; the slide says which lines are hers. Added lines: the `useState` import in LikeButton
  (8-22), `export default Counter;` after the arrow-function Counter (8-23).
- The validator re-reads each snippet from its file and parses it with esbuild, so a moved line or a
  typo fails the build.
- `npm test` renders all ten stages with `renderToStaticMarkup` and checks the output the lecture shows.

## Things noticed in the source slides (also in the speaker notes)
- 7-26 shows "Hello React!", but the code on 7-25 has no such line. The deck shows what the code renders.
- 7-29 shows "Welcome Dana!", but the code on 7-28 returns `Welcome to {name}!`. The live demo shows
  "Welcome to Dana!", and the notes suggest asking the class what to change.
- 8-11: the code in the PDF is right-to-left flipped. It is reconstructed in `code/snippets/l8-vanilla/`
  and `code/snippets/l8-react-welcome.jsx`.
- 7-13 names React 19.2.7 as the stable version (npm showed 19.3.1 when this was built); the notes suggest
  checking the current version with the class.
- The lecturer's e-mail address on her title slides is left out.

## Photos
Backgrounds only on dark section openers; code and lab slides stay on the plain grid.

| id | photographer | site | licence |
|---|---|---|---|
| `bg-l7-cover` | FORTYTWO | Unsplash | [Unsplash License](https://unsplash.com/photos/green-blue-and-yellow-lego-blocks-NBfHoiEgTa4) |
| `bg-l7-why` | Ales Nesetril | Unsplash | [Unsplash License](https://unsplash.com/photos/gray-and-black-laptop-computer-on-surface-Im7lZjxeLhg) |
| `bg-l7-think` | Daniel McCullough | Unsplash | [Unsplash License](https://unsplash.com/photos/person-drafting-on-blueprint--FPFq_trr2Y) |
| `bg-l7-setup` | Nat | Unsplash | [Unsplash License](https://unsplash.com/photos/laptop-with-code-on-dark-desk-3JTi3cg1s0Y) |
| `bg-l7-props` | Aurelijus U. | Pexels | [Pexels License](https://www.pexels.com/photo/winter-birch-tree-canopy-against-blue-sky-30340587/) |
| `bg-l7-close` | Xavi Cabrera | Unsplash | [Unsplash License](https://unsplash.com/photos/yellow-red-blue-and-green-lego-blocks-kn-UmDZQDjM) |
| `bg-l8-cover` | Soothy Spinner | Unsplash | [Unsplash License](https://unsplash.com/photos/person-holding-clear-glass-round-lid-798rQQnOwso) |
| `bg-l8-props` | Lucas van Oort | Unsplash | [Unsplash License](https://unsplash.com/photos/brown-tree-with-green-leaves-during-daytime-RGUS2vu2ics) |
| `bg-l8-events` | RDNE Stock project | Pexels | [Pexels License](https://www.pexels.com/photo/person-pressing-switches-6520215/) |
| `bg-l8-state` | Hugo Rocha | Unsplash | [Unsplash License](https://unsplash.com/photos/assorted-color-sticky-notes-qFpnvZ_j9HU) |
| `bg-l8-hooks` | Ivan Chumak | Pexels | [Pexels License](https://www.pexels.com/photo/close-up-of-a-blue-circuit-board-with-microchips-39808538/) |
| `bg-l8-close` | Luca Bravo | Unsplash | [Unsplash License](https://unsplash.com/photos/turned-on-gray-laptop-computer-XJXWbfSo2f0) |

Each photo is also credited on its slide and on the generated sources slide.
