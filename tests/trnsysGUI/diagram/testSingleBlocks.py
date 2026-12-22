"""The blocks WTH, CTR and ES (one per project, named as their ddck folder) and the migration of older
projects (#664)."""

# pylint: disable=invalid-name  # pytest's tmp_path

import json as _json
import pathlib as _pl
import typing as _tp

import PyQt5.QtCore as _qtc
import PyQt5.QtWidgets as _qtw

import pytrnsys.utils.log as _ulog
import trnsysGUI.BlockItem as _bi
import trnsysGUI.GraphicalItem as _gi
import trnsysGUI.mainWindow as _mw
import trnsysGUI.project as _prj
import trnsysGUI.recentProjectsHandler as _rph


def _graphicalItem(
    itemId: int, imageSource: str, position: tuple[float, float]
) -> dict[str, _tp.Any]:
    return {
        ".__BlockDict__": True,
        "BlockName": "GraphicalItem",
        "BlockPosition": list(position),
        "ID": itemId,
        "Size": [120, 120],
        "ImageSource": imageSource,
        "FlippedH": False,
        "FlippedV": False,
        "RotationN": 0,
    }


def _createOldProject(
    parentDirPath: _pl.Path,
    *,
    withLegacyFolders: bool,
    withWeatherAndControlPictures: bool = True,
) -> _pl.Path:
    """A project saved before #664: Weather and Control pictures, a picture of its own, `weather` and `user_control`."""
    projectDirPath = parentDirPath / "oldProject"
    ddckDirPath = projectDirPath / "ddck"
    ddckDirPath.mkdir(parents=True)
    if withLegacyFolders:
        (ddckDirPath / "weather").mkdir()
        (ddckDirPath / "weather" / "site.ddck").write_text("weather\n")
        (ddckDirPath / "user_control").mkdir()
        (ddckDirPath / "user_control" / "control.ddck").write_text("control\n")
        (projectDirPath / "run.config").write_text(
            "PROJECT$ weather\\site\nPROJECT$ user_control\\control global\n"
        )

    blocks = {
        ".__BlockDct__": True,
        "GraphicalItem-1": _graphicalItem(
            1, "pkg_resource:images/symbols/Weather.svg", (100, 50)
        ),
        "GraphicalItem-2": _graphicalItem(
            2, "pkg_resource:images/symbols/Control.svg", (300, 50)
        ),
        "GraphicalItem-3": _graphicalItem(
            3, "pkg_resource:images/gear.svg", (500, 50)
        ),
        "IDs": {
            "GlobalId": 3,
            "__idDct__": True,
            "globalConnID": 0,
            "trnsysID": 0,
        },
        "Strings": {
            "DiagramName": "oldProject.json",
            "ProjectFolder": str(projectDirPath),
            "__nameDct__": True,
        },
    }
    if not withWeatherAndControlPictures:
        del blocks["GraphicalItem-1"], blocks["GraphicalItem-2"]
    diagram = {
        "Blocks": blocks,
        "hydraulicLoops": [],
        "massFlowSolver": "julia",
    }
    (projectDirPath / "oldProject.json").write_text(
        _json.dumps(diagram, indent=4)
    )
    return projectDirPath


def _createMainWindow(qtbot, monkeypatch, project: _prj.Project) -> _mw.MainWindow:  # type: ignore[name-defined]
    monkeypatch.setattr(
        _mw.MainWindow,  # type: ignore[attr-defined]
        "closeEvent",
        lambda _, closeEvent: closeEvent.accept(),
    )
    # Saving a project adds it to the recent projects of the user's settings, which don't exist on the CI.
    monkeypatch.setattr(
        _rph.RecentProjectsHandler,
        _rph.RecentProjectsHandler.addProject.__name__,
        lambda path: None,
    )
    logger = _ulog.getOrCreateCustomLogger("root", "DEBUG")  # type: ignore[attr-defined]
    mainWindow = _mw.MainWindow(logger, project)  # type: ignore[attr-defined]
    qtbot.addWidget(mainWindow)
    return mainWindow


