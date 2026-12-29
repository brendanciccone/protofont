# Making a font with forge

A brief becomes a design file of 20 to 45 lines. The engine turns that file into a finished variable font (weight 300 to 900, Light to Black) in under twenty seconds, checks it, and draws one picture of it. You make the design decisions; the engine does the geometry. Do not read or edit `forge/`: if a design does not work, change the design.

## What a good design is

A design that sets nothing is already a good plain grotesque. Start from it and make **one clear move**. In a blind panel of three AI reviewers (22 Dec 2026) what cost a font points was a letter form that did not belong (a cross t, a straight j beside a curved y), round capitals too wide for their lowercase, a Bold set tighter than its Regular, and heavy weights that filled up. None of those is needed to be original.

- Fonts differ by **proportion and structure**: how wide, how tall the lowercase is, how the capitals stand beside it, how open the ends are, how much contrast. They do not differ by ornaments.
- Then two to five letter forms that agree with that structure. All the others stay at their defaults.
- Nothing accidental: if you cannot say why a number is there, take it out.

## Steps

1. **Read the brief as a type designer.** Where will it be used and at what size, and what should people feel? Then say the move in one sentence, such as "a gothic: narrow, tall in the lowercase, with real contrast". Ask the person only if the brief leaves you unable to choose.
2. **Pick the nearest starting point** in the table below and open that one file in `fonts/`. `.venv/bin/python -m forge forms` prints everything a design may set; you will seldom need it.
3. **Find a place where no font stands:** `.venv/bin/python -m forge.near` lists the proportions already taken. Go away from all of them by two or three moves that suit the brief; a new font stands 0.13 or more from every other. The small letters' width against their height counts most (measured 22 Dec 2026): `o` with `n` by a tenth is 0.10, `X` by 40 with the widths left alone 0.06, `V` and `H` by a tenth 0.05, `H` at 0.7 of `V` and not 0.9 is 0.04, `O` by a tenth 0.04, `caps` by 0.1 is 0.03, `k` 0.72 with `flat` 0.25 is 0.05. All the letter forms together are 0.02. Moves made together come to less than their sum.
4. **Write `fonts/<name>.toml`** with an original name (search memory for a typeface of that name). Do not copy the starting point's numbers: they are that font's. Then `.venv/bin/python -m forge.near fonts/<name>.toml` must say `original`; if not, it shows the two fonts' proportions side by side: move yours again. It also says how many designs and installed fonts it compared yours with: 0 installed where the computer has no `fc-list`.
5. **Make it:** `.venv/bin/python -m forge make fonts/<name>.toml`. It must end with `every check passes`. A failing check names the letters and weights; change the number that causes it.
6. **Look at both pictures:** `build/forge/<name>/proof.png`, and the close-up from `.venv/bin/python -m forge proof fonts/<name>.toml a g s e r t f y j k G R S Q ampersand question two five nine`. Judge them by the questions at the end, change several things at once, and make it again. Two to four rounds are enough.
7. **Make the italic and the specimen page**, then hand over the `.ttf` and `.woff2` files, the page, and two or three sentences on the idea. Fill in `[info]` (designer, copyright, license) if the person gave them. Say plainly that the name was not checked against trademarks.

## Starting points

| Kind | File | Its move |
|---|---|---|
| Closed neo-grotesque | `ragaz` | large `X`, ends closed and level, tight; a tail on the a, a curved leg on the R, a spur on the G |
| Wide grotesque | `causeway` | `o` near 600 and `O` over 800, everything cut flat |
| Narrow gothic | `tollgate` | narrow, contrast (`H` at 0.73 of `V`), a two-storey g, sloped cuts |
| Early grotesque | `ropewalk` | small `X`, round capitals beside narrow square ones, ends cut at 28 degrees |
| Squared, for systems | `detent` | `k` 0.74 with `flat` 0.30, one width for all capitals |
| Wide and squared, for big words | `pitlane` | `o` near 590 at both weights, `k` 0.76 with `flat` 0.34, everything closed and level |

