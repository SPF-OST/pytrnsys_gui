"""Blocks of which a project has at most one, named as their ddck folder: weather WTH, control CTR, energy sources and
costs ES (#664). Also the migration of projects from the former fixed folders `weather` and `user_control`."""

from __future__ import annotations

import dataclasses as _dc
import importlib.resources as _ilr
import pathlib as _pl
import re as _re
import shutil as _sh
import typing as _tp

import trnsysGUI.components.plugin as _plugin

WEATHER = "WTH"
CONTROL = "CTR"
ENERGY_SOURCES = "ES"

# former folder -> (block, namespace that keeps the variable names of the ddcks in the folder)
_LEGACY_FOLDERS = {"weather": WEATHER, "user_control": CONTROL}
NAMESPACES = {WEATHER: "weather", CONTROL: "user_control"}
"""Namespace of the ddcks in the block's folder when the run config names none: pytrnsys would take the folder name,
but the library ddcks read `$weather...` and the control ddcks were in `user_control` before."""


# the names as constants: a type name read from a project file never becomes part of a path by itself
_TYPE_NAMES = {t: t for t in (WEATHER, CONTROL, ENERGY_SOURCES)}


def getDdckDirPath(projectDirPath: _pl.Path, typeName: str) -> _pl.Path:
    return projectDirPath / "ddck" / _getKnownTypeName(typeName)


def _getKnownTypeName(typeName: str) -> str:
    knownTypeName = _TYPE_NAMES.get(typeName)
    if knownTypeName is None:
        raise ValueError(
            f"Not a block of which a project has one: {typeName!r}"
        )
    return knownTypeName


def getTypeNamesWithFolder(projectDirPath: _pl.Path) -> _tp.Sequence[str]:
    """WTH, CTR and ES whose folder exists and holds anything (e.g. a project that had the folders before the blocks)."""
    return [
        t
        for t in (WEATHER, CONTROL, ENERGY_SOURCES)
        if getDdckDirPath(projectDirPath, t).is_dir()
        and any(getDdckDirPath(projectDirPath, t).iterdir())
    ]


def createDdckFolder(projectDirPath: _pl.Path, typeName: str) -> None:
    """The folder may exist (a project that kept it after deleting the block, or migrated): files are kept. The files of
    the plugin's `ddck` folder (e.g. ES: `library_ddcks.md`) are added if missing.
    """
    knownTypeName = _getKnownTypeName(typeName)
    ddckDirPath = getDdckDirPath(projectDirPath, knownTypeName)
    ddckDirPath.mkdir(parents=True, exist_ok=True)

    templateDir = _ilr.files(_plugin.__name__).joinpath(
        "data", knownTypeName, "ddck"
    )
    if not templateDir.is_dir():
        return
    for template in templateDir.iterdir():
        targetPath = ddckDirPath / template.name
        if not targetPath.exists():
            targetPath.write_bytes(template.read_bytes())


@_dc.dataclass
class MigrationResult:
    movedFolders: list[str]
    notMovedFiles: list[str]
    changedConfigFiles: list[str]


def getLegacyFolderNames(projectDirPath: _pl.Path) -> _tp.Sequence[str]:
    """`weather` / `user_control` of a project from before #664, if they hold anything."""
    ddckDirPath = projectDirPath / "ddck"
    if not ddckDirPath.is_dir():
        return []
    return [
        p.name
        for p in sorted(ddckDirPath.iterdir())
        if p.is_dir()
        and p.name.lower() in _LEGACY_FOLDERS
        and any(p.iterdir())
    ]


def getBlockTypeNameForLegacyFolder(folderName: str) -> str:
    return _LEGACY_FOLDERS[folderName.lower()]


def migrateLegacyFolders(projectDirPath: _pl.Path) -> MigrationResult:
    """Moves `weather` into `WTH` and `user_control` into `CTR` and rewrites the include lines of the run configs."""
    result = MigrationResult([], [], [])
    for folderName in getLegacyFolderNames(projectDirPath):
        oldDirPath = projectDirPath / "ddck" / folderName
        newDirPath = getDdckDirPath(
            projectDirPath, getBlockTypeNameForLegacyFolder(folderName)
        )
        result.notMovedFiles.extend(
            _moveContents(oldDirPath, newDirPath, projectDirPath)
        )
        if not any(oldDirPath.rglob("*")):
            _sh.rmtree(oldDirPath)
        result.movedFolders.append(folderName)

    ddckDirPath = projectDirPath / "ddck"
    for configFilePath in sorted(projectDirPath.rglob("*.config")):
        if ddckDirPath in configFilePath.parents:
            continue
        if rewriteIncludeLines(configFilePath, projectDirPath):
            result.changedConfigFiles.append(
                configFilePath.relative_to(projectDirPath).as_posix()
            )

    return result


