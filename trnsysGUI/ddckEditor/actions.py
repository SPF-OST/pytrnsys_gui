"""The Edit menu's actions while the ddck Editor tab is active.

They act on the current file of the editor tab and are enabled/disabled
according to its state (modified, selection, undo/redo available, locked
library original, ...).

While the text editor itself has the keyboard focus, it handles the
standard shortcuts (Ctrl+S, Ctrl+Z, ...) itself - with the same effect.
"""

import typing as _tp

import PyQt5.QtCore as _qtc
import PyQt5.QtGui as _qtg
import PyQt5.QtWidgets as _qtw

from . import codeEditor as _ce
from . import tab as _tab

_Shortcut = _qtg.QKeySequence.StandardKey | str


class EditorActions(
    _qtc.QObject
):  # pylint: disable=too-many-instance-attributes
    def __init__(
        self, editorTab: _tab.DdckEditorTab, parent: _qtw.QWidget
    ) -> None:
        super().__init__(parent)
        self._editorTab = editorTab
        self._parentWidget = parent
        style = parent.style()

        def icon(pixmap: _qtw.QStyle.StandardPixmap) -> _qtg.QIcon:
            return style.standardIcon(pixmap)

        # File
        self.save = self._create(
            "Save",
            self._editorTab.saveCurrent,
            _qtg.QKeySequence.Save,
            icon(_qtw.QStyle.SP_DialogSaveButton),
        )
        self.saveAll = self._create(
            "Save all", self._editorTab.saveAll, "Ctrl+Shift+S"
        )
        self.close = self._create(
            "Close",
            self._editorTab.closeCurrent,
            "Ctrl+W",
            icon(_qtw.QStyle.SP_DialogCloseButton),
        )

        # Edit
        self.undo = self._createForEditor(
            "Undo",
            _qtw.QPlainTextEdit.undo,
            _qtg.QKeySequence.Undo,
            icon(_qtw.QStyle.SP_ArrowBack),
        )
        self.redo = self._createForEditor(
            "Redo",
            _qtw.QPlainTextEdit.redo,
            _qtg.QKeySequence.Redo,
            icon(_qtw.QStyle.SP_ArrowForward),
        )
        self.cut = self._createForEditor(
            "Cut", _qtw.QPlainTextEdit.cut, _qtg.QKeySequence.Cut
        )
        self.copy = self._createForEditor(
            "Copy", _qtw.QPlainTextEdit.copy, _qtg.QKeySequence.Copy
        )
        self.paste = self._createForEditor(
            "Paste", _qtw.QPlainTextEdit.paste, _qtg.QKeySequence.Paste
        )
        self.selectAll = self._createForEditor(
            "Select all",
            _qtw.QPlainTextEdit.selectAll,
            _qtg.QKeySequence.SelectAll,
        )

        # Find
        self.find = self._create(
            "Find...",
            self._editorTab.showFind,
            _qtg.QKeySequence.Find,
            icon(_qtw.QStyle.SP_FileDialogContentsView),
        )
        self.replace = self._create(
            "Replace...", self._editorTab.showReplace, "Ctrl+H"
        )
        self.goToLine = self._create(
            "Go to line...", self._editorTab.askAndGoToLine, "Ctrl+G"
        )

        # ddck
        self.toggleComment = self._createForEditor(
            "Comment/uncomment lines (!)",
            _ce.CodeEditor.toggleComment,
            "Ctrl+/",
        )
        self.duplicateLines = self._createForEditor(
            "Duplicate line(s)", _ce.CodeEditor.duplicateLines, "Ctrl+D"
        )
        # Tab/Shift+Tab are handled by the editor (only with selected lines
        # for Tab): shown in the menu without being shortcuts.
        self.indent = self._createForEditor(
            "Increase indent\tTab", _ce.CodeEditor.indentLines
        )
        self.unindent = self._createForEditor(
            "Decrease indent\tShift+Tab", _ce.CodeEditor.unindentLines
        )

        # View
        self.zoomIn = self._createForEditor(
            "Zoom in", _ce.CodeEditor.zoomInText, _qtg.QKeySequence.ZoomIn
        )
        self.zoomIn.setShortcuts(
            [_qtg.QKeySequence(_qtg.QKeySequence.ZoomIn), "Ctrl+="]
        )
        self.zoomOut = self._createForEditor(
            "Zoom out", _ce.CodeEditor.zoomOutText, _qtg.QKeySequence.ZoomOut
        )
        self.resetZoom = self._createForEditor(
            "Reset zoom", _ce.CodeEditor.resetZoom, "Ctrl+0"
        )
        self.wordWrap = self._create("Word wrap", self._toggleWordWrap)
        self.wordWrap.setCheckable(True)

        self.groups: _tp.Sequence[_tp.Sequence[_qtw.QAction]] = [
            [self.save, self.saveAll, self.close],
            [
                self.undo,
                self.redo,
                self.cut,
                self.copy,
                self.paste,
                self.selectAll,
            ],
            [self.find, self.replace, self.goToLine],
            [
                self.toggleComment,
                self.duplicateLines,
                self.indent,
                self.unindent,
            ],
            [self.zoomIn, self.zoomOut, self.resetZoom, self.wordWrap],
        ]

        editorTab.stateChanged.connect(self.updateStates)
        clipboard = _qtw.QApplication.clipboard()
        if clipboard:
            clipboard.dataChanged.connect(self.updateStates)
        self.updateStates()

    @property
    def allActions(self) -> _tp.Sequence[_qtw.QAction]:
        return [action for group in self.groups for action in group]

    def addTo(self, menu: _qtw.QMenu) -> None:
        for index, group in enumerate(self.groups):
            if index:
                menu.addSeparator()
            for action in group:
                menu.addAction(action)

    def updateStates(self) -> None:
        editor = self._editorTab.currentEditor
        hasEditor = editor is not None
        isEditable = hasEditor and not editor.isReadOnly()  # type: ignore[union-attr]
        hasSelection = hasEditor and editor.textCursor().hasSelection()  # type: ignore[union-attr]

        self.save.setEnabled(isEditable and self._editorTab.isCurrentModified)
        self.saveAll.setEnabled(self._editorTab.hasUnsavedChanges())
        self.close.setEnabled(hasEditor)

        document = editor.document() if editor else None
        self.undo.setEnabled(
            bool(isEditable and document and document.isUndoAvailable())
        )
        self.redo.setEnabled(
            bool(isEditable and document and document.isRedoAvailable())
        )
        self.cut.setEnabled(bool(isEditable and hasSelection))
        self.copy.setEnabled(bool(hasSelection))
        self.paste.setEnabled(bool(isEditable and editor.canPaste()))  # type: ignore[union-attr]

        for action in [
            self.selectAll,
            self.find,
            self.goToLine,
            self.zoomIn,
            self.zoomOut,
            self.resetZoom,
            self.wordWrap,
        ]:
            action.setEnabled(hasEditor)
        for action in [
            self.replace,
            self.toggleComment,
            self.duplicateLines,
            self.indent,
            self.unindent,
        ]:
            action.setEnabled(bool(isEditable))

        self.wordWrap.setChecked(bool(editor and editor.isWordWrapEnabled()))

    def _create(
        self,
        text: str,
        slot: _tp.Callable[[], object],
        shortcut: _Shortcut | None = None,
        icon: _qtg.QIcon | None = None,
    ) -> _qtw.QAction:
        # Owned by this object: deleted with it (e.g. when the project
        # changes).
        action = _qtw.QAction(text, self)
        if icon:
            action.setIcon(icon)
        if shortcut is not None:
            action.setShortcut(_qtg.QKeySequence(shortcut))
        action.triggered.connect(lambda _=False: slot())
        return action

    def _createForEditor(
        self,
        text: str,
        method: _tp.Callable[[_tp.Any], object],
        shortcut: _Shortcut | None = None,
        icon: _qtg.QIcon | None = None,
    ) -> _qtw.QAction:
        def callOnCurrentEditor() -> None:
            editor = self._editorTab.currentEditor
            if editor:
                method(editor)
                editor.setFocus()

        return self._create(text, callOnCurrentEditor, shortcut, icon)

    def _toggleWordWrap(self) -> None:
        editor = self._editorTab.currentEditor
        if editor:
            editor.setWordWrapEnabled(self.wordWrap.isChecked())
