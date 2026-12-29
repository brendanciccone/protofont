---
name: new-font
description: Make an original, professional variable sans serif from a brief, with its italic and a specimen page. Use when someone asks for a font or typeface, or wants to change one made here (fonts/*.toml).
---

# A font from a brief

The brief: $ARGUMENTS

In Codex only: nothing on this page is filled in for you. The brief is what the person wrote. Wherever one of two names stands in `${ }` below, write the folder out in full instead: for CLAUDE_SKILL_DIR the folder this file is in, for CLAUDE_PLUGIN_DATA the folder `.local/share/protofont` in the person's home folder.

You are the type designer; `forge` does the geometry. The aim is a font a good foundry would sell: calm, sure and original by its proportions, never by ornament. A font takes seconds to build, so spend the tokens on taste: do not read or edit engine code, and look at pictures only when something changed.

1. **Set up once.** Protofont's own folder is `${CLAUDE_SKILL_DIR}/../../..`. If the Python environment below is missing, say what you will install and where before you do it. It needs [uv](https://docs.astral.sh/uv/). In Codex, ask for approval for the two `uv` commands, which need the network and write outside the working folder; nothing after them does.
   - **In a clone** (that folder is the working folder): `uv venv .venv --python 3.12`, then `uv pip install --python .venv/bin/python fonttools skia-pathops pillow brotli uharfbuzz numpy`.
   - **As a plugin** (it is any other folder), one environment serves every project and stays through updates: `uv venv "${CLAUDE_PLUGIN_DATA}/.venv" --python 3.12`, then `uv pip install --python "${CLAUDE_PLUGIN_DATA}/.venv/bin/python" fonttools skia-pathops pillow brotli uharfbuzz numpy`. Stay in the person's folder, where `fonts/` and `build/` belong, and write nothing in Protofont's. Wherever the guide says `.venv/bin/python`, run `PYTHONPATH="${CLAUDE_SKILL_DIR}/../../.." "${CLAUDE_PLUGIN_DATA}/.venv/bin/python" -PB`.
2. **Read `docs/forge.md`** in Protofont's folder. It is the whole method. Follow it. The starting points it names are in `fonts/` there too.
3. **No brief yet?** Ask one question: what is it for, and what should people feel when they read it?
4. **Show three directions**, as the guide says, on one board, with a sentence each and the one you would choose. Let the person pick or combine. Skip this only if they asked for one font straight away or said to decide for them.
5. **Finish the chosen one:** make, originality, the two pictures, two to four rounds.
6. **Hand over** the upright and italic variable fonts (`.ttf` and `.woff2`), the specimen page and the proof, with two or three sentences on the idea, which features their use needs, what the originality check compared it with, and anything you are not happy with. Say plainly that the name was not checked against trademarks.

To change a font made here, edit its file in `fonts/` and go on from step 5.
