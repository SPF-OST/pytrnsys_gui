from __future__ import annotations

import collections.abc as _cabc
import functools as _ft
import pathlib as _pl
import re as _re
import sys as _sys

import trnsysGUI as _tgui
import trnsysGUI.components.singleBlocks as _sblocks

ENERGY_SOURCES_LIBRARY_FOLDER = "EnergySources_Library_SPF"
ENERGY_SOURCES_LIBRARY_DDCKS = (
    "ES_mass_nnc",
    "ES_PE_nnc",
    "ES_CO2_nnc",
    "ES_cost_nnc",
)
# The exchange rates of the prices of ES_cost_nnc (pytrnsys_gui#658).
CURRENCIES_LIBRARY_FOLDER = "Currencies_Library_SPF"
CURRENCIES_LIBRARY_DDCK = "currencies_nnc"
# What the block ES needs, in the order of the include lines: (folder, ddck).
_LIBRARY_DDCKS_OF_ENERGY_SOURCES = (
    (CURRENCIES_LIBRARY_FOLDER, CURRENCIES_LIBRARY_DDCK),
    *(
        (ENERGY_SOURCES_LIBRARY_FOLDER, n)
        for n in ENERGY_SOURCES_LIBRARY_DDCKS
    ),
)
_LIBRARY_VARIABLE = "LIBRARY$"

_PATH_VARIABLE_PATTERN = _re.compile(
    r'^\s*string\s+(\w+\$)\s+"([^"]*)"', _re.IGNORECASE
)
_INCLUDE_PATTERN = _re.compile(r"^\s*\w+\$\s+\S")
_ENERGY_SOURCES_INCLUDE_PATTERN = _re.compile(
    rf"^\s*\w+\$\s+({ENERGY_SOURCES_LIBRARY_FOLDER}[/\\]ES_\w+"
    rf"|{CURRENCIES_LIBRARY_FOLDER}[/\\]{CURRENCIES_LIBRARY_DDCK}\b)",
    _re.IGNORECASE,
)
_FLAG_PATTERN = _re.compile(
    r"^\s*bool\s+addAutomaticEnergySources\b", _re.IGNORECASE
)
_ENERGY_SOURCES_COMMENT = "# energy sources (block ES), pytrnsys_gui#657"


def getDdckLibraryDirPath() -> _pl.Path:
    """The GUI's ddck library: `data/ddck` of a checkout, `pytrnsys_gui_data/ddck` of an installation or release."""
    packageDirPath = _pl.Path(_tgui.__file__).parent
    candidates = [
        packageDirPath.parent / "data" / "ddck",
        _pl.Path(_sys.prefix) / "pytrnsys_gui_data" / "ddck",
        packageDirPath.parent.parent / "pytrnsys_gui_data" / "ddck",
    ]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate.resolve()
    return candidates[0].resolve()


