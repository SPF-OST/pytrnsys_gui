# type: ignore
# pylint: skip-file

import os
import pathlib as _pl
import shutil
import subprocess

import PyQt5.QtCore as _qtc
import PyQt5.QtGui as _qtg
import PyQt5.QtWidgets as _qtw
import pytrnsys.utils.log as _ulog
import pytrnsys.utils.result as _res
import pytrnsys.utils.warnings as _warn
from PyQt5.QtWidgets import QAction

import trnsysGUI.blockItemHasInternalPiping as _biip
import trnsysGUI.ddckEditor as _dde
import trnsysGUI.ddckEditor.actions as _dea
import trnsysGUI.ddckEditor.placeholders as _dph
import trnsysGUI.diagram.export as _dexp
import trnsysGUI.menus.projectMenu.placeholders as _phv
import trnsysGUI.componentDdcks.projectWindow as _pdw
import trnsysGUI.components.ddckFolderHelpers as _dfh
import trnsysGUI.runConfig.controller as _rcc
import trnsysGUI.runConfig.context as _rcctx
import trnsysGUI.runConfig.library as _rclib
import trnsysGUI.runConfig.model as _rcm
import trnsysGUI.runConfig.sync as _rcsync
import trnsysGUI.loggingCallback as _lgcb
import trnsysGUI.menus.projectMenu.exportPlaceholders as _eph
from trnsysGUI import buildDck as buildDck
from trnsysGUI import constants
from trnsysGUI import images as _img
from trnsysGUI import project as _prj
from trnsysGUI import settings as _settings
from trnsysGUI import settingsDlg as _sdlg
from trnsysGUI import warningsAndErrors as _werrors
from trnsysGUI.BlockItem import BlockItem
from trnsysGUI.MassFlowVisualizer import MassFlowVisualizer
from trnsysGUI.ProcessMain import ProcessMain
from trnsysGUI.RunMain import RunMain
from trnsysGUI.common import cancelled as _ccl
from trnsysGUI.diagram import Editor as _de
from trnsysGUI.menus.hydraulicModesMenu import hydraulicModes as hm
from trnsysGUI.messageBox import MessageBox
from trnsysGUI.recentProjectsHandler import RecentProjectsHandler
from trnsysGUI.storageTank.widget import StorageTank
from trnsysGUI.variablePlot import VariablePlotTab

# Only applied to the main tab bar (Diagram / Plots / ddck Editor).
_MAIN_TAB_BAR_STYLE_SHEET = """
QTabBar::tab {
    padding: 7px 18px;
    margin-right: 2px;
    border: 1px solid #c8c8c8;
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    background: #ececec;
    color: #555555;
}
QTabBar::tab:hover {
    background: #f5f5f5;
}
QTabBar::tab:selected {
    background: #ffffff;
    color: #1a1a1a;
    font-weight: bold;
    border-top: 3px solid #1f77b4;
}
"""

_MAIN_TAB_ICON_SIZE = 20