AI reviewers who did not know which font was which scored them all, each with the same pages for every font (22 Dec 2026). In the last round, of 10: Ragaz 8.1, Pitlane 8.0, Clerestory 7.6, Hoarding 7.5, Penstock 7.5, Gasholder 7.2. **A font is finished when it scores level with the finished fonts here in the same round**; Pitlane does, and the drafts do not yet. Compare scores only within a round: they move from one to the next.

What reviewers faulted was mended: the Q's tail, the tail of the a, the ampersand, the question mark, the @, the Å, the 6 and 9, the tight whites of the Bold. Each new letter was then shown beside the old one in unlabelled pairs, and kept only where it was preferred. That caught what we had not: a first new y and j lost 15 times of 15, because a j cut short to end square had become a stub. So compare a redrawn letter with the one it replaces, unlabelled, before you keep it.

The ones in `fonts/drafts/` came out under the finished fonts. Four of them, all but Fairlead, have been mended since and wait for the owner's own blind review. Use them for their numbers; the first lines of each file say where it stands:

| Kind | File | Its move |
|---|---|---|
| Condensed, for posters | `drafts/hoarding` | `o` 374 with `flat` 0.16, capitals as narrow as the lowercase, the largest `X` |
| Engineered and narrow | `drafts/penstock` | half circles between straight sides (`k` 0.56 with `flat` 0.36), an upright leg on the R |
| Open, for signs | `drafts/fairlead` | `ap` 0.85, long ascenders, a tail on the l, round dots |
| Geometric | `drafts/gasholder` | o and O near enough circles, `caps` 0.83, a splayed M |
| Flared, for magazines | `drafts/clerestory` | `H` at half of `V` with `stress` 14 and `flare` 10, narrow straight capitals (`caps` 0.79) |

## Three directions first

When the person has not said what the font should look like, show three answers and let them choose.

1. **Give each its own place** in the list `.venv/bin/python -m forge.near` prints, then **write three design files** for the same brief, `fonts/<brief>-a.toml`, `-b` and `-c`, each with its own `name` and its own move. They must differ in structure: three sets of letter forms on one skeleton are one direction, not three. Each must be an answer you would defend, and `forge.near` must call each `original`.
2. **Run** `.venv/bin/python -m forge board fonts/<brief>-a.toml fonts/<brief>-b.toml fonts/<brief>-c.toml`. It writes `build/forge/board.png`: the three side by side, and how far apart they are. Aim for `clearly different` on every pair.
3. **Look at the board yourself first** and mend what is plainly broken, in one round.
4. **Show it** with one sentence each: what the idea is and what it costs ("saves a fifth of the line, but is the least friendly"). Say which you would take.
5. **They pick or combine.** For "a, but with c's figures", take the skeleton of one and only the forms of the other. Then go on with that one file from the originality check in step 4 of the list above, and delete the others. Half of a squared font and half of a round one is neither.

## Setting the numbers

**Structure first. It is what people recognise.**

| Decision | Numbers | What it does |
|---|---|---|
| Width | `o`, `n`, `O`, `caps` | `o` is the round letters' width: 480 to 530 ordinary, 400 to 470 narrow, 560 to 600 wide, and 600 is the most. `n` is 0.86 to 0.89 of it at Regular. `O` is 1.25 to 1.4 times `o`. `caps` near 1 makes all capitals one width, modern; 0.82 to 0.9 sets narrow E, F, S beside a round O, older and more classical |
| Height | `X`, `C`, `A`, `T` | `X` 520 to 550 for screens, small text and tight headlines; 480 to 500 is quieter and more elegant. `A` 10 over `C` lets lines stand close; 40 to 70 over it reads better in text |
| Ends | `ap`, `cut` | `ap` 0 to 0.2 closed and level, the plainest voice; 0.3 to 0.5 half open; 0.8 and over open, for signs and small sizes. `cut` 0 is level; 10 to 28 slopes the ends as early grotesques do |
| Curve | `k`, `flat` | 0.5523 a true oval; 0.575 to 0.63 a grotesque; 0.70 to 0.76 with `flat` 0.2 to 0.35 squared |
| Contrast | `V`, `H`, `stress` | `H` at 0.88 to 0.95 of `V` is a neo-grotesque; 0.7 to 0.75 with `stress` about 10 is a gothic. In the Bold keep `H` near 0.215 of `X`: heavier, the whites of a, s, & and G close up. More `stress` than 14 stops being a grotesque |
| Weight | `V` | Text: 75 to 95 at Regular, 133 to 158 at Bold. The Bold's widths should be 6 to 12 percent more than the Regular's |
| Space | `fit` | 1 for text and signs; 0.92 to 0.95 for a tight headline; 0.86 to 0.90 where `o` is near 600, whose text falls apart at more. Give the Bold as much as the Regular or a little more: a tighter one reads as a dark patch |
| The s | `spine` | 6 to 13. A steeper one makes the s slide; under 6 when `flat` is over 0.15 |

