# pylint: disable=invalid-name  # `tmp_path` fixture
# pylint: disable=protected-access
import pathlib as _pl
import shutil as _sh

import PyQt5.QtCore as _qtc
import PyQt5.QtGui as _qtg
import PyQt5.QtWidgets as _qtw
import pytest as _pt
from PyQt5.QtTest import QTest

import pytrnsys.utils.log as _ulog
import trnsysGUI.ddckEditor.actions as _actions
import trnsysGUI.ddckEditor.codeEditor as _ce
import trnsysGUI.ddckEditor.tab as _tab
import trnsysGUI.mainWindow as _mw
import trnsysGUI.project as _prj

_TEXT = "EQUATIONS 2\na = 1\n\nb = 2"


@_pt.fixture(name="editor")
def _editor(qtbot) -> _ce.CodeEditor:
    editor = _ce.CodeEditor()
    qtbot.addWidget(editor)
    editor.setPlainText(_TEXT)
    return editor


def _select(editor, start: int, end: int) -> None:
    cursor = editor.textCursor()
    cursor.setPosition(start)
    cursor.setPosition(end, _qtg.QTextCursor.KeepAnchor)
    editor.setTextCursor(cursor)


class TestCodeEditorEditing:
    def testToggleCommentOfSelectionIsOneUndoStep(self, editor):
        _select(editor, 0, len(_TEXT))

        editor.toggleComment()
        assert editor.toPlainText() == (
            "! EQUATIONS 2\n! a = 1\n\n! b = 2"
        )  # blank lines stay blank

        editor.toggleComment()
        assert editor.toPlainText() == _TEXT

        editor.undo()
        assert editor.toPlainText().startswith("! EQUATIONS 2")

    def testToggleCommentCurrentLineAndMixed(self, editor):
        editor.toggleComment()  # cursor on the first line
        assert editor.toPlainText().splitlines()[0] == "! EQUATIONS 2"

        _select(editor, 0, len(_TEXT))
        editor.toggleComment()  # not all commented: comment all
        assert editor.toPlainText().splitlines()[:2] == [
            "! ! EQUATIONS 2",
            "! a = 1",
        ]

    def testUncommentWithoutSpace(self, editor):
        editor.setPlainText("  !x = 1")

        editor.toggleComment()

        assert editor.toPlainText() == "  x = 1"

    def testDuplicateLines(self, editor):
        editor.duplicateLines()
        assert editor.toPlainText().splitlines()[:2] == [
            "EQUATIONS 2",
            "EQUATIONS 2",
        ]
        assert editor.textCursor().blockNumber() == 1

        # A selection ending at the start of a line doesn't include it.
        lines = editor.toPlainText().split("\n")
        start = len(lines[0]) + len(lines[1]) + 2
        _select(editor, start, start + len(lines[2]) + 1)
        editor.duplicateLines()
        assert editor.toPlainText().split("\n")[2:4] == ["a = 1", "a = 1"]

    def testTabIndentsSelectedLinesAndShiftTabUnindents(self, editor):
        _select(editor, 0, len("EQUATIONS 2\na"))

        QTest.keyClick(editor, _qtc.Qt.Key_Tab)
        assert editor.toPlainText().splitlines()[:2] == [
            "    EQUATIONS 2",
            "    a = 1",
        ]

        QTest.keyClick(editor, _qtc.Qt.Key_Backtab)
        assert editor.toPlainText() == _TEXT

    def testTabWithoutSelectionInsertsTab(self, editor):
        QTest.keyClick(editor, _qtc.Qt.Key_Tab)

        assert editor.toPlainText().startswith("\tEQUATIONS")

    def testZoomAndWordWrap(self, editor):
        pointSize = editor.font().pointSize()

        editor.zoomInText()
        editor.zoomInText()
        assert editor.font().pointSize() > pointSize
        editor.resetZoom()
        assert editor.font().pointSize() == pointSize
        assert editor.zoomSteps == 0

        assert not editor.isWordWrapEnabled()
        editor.setWordWrapEnabled(True)
        assert editor.isWordWrapEnabled()