def _moveContents(
    oldDirPath: _pl.Path, newDirPath: _pl.Path, projectDirPath: _pl.Path
) -> list[str]:
    notMoved = []
    newDirPath.mkdir(parents=True, exist_ok=True)
    for oldPath in sorted(oldDirPath.iterdir()):
        newPath = newDirPath / oldPath.name
        if newPath.exists():
            if oldPath.is_dir() and newPath.is_dir():
                notMoved.extend(
                    _moveContents(oldPath, newPath, projectDirPath)
                )
                if not any(oldPath.rglob("*")):
                    _sh.rmtree(oldPath)
            else:
                notMoved.append(str(oldPath.relative_to(projectDirPath)))
            continue
        _sh.move(oldPath, newPath)
    return notMoved


_PROJECT_PATH_VARIABLE = "PROJECT$"
_PATH_VARIABLE_DEFINITION = _re.compile(
    r'^\s*string\s+(\S+\$)\s+"([^"]*)"', _re.IGNORECASE
)


def rewriteIncludeLines(
    configFilePath: _pl.Path, projectDirPath: _pl.Path
) -> bool:
    """`<VAR>$ weather\\x [...]` -> `<VAR>$ WTH\\x [...] as weather`, the same for `user_control`, for the path variables
    that point to the project's ddck folder (relative paths are relative to the folder of the config, where pytrnsys
    runs, e.g. the folder of a variant).
    Lines of other folders (e.g. the library's `Weather`) and commented lines are not changed.
    """
    contents = configFilePath.read_bytes().decode("utf-8")
    lines = contents.splitlines(keepends=True)

    projectDdckDirPath = (projectDirPath / "ddck").resolve()
    pathVariables = set()
    definedPathVariables = set()
    for line in lines:
        match = _PATH_VARIABLE_DEFINITION.match(line)
        if not match:
            continue
        name, value = match.groups()
        definedPathVariables.add(name.upper())
        path = _pl.Path(value)
        if not path.is_absolute():
            path = configFilePath.parent / path
        if path.resolve() == projectDdckDirPath:
            pathVariables.add(name.upper())

    if _PROJECT_PATH_VARIABLE not in definedPathVariables:
        # "Update run.config" sets it to the project's ddck folder
        pathVariables.add(_PROJECT_PATH_VARIABLE)

    isChanged = False
    for i, line in enumerate(lines):
        newLine = _rewriteIncludeLine(line, pathVariables)
        if newLine != line:
            lines[i] = newLine
            isChanged = True

    if isChanged:
        configFilePath.write_bytes("".join(lines).encode("utf-8"))
    return isChanged


def _rewriteIncludeLine(line: str, pathVariables: set[str]) -> str:
    body = line.rstrip("\r\n")
    ending = line[len(body) :]
    parts = body.split("#", 1)[0].split()
    if len(parts) < 2 or parts[0].upper() not in pathVariables:
        return line

    relativePath = parts[1]
    pathParts = _re.split(r"([\\/])", relativePath, maxsplit=1)
    if len(pathParts) != 3 or pathParts[0].lower() not in _LEGACY_FOLDERS:
        return line
    folderName, separator, rest = pathParts

    typeName = _LEGACY_FOLDERS[folderName.lower()]
    newPath = f"{typeName}{separator}{rest}"
    newBody = body.replace(relativePath, newPath, 1)
    hasNamespaceOrGlobal = len(parts) > 2
    if not hasNamespaceOrGlobal:
        # without `as`, pytrnsys would take the new folder name as the namespace
        comment = ""
        if "#" in newBody:
            newBody, comment = newBody.split("#", 1)
            newBody = newBody.rstrip()
            comment = "  #" + comment
        newBody = f"{newBody} as {NAMESPACES[typeName]}{comment}"
    return newBody + ending