Every number may be one value or `[Regular, Bold]`; `cut`, `flat`, `notch` and `flare` take one value only. Leave out what you do not mean to decide: each number follows from the others.

A condensed design sets `o` from 300 to 400 at Regular and 40 to 45 more at Bold, `n` at 0.91 to 0.95 of it, `O` at 1.2 times, with some `flat` (0.15 to 0.45) to keep the counters open. Its strokes give way where they do not fit. It is for headlines, not for text.

`[width]` takes a factor for one letter that looks too wide or narrow in the paragraph, such as `s = 0.93`.

**Then the letter forms.** These belong to the grotesque family, and any few of them may be used together:

| Letter | Forms | What they say |
|---|---|---|
| `a` | `double`, `tailed` | the tail is the businesslike one |
| `g` | `single`, `double` | the two-storey g is the gothic's; set it under `[italic]` too, or the italic loses it |
| `t` | `hook`, `cut` | a slanted top, as early grotesques have it |
| `y` | `straight`, `curved` | the curved tail goes with a hooked j, in a squared design too |
| `G` | `bar`, `hook` | the hook has the spur, which looks best in a closed, round G |
| `R` | `straight`, `curved`, `upright` | curved is a leg that comes down out of the bowl, the businesslike one |
| `Q` | `cross`, `below`, `level` | give each font of a set another one: with the same tail in every font reviewers called them relatives (22 Dec 2026). below keeps the counter clear, and most reviewers liked it best on a round O; cross suits a gothic or an early grotesque; level runs along the line and belongs to a squared face (on a round O it read as a spur) |
| `seven`, `six` | `plain`, `curved`; `curled`, `straight` | a curved 7 goes with a tailed a |
| `dot` | `square`, `round` | round is friendlier and more geometric |
| `l`, `one`, `I`, `zero` | `tail`, `foot`, `serif`, `slashed` | only to tell I, l, 1 and O, 0 apart: interfaces, codes, signs |

The rest are for display faces with a reason: at most one in a design. Single `a` and cross `t` are geometric; `y = "u"`, flat `J` and `three`, `tail = "shelf"`, `two = "turn"`, upright `Q` and `M = "splayed"` are squared or technical; slanted `e`, wave `Q`, `K = "branch"`, `amp = "et"` or `"open"`, crossed `W`, low `w`, open `four`, round `A` and diamond dots each draw the eye by themselves. The same holds for `notch` (ink traps), `flare` (uprights and diagonals that widen to their ends, level strokes parallel), `soft` (rounded corners; about 0.48 of `V` makes every end a half circle) and `top` (slanted stem tops): leave them at 0 unless the brief is about them, and then set one of them low. A flared sans is the exception: it needs real contrast to be believed, `H` at about half of `V` with `stress` 14, and `flare` at about 10. Less reads as an accident in the Regular; at 12, or with a Bold `V` over 140, the Bold's stems are wedges beside its thin arms (22 Dec 2026).

**The two ends of the weights.** You design Regular and Bold; Light 300 and Black 900 are worked out from them. Settle Regular and Bold first. If an end needs a decision of its own, give it a table with only the numbers you mean:

