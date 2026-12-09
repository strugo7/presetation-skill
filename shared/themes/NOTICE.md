# Theme sources and licences

The 34 "bold" themes in `catalog.json` are adapted from the **Bold Template Pack** in
[zarazhangrui/frontend-slides](https://github.com/zarazhangrui/frontend-slides), whose design
systems come from [zarazhangrui/beautiful-html-templates](https://github.com/zarazhangrui/beautiful-html-templates).
Both are released under the MIT License:

```
MIT License

Copyright (c) 2025-2026 Zara Zhang

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

What was adapted: each template's colour tokens, font families, corner radius and selection
metadata (name, tagline, mood, best-for). No template HTML, CSS or illustration was copied; our
renderers draw every slide. Colour roles were mapped to our 8-key palette by
`import_bold_pack.py` (with hand corrections in its `OVERRIDES`), and Hebrew counterpart fonts
were chosen for Hebrew decks. All fonts are SIL OFL 1.1 (see `shared/fonts/lib/*/OFL.txt`).
