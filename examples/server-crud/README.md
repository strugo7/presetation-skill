# Server programming, lecture 7: completing CRUD against a database

A Hebrew lecture deck based on lecture 7 by Dr. Orly Barzilai ("השלמת כל הפעולות מול בסיס נתונים"),
rebuilt so that **the code on the slides is the code that runs**.

```
code/                      a working Express + mysql2 project: the single source of truth for every snippet
  app.js, routes/, controllers/, models/, util/database.js, schema.sql, seed.sql
  variants/product-unsafe.js   a deliberately unsafe Model (string concatenation) for the injection demo
  test/api.test.js             node:test: the full CRUD lifecycle, status codes, validation, injection
  test/fake-db.js              mysql2's db.execute contract on an in-memory SQL database (AlaSQL)
server-crud-he.blueprint.json  21 slides: code walkthroughs, two live labs, quizzes, KFD arc
build.sh                       tests → validate → HTML, PPTX, PDF into build/
```

## How the code stays correct
1. `cd code && npm install && npm test` runs the API tests on the in-memory database;
   `TEST_DB=mysql DB_PASSWORD=… npm test` runs the same tests against a real MySQL/MariaDB.
2. Slides point at the files (`"src": "code/controllers/products.js", "lines": "40-53"`); the validator
   re-reads them and checks that every snippet parses, so a wrong line range or a broken edit fails the build.
3. The playground slides run these same files in the browser. `node tests/playground_parity.js
   examples/server-crud/code` sends 20 requests to the playground and to the real server and requires
   identical status codes and bodies.

## Issues found in the original slides, and what the deck does instead
| Slide | Original | Here |
|---|---|---|
| 4 | `name VARCHAR(,LLUN TON (100` (RTL-flipped) | `name VARCHAR(100) NOT NULL` from `schema.sql` |
| 10 | `getById(id)}`: braces flipped | loaded from `models/product.js` |
| 11 | injection example `', + id` (does not parse) | a parsing before/after pair, demonstrated live with `category` |
| 16 | `()Product.getAll`, `('/')router.get` | loaded from the project files |
| 23 | `localhost:2/stcudorp/ipa/3000` and a flipped JSON body | presets in the playground (`PUT /api/products/5` + valid JSON) |
| 25, 28, 30 | `router. delete:/')id'`, `2api/products//`, `express;()` | loaded from `routes/products.js` / `app.js` |
| 26 | "undefind" | — |
| 33 | `insertedId` | `insertId` (the real mysql2 field), called out on the slide |
| PUT validation | checks only for `undefined` (so `price: "1"` passes) | type and range checks, tested (`400`) |
| `req.query.category` | not checked (`?category=a&category=b` gives an array) | `400` for a non-string, tested |
| prices | not mentioned | mysql2 returns `DECIMAL` as a string (`"12.50"`); the fake database does the same |

The lecturer's contact details are intentionally not on the slides; the deck credits the lecture as its source.
