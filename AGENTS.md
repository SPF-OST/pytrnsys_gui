# Working on pytrnsys_gui

For setup, checks and tests, see `DEVELOPER-README.md`; for how the code is organized, see `ARCHITECTURE.md`.

How pytrnsys works for users (`run.config` commands such as `deck` and `variation`, the ddck structure, local and
global variables): https://github.com/SPF-OST/pytrnsys_doc, `guide/`. It was last updated in early 2025: where it
disagrees with the code, the code wins, and suggest an update to the docs.

## Keeping docs current

1. When a change makes `ARCHITECTURE.md` or `DEVELOPER-README.md` wrong or outdated, update it in the same commit.

## Code style and design

1. Follow "Code style and design" in `DEVELOPER-README.md`.

## Pitfalls

1. Don't import a test class (e.g. `TestEditor` from `tests/trnsysGUI/diagram/testEditor.py`) into another test
   module to reuse its helpers: pytest then also collects and runs the whole class there. Copy the helper instead.
2. The GUI opens a project only if its JSON file is named after its folder (`<folder>/<folder>.json`) and the folder
   contains a `ddck` folder; otherwise it offers to migrate the project to a new folder
   (`checkIfProjectEnviromentIsValid` in `trnsysGUI/project.py`). Keep to that when creating example projects or
   test data by hand.
3. An editor test that hangs is usually waiting on a modal `QMessageBox`, possibly hidden behind other windows (see
   the note on message boxes in `DEVELOPER-README.md`). Run long test runs in the background and treat about 90 s
   without new output as a hang, not as slowness.
4. TRNSYS variable names are case-insensitive: scripts that match them (e.g. across ddcks) must compare them
   case-insensitively.
5. The GUI's deck export (`DckBuilder`, `trnsysGUI/buildDck.py`) applies `run.config`'s `replace` lines (text
   substitution in the ddcks) but not its `deck` lines, so the exported deck has the ddcks' default values. To get a
   deck with the overrides, build it through pytrnsys (`RunParallelTrnsys`), as users' runs do.
6. Saving a project reorders the entries of its JSON, and the export numbers the nodes and units of `hydraulic.ddck`
   by `trnsysId`, so redrawing a connection shifts them (#687). Compare two versions of either file by names, not
   with a plain diff.
