# Working on pytrnsys_gui

For setup, checks and tests, see `DEVELOPER-README.md`; for how the code is organized, see `ARCHITECTURE.md`.

## Keeping docs current

1. When a change makes `ARCHITECTURE.md` or `DEVELOPER-README.md` wrong or outdated, update it in the same commit.

## Code style

1. Import modules, not names, with `import a.b.c as _c`, or relatively with `from . import c as _c` within the same
   package; not with `from a.b import c`. This applies to third-party packages too (e.g.
   `import PyQt5.QtWidgets as _qtw`). Many older modules still import otherwise: don't copy it.

## Pitfalls

1. Don't import a test class (e.g. `TestEditor` from `tests/trnsysGUI/diagram/testEditor.py`) into another test
   module to reuse its helpers: pytest then also collects and runs the whole class there. Copy the helper instead.
2. The GUI opens a project only if its JSON file is named after its folder (`<folder>/<folder>.json`) and the folder
   contains a `ddck` folder; otherwise it offers to migrate the project to a new folder
   (`checkIfProjectEnviromentIsValid` in `trnsysGUI/project.py`). Keep to that when creating example projects or
   test data by hand.
3. An editor test that hangs is usually waiting on a modal `QMessageBox`, possibly hidden behind other windows (see
   the note on message boxes in `DEVELOPER-README.md`).
4. TRNSYS variable names are case-insensitive: scripts that match them (e.g. across ddcks) must compare them
   case-insensitively.
