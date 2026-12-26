# AGENTS.md

Guidance for AI coding agents working in this repository.

## What this project is

kcauto_custom is a fork of the archived [kcauto](https://github.com/perryhuynh/kcauto). It automates
Kantai Collection (KanColle): expeditions, sorties, PvP, repair/resupply, quests, factory, LBAS, and
ship/fleet/equipment switching. Users plan fleets in Noro6, and kcauto_custom carries out the plan.
It was written for Linux first. Windows mostly works, but treat it as second-class.

It has two programs:

- **kcauto** (`kcauto/__main__.py`): the bot. It reads game state from KCSAPI responses and clicks
  the game window, which it finds with OpenCV template matching on `assets/`.
- **kcauto_cui** (`kcauto/kcauto_cui.py`, package `kcauto/cui/`): a Textual dashboard and config
  editor. It edits `configs/config_cui.json`, starts kcauto as a child process and shows its log.
  Read `kcauto/cui/README.md` before changing the CUI.

## Repository layout

| Path | Contents |
|---|---|
| `kcauto/` | All Python source. **The directory itself is on `sys.path`**, so imports are top-level: `import combat.combat_core as com`, `from util.logger import Log`. Never write `from kcauto.x import ...`. |
| `kcauto/startup/kcauto.py` | The main loop (`Kcauto` class) that calls each module in turn. Diagram: `reference/main_loop.png`. |
| `kcauto/<module>/<module>_core.py` | One module per feature (combat, expedition, pvp, quest, repair, resupply, factory, fleet_switcher, ship_switcher, ship_rotation, scheduler, ...). Each file ends with a module-level singleton, e.g. `com.combat`, `exp.expedition`, `cfg.config`. |
| `kcauto/config/` | Config classes, one per section (`config.general`, `config.combat`, ...). `config_core.py` loads the JSON and reloads it when it changes. |
| `kcauto/kca_enums/` | Enums: maps, KCSAPI paths, ship types, ... |
| `kcauto/api/` | Reading and parsing KCSAPI responses. |
| `kcauto/util/` | Core helpers: `kca.py` (window/game control), `pyvisauto.py` (image regions), `interaction_drivers.py` / `interaction_backend.py` (the `direct_control`, `chrome_driver` and `poi` input modes), `logger.py` (`Log`). |
| `kcauto/constants.py`, `kcauto/version.py` | Shared constants and `__version__`. |
| `assets/` | PNG templates for image matching, one folder per module. Matching depends on pixels, so never re-encode or resize these images. |
| `data/` | Static game data shipped with the tool: per-map combat data (`data/combat/<map>.json`, `map_enum.json`), quests, expeditions, equipment ignore list. |
| `template/` | Default configs and data. They are layered under the user's own files (see the CUI README). |
| `configs/` | User configs. Only `configs/template/` and the Noro6 examples are tracked. |
| `reference/` | Design notes, API reference dumps, PlantUML diagrams, and the translation glossary and style guide. |
| `tool/` | Developer tools: PyInstaller packers (`tool/execution_packer/`), map coordinate updater, Noro6 equipment scripts, `pic_find.py`. |
| `wiki/` | MkDocs user wiki in English, zh-TW and ja (`ChX.md`, `ChX.zh.md`, `ChX.ja.md`). It is deployed to GitHub Pages on every push to `develop` (`.github/workflows/ci.yml`). |

## Environment

- Python 3.11+. Files disagree on the exact version: `requirements.txt` says 3.11, the wiki says 3.13.
  Dependencies are pinned in `requirements.txt` (OpenCV, PyAutoGUI, Textual, pyppeteer, ruff, PyInstaller).
- The virtualenv is expected at `.venv/` in the repo root. The pre-commit hook calls
  `.venv/bin/python3` directly; the packers fall back to the `python` on `PATH` if there is no `.venv`.
- Run everything from the repo root. kcauto resolves `configs/`, `data/`, `assets/` and `log/` from the
  current working directory.

## Running and verifying

**Do not start kcauto (`python kcauto ...`) on your own.** It hooks a real browser or POI window,
moves the mouse and plays on a live game account. Sorties can lose ships, and botting can get the
account banned. Leave live testing to the maintainer, and tell them what you could not verify.

Checks that are safe to run:

```sh
.venv/bin/python3 -m ruff format --check kcauto      # formatting (ruff defaults; there is no ruff config file)
.venv/bin/python3 -m ruff check kcauto               # lint (not enforced by the hook; report, do not mass-fix)
.venv/bin/python3 -m py_compile <changed .py files>
.venv/bin/python3 -m json.tool <changed .json file> > /dev/null
python kcauto --help                                 # argparse only; does not start the bot
```

- There is currently **no `tests/` directory**, even though `kcauto/cui/README.md` mentions one. If you
  add tests, keep them free of screen, browser and game access, and use `unittest`, as that README describes.
- The CUI can be opened with `python kcauto/kcauto_cui.py`. Do not pass `--autostart`.

## Code conventions

- Format Python with ruff (default style, line length 88). Indent JSON with 2 spaces and no trailing
  newline. The pre-commit hook `.githooks/pre-commit` enforces both: it reformats the staged files,
  re-stages them and stops the commit so you can look at the result. Turn it on with
  `git config core.hooksPath .githooks`.
- Follow the module pattern: classes in `*_core.py` keep their state in class attributes and are used
  through the module-level singleton. Do not create new instances.
- Log with `Log.log_msg / log_success / log_warn / log_error / log_debug_1..` (`util/logger.py`).
  Do not add new `print` calls.
- Read new values through the config classes, and add each new key to the template configs
  (`template/configs/config_cui.json`, `configs/template/*.json`), the CUI schema
  (`kcauto/cui/schema/fields.py`) and the wiki (`wiki/docs/Ch5*.md`).
- Keep diffs small and focused. Do not reformat or refactor code you were not asked to touch.
- `.gitignore` ignores `*.json` everywhere except `data/`, `template/`, `reference/` and a few listed
  paths. **A new JSON file elsewhere, such as `kcauto/cui/locales/*.json`, is silently left untracked**
  until you add a `!` exception. Check with `git status` / `git check-ignore -v <file>`.
- Some names keep historical misspellings (`sorite_rank`, `sorite_quest_priority.json`,
  `noro6_tempalate`). Code and data refer to them, so do not rename them as a side change.

## Game data updates

Event maps, seasonal quests and Noro6 equipment updates are frequent, routine changes. Follow the
step-by-step appendices in `wiki/docs/Ch99.1.md` (event map support), `Ch99.2.md` (limited-time
quests) and `Ch99.3.md` (Noro6 equipment update). A new map usually touches `data/combat/<map>.json`,
`data/combat/map_enum.json`, `kca_enums/maps.py`, assets under `assets/combat/`, and the CUI's map
lists (`MAP_COUNTS` / `EVENT_MAPS` in `kcauto/cui/editor/model.py`).

## Template files

A shipped file that users are expected to edit needs a default copy in `template/`, at the same path
(`data/quests/quests.json` -> `template/data/quests/quests.json`). Updates change only the template; the
file outside `template/` belongs to the user. Decide this for every JSON file you add:

- **Needs a template**: it holds a choice or preference, e.g. `recommended_map` in `quests.json`, quest
  priorities, `data/config/combat/*.json`, expedition and recipe presets, everything kcauto reads from `configs/`.
- **No template**: it holds facts about the game or generated data, e.g. `data/combat/*.json`,
  `expedition.json`, `kc3_quests_en.json`. Users should not edit these.
- The code must fall back to the template when the user has no file (`load_user_json` / `ensure_user_file` in
  `kcauto/util/template_file.py`), and the user file must be in `.gitignore`, not tracked.
- The copy is never updated: a template change to an existing key reaches the user only after they delete
  their file. This is intended.
- The wiki names the user's file (`data/quests/quests.json`), never the one in `template/`. When you change a
  shipped default, e.g. new quests from `Ch99.2.md`, edit the file in `template/`: the user's file is git-ignored.

## Docs and translation

- A change to the English wiki page `wiki/docs/ChX.md` must also update `ChX.zh.md` (Traditional
  Chinese) and `ChX.ja.md`.
- Translate with `reference/terms_translation_table.md` (glossary) and
  `reference/ai_translation_style_guide.md` (tone, spacing between CJK and Latin text, code and paths
  left untranslated).
- New user-facing CUI strings go through `cui/i18n.py`. Language switching is turned off for now
  (`SWITCHING_ENABLED = False`), but the locale files should still be kept complete.

## Git workflow

- Default and integration branch: `develop`. `master` is legacy.
- Releases are built by `.github/workflows/release.yml`: pushing a `v*` tag on `develop` builds Linux and
  Windows and creates a draft release. The tag must match `kcauto/version.py`. Only push a tag when asked.
- Work comes from GitHub issues. Name branches `<issue#>-<kebab-case-title>`
  (e.g. `388-1-6-last-node-doesnt-get-update`) and branch them off `develop`.
- PRs target `develop` and are squash-merged with the title `<issue#> <issue title> (#<PR#>)`.
  Use the ticket layout in `.github/ISSUE_TEMPLATE/ticket.md` (What / How / Result / Reference) for
  issue and PR descriptions.
- Bump `kcauto/version.py` only when asked to prepare a release.
- Never commit user configs, logs, `bin/`, `.venv/` or screenshots.

## Reporting on GitHub

The maintainer reads every issue comment and PR description to check the work, so make that quick:

- **Always leave a report**: when you work on an issue, post the result as a comment on that issue
  (`gh issue comment <n> --body-file <file>`), not only in the chat.
- **Keep it extremely short**: about 5 short bullets or fewer, one line each. Say what changed, what is
  not verified, and what the maintainer must decide or do. No background, no step-by-step story, no
  repeating the diff or an earlier comment.
- **Post the critical code and the proof**: the few lines that matter most for review (with
  `file:line`), and the command that was run with its real output, trimmed to the lines that count.
  "Tested, works" without output is not proof.
- If something was not tested, say so in one line.
- These limits also apply to the What / How / Result / Reference layout. Drop sections with nothing to say.
