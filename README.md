# Protofont

![Eight fonts made with Protofont: tall, loud, round, wide, fast, elegant, clean and square.](docs/range.svg)

**An AI font engine. Describe a sans serif. AI designs it, the engine draws it.**

## Install

Protofont is a plugin for Claude Code and for Codex. Install it from the desktop app or from a terminal.

**In the desktop app,** Claude Code or Codex: open the plugins, add `brendanciccone/protofont` as a marketplace, then install Protofont from it.

**In a terminal, for Claude Code:** start `claude`, then type:

```
/plugin install protofont --marketplace brendanciccone/protofont
```

**In a terminal, for Codex:** run these before you start `codex`:

```
codex plugin marketplace add brendanciccone/protofont
codex plugin add protofont@protofont
```

You also need [uv](https://docs.astral.sh/uv/), which sets up Python the first time you make a font.
A clone of this repository works too: open it in Claude Code or Codex.

## Ask for a font

Ask in plain words, from any folder, in the app or in a terminal. Or type the command:

| | Plugin | Clone |
|---|---|---|
| Claude Code | `/protofont:new-font Make a font that's tall` | `/new-font Make a font that's tall` |
| Codex | `$protofont:new-font Make a font that's tall` | the same |

The font is made in the folder you are in.

Ask for something else and you get a different font. Each word in the picture above is one it made.

## What you get

![One font in Light, Regular, Bold and Black, and its italic.](docs/weights.svg)

- **One variable font,** Light to Black, and its italic.
- **586 characters in each,** with the accents for Latin Europe and Vietnamese.
- **Files to use:** `.ttf` to install, `.woff2` for the web.
- **A page that shows the font off,** to open or send.

## How it works

1. **You describe it.** AI offers three directions and you pick one.
2. **AI designs it.** Its decisions go in one short file, 20 to 45 lines, that you can read and edit.
3. **The engine draws it.** Code draws, spaces and kerns every character, then checks it.

When it was last measured (four fonts, 22 Dec 2026) a font took an agent under 4 minutes and about 95,000 tokens.

## Good to know

Sans serif only. No Greek or Cyrillic yet. Names are not checked against trademarks.

## Run it

- **With Claude Code or Codex:** [ask for a font](#ask-for-a-font). It follows [`docs/forge.md`](docs/forge.md), the
  whole method on a few pages; any other agent, or a person, can follow it too.
- **In the browser:** `python -m forge studio` writes a page that holds the engine itself. Describe the font,
  take one of three directions drawn live, shape it with sliders or by saying what to change, and save
  the finished font. Published as a Claude artifact it asks Claude for the designs. It saves the design
  as text too: put that in `fonts/` under a name ending in `.toml` to make the font and its italic here.
- **By hand:** copy a file in `fonts/` and change its numbers.

```
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python fonttools skia-pathops pillow brotli uharfbuzz numpy

.venv/bin/python -m forge make fonts/ragaz.toml       # the font, every check and a proof -> build/forge/ragaz/
.venv/bin/python -m forge italic fonts/ragaz.toml     # its italic, after every make
.venv/bin/python -m forge specimen fonts/ragaz.toml   # a page that presents it, to open or send
.venv/bin/python -m forge.near fonts/ragaz.toml       # how far it stands from the fonts here, and from installed ones where there is fc-list
.venv/bin/python -m forge board a.toml b.toml c.toml     # directions side by side
.venv/bin/python -m forge proof fonts/ragaz.toml a g  # letters large
.venv/bin/python -m forge forms                          # everything a design may set
.venv/bin/python -m forge new NAME                       # start a design
.venv/bin/python -m forge studio                         # the page that makes fonts in the browser
```

`make` ends with `every check passes` or names the letters and weights that fail.

## Rules

- **No third-party fonts in the repository,** open source or not, and no outlines or images copied from them.
  A new font is compared with the ones here, and with those installed on your computer where `fc-list` can find them,
  only to keep it apart from them.
- **No font files or images in git.** `build/`, `local/` and `proofs/` are ignored.
  The two drawings on this page are outlines from Protofont's own fonts.
- **Licences:** code under MIT (`LICENSE`), fonts under the SIL Open Font License (`OFL.txt`).

## Layout

| path | what |
|---|---|
| `fonts/` | the designs: one short file each |
| `forge/dna.py` | what a design may set, its limits, and how Light and Black follow from Regular and Bold |
| `forge/core.py`, `letters.py`, `forms.py`, `signs.py`, `latin.py`, `sets.py` | the drawing: strokes, letters and figures, special forms, signs, accents, small capitals and old-style figures |
| `forge/space.py`, `features.py`, `font.py`, `italic.py` | spacing and kerning, OpenType features, the variable font, its italic |
| `forge/check.py`, `near.py`, `proof.py`, `board.py`, `specimen.py` | the checks, originality, and the pictures and pages |
| `studio/`, `forge/studio.py`, `forge/live.py` | the studio page and what it asks of the engine |
| `docs/forge.md` | the method, from brief to finished font |
| `.claude/skills/new-font/` | the `new-font` skill, in a clone and in the plugin |
| `.agents/skills/new-font` | a link to that skill, where Codex looks for it in a clone |
| `.claude-plugin/` | what makes this repository a plugin, for Claude Code and Codex |
| `CLAUDE.md` | the rules for agents working on the engine; `AGENTS.md` sends Codex there |

