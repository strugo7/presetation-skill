# Know · Feel · Do — the arc every deck must carry

A deck that only informs is a document. People act on what they **know**, but they decide to act
because of what they **feel**, and they actually act only when the next step is **concrete and easy**.
This file is the method behind `narrative.objectives` and `slide.intent`. The engineer plans the arc;
the designer, writer and animator read `intent` and amplify it. `shared/arc_report.py` shows it.

Grounding (use as mechanisms, not as precise numbers):
- Learning objectives in three domains — cognitive, affective, behavioural (Bloom; Krathwohl, Bloom &
  Masia 1964 for the affective domain). L&D practice shortens this to *Know / Feel / Do*.
- Emotion makes material memorable and shareable (Heath & Heath, *Made to Stick*: the "Emotional" and
  "Stories" principles); a moving talk alternates *what is* and *what could be* (Duarte, *Resonate*).
- Behaviour happens when motivation, ability and a prompt meet (Fogg, B = MAP); a stated "when X, I
  will Y" plan raises follow-through (Gollwitzer, implementation intentions). Kirkpatrick level 3 —
  behaviour on the job — is what a training deck is ultimately for.

---

## 1. Write the objectives (from the brief)

```jsonc
"narrative": { "objectives": {
  "know": ["≤3 things they must know or understand"],
  "feel": { "from": "how they arrive", "to": "how they should leave" },
  "do":   { "action": "observable action", "when": "situation / deadline", "firstStep": "≤24h, tiny" }
}}
```
- **Know: at most three.** If there are five, two belong in the appendix or a handout.
- **Feel is a shift, not an adjective.** "Inspired" is not an objective; "from *this isn't my problem*
  to *I'm the one who can stop it*" is. Name the starting feeling honestly — scepticism, fatigue,
  fear, boredom, "we tried this before". The arc is planned to move *from* it.
- **Do is observable.** A camera could record it. Reject "understand", "be aware", "think about",
  "להבין", "לדעת", "להכיר" (the validator warns). Attach *when* (the trigger situation) and the
  *first step* that can happen today — ideally in the room.

Match the objectives to `meta.audience.goal`:
| goal | weight | the "do" usually is |
|---|---|---|
| decide | know-heavy, one sharp feel (cost of inaction) | approve / choose / fund — in this meeting |
| learn | know + practice, feel = confidence | apply the method once, this week |
| buy-in | feel-heavy around the stakes, know as proof | sponsor, sign up, tell their team |
| inspire | feel-led, know as anchors | one personal commitment, said or written |

## 2. Tag every slide (`slide.intent`)

```jsonc
"intent": { "type": "know|feel|do", "energy": 1-5, "device": "story", "serves": ["know:0"] }
```
- `type` — the slide's **primary** job. A slide can inform and move, but it has one main job.
- `energy` — the audience energy you aim for: 1 calm/reflective · 3 attentive · 5 peak.
- `device` — *how* the slide does its job (libraries below). Required for `feel`.
- `serves` — which objective it advances (`know:0`, `feel`, `do`). Every `know` objective should be
  served by at least one slide; a slide that serves nothing is a cut candidate.

### Feel devices
| device | what it is | honest version |
|---|---|---|
| `story` | one person, one moment, a turn | real or clearly marked as illustrative |
| `human` | a face, a name, a quote from someone affected | with consent; not a stock "sad person" |
| `surprise` | a prediction the room gets wrong (poll → reveal) | the number is cited |
| `contrast` | what is ↔ what could be, side by side | both sides from the same data |
| `stakes` | what it costs if nothing changes | real cost, not catastrophising |
| `vision` | the after-state, concrete and specific | achievable, with the evidence it's achievable |
| `silence` | one sentence on a dark slide, then a pause | used once or twice per talk |
| `humor` | a light moment that releases tension | never at the audience's expense |

### Do devices
| device | what it is |
|---|---|
| `first-step` | the smallest action, doable today, ideally now ("open your inbox") |
| `commitment` | each person writes/says one "when X, I will Y" |
| `checklist` | a 3-item card/QR to take away |
| `demo-to-try` | they do it once in the room (quiz, exercise, live attempt) |
| `choice` | two or three concrete options; pick one |
| `deadline` | a date and an owner |

## 3. The arc rules (2–5 are checked by `validate_blueprint.py` and `arc_report.py`; 1 and 6 are yours)
1. **Open on feel, not on agenda.** The first beat earns attention (stakes, surprise, a story); the
   objective slide (Gagné event 2) can follow it.
2. **No more than 4 `know` slides in a row** without a feel beat or an engagement moment. Attention
   sags; a feel or do beat resets it.
3. **Every section of 3+ slides has at least one `feel` beat** — usually the section's payoff.
4. **End on `do`.** The last beat before references is the ask with its first step. Never on a
   summary of knowledge, never on "thank you".
5. **The energy curve has peaks and rests.** A flat line (all 3s) is a lecture; all 5s is exhausting.
   Follow a peak with a calm `know` slide where the content can land.
6. **Feel is earned by evidence.** Every emotional claim sits next to, or right before, a cited fact.
   Emotion without evidence is manipulation, and expert audiences punish it. Don't invent stories,
   victims or quotes; an illustrative scenario is labelled as such.

### Typical shapes (letters = beats)
- **Teaching / workshop:** `F K K D(try) K F D` — hook, model, worked example, practice, debrief,
  confidence, commitment.
- **Decide / exec:** `F(stakes) K K F(contrast) K D` — answer-first; the feel beat is the cost of inaction.
- **Pitch / change:** Duarte — alternate `K`(what is) and `F`(what could be), end `F(vision) D`.
- **Inspire / keynote:** `F F K F K F D` — story-led, knowledge as anchors.

## 4. How the other agents use `intent`
- **deck-designer** — `feel`: statement or big-number layout, dark or photo background, few words, room
  to breathe. `know`: calm, grid, the exhibit leads. `do`: the action is the largest element; a
  checklist, QR or clear numbered step; the warm accent (`accent2`) is spent here and on the payoff.
- **deck-writer** — `feel`: concrete, sensory, short sentences; a person and a moment; notes carry
  pause cues (`[pause]`). `know`: precise, telegraphic, cited. `do`: imperative verbs, second person,
  *when* + *first step* spelled out; no hedging.
- **deck-animator** — motion follows energy: `know` → segmenting reveals, quiet transitions; `feel` →
  slower, cinematic (morph in, longer holds, a single reveal of the key line); `do` → one clean reveal
  of the action, no decoration competing with it. Peaks get the richest motion; rests get almost none.
- **orchestrator** — shows the arc (`arc_report.py`) with the outline for approval.

## 5. Ethics line
Emotion serves the audience's own interest and the truth of the evidence. Don't manufacture fear to
sell, don't use real people's suffering without consent, don't hide a weak argument behind a moving
story. If the evidence is weak, the feel beat says so ("we don't know yet — and that's the risk").