class MainWindow(_qtw.QMainWindow):
    def __init__(self, logger, project: _prj.Project, parent=None):
        super().__init__(parent)

        self.editor = None
        self.ddckEditorTab: _dde.DdckEditorTab | None = None
        self._editorActions: _dea.EditorActions | None = None
        self._centralTabWidget: _qtw.QTabWidget | None = None

        # ==================================
        # When we change to a different project the mainWindow should also be updated with that project
        self.project = project
        # ==================================
        self.logger = logger

        self.labelVisState = False
        self.calledByVisualizeMf = False
        self.currentFile = "Untitled"
        self.showBoxOnClose = True

        # Toolbar actions
        saveDiaAction = _qtw.QAction(_img.INBOX_PNG.icon(), "Save", self)
        saveDiaAction.triggered.connect(self.saveDia)

        loadDiaAction = _qtw.QAction(_img.OUTBOX_PNG.icon(), "Open", self)
        loadDiaAction.triggered.connect(self.loadDia)

        self._runConfigs = _rcc.RunConfigController(
            self, lambda: self._projectDirPath, self.getTrnsysExePath
        )
        self._runConfigs.syncAction.setIcon(_img.UPDATE_CONFIG_PNG.icon())
        # After the controller's own handler, which activates the config.
        self._runConfigs.comboBox.activated.connect(
            self._onActiveConfigChanged
        )

        projectDdcksAction = _qtw.QAction("Project ddcks...", self)
        projectDdcksAction.setToolTip(
            "The ddcks of the active config without component (head,"
            " control, weather, ..., end) and the order of all ddcks. Also by"
            " double-clicking an empty area of the diagram."
        )
        projectDdcksAction.triggered.connect(self.showProjectDdckWindow)

        runSimulationAction = _qtw.QAction(
            _img.RUN_SIMULATION_PNG.icon(), "Run simulation", self
        )
        runSimulationAction.triggered.connect(self.runSimulation)

        processSimulationAction = _qtw.QAction(
            _img.PROCESS_SIMULATION_PNG.icon(), "Process data", self
        )
        processSimulationAction.triggered.connect(self.processSimulation)

        deleteDiaAction = _qtw.QAction(
            _img.TRASH_PNG.icon(), "Delete diagram", self
        )
        deleteDiaAction.triggered.connect(self.deleteDia)

        zoomInAction = _qtw.QAction(_img.ZOOM_IN_PNG.icon(), "Zoom in", self)
        zoomInAction.triggered.connect(self.setZoomIn)

        zoomOutAction = _qtw.QAction(
            _img.ZOOM_OUT_PNG.icon(), "Zoom out", self
        )
        zoomOutAction.triggered.connect(self.setZoomOut)

        zoomToFitAction = _qtw.QAction(
            _img.ZOOM_FIT_SVG.icon(), "Zoom to fit (Ctrl+0)", self
        )
        zoomToFitAction.triggered.connect(self.setZoomToFit)
        zoomToFitAction.setShortcut("Ctrl+0")
        self._zoomToFitAction = zoomToFitAction

        toggleConnLabels = _qtw.QAction(
            _img.LABEL_TOGGLE_PNG.icon(), "Toggle labels", self
        )
        toggleConnLabels.triggered.connect(self.toggleConnLabels)

        exportHydraulicsAction = _qtw.QAction(
            _img.EXPORT_HYDRAULICS_PNG.icon(), "Export hydraulic.ddck", self
        )
        exportHydraulicsAction.triggered.connect(self.exportHydraulicsDdck)

        exportHydCtrlAction = _qtw.QAction(
            _img.EXPORT_HYDRAULIC_CONTROL_PNG.icon(),
            "Export hydraulic_control.ddck",
            self,
        )
        exportHydCtrlAction.triggered.connect(self.exportHydraulicControl)

        exportDckAction = _qtw.QAction(
            _img.EXPORT_DCK_PNG.icon(), "Export dck", self
        )
        exportDckAction.triggered.connect(self.exportDck)

        toggleSnapAction = _qtw.QAction("Toggle snap grid", self)
        toggleSnapAction.triggered.connect(self.toggleSnap)
        toggleSnapAction.setShortcut("a")

        toggleAlignModeAction = _qtw.QAction("Toggle align mode", self)
        toggleAlignModeAction.triggered.connect(self.toggleAlignMode)
        toggleAlignModeAction.setShortcut("q")

        runMassflowSolverAction = _qtw.QAction(
            _img.RUN_MFS_PNG.icon(), "Run the massflow solver", self
        )
        runMassflowSolverAction.triggered.connect(self.runAndVisMf)

        openVisualizerAction = _qtw.QAction(
            _img.VIS_MFS_PNG.icon(), "Start visualization of mass flows", self
        )
        openVisualizerAction.triggered.connect(self.visualizeMf)

        # Tool bar
        tb = self.addToolBar("Main Toolbar...")
        tb.setObjectName("Toolbar")
        tb.addAction(saveDiaAction)
        tb.addAction(loadDiaAction)
        tb.addAction(zoomInAction)
        tb.addAction(zoomOutAction)
        tb.addAction(zoomToFitAction)
        tb.addAction(toggleConnLabels)
        tb.addAction(runMassflowSolverAction)
        tb.addAction(openVisualizerAction)
        tb.addAction(exportHydraulicsAction)
        tb.addAction(exportHydCtrlAction)
        tb.addSeparator()
        tb.addWidget(_qtw.QLabel(" Config: "))
        tb.addWidget(self._runConfigs.comboBox)
        tb.addAction(projectDdcksAction)
        tb.addAction(self._runConfigs.exportAction)
        tb.addAction(self._runConfigs.syncAction)
        tb.addAction(exportDckAction)
        tb.addAction(runSimulationAction)
        tb.addAction(processSimulationAction)
        tb.addAction(deleteDiaAction)

        # Menu bar actions
        self.fileMenu = _qtw.QMenu("File")

        fileMenuNewAction = _qtw.QAction("New", self)
        fileMenuNewAction.triggered.connect(self.newDia)
        fileMenuNewAction.setShortcut("Ctrl+n")
        self.fileMenu.addAction(fileMenuNewAction)

        fileMenuOpenAction = _qtw.QAction("Open", self)
        fileMenuOpenAction.triggered.connect(self.openFile)
        fileMenuOpenAction.setShortcut("Ctrl+o")
        self.fileMenu.addAction(fileMenuOpenAction)

        self.recentProjectsMenu = _qtw.QMenu("Recent Projects")
        # ===============================================================================
        # Must be monospaced font to ensure paths align nicely.
        self.recentProjectsMenu.setFont(
            _qtg.QFont(constants.DEFAULT_MONOSPACED_FONT)
        )
        # ===============================================================================
        self.recentProjectsMenu.triggered.connect(self.openRecentFile)
        self.fileMenu.addMenu(self.recentProjectsMenu)
        self.updateRecentFileMenu(project.jsonFilePath)

        fileMenuSaveAction = _qtw.QAction("Save", self)
        fileMenuSaveAction.triggered.connect(self.saveDia)
        fileMenuSaveAction.setShortcut("Ctrl+s")
        self._fileMenuSaveAction = fileMenuSaveAction
        self.fileMenu.addAction(fileMenuSaveAction)

        fileMenuCopyToNewAction = _qtw.QAction("Copy to new folder", self)
        fileMenuCopyToNewAction.triggered.connect(self.copyToNew)
        self.fileMenu.addAction(fileMenuCopyToNewAction)

        exportDiagram = _qtw.QAction("Export diagram", self)
        exportDiagram.triggered.connect(self.exportDiagram)
        exportDiagram.setShortcut("Ctrl+e")
        self.fileMenu.addAction(exportDiagram)

        debugConnections = _qtw.QAction("Debug Conn", self)
        debugConnections.triggered.connect(self.debugConns)
        self.fileMenu.addAction(debugConnections)

        def askForSaveAndLoadSettings() -> None:
            self.askUserForSettingsValuesAndSave()
            self.loadTrnsysPath()

        setTransysPath = _qtw.QAction("Settings...", self)
        setTransysPath.setToolTip("TRNSYS path and ddck library")
        setTransysPath.triggered.connect(askForSaveAndLoadSettings)
        self.fileMenu.addAction(setTransysPath)

        self.editMenu = _qtw.QMenu("Edit")
        self.editMenu.addAction(toggleSnapAction)
        self.editMenu.addAction(toggleAlignModeAction)

        runMassflowSolverActionMenu = _qtw.QAction(
            "Run mass flow solver", self
        )
        runMassflowSolverActionMenu.triggered.connect(self.runAndVisMf)

        openVisualizerActionMenu = _qtw.QAction(
            "Start mass flow visualizer", self
        )
        openVisualizerActionMenu.triggered.connect(self.visualizeMf)

        exportHydraulicsActionMenu = _qtw.QAction(
            "Export hydraulic.ddck", self
        )
        exportHydraulicsActionMenu.triggered.connect(self.exportHydraulicsDdck)

        exportHydCtrlActionMenu = _qtw.QAction(
            "Export hydraulic_control.ddck", self
        )
        exportHydCtrlActionMenu.triggered.connect(self.exportHydraulicControl)

        exportDdckPlaceHolderValuesJsonFileActionMenu = _qtw.QAction(
            "Export ddck placeholder values JSON file", self
        )
        exportDdckPlaceHolderValuesJsonFileActionMenu.triggered.connect(
            self.exportDdckPlaceHolderValuesJson
        )

        exportDckActionMenu = _qtw.QAction("Export dck", self)
        exportDckActionMenu.triggered.connect(self.exportDck)

        runSimulationActionMenu = _qtw.QAction("Run simulation...", self)
        runSimulationActionMenu.triggered.connect(self.runSimulation)

        processSimulationActionMenu = _qtw.QAction(
            "Process simulation...", self
        )
        processSimulationActionMenu.triggered.connect(self.processSimulation)

        self.projectMenu = _qtw.QMenu("Project")
        self.projectMenu.addAction(runMassflowSolverActionMenu)
        self.projectMenu.addAction(openVisualizerActionMenu)
        self.projectMenu.addAction(exportHydraulicsActionMenu)
        self.projectMenu.addAction(exportHydCtrlActionMenu)
        self.projectMenu.addAction(
            exportDdckPlaceHolderValuesJsonFileActionMenu
        )
        self.projectMenu.addAction(projectDdcksAction)
        self.projectMenu.addAction(self._runConfigs.syncAction)
        self.projectMenu.addAction(self._runConfigs.exportAction)
        self.projectMenu.addAction(exportDckActionMenu)
        self.projectMenu.addAction(runSimulationActionMenu)
        self.projectMenu.addAction(processSimulationActionMenu)

        pytrnsysOnlineDocAction = _qtw.QAction(
            "pytrnsys online documentation", self
        )
        pytrnsysOnlineDocAction.triggered.connect(self.openPytrnsysOnlineDoc)

        self.helpMenu = _qtw.QMenu("Help")
        self.helpMenu.addAction(pytrnsysOnlineDocAction)

        # Menu bar
        self.mb = self.menuBar()
        self.mb.addMenu(self.fileMenu)
        self.mb.addMenu(self.projectMenu)
        self.mb.addMenu(hm.getHydraulicModesMenu(self))
        self.mb.addMenu(self.editMenu)
        self.mb.addMenu(self.helpMenu)
        self.mb.addSeparator()

        # Status bar
        self.sb = self.statusBar()

        # QUndo framework
        self.undoStack = _qtw.QUndoStack(self)
        undoAction = self.undoStack.createUndoAction(self, "Undo")
        undoAction.setShortcut("Ctrl+z")

        redoAction = self.undoStack.createRedoAction(self, "Redo")
        redoAction.setShortcut("Ctrl+y")

        self.editMenu.addAction(undoAction)
        self.editMenu.addAction(redoAction)

        # The Edit menu while the diagram (or the plots) are shown; the ddck
        # Editor has its own (see `_updateEditMenu`).
        self._diagramEditActions = [
            toggleSnapAction,
            toggleAlignModeAction,
            undoAction,
            redoAction,
        ]

        self._resetEditor(project)

    def isRunning(self):
        return self.editor.isRunning()

    def start(self) -> None:
        _lgcb.configureLoggingCallback(
            self.logger, self._loggingCallback, _ulog.FORMAT
        )
        self.editor.start()

    def shutdown(self) -> None:
        _lgcb.removeLoggingCallback(self.logger, self._loggingCallback)
        self.editor.shutdown()

    def newDia(self):
        if (
            MessageBox.create(messageText=constants.UNSAVED_PROGRESS_LOST)
            == _qtw.QMessageBox.Cancel
        ):
            return

        startingDirectoryPath = self._projectDirPath.parent

        createProjectMaybeCancelled = _prj.getCreateProject(
            startingDirectoryPath
        )
        if _ccl.isCancelled(createProjectMaybeCancelled):
            return

        createProject = _ccl.value(createProjectMaybeCancelled)

        self.updateRecentFileMenu(createProject.jsonFilePath)
        self._resetEditor(createProject)

    def saveDia(self):
        self.logger.info("Saving diagram")
        self.editor.saveProject()

    def copyToNew(self):
        currentProjectFolderPath = self._projectDirPath

        startingDirectoryPath = currentProjectFolderPath.parent

        maybeCancelled = _prj.getExistingEmptyDirectory(startingDirectoryPath)
        if _ccl.isCancelled(maybeCancelled):
            return
        newProjectFolderPath = _ccl.value(maybeCancelled)

        oldProjectFolderPath = self._projectDirPath

        self.copyContentsToNewFolder(
            newProjectFolderPath, oldProjectFolderPath
        )

    def copyContentsToNewFolder(
        self, newProjectFolderPath, oldProjectFolderPath
    ):
        self._copyContents(oldProjectFolderPath, newProjectFolderPath)
        newJsonFilePath = self._changeAndGetNewJsonFileName(
            newProjectFolderPath, oldProjectFolderPath
        )

        loadProject = _prj.LoadProject(newJsonFilePath)

        self._resetEditor(loadProject)

        self.editor.saveProject(showWarning=False)

    @staticmethod
    def _copyContents(oldProjectFolderPath, newProjectFolderPath):
        for child in oldProjectFolderPath.iterdir():
            destinationPath = newProjectFolderPath / child.name
            if child.is_dir():
                shutil.copytree(child, destinationPath)
            else:
                shutil.copy(child, destinationPath)

    @staticmethod
    def _changeAndGetNewJsonFileName(
        newProjectFolderPath, oldProjectFolderPath
    ):
        oldJsonFileName = f"{oldProjectFolderPath.name}.json"
        newJsonFileName = f"{newProjectFolderPath.name}.json"
        shutil.move(
            newProjectFolderPath / oldJsonFileName,
            newProjectFolderPath / newJsonFileName,
        )
        newJsonFilePath = newProjectFolderPath / newJsonFileName
        return newJsonFilePath

    def loadDia(self):
        self.logger.info("Loading diagram")
        self.openFile()

    def updateRun(self):
        """Synchronizes the active config (formerly regenerated all
        `PROJECT$` lines of run.config from the ddck folder)."""
        self._runConfigs.syncConfig()

    def showProjectDdckWindow(self) -> None:
        componentNames = [
            o.displayName
            for o in self.editor.trnsysObj
            if isinstance(o, BlockItem) and _dfh.hasComponentDdckFolder(o)
        ]
        _pdw.showProjectDdckWindow(
            self._projectDirPath,
            self._runConfigs.loadActiveConfig,
            _rclib.getDdckLibraryDirPath(),
            componentNames=componentNames,
            openFile=self.openFileInDdckEditor,
            parent=self,
        )
        self._runConfigs.refresh()

    def _updateEditMenu(self, _index: int = 0) -> None:
        """The Edit menu (and its shortcuts) act on the current tab: text
        in the ddck Editor, the diagram otherwise. Diagram shortcuts the ddck
        Editor uses too are switched off while it's shown."""
        isDdckEditorShown = bool(
            self._centralTabWidget
            and self.ddckEditorTab
            and self._centralTabWidget.currentWidget() is self.ddckEditorTab
        )

        self.editMenu.clear()
        if isDdckEditorShown and self._editorActions:
            self._editorActions.addTo(self.editMenu)
            self._editorActions.updateStates()
        else:
            for action in self._diagramEditActions:
                self.editMenu.addAction(action)

        diagramShortcuts = [
            (self._fileMenuSaveAction, "Ctrl+s"),
            (self._zoomToFitAction, "Ctrl+0"),
        ]
        for action, shortcut in diagramShortcuts:
            action.setShortcut(
                _qtg.QKeySequence() if isDdckEditorShown else shortcut
            )

    def _onActiveConfigChanged(self, _index: int = 0) -> None:
        if self.ddckEditorTab:
            self.ddckEditorTab.refreshConfigContext()

    def _getActiveConfigContext(self) -> _rcctx.ConfigContext | None:
        """The active config as the ddck editor sees it (None if it doesn't
        exist yet)."""
        configFilePath = self.activeConfigFilePath
        if not configFilePath.is_file():
            return None
        return _rcctx.ConfigContext(
            _rcm.RunConfig.read(configFilePath),
            self._projectDirPath,
            _rclib.getDdckLibraryDirPath(),
        )

    @property
    def activeConfigFilePath(self) -> _pl.Path:
        return self._runConfigs.activeConfigFilePath

    def getTrnsysExePath(self) -> str:
        settings = _settings.Settings.tryLoadOrNone()
        return settings.trnsysBinaryPath if settings else ""

    @property
    def _projectDirPath(self) -> _pl.Path:
        return _pl.Path(self.projectFolder)

    def runSimulation(self):
        ddckPath = os.path.join(self.projectFolder, "ddck")

        #   Check hydraulic.ddck
        hydraulicPath = os.path.join(ddckPath, "hydraulic\\hydraulic.ddck")
        if not os.path.isfile(hydraulicPath):
            self.exportHydraulicsDdck()

        #   Check ddcks of storage tanks
        storageWithoutFile = []
        for object in self.editor.trnsysObj:
            if isinstance(object, StorageTank):
                storageTankFile = os.path.join(
                    object.displayName, object.displayName + ".ddck"
                )
                storageTankPath = os.path.join(ddckPath, storageTankFile)
                if not (os.path.isfile(storageTankPath)):
                    storageWithoutFile.append(object.displayName + "\n")

        if storageWithoutFile:
            errorMessage = "The following storage tank(s) do(es) not have a corresponding ddck:\n\n"
            for storage in storageWithoutFile:
                errorMessage += storage
            errorMessage += "\nPlease make sure you that you export the ddck for every storage tank before starting a simulation."
            _werrors.showMessageBox(errorMessage)
            return

        #   Create the active config if needed and add missing settings
        if not self._runConfigs.prepareForRun():
            return

        #   Start simulation
        runApp = RunMain()
        executionFailed, errorStatement = runApp.runAction(
            self.logger,
            self.editor.projectFolder,
            self._runConfigs.activeConfigFileName,
        )

        if executionFailed:
            errorMessage = f"Exception while trying to execute RunParallelTrnsys:\n\n{errorStatement}"
            _werrors.showMessageBox(errorMessage)

        return

    def processSimulation(self):
        processPath = os.path.join(self.projectFolder, "process.config")
        if not os.path.isfile(processPath):
            errorMessage = f"No such file: {processPath}"
            _werrors.showMessageBox(errorMessage)
            return
        processApp = ProcessMain()
        result = processApp.processAction(
            self.logger, self.editor.projectFolder
        )

        if _res.isError(result):
            error = _res.error(result)
            _werrors.showMessageBox(error.message)

        return

    def exportDdckPlaceHolderValuesJson(self):
        result = _eph.exportDdckPlaceHolderValuesJsonFile(self.editor)
        if _res.isError(result):
            errorMessage = (
                f"The json file could not be generated: {result.message}"
            )
            _werrors.showMessageBox(errorMessage)

    def renameDia(self):
        self.logger.info("Renaming diagram...")
        self.editor.showDiagramDlg()

    def deleteDia(self):
        qmb = _qtw.QMessageBox()
        qmb.setText(
            'Are you sure you want to delete the diagram? (There is no possibility to "undo".)'
        )
        qmb.setStandardButtons(_qtw.QMessageBox.Yes | _qtw.QMessageBox.Cancel)
        qmb.setDefaultButton(_qtw.QMessageBox.Cancel)
        ret = qmb.exec()
        if ret == _qtw.QMessageBox.Yes:
            self.logger.info("Deleting diagram")
            self.editor.delBlocks()
        else:
            self.logger.info("Canceling")
            return

    def setZoomIn(self):
        self.logger.info("Setting zoom in")
        self.editor.diagramView.scale(1.2, 1.2)

    def setZoomOut(self):
        self.logger.info("Setting zoom out")
        self.editor.diagramView.scale(0.8, 0.8)

    def setZoomToFit(self) -> None:
        self.editor.diagramView.fitDiagramInView()

    def setZoom0(self):
        self.logger.info("Setting zoom 0")
        self.editor.diagramView.resetTransform()

    def runAndVisMf(self):
        self.calledByVisualizeMf = True
        filePaths = self.runMassflowSolver()
        if not filePaths:
            self.logger.error("Could not execute runMassflowSolver")
            return

        mfrFile, tempFile = filePaths
        if not os.path.isfile(mfrFile) or not os.path.isfile(tempFile):
            self.logger.error("No mfrFile or tempFile found!")
            return

        MassFlowVisualizer(self, mfrFile, tempFile)

    def visualizeMf(self):
        qmb = _qtw.QMessageBox()
        qmb.setText(
            "Please select the mass flow rate prt-file that you want to visualize."
        )
        qmb.setStandardButtons(_qtw.QMessageBox.Ok)
        qmb.setDefaultButton(_qtw.QMessageBox.Ok)
        qmb.exec()

        mfrFile = _qtw.QFileDialog.getOpenFileName(
            self, "Open diagram", filter="*Mfr.prt"
        )[0].replace("/", "\\")
        tempFile = mfrFile.replace("Mfr", "T")
        self.calledByVisualizeMf = True
        if os.path.isfile(mfrFile) and os.path.isfile(tempFile):
            MassFlowVisualizer(self, mfrFile, tempFile)
        else:
            self.logger.info("No mfrFile or tempFile found!")

    def openFile(self):
        self.logger.info("Opening diagram")

        if (
            MessageBox.create(messageText=constants.UNSAVED_PROGRESS_LOST)
            == _qtw.QMessageBox.Cancel
        ):
            return

        maybeCancelled = _prj.getLoadOrMigrateProject()
        if _ccl.isCancelled(maybeCancelled):
            return
        self.project = _ccl.value(maybeCancelled)
        RecentProjectsHandler.addProject(self.project.jsonFilePath)
        self.updateRecentFileMenu(self.project.jsonFilePath)
        self._resetEditor(self.project)

        if isinstance(self.project, _prj.MigrateProject):
            self.editor.saveProject()

    def openRecentFile(self, actionClicked: QAction):
        if (
            MessageBox.create(messageText=constants.UNSAVED_PROGRESS_LOST)
            == _qtw.QMessageBox.Cancel
        ):
            return

        maybeCancelled = _prj.loadRecentProject(actionClicked.data())
        if _ccl.isCancelled(maybeCancelled):
            self.recentProjectsMenu.removeAction(actionClicked)
            return

        self.project = _ccl.value(maybeCancelled)
        RecentProjectsHandler.addProject(self.project.jsonFilePath)
        self.updateRecentFileMenu(self.project.jsonFilePath)
        self._resetEditor(self.project)

    def _resetEditor(self, project):
        wasRunning = self.editor and self.editor.isRunning()

        # The files of the previous project are closed - give the user
        # the chance to save them (it's too late to cancel at this point).
        if self.ddckEditorTab:
            self.ddckEditorTab.maybeSaveAll(allowCancel=False)

        self.undoStack.clear()

        self.editor = self._createDiagramEditor(project)

        tabWidget = _qtw.QTabWidget()
        tabWidget.setIconSize(
            _qtc.QSize(_MAIN_TAB_ICON_SIZE, _MAIN_TAB_ICON_SIZE)
        )
        tabWidget.tabBar().setStyleSheet(_MAIN_TAB_BAR_STYLE_SHEET)
        tabWidget.addTab(self.editor, _img.TAB_DIAGRAM_SVG.icon(), "Diagram")
        self.variablePlotTab = VariablePlotTab(self)
        tabWidget.addTab(
            self.variablePlotTab, _img.TAB_PLOTS_SVG.icon(), "Plots"
        )
        self.ddckEditorTab = _dde.DdckEditorTab(
            self._getPlaceholderValues,
            configContextProvider=self._getActiveConfigContext,
        )
        tabWidget.addTab(
            self.ddckEditorTab, _img.TAB_DDCK_EDITOR_SVG.icon(), "ddck Editor"
        )
        self.setCentralWidget(tabWidget)
        self._centralTabWidget = tabWidget

        if self._editorActions:
            self._editorActions.deleteLater()
        self._editorActions = _dea.EditorActions(self.ddckEditorTab, self)
        tabWidget.currentChanged.connect(self._updateEditMenu)
        self._updateEditMenu()

        self._runConfigs.refresh()

        self.editor.fileSystemTreeView.openTextFileRequested.connect(
            self.openFileInDdckEditor
        )

        if wasRunning:
            self.editor.start()

    def openFileInDdckEditor(self, filePath: _pl.Path) -> None:
        assert self.ddckEditorTab and self._centralTabWidget
        if self.ddckEditorTab.openFile(filePath):
            self._centralTabWidget.setCurrentWidget(self.ddckEditorTab)

    def _getPlaceholderValues(self) -> _dph.ValuesByComponent | None:
        """The placeholder values as the current diagram defines them, i.e.
        what "Export placeholders" would write to `DdckPlaceHolderValues.json`.
        """
        if not self.editor or not self.editor.isHydraulicConnected():
            return None

        ddckDirPath = _pl.Path(self.editor.projectFolder) / "ddck"
        ddckDirNames = (
            [
                p.name
                for p in ddckDirPath.iterdir()
                if p.is_dir() and not p.name.startswith(".")
            ]
            if ddckDirPath.is_dir()
            else []
        )
        blockItems = [
            o
            for o in self.editor.trnsysObj
            if isinstance(o, _biip.BlockItemHasInternalPiping)
        ]

        valuesWithWarnings = _phv.getPlaceholderValues(
            ddckDirNames, blockItems, self.editor.hydraulicLoops
        )
        return valuesWithWarnings.value

    def toggleConnLabels(self):
        self.labelVisState = not self.labelVisState
        self.editor.setConnLabelVis(self.labelVisState)

    def exportHydraulicsDdck(self):
        self.editor.exportHydraulics(exportTo="ddck")

    def exportHydraulicControl(self):
        self.editor.exportHydraulicControl()

    def exportDck(self):
        jsonResult = _eph.exportDdckPlaceHolderValuesJsonFile(self.editor)
        if _res.isError(jsonResult):
            errorMessage = f"The placeholder values JSON file could not be generated: {jsonResult.message}"
            _werrors.showMessageBox(errorMessage)
            return

        builder = buildDck.DckBuilder(
            self._projectDirPath, self._runConfigs.activeConfigFileName
        )

        # Relative paths in the config are relative to the project.
        with _rcsync.workingDirectory(self._projectDirPath):
            result = builder.buildTrnsysDeck()
        if _res.isError(result):
            errorMessage = (
                f"The deck file could not be generated: {result.message}"
            )
            _werrors.showMessageBox(errorMessage)
            return
        warnings: _warn.ValueWithWarnings[str | None] = _res.value(result)

        if warnings.hasWarnings():
            warningMessage = warnings.toWarningMessage()
            _werrors.showMessageBox(warningMessage, _werrors.Title.WARNING)

    def toggleAlignMode(self):
        self.logger.info("Toggling alignMode")
        self.editor.alignMode = not self.editor.alignMode

    def toggleSnap(self):
        self.editor.toggleSnap()

    def runMassflowSolver(self):
        self.logger.info("Running massflow solver...")

        exportPath = self.editor.exportHydraulics(exportTo="mfs")
        if not exportPath:
            return None

        self.exportedTo = exportPath
        self.logger.info(exportPath)

        if not self.editor.trnsysPath.is_file():
            errorMessage = "TRNExe.exe not found! Consider correcting the path in the settings."
            _werrors.showMessageBox(errorMessage)
            return None

        try:
            subprocess.run(
                [str(self.editor.trnsysPath), exportPath, "/H"], check=True
            )
            mfrFile = os.path.join(
                self.projectFolder,
                self.projectFolder.split("\\")[-1] + "_Mfr.prt",
            )
            tempFile = os.path.join(
                self.projectFolder,
                self.projectFolder.split("\\")[-1] + "_T.prt",
            )
            self.calledByVisualizeMf = False
            return mfrFile, tempFile
        except Exception as exception:
            errorMessage = f"An exception occurred while trying to execute the mass flow solver: {exception}"
            _werrors.showMessageBox(errorMessage)
            self.logger.error(errorMessage)

            return None

    def movePorts(self):
        self.editor.moveDirectPorts = True

    def openPytrnsysOnlineDoc(self):
        os.system('start "" https://pytrnsys.readthedocs.io')

    def exportDiagram(self):
        fileName, _ = _qtw.QFileDialog.getSaveFileName(
            self,
            "Export PDF",
            None,
            "PDF files (*.pdf);;SVG files (*.svg);;All Files (*)",
            "PDF files (*.svg)",
        )
        if fileName == "":
            return

        if _dexp.getExtension(fileName) == "":
            fileName += ".pdf"

        _dexp.export(self.editor.diagramScene, fileName)

    def closeEvent(self, e):
        if self.ddckEditorTab and not self.ddckEditorTab.maybeSaveAll():
            e.ignore()
            return

        if self.showBoxOnClose:
            ret = MessageBox.create(
                messageText=constants.SAVE_BEFORE_CLOSE,
                buttons=[
                    _qtw.QMessageBox.Save,
                    _qtw.QMessageBox.Close,
                    _qtw.QMessageBox.Cancel,
                ],
                defaultButton=_qtw.QMessageBox.Cancel,
            )
            if ret == _qtw.QMessageBox.Cancel:
                e.ignore()
                return
            if ret == _qtw.QMessageBox.Save:
                self.editor.saveProject()

            RecentProjectsHandler.save()
            e.accept()

    def askUserForSettingsValuesAndSave(self):
        newSettings = _sdlg.SettingsDlg.showDialogAndGetSettings(parent=self)
        while newSettings == _sdlg.CANCELLED:
            newSettings = _sdlg.SettingsDlg.showDialogAndGetSettings(
                parent=self
            )
        newSettings.save()

    def loadTrnsysPath(self):
        settings = _settings.Settings.load()
        self.editor.trnsysPath = _pl.Path(settings.trnsysBinaryPath)

    def debugConns(self):
        """
        Check each block items for error connections.
        Returns warning message if blockitem contains two input connections or two output connections
        """
        self.logger.info("trnsysObjs:", self.editor.trnsysObj)
        self.noErrorConns = True
        for o in self.editor.trnsysObj:
            self.logger.info(o)
            if (
                isinstance(o, BlockItem)
                and len(o.outputs) == 1
                and len(o.inputs) == 1
            ):
                self.logger.info("Checking block connections", o.displayName)
                objInput = o.inputs[0]
                objOutput = o.outputs[0]
                connToInputToPort = objInput.connectionList[0].toPort
                connToOutputToPort = objOutput.connectionList[0].toPort
                connToInputFromPort = objInput.connectionList[0].fromPort
                connToOutputFromPort = objOutput.connectionList[0].fromPort
                connName1 = objInput.connectionList[0].displayName
                connName2 = objOutput.connectionList[0].displayName
                objName = o.displayName

                if (
                    objInput == connToInputToPort
                    and objOutput == connToOutputToPort
                ):
                    msgBox = _qtw.QMessageBox()
                    msgBox.setText(
                        "both %s and %s are input ports into %s"
                        % (connName1, connName2, objName)
                    )
                    msgBox.exec_()
                    self.noErrorConns = False

                elif (
                    objInput == connToInputFromPort
                    and objOutput == connToOutputFromPort
                ):
                    msgBox = _qtw.QMessageBox()
                    msgBox.setText(
                        "both %s and %s are output ports from %s"
                        % (connName1, connName2, objName)
                    )
                    msgBox.exec_()
                    self.noErrorConns = False
        return self.noErrorConns

    def _createDiagramEditor(self, project: _prj.Project) -> _de.Editor:
        if isinstance(project, _prj.LoadProject):
            self.projectFolder = str(project.jsonFilePath.parent)
            return _de.Editor(
                self,
                str(project.jsonFilePath.parent),
                jsonPath=None,
                loadValue="load",
                logger=self.logger,
            )

        if isinstance(project, _prj.MigrateProject):
            self.projectFolder = str(project.newProjectFolderPath)
            return _de.Editor(
                self,
                str(project.newProjectFolderPath),
                str(project.oldJsonFilePath),
                loadValue="json",
                logger=self.logger,
            )

        if isinstance(project, _prj.CreateProject):
            self.projectFolder = str(project.jsonFilePath.parent)
            return _de.Editor(
                self,
                self.projectFolder,
                jsonPath=str(project.jsonFilePath),
                loadValue="new",
                logger=self.logger,
            )

        raise AssertionError(f"Unknown `project' type: {type(project)}")

    def _loggingCallback(self, logMessage: str) -> None:
        self.editor.loggingTextEdit.appendPlainText(logMessage)

    def updateRecentFileMenu(self, currentProject: _pl.Path):
        self.recentProjectsMenu.clear()
        maxLength = RecentProjectsHandler.getLengthOfLongestFileName()
        for recentProject in RecentProjectsHandler.recentProjects:
            if recentProject != currentProject:
                formattedFileName = recentProject.stem.ljust(maxLength)
                recentProjectAction = _qtw.QAction(
                    f"{formattedFileName} {recentProject}", self
                )
                recentProjectAction.setData(recentProject)
                self.recentProjectsMenu.addAction(recentProjectAction)
