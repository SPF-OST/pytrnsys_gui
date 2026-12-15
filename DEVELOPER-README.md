For how the code is organized, see [ARCHITECTURE.md](ARCHITECTURE.md).

## Installation from source / Developer installation

#### Prerequisites

##### Required

1. [Python 3.12](https://www.python.org/ftp/python/3.12.2/python-3.12.2-amd64.exe): !!ENSURE LONG PATHS ARE ENABLED!!
1. Enable long paths in the Terminal:
   ```commandline
      New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name "LongPathsEnabled" -Value 1 -PropertyType DWORD -Force
   ```
1. Enable long paths in git (system is for CI servers, global is for User):
   ```commandline
      git config --system core.longpaths true
      git config --global core.longpaths true
   ```
1. Local clones of the following GIT repositories:
    1. `https://github.com/SPF-OST/pytrnsys.git`
    1. `https://github.com/SPF-OST/pytrnsys_gui.git`

    They should be next to each other and be called `pytrnsys` and `pytrnsys_gui` like so:
    ```
    parent/
      pytrnsys/
      pytrnsys_gui/
    ```
1. Make sure Inkscape is installed, and the Inkscape/bin is added to the system environmental variables.

##### Recommended
* [PyCharm Community IDE](https://www.jetbrains.com/pycharm/download)
* [Ghostscript](https://ghostscript.com/releases/gsdnld.html): without it, the unit test `testMplInstallation` fails,
  and the regime exporter's image tests (`testPrintRegimesAndCopyFiles.py`) are skipped, as matplotlib can only
  compare PDF images with Ghostscript installed.

#### Getting started

All the following commands should be run from the `pytrnsys_gui` directory. The command should be run in a 
"Windows Command Prompt" (cmd).

1. Create a virtual environment:
    ```commandline
    py -3.12 -m venv venv
    ```
2. Activate it:
    ```commandline
    venv\Scripts\activate
    ```
3. Install the requirements:
    ```commandline
    python -m pip install --upgrade pip
    python -m pip install wheel uv
    python -m uv pip install -r requirements\dev.txt
    ```
4. Generate Python files from the include Qt creator files:
   ```commandline
   python dev-tools\generateGuiClassesFromQtCreatorStudioUiFiles.py
   ```
5. Now you can run `pytrnsys-gui`!
    ```commandline
    python trnsysGUI\gui.py
    ```

Several custom TRNSYS types in the form of compiled DLLs are delivered with `pytrnsys`.

You'll have to manually copy the files from

    pytrnsys\data\ddcks\dlls
    
to the respective folder of your TRNSYS installation:

    ...\UserLib\ReleaseDLLs
    
Beware that the GUI can only be started from within the virtual environment you created in step 1. 
I.e., whenever you open a new console window from which you want to start the GUI you first need 
to activate the environment (step 2. above).

## Managing requirements

Write editable requirements in the `.in` files without an `#egg=` suffix (e.g. `-e file:.`): with the suffix,
`pip-compile-multi` compiles them into non-editable ones.

### Adding new/removing packages and updating package versions pinned in .in files
```commandline
pip-compile-multi --use-cache --backtracking --uv --no-upgrade -d .\requirements\
```

### Upgrading specific package version to latest (e.g. `pytrnsys-process`)
```commandline
pip-compile-multi --use-cache --backtracking --uv -P pytrnsys-process -d .\requirements\
```

### Upgrading all package versions to latest
```commandline
pip-compile-multi --use-cache --backtracking --uv -d .\requirements\
```

## Keeping your virtual environment up to date

### Syncing virtual environment with package versions (of `dev.txt, e.g.)
```commandline
python -m uv pip sync .\requirements\dev.txt
```

## Code style and design

These rules apply to code you write or rewrite. Don't restyle existing code just for their sake.

1. Import modules, not names, with `import a.b.c as _c`, or relatively with `from . import c as _c` within the same
   package; not with `from a.b import c`. This applies to third-party packages too (e.g.
   `import PyQt5.QtWidgets as _qtw`). Many older modules still import otherwise: don't copy it.
2. Extract a block into a named helper function when its name says what the block does more clearly than the code,
   even if it's called only once, so that the caller reads as a sequence of steps at one level of abstraction. Don't
   extract a line or two whose name would only restate the code.
3. Give a call its own line, with its result in a variable named for what it is, rather than passing the result
   straight into another call (e.g. `send(format(report))`). Combining results in one expression
   (`isGiven(a) or isGiven(b)`) is fine.
4. Group a function's lines into blocks separated by blank lines, one block per step. A block of more than about 5
   lines is a candidate for a helper function (2).
5. Name booleans (variables, parameters, and functions returning one) with a prefix such as `is`, `has`, `can` or
   `shall`, e.g. `isForHydraulicControlDdck`, not `forHydraulicControlDdck`.
6. Name things in the vocabulary of the domain (TRNSYS, hydraulics, ...) or of a standard the code implements, rather
   than inventing names.
7. Where a word has two meanings, qualify both, at least where both meet, e.g. a Python `type` and a TRNSYS Type.
8. Comment only what the code can't say, such as a surprise or a tricky edge case. Where a better name or a helper
   function would say it, use that instead.
9. Define each piece of knowledge once, in the narrowest scope that all of its users share (a function, a class, a
   module), e.g. a component's terminals in the component, not in a table of all components' terminals. Other code
   uses that knowledge through its owner's interface, not by reaching into the owner's internals. Code that merely
   looks alike isn't the same knowledge: don't merge it.
10. Prefer spelling out a mapping in code, as calls or `if`s, over a data constant that drives the code.
11. Never fail silently: where a value isn't what the code can handle, raise or report it, rather than pass it on, skip
    it or fall back to a default. A fallback that is the intended behaviour is fine.
12. Keep layers apart, each with one concern, e.g. the domain model (data and its rules), the logic on it
    (computations, exports, persistence), and the UI that shows and edits it. A lower layer doesn't depend on a higher
    one: the logic works on the model, not on widgets, and the model knows nothing of the UI framework. Here: the
    models (saved versioned, see `ARCHITECTURE.md`), the logic on them (exports, the mass flow solver's input), and
    the Qt items and dialogs. Many components still export from their Qt items (e.g. `Pump`): don't copy it.

## Static checks and unit tests

Run `black`, `pylint` and `mypy` only through `devTools.py`, as CI does, not directly or on single files: their
settings, e.g. black's line length, are only set there.

### Show all `devTools` script options
```commandline
python .\dev-tools\devTools.py --help
```

### Format code with `black` ###
```commandline
python .\dev-tools\devTools.py --black=""
```

### Run static checks and unit tests ###
```commandline
python .\dev-tools\devTools.py -s -u
```

The unit tests leave untracked output files under `tests\**\data\`. To list them, run `git clean -nd -- tests`.
Remove them before rerunning the tests: some tests fail if they're still there (e.g.
`testHydraulicModesGui.py::testRunModesInvalidDckUnmodifiedDlls`). Stage new expected files and test projects before
you remove that output with `git clean -fd -- tests`.

The editor tests delete untracked files in a test project's folder before they run (`Helper.setup` in
`tests/trnsysGUI/diagram/_testHelper.py`): stage new test projects and new files in existing ones first.

Don't commit generated files in a test project's folder, e.g. `ddck/user_control/user_control_default.ddck`. The setup
only deletes untracked files, so a committed one makes the export ask whether to overwrite it, and that blocks the run.
Add test projects file by file and check `git status`, rather than `git add -A` on a test folder.

Tests must not show message boxes: a box blocks the test run, possibly behind other windows. Set the test up so that
none appears; patch `QMessageBox` only for a warning the test expects, and check it (see `LoadDiagramWarningHelper`).

The tests run DPI-unaware, i.e. as on a screen without scaling, whatever your display settings (`tests/conftest.py`):
the regime exporter's expected PDFs and SVGs depend on the DPI, because text sizes do. Expected files regenerated
locally therefore match CI's.

Run the tests in a checkout named `pytrnsys_gui` at a short path: the `testConfigFileUpdater` tests compare
paths that contain the checkout's name, and TRNSYS isn't long-path aware. In a checkout about 115 characters
deep, `testMassFlowSolver` crashed TRNSYS for the projects with long names
(`ex-hx-two-flow-solver-parameter-lines_*_99`).

Some decks exceed the equation limit of a stock TRNSYS 18: TRNSYS stops with error 22 ("The array which holds the
EQUATIONs and CONSTANTs has been corruped"). So far: the mass flow solver deck of
`ex-hx-two-flow-solver-parameter-lines_complex_99` (`testMassFlowSolver`). The tests therefore need a TRNSYS kernel
compiled with a higher limit on the number of CONSTANTs and EQUATIONs, at `C:\TRNSYS18\Exe\TrnEXE.exe` (CI:
`C:\CI-Programs\TRNSYS18_pytrnsys`): the pytrnsys developers provide it, get in touch at spf-info@ost.ch. Regenerate
such expected files with it. When tests fail in CI, the job uploads the `tests` folder with the actual outputs as the
artifact `tests-folder-windows`.

To run the tests on another commit without touching your checkout, use a worktree in a folder that is also named
`pytrnsys_gui`, at a short path (`git worktree add --detach <dir>\pytrnsys_gui <commit>`). Generate the UI code
there first (`python dev-tools\generateGuiClassesFromQtCreatorStudioUiFiles.py`). The virtual environment of your
main checkout can be reused: run `python -m pytest` from the worktree, which puts it first on the path, so its
`trnsysGUI` is tested and not the editable install.

A pull request with merge conflicts gets no CI run: GitHub runs the `pull_request` workflows on the PR merged into
its base, which doesn't exist until the conflicts are resolved.

## SonarCloud

SonarCloud analyses every PR and every push to `master`, and its quality gate shows up as a GitHub check.

1. On a PR, the gate only looks at the code the PR changes. On `master`, it looks at all code changed since a
   baseline set in the SonarCloud project settings.
2. Sonar adds and changes rules without notice, and you'll only see them in the next analysis after a push. So a
   push to `master` can fail the gate on code it didn't touch: check the gate's issue list for what it found.
3. To suppress an issue, put `# NOSONAR` at the end of the line Sonar reports it on. If black would wrap that line,
   shorten it, e.g. with a type alias.
4. Don't write the word NOSONAR anywhere else in a comment: Sonar reads it as a malformed suppression (`S7632`).
5. `devTools.py` doesn't run Sonar. Before calling a PR ready, check all its checks with `gh pr checks <n>`, and list
   the gate's findings with
   https://sonarcloud.io/api/issues/search?componentKeys=SPF-OST_pytrnsys_gui&pullRequest=<n>&resolved=false.
