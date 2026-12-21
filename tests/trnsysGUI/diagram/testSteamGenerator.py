import logging as _log
import unittest.mock as _mock

import PyQt5.QtWidgets as _qtw

import trnsysGUI.blockItems.getBlockItem as _gbi
import trnsysGUI.images as _img
import trnsysGUI.names.manager as _nman
import trnsysGUI.placeHolderNames as _phn
from trnsysGUI.SteamGenerator import SteamGenerator


class _NoDdckDirFileOrDirNames(_nman.AbstractDdckDirFileOrDirNamesProvider):
    def hasFileOrDirName(self, name: str) -> bool:
        return False


def _createSteamGenerator(
    tmp_path, qtbot  # pylint: disable=invalid-name  # NOSONAR
):  # untyped: the editor is a mock
    mainWindow = _qtw.QMainWindow()
    qtbot.addWidget(mainWindow)

    editorMock = _qtw.QWidget(parent=mainWindow)
    editorMock.logger = _log.getLogger("root")
    editorMock.trnsysObj = []
    editorMock.connectionList = []
    editorMock.projectFolder = str(tmp_path)
    editorMock.idGen = _mock.Mock(
        name="idGen", spec_set=["getID", "getTrnsysID", "getStorageType"]
    )
    editorMock.idGen.getID = lambda: 7701
    editorMock.idGen.getTrnsysID = lambda: 7702
    editorMock.moveDirectPorts = True
    editorMock.snapGrid = False
    editorMock.alignMode = False
    editorMock.diagramScene = _qtw.QGraphicsScene(parent=editorMock)
    mainWindow.setCentralWidget(editorMock)

    namesManager = _nman.NamesManager([], _NoDdckDirFileOrDirNames())
    blockItem = _gbi.createBlockItem(
        "SteamGenerator", editorMock, namesManager
    )
    assert isinstance(blockItem, SteamGenerator)
    return blockItem


def testSteamGeneratorIsNamedSgAndHasRolePortNames(
    tmp_path, qtbot  # pylint: disable=invalid-name  # NOSONAR
) -> None:
    steamGenerator = _createSteamGenerator(tmp_path, qtbot)

    assert steamGenerator.displayName == "SG"

    internalPiping = steamGenerator.getInternalPiping()
    qualifiedPortNames = [
        _phn.getQualifiedPortName(pipe.name, portItem.name)
        for pipe in internalPiping.nodes
        for portItem in pipe.getPortItems()
    ]
    assert qualifiedPortNames == ["HotIn", "HotOut", "SteamIn", "SteamOut"]


def testSteamGeneratorPortsAreAtTheNozzlesOfTheIcon(
    tmp_path, qtbot  # pylint: disable=invalid-name  # NOSONAR
) -> None:
    steamGenerator = _createSteamGenerator(tmp_path, qtbot)

    hotIn, steamIn = steamGenerator.inputs
    hotOut, steamOut = steamGenerator.outputs

    positions = [
        (port.pos().x(), port.pos().y())
        for port in [hotIn, hotOut, steamIn, steamOut]
    ]
    assert positions == [(0, 46), (0, 66), (120, 62), (70, 0)]


def testSteamGeneratorIconHasTheSizeOfTheBlock(
    qtbot,  # pylint: disable=unused-argument  # a QApplication is needed
) -> None:
    viewBox = _img.STEAM_GENERATOR_SVG.renderer.viewBoxF()

    assert (viewBox.width(), viewBox.height()) == (120, 80)