```toml
[light]
V = 52              # a finer Light, for headlines

[black]
V = 188             # a calmer Black, with more white inside
o = 600
```

`cut`, `flat` and `notch` belong to the whole family and cannot be set there.

**Known traps**

- Three numbers near their limits at once.
- A very large `soft` (over about a quarter of `H`): 18 of 24 random designs with `soft` from 8 to 60 passed, 28 Dec 2026. What fails is mostly a small kink between two weights, and the check names the letter: take `soft` down a little.
- A round `O` over 1.45 times `o` looks as if it came from somewhere else.
- A straight j beside a curved y, or the other way round: they end alike or they fight.
- An `X` within 140 of `C` leaves a Black T no room over small letters: "Ty" stands side by side there instead of tucked.
- A Black that fills up in a, e or s: lower its `H` or widen its `o` in `[black]` before you touch its `V`.
- `A = "round"` fails the check that wants A and V kerned.
- "Technical" does not have to mean squared. Narrow, level cuts and one width for the capitals say it too.

## What every font has

Tell the person which of these their use needs.

- `tnum` (figures in columns), `zero` (slashed zero), `ss01` (dotted zero), `case`, `frac`, `sups`, `subs`.
- Small capitals for every letter (`smcp`, and `c2sc` from capitals and figures), old-style figures (`onum`), and `ff ft tt fi fl` joined by one bar (`liga`, on by itself).
- `zero = "slashed"` (or `"dotted"`) under `[form]` makes that the zero every text starts with, and the feature `zero` then gives the plain one.

## The italic

`.venv/bin/python -m forge italic fonts/<name>.toml` writes `<Name>-Italic[wght].ttf` and `.woff2` beside the upright, checks it, and draws the two together in `italic.png`. Do this once the upright is settled, and again after every later `make`, never at the same time as one, for it writes the upright's files again too: it follows the same design file, and it marks the upright as the roman of the pair.

It is a drawn italic: slanted 9.5 degrees, 4 percent narrower (not in the Black's round letters, whose counters need the room), a touch lighter, with strokes corrected so that rounds and diagonals keep their weight, one-storey `a` and `g`, and a curved `y`. To choose otherwise add a table, with any names from `[form]` and `[number]` too:

```toml
[italic]
italic_angle = 10   # 8 to 11: more for a lively face, less for a squared one
narrow = 0.96       # widths against the upright's, 0.92 to 1
light = 0.985       # strokes against the upright's, 0.94 to 1
long_f = false      # an f that stays on the line: a long one crowds a y or a j after it
a = "double"        # keeps the upright's a, for a plainer voice
g = "double"        # keeps a gothic's two-storey g
```

Judge it in the paragraph and the mixed line of the picture: it should be seen at once among upright words, and be no darker or lighter than they are.

## Presenting the font

`.venv/bin/python -m forge specimen fonts/<name>.toml` writes `build/forge/<name>/specimen.html`: one page with the font inside it, to open on any computer or phone or to send. It has a type tester, headlines, text, weights, features, languages and every glyph. The words are better when they belong to the brief:

```toml
[specimen]
words = ["Relay room", "Platform 9, 06:42"]   # headlines of two to four words; five are best
text = "A paragraph of 60 to 90 words, with figures and a quotation in it."
accent = "#0b5fd0"                            # the page's one colour
idea = "A timetable face for bad light."      # one plain line under the name
```

All four are optional. Write about the thing the font is for, not about the font.

## Judging the proof

- Would a foundry sell it? Is anything there only to be different?
- Does one letter jump out of the paragraph? Its width is off (`[width]`), or its form does not belong.
- Look at a, g, s, y and R large, beside each other: do they end the same way, and does each curve run into its stem?
- Is the Bold the same voice, with its counters open? Read each row of four from Light to Black: no letter should turn black before its neighbours.
- Do capitals look too light, dark or wide beside the lowercase? `CV`, `CH`, `O`, `caps`.
- Is the 16 pixel paragraph even grey, with words that hold together?

Passing the checks means the font is sound. It does not mean it is good; the picture decides.