@_pt.fixture(name="editorTab")
def _editorTab(qtbot, tmp_path) -> _tab.DdckEditorTab:
    (tmp_path / "file.txt").write_text("hello\nworld\n")
    editorTab = _tab.DdckEditorTab(lambda: None)
    qtbot.addWidget(editorTab)
    editorTab.openFile(tmp_path / "file.txt")
    return editorTab


@_pt.fixture(name="actions")
def _actionsFixture(qtbot, editorTab) -> _actions.EditorActions:
    widget = _qtw.QWidget()
    qtbot.addWidget(widget)
    return _actions.EditorActions(editorTab, widget)


class TestEditorActions:
    def testStatesFollowTheEditor(self, editorTab, actions):
        editor = editorTab.currentEditor

        assert not actions.save.isEnabled()
        assert not actions.copy.isEnabled()
        assert not actions.undo.isEnabled()

        editor.selectAll()
        assert actions.copy.isEnabled()
        assert actions.cut.isEnabled()

        editor.insertPlainText("x")
        assert actions.save.isEnabled()
        assert actions.saveAll.isEnabled()
        assert actions.undo.isEnabled()

    def testReadOnlyDisablesEditing(self, editorTab, actions):
        editor = editorTab.currentEditor
        editor.selectAll()
        editor.setReadOnly(True)
        editorTab.stateChanged.emit()

        assert actions.copy.isEnabled()
        for action in [
            actions.cut,
            actions.paste,
            actions.toggleComment,
            actions.replace,
        ]:
            assert not action.isEnabled()

    def testActionsActOnCurrentEditor(self, editorTab, actions, tmp_path):
        actions.duplicateLines.trigger()
        actions.toggleComment.trigger()

        assert editorTab.currentEditor.toPlainText() == (
            "hello\n! hello\nworld\n"
        )

        actions.save.trigger()
        assert (tmp_path / "file.txt").read_text() == "hello\n! hello\nworld\n"
        assert not actions.save.isEnabled()

    def testNoDocument(self, editorTab, actions):
        editorTab.closeCurrent()

        assert not any(
            action.isEnabled()
            for action in actions.allActions
            if action is not actions.saveAll
        )

    def testGoToLine(self, editorTab, actions, monkeypatch):
        monkeypatch.setattr(_qtw.QInputDialog, "getInt", lambda *_: (2, True))

        actions.goToLine.trigger()

        assert editorTab.currentEditor.textCursor().blockNumber() == 1


_EXAMPLE_DIR_PATH = (
    _pl.Path(__file__).parent / "data" / "exampleDiagrams" / "solar_dhw_GUI"
)


class TestEditMenuFollowsTab:
    def testEditMenuAndShortcuts(self, qtbot, tmp_path, monkeypatch):
        projectDirPath = tmp_path / "solar_dhw_GUI"
        (projectDirPath / "ddck").mkdir(parents=True)
        _sh.copy(_EXAMPLE_DIR_PATH / "solar_dhw_GUI.json", projectDirPath)
        monkeypatch.setattr(
            _qtw.QMessageBox, "warning", lambda *_, **__: _qtw.QMessageBox.Ok
        )
        logger = _ulog.getOrCreateCustomLogger("root", "DEBUG")
        mainWindow = _mw.MainWindow(
            logger, _prj.LoadProject(projectDirPath / "solar_dhw_GUI.json")
        )
        mainWindow.showBoxOnClose = False
        qtbot.addWidget(mainWindow)

        def menuTexts():
            return [a.text() for a in mainWindow.editMenu.actions()]

        assert menuTexts() == [
            "Toggle snap grid",
            "Toggle align mode",
            "Undo",
            "Redo",
        ]
        assert mainWindow._fileMenuSaveAction.shortcut().toString() == "Ctrl+S"

        mainWindow._centralTabWidget.setCurrentWidget(mainWindow.ddckEditorTab)

        assert "Comment/uncomment lines (!)" in menuTexts()
        assert "Toggle snap grid" not in menuTexts()
        assert mainWindow._fileMenuSaveAction.shortcut().isEmpty()
        assert mainWindow._zoomToFitAction.shortcut().isEmpty()

        mainWindow._centralTabWidget.setCurrentIndex(0)

        assert menuTexts()[0] == "Toggle snap grid"
        assert mainWindow._zoomToFitAction.shortcut().toString() == "Ctrl+0"
