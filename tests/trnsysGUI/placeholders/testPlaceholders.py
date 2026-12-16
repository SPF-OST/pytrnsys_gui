import logging as _log
import pathlib as _pl

import trnsysGUI.diagram.Editor as _de
import trnsysGUI.menus.projectMenu.exportPlaceholders as _eph

_DATA_DIR_ = _pl.Path(__file__).parent / "data"


class TestPlaceholders:
    def testPlaceholders(self, qtbot):
        actualDirPath = _DATA_DIR_ / "TRIHP_dualSource"
        expectedDirPath = _DATA_DIR_ / "expected"
        actualJsonFilePath = actualDirPath / "DdckPlaceHolderValues.json"
        expectedJsonFilePath = expectedDirPath / "DdckPlaceHolderValues.json"

        editor = self._createEditor(actualDirPath)
        qtbot.addWidget(editor)

        _eph.encodeDdckPlaceHolderValuesToJson(
            actualJsonFilePath,
            editor.trnsysObj,
            editor.hydraulicLoops,
        )

        actualJsonText = (
            actualJsonFilePath.read_text()
        )  # pylint: disable=bad-option-value,unspecified-encoding
        expectedJsonText = (
            expectedJsonFilePath.read_text()
        )  # pylint: disable=bad-option-value,unspecified-encoding

        assert actualJsonText == expectedJsonText

    @staticmethod
    def _createEditor(projectFolderPath):  # pylint: disable=duplicate-code
        logger = _log.Logger("root")
        editor = _de.Editor(
            parent=None,
            projectFolder=str(projectFolderPath),
            jsonPath=None,
            loadValue="load",
            logger=logger,
        )
        return editor