class ConfigFileUpdater:
    def __init__(self, configFilePath: _pl.Path) -> None:  # type: ignore[name-defined]
        self._configFilePath = configFilePath

        configFileContents = _pl.Path(self._configFilePath).read_text("UTF8")
        self.lines = configFileContents.splitlines()

    def statementChecker(self, keyword: str) -> int:
        for i, line in enumerate(self.lines):
            if keyword in line:
                return i
        return -1

    def updateConfig(self, hasEnergySources: bool = False) -> None:
        """`hasEnergySources`: the diagram has the block ES, whose library ddcks are then included (if missing)."""
        self.lines = [l for l in self.lines if not l.startswith("PROJECT$ ")]

        lineNameRef = self.statementChecker("string nameRef")
        projectDirName = self._projectDirPath.name
        if lineNameRef == -1:
            self.lines.append(f'string nameRef "{projectDirName}"')
        else:
            self.lines[lineNameRef] = f'string nameRef "{projectDirName}"'

        ddckDirPath = self._projectDirPath / "ddck"

        linePaths = self.statementChecker("#PATHS#")
        if linePaths == -1:
            self.lines.append(
                f'''\

"##################PATHS##################"

string PROJECT$ "{ddckDirPath}"'''
            )
        else:
            lineProjectPathDdck = self.statementChecker("PROJECT$ ")
            if lineProjectPathDdck == -1:
                self.lines.append(f'string PROJECT$ "{ddckDirPath}"')
            else:
                self.lines[lineProjectPathDdck] = (
                    f'string PROJECT$ "{ddckDirPath}"'
                )

        lineProjectPath = self.statementChecker("string projectPath")
        if lineProjectPath == -1:
            self.lines.append(f'string projectPath "{self._projectDirPath}"')
        else:
            self.lines[lineProjectPath] = (
                f'string projectPath "{self._projectDirPath}"'
            )

        lineDdck = self.statementChecker("USED DDCKs")
        if lineDdck == -1:
            self.lines.append("\n#############USED DDCKs##################\n")
            lineDdck = len(self.lines) - 2

        self._insertProjectIncludeLines(ddckDirPath, lineDdck + 2)

        if hasEnergySources:
            self._addEnergySources()

        newConfigFileContents = "\n".join(self.lines)
        self._configFilePath.write_text(newConfigFileContents)

    def _insertProjectIncludeLines(
        self, ddckDirPath: _pl.Path, index: int
    ) -> None:
        sortedDdckFilePaths = self._getSortedDdckFilePaths(ddckDirPath)
        for i, ddckFilePath in enumerate(sortedDdckFilePaths):
            ddckFilePathWithoutSuffix = ddckFilePath.with_suffix("")
            line = f"PROJECT$ {ddckFilePathWithoutSuffix}"
            namespace = self._getNamespace(ddckFilePath)
            if namespace:
                line += f" as {namespace}"
            self.lines.insert(index + i, line)

    def _addEnergySources(self) -> None:
        """What the block ES needs: the totals of the sources that the ddcks declare with `@energysources`
        (`bool addAutomaticEnergySources True`, pytrnsys) and the library ddcks that convert them into fuel mass,
        primary energy, CO2 and costs, with the exchange rates of the prices (`currencies_nnc`), global, after the
        components and before `end`. Lines already there (also with
        another path variable) keep their text but move before `end`, as the include lines of the project are
        written anew; commented-out ones stay where they are: the user switched them off.
        """
        includeLines = [
            l for l in self.lines if _ENERGY_SOURCES_INCLUDE_PATTERN.match(l)
        ]
        flagLines = [l for l in self.lines if _FLAG_PATTERN.match(l)]
        self.lines = [
            l
            for l in self.lines
            if l not in includeLines
            and l not in flagLines
            and l != _ENERGY_SOURCES_COMMENT
        ]

        missingDdcks = [
            (f, n)
            for f, n in _LIBRARY_DDCKS_OF_ENERGY_SOURCES
            if not any(
                _re.search(rf"[/\\]{n}\b", l, _re.IGNORECASE)
                for l in includeLines
            )
            and not self._hasLineMatching(rf"^\s*#.*{f}[/\\]{n}\b")
        ]
        hasCommentedOutFlag = self._hasLineMatching(
            r"^\s*#.*\baddAutomaticEnergySources\b"
        )

        newLines = [_ENERGY_SOURCES_COMMENT, *flagLines]
        if not flagLines and not hasCommentedOutFlag:
            newLines.append("bool addAutomaticEnergySources True")
        newLines += includeLines
        if missingDdcks:
            libraryVariable = self._getOrAddLibraryVariable()
            newLines += [
                f"{libraryVariable} {f}/{n} global" for f, n in missingDdcks
            ]
        if len(newLines) == 1:
            return

        insertIndex = self._getIndexBeforeEnd()
        self.lines[insertIndex:insertIndex] = newLines

    def _hasLineMatching(self, pattern: str) -> bool:
        """Case-insensitive (TRNSYS and Windows), commented-out lines included: the user switched it off."""
        return any(_re.search(pattern, l, _re.IGNORECASE) for l in self.lines)

    def _getOrAddLibraryVariable(self) -> str:
        """A path variable of the config that points to the GUI's ddck library, else `LIBRARY$` (added)."""
        libraryDirPath = getDdckLibraryDirPath()
        definedVariables = set()
        for line in self.lines:
            match = _PATH_VARIABLE_PATTERN.match(line)
            if not match:
                continue
            variable, path = match.group(1), match.group(2)
            definedVariables.add(variable.upper())
            dirPath = _pl.Path(path)
            if not dirPath.is_absolute():
                dirPath = self._projectDirPath / dirPath
            if dirPath.is_dir() and dirPath.resolve() == libraryDirPath:
                return variable

        variable = _LIBRARY_VARIABLE
        if variable in definedVariables:
            variable = "PYTRNSYS_GUI_LIBRARY$"
        lineProjectPath = self.statementChecker("string PROJECT$")
        self.lines.insert(
            lineProjectPath + 1, f'string {variable} "{libraryDirPath}"'
        )
        return variable

    def _getIndexBeforeEnd(self) -> int:
        """After the last include line, or before it if it is `end`."""
        includeIndices = [
            i
            for i, l in enumerate(self.lines)
            if _INCLUDE_PATTERN.match(l)
            and not l.lstrip().lower().startswith("string")
        ]
        if not includeIndices:
            return len(self.lines)
        lastIndex = includeIndices[-1]
        includedPath = self.lines[lastIndex].split()[1]
        if _re.split(r"[/\\]", includedPath)[-1].lower() == "end":
            return lastIndex
        return lastIndex + 1

    @staticmethod
    def _getNamespace(relativeDdckFilePath: _pl.Path) -> str | None:
        """The ddcks of the blocks WTH and CTR keep the namespaces of the former folders `weather` and `user_control`
        (pytrnsys would take the folder name)."""
        folderName = relativeDdckFilePath.parts[0].upper()
        if len(relativeDdckFilePath.parts) < 2:
            return None
        return _sblocks.NAMESPACES.get(folderName)

    @staticmethod
    def _getSortedDdckFilePaths(
        ddckDirPath: _pl.Path,
    ) -> _cabc.Sequence[_pl.Path]:
        @_ft.cmp_to_key
        def cmpHeadFirstEndLast(path1: _pl.Path, path2: _pl.Path) -> int:
            stem1 = path1.stem
            stem2 = path2.stem

            if stem1 == "head" and stem2 != "head":
                return -1
            if stem1 != "head" and stem2 == "head":
                return 1
            if stem1 == "end" and stem2 != "end":
                return 1
            if stem1 != "end" and stem2 == "end":
                return -1

            if path1 == path2:
                return 0

            return -1 if str(path1) < str(path2) else 1

        absoluteDdckFilePaths = ddckDirPath.rglob("*.ddck")
        relativeDdckFilePaths = [
            p.relative_to(ddckDirPath) for p in absoluteDdckFilePaths
        ]
        sortedDdckFilePaths = sorted(
            relativeDdckFilePaths, key=cmpHeadFirstEndLast
        )
        return sortedDdckFilePaths

    @property
    def _projectDirPath(self) -> _pl.Path:
        return self._configFilePath.parent