class _MessageBoxes:
    def __init__(
        self, monkeypatch, answer: _qtw.QMessageBox.StandardButton
    ) -> None:
        self.questions: list[str] = []
        self.informations: list[str] = []
        self.warnings: list[str] = []

        def question(_parent, title, _text, *_args, **_kwargs):
            self.questions.append(title)
            return answer

        monkeypatch.setattr(_qtw.QMessageBox, "question", question)
        monkeypatch.setattr(
            _qtw.QMessageBox,
            "information",
            lambda _p, title, _t, *_a, **_k: self.informations.append(title),
        )
        monkeypatch.setattr(
            _qtw.QMessageBox,
            "warning",
            lambda _p, _title, text, *_a, **_k: self.warnings.append(text),
        )


def _getBlockNames(editor) -> list[str]:
    return sorted(
        b.displayName for b in editor.trnsysObj if isinstance(b, _bi.BlockItem)
    )


class TestSingleBlocks:
    def testNewProjectHasWeatherAndControlBlocks(
        self, tmp_path, qtbot, monkeypatch
    ) -> None:
        projectDirPath = tmp_path / "newProject"
        project = _prj.CreateProject(projectDirPath / "newProject.json")

        editor = _createMainWindow(qtbot, monkeypatch, project).editor

        assert _getBlockNames(editor) == ["CTR", "WTH"]
        ddckDirNames = sorted(
            p.name for p in (projectDirPath / "ddck").iterdir()
        )
        assert ddckDirNames == ["CTR", "WTH", "generic", "hydraulic"]

    def testOldPicturesBecomeBlocksAndFoldersAreMigrated(
        self, tmp_path, qtbot, monkeypatch
    ) -> None:
        projectDirPath = _createOldProject(tmp_path, withLegacyFolders=True)
        messageBoxes = _MessageBoxes(monkeypatch, _qtw.QMessageBox.Yes)

        editor = _createMainWindow(
            qtbot,
            monkeypatch,
            _prj.LoadProject(projectDirPath / "oldProject.json"),
        ).editor

        assert _getBlockNames(editor) == ["CTR", "WTH"]
        assert editor.findBlockOfType("WTH").pos() == _qtc.QPointF(100, 50)
        assert editor.findBlockOfType("CTR").pos() == _qtc.QPointF(300, 50)
        graphicalItemClass = _gi.GraphicalItem  # type: ignore[attr-defined]
        assert [type(g) for g in editor.graphicalObj] == [graphicalItemClass]

        assert messageBoxes.questions == [
            "Migrate weather and control folders"
        ]
        assert not messageBoxes.warnings
        ddckDirPath = projectDirPath / "ddck"
        assert sorted(p.name for p in ddckDirPath.iterdir()) == ["CTR", "WTH"]
        assert (ddckDirPath / "WTH" / "site.ddck").read_text() == "weather\n"
        assert (
            ddckDirPath / "CTR" / "control.ddck"
        ).read_text() == "control\n"
        assert (projectDirPath / "run.config").read_text() == (
            "PROJECT$ WTH\\site as weather\nPROJECT$ CTR\\control global\n"
        )

        savedBlockNames = [
            b["BlockName"]
            for b in _json.loads(
                (projectDirPath / "oldProject.json").read_text()
            )["Blocks"].values()
            if isinstance(b, dict) and ".__BlockDict__" in b
        ]
        assert sorted(savedBlockNames) == ["CTR", "GraphicalItem", "WTH"]

    def testDecliningTheMigrationKeepsTheFolders(
        self, tmp_path, qtbot, monkeypatch
    ) -> None:
        projectDirPath = _createOldProject(tmp_path, withLegacyFolders=True)
        messageBoxes = _MessageBoxes(monkeypatch, _qtw.QMessageBox.No)

        _createMainWindow(
            qtbot,
            monkeypatch,
            _prj.LoadProject(projectDirPath / "oldProject.json"),
        )

        ddckDirPath = projectDirPath / "ddck"
        assert (ddckDirPath / "weather" / "site.ddck").is_file()
        assert (ddckDirPath / "user_control" / "control.ddck").is_file()
        assert (projectDirPath / "run.config").read_text() == (
            "PROJECT$ weather\\site\nPROJECT$ user_control\\control global\n"
        )
        assert len(messageBoxes.warnings) == 1
        assert (
            "user_control" in messageBoxes.warnings[0]
            and "weather" in messageBoxes.warnings[0]
        )

    def testSecondBlockIsRefusedAndControlIsExportedIntoItsFolder(
        self, tmp_path, qtbot, monkeypatch
    ) -> None:
        projectDirPath = _createOldProject(tmp_path, withLegacyFolders=False)
        _MessageBoxes(monkeypatch, _qtw.QMessageBox.Yes)
        editor = _createMainWindow(
            qtbot,
            monkeypatch,
            _prj.LoadProject(projectDirPath / "oldProject.json"),
        ).editor

        assert editor.addSingleBlock("WTH", _qtc.QPointF(0, 0)) is None
        energySources = editor.addSingleBlock("ES", _qtc.QPointF(0, 0))
        assert energySources is not None and energySources.displayName == "ES"
        assert (projectDirPath / "ddck" / "ES" / "library_ddcks.md").is_file()
        assert _getBlockNames(editor) == ["CTR", "ES", "WTH"]

        exportPath = editor.exportHydraulicControl()
        assert (
            exportPath
            == projectDirPath / "ddck" / "CTR" / "user_control_default.ddck"
        )

    def testExistingFoldersGetTheirBlocksAboveTheDiagram(
        self, tmp_path, qtbot, monkeypatch
    ) -> None:
        projectDirPath = _createOldProject(
            tmp_path,
            withLegacyFolders=False,
            withWeatherAndControlPictures=False,
        )
        for typeName in ["WTH", "CTR", "ES"]:
            (projectDirPath / "ddck" / typeName).mkdir()
            (projectDirPath / "ddck" / typeName / "a.ddck").write_text("a\n")
        messageBoxes = _MessageBoxes(monkeypatch, _qtw.QMessageBox.Yes)

        editor = _createMainWindow(
            qtbot,
            monkeypatch,
            _prj.LoadProject(projectDirPath / "oldProject.json"),
        ).editor

        assert not messageBoxes.questions and not messageBoxes.warnings
        assert _getBlockNames(editor) == ["CTR", "ES", "WTH"]
        # above the diagram (the gear picture at x 500..620, y = 50): WTH and CTR at the left, ES at the right
        positions = {
            t: editor.findBlockOfType(t).pos() for t in ["WTH", "CTR", "ES"]
        }
        assert all(p.y() < 50 for p in positions.values())
        assert positions["WTH"].x() < positions["CTR"].x()
        assert positions["CTR"].x() < positions["ES"].x()
        assert positions["ES"].x() + 120 >= 600
        assert (projectDirPath / "ddck" / "ES" / "a.ddck").read_text() == "a\n"

    def testFolderCheckIgnoresCase(self, tmp_path, qtbot, monkeypatch) -> None:
        projectDirPath = _createOldProject(tmp_path, withLegacyFolders=False)
        (projectDirPath / "ddck" / "wth").mkdir()
        (projectDirPath / "ddck" / "wth" / "site.ddck").write_text("weather\n")
        messageBoxes = _MessageBoxes(monkeypatch, _qtw.QMessageBox.Yes)

        editor = _createMainWindow(
            qtbot,
            monkeypatch,
            _prj.LoadProject(projectDirPath / "oldProject.json"),
        ).editor

        assert not messageBoxes.warnings
        assert _getBlockNames(editor) == ["CTR", "WTH"]
        assert (projectDirPath / "ddck" / "wth" / "site.ddck").is_file()

    def testUpdateRunConfigIncludesTheEnergySourcesWithTheBlock(
        self, tmp_path, qtbot, monkeypatch
    ) -> None:
        projectDirPath = _createOldProject(tmp_path, withLegacyFolders=False)
        _MessageBoxes(monkeypatch, _qtw.QMessageBox.Yes)
        mainWindow = _createMainWindow(
            qtbot,
            monkeypatch,
            _prj.LoadProject(projectDirPath / "oldProject.json"),
        )
        configFilePath = projectDirPath / "run.config"

        mainWindow.updateRun()
        assert "EnergySources_Library_SPF" not in configFilePath.read_text()

        mainWindow.editor.addSingleBlock("ES", _qtc.QPointF(0, 0))
        mainWindow.updateRun()
        text = configFilePath.read_text()
        assert "bool addAutomaticEnergySources True" in text
        assert "EnergySources_Library_SPF/ES_cost_nnc global" in text
