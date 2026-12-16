"""Window to manage the fluids of a diagram: the built-in `water` and `brine`, fluids from the library
(fluidLibrary.py) and own fluids. The fluids are saved in the diagram and exported to hydraulic.ddck
(`F<name>Rho`, `F<name>Cp`, `F<name>Lambda`, `F<name>Mu`, ... see Export.exportFluids).
"""

from __future__ import annotations

import collections.abc as _cabc
import re as _re
import typing as _tp

import PyQt5.QtCore as _qtc
import PyQt5.QtWidgets as _qtw

from . import _serialization as _ser
from . import fluidLibrary as _lib
from . import model as _model

_VALID_NAME = _re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_NAME, _CP, _RHO, _LAMBDA, _MU, _USED, _DESCRIPTION = range(7)
_HEADERS = [
    "Name",
    "cp [J/(kg K)]",
    "rho [kg/m3]",
    "lambda [W/(m K)]",
    "mu [mPa s]",
    "Used by loops",
    "Description",
]
_MPAS_PER_PAS = 1000.0  # viscosity shown in mPa s (= cP), stored in Pa s


class FluidsDialog(_qtw.QDialog):
    def __init__(
        self,
        fluids: _model.Fluids,
        hydraulicLoops: _tp.Sequence[_model.HydraulicLoop],
        parent: _qtw.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Fluids of the diagram")
        self.resize(1050, 380)

        self._fluids = fluids
        self._hydraulicLoops = hydraulicLoops

        self._table = _createTable()
        for fluid in fluids.fluids:
            self._addRow(fluid)

        self._libraryComboBox = _createLibraryComboBox()
        buttonsLayout = self._createButtonsLayout()
        okCancelButtonBox = self._createOkCancelButtonBox()
        note = _createNote()

        layout = _qtw.QVBoxLayout(self)
        layout.addWidget(note)
        layout.addWidget(self._table)
        layout.addLayout(buttonsLayout)
        layout.addWidget(okCancelButtonBox)

        self._table.resizeColumnsToContents()

    def _createButtonsLayout(self) -> _qtw.QHBoxLayout:
        addFromLibraryButton = _qtw.QPushButton("Add from library")
        addFromLibraryButton.clicked.connect(self._addFromLibrary)
        newButton = _qtw.QPushButton("New fluid")
        newButton.clicked.connect(self._addNew)
        removeButton = _qtw.QPushButton("Remove")
        removeButton.clicked.connect(self._removeSelected)

        buttonsLayout = _qtw.QHBoxLayout()
        buttonsLayout.addWidget(self._libraryComboBox, 1)
        buttonsLayout.addWidget(addFromLibraryButton)
        buttonsLayout.addSpacing(20)
        buttonsLayout.addWidget(newButton)
        buttonsLayout.addWidget(removeButton)
        return buttonsLayout

    def _createOkCancelButtonBox(self) -> _qtw.QDialogButtonBox:
        okCancelButtonBox = _qtw.QDialogButtonBox(
            _qtw.QDialogButtonBox.Ok | _qtw.QDialogButtonBox.Cancel
        )
        okCancelButtonBox.accepted.connect(self.accept)
        okCancelButtonBox.rejected.connect(self.reject)
        return okCancelButtonBox

    def _getNamesOfLoopsUsing(self, fluidName: str) -> list[str]:
        return [
            loop.name.value
            for loop in self._hydraulicLoops
            if loop.fluid.name == fluidName
        ]

    def _addRow(self, fluid: _ser.Fluid, description: str = "") -> None:
        row = self._table.rowCount()
        self._table.insertRow(row)

        isBuiltIn = fluid.name in _lib.BUILT_IN_DESCRIPTIONS
        namesOfLoopsUsingFluid = self._getNamesOfLoopsUsing(fluid.name)
        description = _lib.BUILT_IN_DESCRIPTIONS.get(fluid.name, description)

        cells: list[tuple[str, bool]] = [
            (fluid.name, not isBuiltIn and not namesOfLoopsUsingFluid),
            (f"{fluid.specificHeatCapacityInJPerKgK:g}", True),
            (f"{fluid.densityInKgPerM3:g}", True),
            (f"{fluid.thermalConductivityInWPerMK:g}", True),
            (f"{fluid.dynamicViscosityInPaS * _MPAS_PER_PAS:g}", True),
            (", ".join(namesOfLoopsUsingFluid), False),
            (description, False),
        ]
        for column, (text, isEditable) in enumerate(cells):
            item = _qtw.QTableWidgetItem(text)
            if not isEditable:
                item.setFlags(item.flags() & ~_qtc.Qt.ItemIsEditable)
            self._table.setItem(row, column, item)

        self._table.resizeColumnToContents(_NAME)

    def _getCell(self, row: int, column: int) -> _qtw.QTableWidgetItem:
        item = self._table.item(row, column)
        assert item is not None
        return item

    def _getCellText(self, row: int, column: int) -> str:
        cell = self._getCell(row, column)
        return cell.text()

    def _getLowerCaseNames(self) -> set[str]:
        return {
            self._getCellText(r, _NAME).strip().lower()
            for r in range(self._table.rowCount())
        }

    def _addFromLibrary(self) -> None:
        libraryFluid = self._libraryComboBox.currentData()
        if libraryFluid.name.lower() in self._getLowerCaseNames():
            _qtw.QMessageBox.information(
                self,
                "Fluid exists",
                f"The diagram already has a fluid called `{libraryFluid.name}`.",
            )
            return

        fluid = _model.createFluid(libraryFluid)
        self._addRow(fluid, libraryFluid.description)

    def _addNew(self) -> None:
        lowerCaseNames = self._getLowerCaseNames()
        name = getUnusedDefaultName(lowerCaseNames)
        water = _lib.WATER
        newFluid = _ser.Fluid(
            name,
            specificHeatCapacityInJPerKgK=water.specificHeatCapacityInJPerKgK,
            densityInKgPerM3=water.densityInKgPerM3,
            thermalConductivityInWPerMK=water.thermalConductivityInWPerMK,
            dynamicViscosityInPaS=water.dynamicViscosityInPaS,
        )
        self._addRow(newFluid, "own fluid")

        lastRow = self._table.rowCount() - 1
        nameCell = self._getCell(lastRow, _NAME)
        self._table.editItem(nameCell)

    def _removeSelected(self) -> None:
        rows = sorted(
            {i.row() for i in self._table.selectedIndexes()}, reverse=True
        )
        for row in rows:
            name = self._getCellText(row, _NAME)
            if not self._isRemovable(name):
                _qtw.QMessageBox.information(
                    self,
                    "Fluid can't be removed",
                    f"`{name}` is built in or used by a hydraulic loop.",
                )
                continue
            self._table.removeRow(row)

    def _isRemovable(self, fluidName: str) -> bool:
        isBuiltIn = fluidName in _lib.BUILT_IN_DESCRIPTIONS
        isUsedByALoop = bool(self._getNamesOfLoopsUsing(fluidName))
        return not isBuiltIn and not isUsedByALoop

    @_tp.override
    def accept(self) -> None:
        fluidsOrProblem = self._readFluids()
        if isinstance(fluidsOrProblem, str):
            _qtw.QMessageBox.warning(self, "Invalid fluids", fluidsOrProblem)
            return

        self._fluids.fluids = sorted(fluidsOrProblem, key=lambda f: f.name)
        self._giveLoopsTheirFluidsNewValues()
        super().accept()

    def _giveLoopsTheirFluidsNewValues(self) -> None:
        """The loops keep their fluid by name."""
        for loop in self._hydraulicLoops:
            newFluid = self._fluids.getFluid(loop.fluid.name)
            assert newFluid
            loop.fluid = newFluid

    def _readFluids(self) -> list[_ser.Fluid] | str:
        fluids: list[_ser.Fluid] = []
        lowerCaseNames: set[str] = set()
        for row in range(self._table.rowCount()):
            name = self._getCellText(row, _NAME).strip()
            nameProblem = getProblemWithName(name, lowerCaseNames)
            if nameProblem:
                return nameProblem
            lowerCaseNames.add(name.lower())

            fluidOrProblem = parseFluid(
                name,
                self._getCellText(row, _CP),
                self._getCellText(row, _RHO),
                self._getCellText(row, _LAMBDA),
                self._getCellText(row, _MU),
            )
            if isinstance(fluidOrProblem, str):
                return fluidOrProblem
            fluids.append(fluidOrProblem)

        return fluids

    @classmethod
    def showDialog(
        cls,
        fluids: _model.Fluids,
        hydraulicLoops: _tp.Sequence[_model.HydraulicLoop],
        parent: _qtw.QWidget | None = None,
    ) -> bool:
        dialog = cls(fluids, hydraulicLoops, parent)
        dialogCode = dialog.exec()
        return dialogCode == _qtw.QDialog.Accepted


def _createTable() -> _qtw.QTableWidget:
    table = _qtw.QTableWidget(0, len(_HEADERS))
    table.setHorizontalHeaderLabels(_HEADERS)
    table.horizontalHeader().setStretchLastSection(True)
    table.verticalHeader().setVisible(False)
    return table


def _createLibraryComboBox() -> _qtw.QComboBox:
    libraryComboBox = _qtw.QComboBox()
    for libraryFluid in _lib.LIBRARY_FLUIDS:
        libraryComboBox.addItem(
            f"{libraryFluid.name} - {libraryFluid.description}",
            userData=libraryFluid,
        )
    return libraryComboBox


def _createNote() -> _qtw.QLabel:
    note = _qtw.QLabel(
        "Properties are constants (one value per fluid), exported to hydraulic.ddck as F<name>Rho, "
        "F<name>Cp (kJ/(kg K)), F<name>CpSI, F<name>Lambda, F<name>LambdaKJh, F<name>Mu (Pa s), "
        "F<name>MuKgmh.\nwater and brine are built in (their names can't be changed); a fluid used by a loop "
        "can't be removed or renamed."
    )
    note.setWordWrap(True)
    return note


def getUnusedDefaultName(lowerCaseNames: _cabc.Set[str]) -> str:
    suffix = 1
    while f"fluid{suffix}" in lowerCaseNames:
        suffix += 1
    return f"fluid{suffix}"


def getProblemWithName(
    name: str, lowerCaseNamesSoFar: _cabc.Set[str]
) -> str | None:
    if not _VALID_NAME.match(name):
        return f"`{name}`: a name must start with a letter and contain only letters, digits and `_`."

    if name.lower() in lowerCaseNamesSoFar:
        return f"The name `{name}` is used twice (names are case insensitive)."

    return None


def parseFluid(
    name: str,
    specificHeatCapacityText: str,
    densityText: str,
    thermalConductivityText: str,
    dynamicViscosityInMPaSText: str,
) -> _ser.Fluid | str:
    """The fluid of a row of the table, or what's wrong with its properties."""
    try:
        specificHeatCapacity = float(specificHeatCapacityText)
        density = float(densityText)
        thermalConductivity = float(thermalConductivityText)
        dynamicViscosity = float(dynamicViscosityInMPaSText) / _MPAS_PER_PAS
    except ValueError:
        return f"`{name}`: the properties must be numbers."

    properties = (
        specificHeatCapacity,
        density,
        thermalConductivity,
        dynamicViscosity,
    )
    if any(p <= 0 for p in properties):
        return f"`{name}`: the properties must be positive."

    return _ser.Fluid(
        name,
        specificHeatCapacityInJPerKgK=specificHeatCapacity,
        densityInKgPerM3=density,
        thermalConductivityInWPerMK=thermalConductivity,
        dynamicViscosityInPaS=dynamicViscosity,
    )
