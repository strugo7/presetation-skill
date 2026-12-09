# Server programming, lecture 7: fetching data by parameter, and CRUD

A Hebrew lecture deck based on lecture 7 by Dr. Orly Barzilai, rebuilt so that **the code on the slides is
the lecturer's own code, and it runs**.

```
code/      products_lecture7: the lecturer's project (Express + mysql2 + dotenv), the source of every snippet
           + test/api.test.js, test/fake-db.js, seed.sql   tests and demo rows (added; not the lecturer's)
           + variants/product-unsafe.js                     a deliberately unsafe Model for the injection demo
rooms/     rooms_lecture7: the lecturer's rooms exercise (lecture 4 → MySQL), used by the rooms lab slide
server-crud-he.blueprint.json   22 slides: code walkthroughs, three live labs, quizzes, KFD arc
build.sh                        tests → validate → HTML, PPTX, PDF into build/
```

Both projects run exactly as the lecturer ships them: copy `.env.example` to `.env`, run `schema.sql`, then
`npm install` and `node app.js`. Her `Postman.collection.json` files are included. The only change to her
code: `code/util/database.js` had a database password written into the file. It now reads the `.env`
values (`DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`), as her `.env.example` and her rooms project already do.

## How the code stays correct
1. `cd code && npm install && npm test` drives the whole product lifecycle over HTTP against her `app.js`
   on an in-memory database. `TEST_DB=mysql DB_PASSWORD=… npm test` does the same on a real MySQL/MariaDB.
2. Slides point at her files (`"src": "code/controllers/products.js", "lines": "15-27"`). The validator
   re-reads them and checks that every snippet parses, so an edit in her code that moves lines fails the
   build instead of showing the wrong lines.
3. The lab slides run these same files in the browser. `node tests/playground_parity.js examples/server-crud/code`
   (and `… examples/server-crud/rooms tests/parity/rooms.json`) send the same requests to the lab and to the
   real server and require identical status codes and bodies. Both projects pass, on the in-memory database
   and on MySQL.

To update after the lecturer changes her code: replace the files in `code/` or `rooms/`, run `bash build.sh`.
If a line range no longer fits, the validator names the slide.

## Issues in the original PDF slides (the lecturer's code examples are correct)
| Slide | In the PDF | In the deck |
|---|---|---|
| 4 | `name VARCHAR(,LLUN TON (100` (text flipped right-to-left) | `schema.sql`, loaded from the project |
| 10, 16 | `getById(id)}`, `()Product.getAll`, `('/')router.get`: flipped | loaded from her files |
| 11 | injection example `', + id` (does not parse) | a parsing before/after pair, demonstrated live with `category` |
| 23 | `localhost:2/stcudorp/ipa/3000` and a flipped JSON body | lab presets taken from her Postman collection |
| 25, 28, 30 | `router. delete:/')id'`, `2api/products//`, `express;()` | loaded from `routes/products.js` / `app.js` |
| 26 | "undefind" | — |
| 33 | `insertedId` next to the mysql2 result | explained: mysql2 returns `insertId`; her API sends it as `insertedId` |

Also on a slide: mysql2 returns `DECIMAL` as a string (`"12.50"`), as her README notes. The in-memory
database does the same, so the lab shows what the real server sends.

The lecturer's contact details are intentionally not on the slides; the deck credits the lecture as its source.
