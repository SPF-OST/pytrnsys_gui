# pylint: disable=invalid-name  # pytest's tmp_path

import pathlib as _pl

import pytest as _pt

import trnsysGUI.components.singleBlocks as _sb


def _createProject(projectDirPath: _pl.Path) -> None:
    ddckDirPath = projectDirPath / "ddck"
    (ddckDirPath / "weather").mkdir(parents=True)
    (ddckDirPath / "weather" / "site.ddck").write_text("weather")
    (ddckDirPath / "user_control").mkdir()
    (ddckDirPath / "user_control" / "user_control.ddck").write_text("control")
    (ddckDirPath / "user_control" / "pumps.ddck").write_text("old pumps")
    (ddckDirPath / "CTR").mkdir()
    (ddckDirPath / "CTR" / "pumps.ddck").write_text("new pumps")


_CONFIG = """\
string PROJECT$ "ddck"
string LIBRARY$ "C:\\library\\ddck"
LIBRARY$ Weather\\Weather_SPF\\site as weather
PROJECT$ weather\\site
PROJECT$ weather/site as myWeather
PROJECT$ user_control\\user_control global
PROJECT$ user_control\\user_control # comment
#PROJECT$ user_control\\user_control
PROJECT$ user_controls\\other
"""

_EXPECTED_CONFIG = """\
string PROJECT$ "ddck"
string LIBRARY$ "C:\\library\\ddck"
LIBRARY$ Weather\\Weather_SPF\\site as weather
PROJECT$ WTH\\site as weather
PROJECT$ WTH/site as myWeather
PROJECT$ CTR\\user_control global
PROJECT$ CTR\\user_control as user_control  # comment
#PROJECT$ user_control\\user_control
PROJECT$ user_controls\\other
"""


def testRewriteIncludeLines(tmp_path: _pl.Path) -> None:
    configFilePath = tmp_path / "run.config"
    configFilePath.write_bytes(_CONFIG.replace("\n", "\r\n").encode())

    assert _sb.rewriteIncludeLines(configFilePath, tmp_path)

    assert configFilePath.read_bytes().decode() == _EXPECTED_CONFIG.replace(
        "\n", "\r\n"
    )


def testRewriteIncludeLinesOfVariantWithoutProjectPathVariable(
    tmp_path: _pl.Path,
) -> None:
    # a variant in a subfolder: the path is relative to its folder; PROJECT$ without definition is the project's ddck
    variantDirPath = tmp_path / "variant"
    variantDirPath.mkdir()
    configFilePath = variantDirPath / "run.config"
    configFilePath.write_text(
        'string CUSTOM$ "..\\ddck"\nstring OTHER$ "ddck"\n'
        "CUSTOM$ user_control\\grid\nPROJECT$ weather\\site global\nOTHER$ weather\\site\n"
    )

    assert _sb.rewriteIncludeLines(configFilePath, tmp_path)

    assert configFilePath.read_text() == (
        'string CUSTOM$ "..\\ddck"\nstring OTHER$ "ddck"\n'
        "CUSTOM$ CTR\\grid as user_control\nPROJECT$ WTH\\site global\nOTHER$ weather\\site\n"
    )


def testMigrateLegacyFolders(tmp_path: _pl.Path) -> None:
    _createProject(tmp_path)
    (tmp_path / "run.config").write_text(
        "PROJECT$ user_control\\user_control\n"
    )

    assert _sb.getLegacyFolderNames(tmp_path) == ["user_control", "weather"]

    result = _sb.migrateLegacyFolders(tmp_path)

    ddckDirPath = tmp_path / "ddck"
    assert result.movedFolders == ["user_control", "weather"]
    assert result.changedConfigFiles == ["run.config"]
    assert result.notMovedFiles == [
        str(_pl.Path("ddck/user_control/pumps.ddck"))
    ]
    assert (ddckDirPath / "WTH" / "site.ddck").read_text() == "weather"
    assert (ddckDirPath / "CTR" / "user_control.ddck").read_text() == "control"
    assert (ddckDirPath / "CTR" / "pumps.ddck").read_text() == "new pumps"
    assert not (ddckDirPath / "weather").exists()
    assert (
        ddckDirPath / "user_control" / "pumps.ddck"
    ).read_text() == "old pumps"
    assert (
        tmp_path / "run.config"
    ).read_text() == "PROJECT$ CTR\\user_control as user_control\n"
    assert _sb.getLegacyFolderNames(tmp_path) == ["user_control"]


def testCreateDdckFolderOfEnergySourcesAddsLibraryDdcksAndKeepsFiles(
    tmp_path: _pl.Path,
) -> None:
    esDirPath = tmp_path / "ddck" / "ES"
    esDirPath.mkdir(parents=True)
    (esDirPath / "costs.ddck").write_text("costs")

    _sb.createDdckFolder(tmp_path, _sb.ENERGY_SOURCES)
    (esDirPath / "library_ddcks.md").write_text("edited")
    _sb.createDdckFolder(tmp_path, _sb.ENERGY_SOURCES)

    assert sorted(p.name for p in esDirPath.iterdir()) == [
        "costs.ddck",
        "library_ddcks.md",
    ]
    assert (esDirPath / "library_ddcks.md").read_text() == "edited"
    assert (esDirPath / "costs.ddck").read_text() == "costs"

    _sb.createDdckFolder(tmp_path, _sb.WEATHER)
    assert not any((tmp_path / "ddck" / "WTH").iterdir())


def testOnlyTheKnownBlocksGetAFolder(tmp_path: _pl.Path) -> None:
    for typeName in ["..", "../outside", "Pump"]:
        with _pt.raises(ValueError):
            _sb.createDdckFolder(tmp_path, typeName)
    assert not (tmp_path / "ddck").exists()
