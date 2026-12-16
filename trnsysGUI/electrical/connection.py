from __future__ import annotations

import collections.abc as _cabc
import math as _math
import re as _re
import typing as _tp

import PyQt5.QtCore as _qtc
import PyQt5.QtGui as _qtg
import PyQt5.QtWidgets as _qtw

import trnsysGUI.BlockItem as _bi
import trnsysGUI.electrical.model as _emodel
import trnsysGUI.electrical.terminals as _et

_STUB_LENGTH = 12
_POWER_TEXT_WITHOUT_RESULTS = "-- kW"
_MIN_SHOWN_POWER_IN_KW = 1e-4
_VALID_NAME = _re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")

_ARROW_TIP_BEYOND_MIDDLE = 5
_ARROW_LENGTH = 9
_ARROW_HALF_WIDTH = 4

TerminalsByReference = _cabc.Mapping[
    tuple[int, str], _et.ElectricalTerminalItem
]


class ElectricalConnection(
    _qtw.QGraphicsPathItem
):  # pylint: disable=too-many-instance-attributes
    """Electrical connection from an `out` terminal (`fromTerminal`) to an `in` terminal (`toTerminal`). Its power
    `Pel<Name>` [kW] is positive in the direction of the arrow, i.e. as seen by both terminals, and may be
    negative (e.g. a battery charging).
    """

    def __init__(
        self,
        name: str,
        fromTerminal: _et.ElectricalTerminalItem,
        toTerminal: _et.ElectricalTerminalItem,
    ) -> None:
        super().__init__()
        self.name = name
        self.fromTerminal = fromTerminal
        self.toTerminal = toTerminal

        self.setZValue(0.6)
        self.setFlag(self.ItemIsSelectable, True)
        pointingHandCursor = _qtg.QCursor(_qtc.Qt.PointingHandCursor)
        self.setCursor(pointingHandCursor)

        purpleBrush = _qtg.QBrush(_et.PURPLE)

        self.label = _qtw.QGraphicsSimpleTextItem(name, self)
        self.label.setBrush(purpleBrush)
        font = self.label.font()
        font.setPointSizeF(7)
        self.label.setFont(font)
        self.label.setVisible(False)

        self.powerLabel = _qtw.QGraphicsSimpleTextItem(
            _POWER_TEXT_WITHOUT_RESULTS, self
        )
        self.powerLabel.setBrush(purpleBrush)
        self.powerLabel.setFont(font)
        self.powerLabel.setVisible(False)
        # The power shown by the flow visualizer; None: normal drawing
        self._power: float | None = None
        self._powerWidth = 1.8

        self._arrow = _qtg.QPolygonF()
        self._reversedArrow = _qtg.QPolygonF()
        self._labelAnchor = (_qtc.QPointF(), True)

    @property
    def editor(self):
        return self.fromTerminal.editor

    @property
    def variableName(self) -> str:
        return getVariableName(self.name)

    def attach(self) -> None:
        self.fromTerminal.connections.append(self)
        self.toTerminal.connections.append(self)
        self.editor.electricalConnections.append(self)
        self.editor.diagramScene.addItem(self)
        self.updatePath()

    def delete(self) -> None:
        for terminal in (self.fromTerminal, self.toTerminal):
            if self in terminal.connections:
                terminal.connections.remove(self)
        if self in self.editor.electricalConnections:
            self.editor.electricalConnections.remove(self)
        if self.scene() is not None:
            self.scene().removeItem(self)

    def rename(self, newName: str) -> None:
        self.name = newName
        self.label.setText(newName)
        self._updateToolTip()

    def _updateToolTip(self) -> None:
        self.setToolTip(
            f"{self.name}: {self.fromTerminal.qualifiedName} -> {self.toTerminal.qualifiedName}\n"
            f"{self.variableName} [kW], positive in the direction of the arrow"
        )

    def updatePath(self) -> None:
        points = _route(self.fromTerminal, self.toTerminal)

        path = _createPath(points)
        self.setPath(path)

        self._arrow = getArrowAtLongestSegment(points)
        self._reversedArrow = getArrowAtLongestSegment(points[::-1])

        start, end = getLongestSegment(points)
        middle = (start + end) / 2
        self.label.setPos(middle + _qtc.QPointF(4, -12))
        isLongestSegmentHorizontal = _isHorizontal(end - start)
        self._labelAnchor = (middle, isLongestSegmentHorizontal)
        self._placePowerLabel()

        self._updateToolTip()

    def boundingRect(self) -> _qtc.QRectF:
        arrowRect = self._arrow.boundingRect()
        return (
            super().boundingRect().united(arrowRect).adjusted(-12, -12, 12, 12)
        )

    def shape(self) -> _qtg.QPainterPath:
        stroker = _qtg.QPainterPathStroker()
        stroker.setWidth(8)
        path = self.path()
        return stroker.createStroke(path)

    def setPower(self, power: float, width: float) -> None:
        """Show the power [kW] of a time step: line width from its magnitude, arrow in the direction
        the power actually flows (reversed if negative), no arrow and a dashed line without power.
        """
        self._power = power
        self._powerWidth = width
        self.powerLabel.setText(f"{abs(power):.2f} kW")
        self._placePowerLabel()
        self.update()

    def _placePowerLabel(self) -> None:
        """Next to the middle of the longest segment, clear of the (possibly thick) line."""
        middle, isHorizontal = self._labelAnchor
        textRect = self.powerLabel.boundingRect()
        clearance = self._powerWidth / 2 + 2
        if isHorizontal:
            offset = _qtc.QPointF(-textRect.width() / 2, clearance)
        else:
            offset = _qtc.QPointF(clearance, -textRect.height() / 2)
        self.powerLabel.setPos(middle + offset)

    def clearPower(self) -> None:
        self._power = None
        self.powerLabel.setText(_POWER_TEXT_WITHOUT_RESULTS)
        self.powerLabel.setVisible(False)
        self._placePowerLabel()
        self.update()

    def paint(
        self, painter, option, widget=None
    ):  # pylint: disable=unused-argument
        painter.setRenderHint(_qtg.QPainter.Antialiasing)
        linePen, arrow = self._getLinePenAndArrow()

        painter.setPen(linePen)
        painter.setBrush(_qtc.Qt.NoBrush)
        path = self.path()
        painter.drawPath(path)

        arrowPen = _qtg.QPen(_et.PURPLE, 1)
        arrowBrush = _qtg.QBrush(_et.PURPLE)
        painter.setPen(arrowPen)
        painter.setBrush(arrowBrush)
        painter.drawPolygon(arrow)

    def _getLinePenAndArrow(self) -> tuple[_qtg.QPen, _qtg.QPolygonF]:
        width = 3.0 if self.isSelected() else 1.8
        pen = _qtg.QPen(_et.PURPLE, width)

        if self._power is None:
            return pen, self._arrow

        pen.setWidthF(self._powerWidth)
        if abs(self._power) < _MIN_SHOWN_POWER_IN_KW:
            pen.setStyle(_qtc.Qt.DashLine)
            arrow = _qtg.QPolygonF()
        elif self._power < 0:
            arrow = self._reversedArrow
        else:
            arrow = self._arrow

        scaleFactor = max(1.0, self._powerWidth / 3)
        scaledArrow = scaledAboutCenter(arrow, scaleFactor)

        return pen, scaledArrow

    def mouseDoubleClickEvent(self, event):  # pylint: disable=unused-argument
        self.askForNewName()

    def contextMenuEvent(self, event):
        # same entries as the context menu of the pipes
        menu = _qtw.QMenu()
        menu.addAction("Rename...").triggered.connect(self.askForNewName)
        menu.addAction("Delete this connection").triggered.connect(self.delete)
        menu.addAction("Toggle name").triggered.connect(self.toggleName)
        menu.addAction("Toggle electric power").triggered.connect(
            self.togglePower
        )
        position = event.screenPos()
        menu.exec_(position)

    def toggleName(self) -> None:
        isVisible = self.label.isVisible()
        self.label.setVisible(not isVisible)

    def togglePower(self) -> None:
        """Show or hide the power of the time step shown by the flow visualizer ("-- kW" without results)."""
        isVisible = self.powerLabel.isVisible()
        self.powerLabel.setVisible(not isVisible)

    def askForNewName(self) -> None:
        newName, isAccepted = _qtw.QInputDialog.getText(
            self.editor,
            "Rename electrical connection",
            "Name:",
            text=self.name,
        )
        if not isAccepted or newName == self.name:
            return

        problem = getProblemWithName(
            newName, self.editor.electricalConnections
        )
        if problem:
            _qtw.QMessageBox.warning(None, "Invalid name", problem)
            return

        self.rename(newName)

    def toDict(self) -> dict[str, _tp.Any]:
        terminal1 = _createTerminalReference(self.fromTerminal)
        terminal2 = _createTerminalReference(self.toTerminal)
        model = _emodel.ElectricalConnectionModel(
            self.name, terminal1, terminal2
        )
        return model.to_dict()


def getVariableName(connectionName: str) -> str:
    return f"Pel{connectionName[0].upper()}{connectionName[1:]}"


def getProblemWithName(
    name: str, connections: _cabc.Sequence[ElectricalConnection]
) -> str | None:
    if not _VALID_NAME.match(name):
        return "The name must start with a letter and contain only letters, digits and `_`."
    if any(c.name == name for c in connections):
        return f"There is already an electrical connection called `{name}`."
    return None


class OrientationError(ValueError):
    pass


def orient(
    terminal1: _et.ElectricalTerminalItem,
    terminal2: _et.ElectricalTerminalItem,
) -> tuple[_et.ElectricalTerminalItem, _et.ElectricalTerminalItem]:
    """Return the `out` terminal and the `in` terminal of a connection, in that order."""
    if terminal1.direction == "out" and terminal2.direction == "in":
        return terminal1, terminal2

    if terminal1.direction == "in" and terminal2.direction == "out":
        return terminal2, terminal1

    raise OrientationError(
        f"{terminal1.qualifiedName} and {terminal2.qualifiedName} are both `{terminal1.direction}` terminals: "
        "an electrical connection runs from an `out` terminal to an `in` terminal."
    )


def connect(
    terminal1: _et.ElectricalTerminalItem,
    terminal2: _et.ElectricalTerminalItem,
) -> ElectricalConnection | None:
    """Connect two terminals. The arrow points from the terminal that delivers power (`out`) to the one that
    receives it (`in`).
    """
    if terminal1.blockItem is terminal2.blockItem:
        return None

    # one connection per terminal, so that `@pel(T)` names exactly one variable
    occupiedTerminalNames = [
        t.qualifiedName for t in (terminal1, terminal2) if t.connections
    ]
    if occupiedTerminalNames:
        _informAboutOccupiedTerminals(occupiedTerminalNames)
        return None

    try:
        fromTerminal, toTerminal = orient(terminal1, terminal2)
    except OrientationError as error:
        _qtw.QMessageBox.information(None, "Cannot connect", str(error))
        return None

    editor = terminal1.editor
    name = _getUniqueDefaultName(
        fromTerminal, toTerminal, editor.electricalConnections
    )

    connection = ElectricalConnection(name, fromTerminal, toTerminal)
    connection.attach()
    return connection


def _informAboutOccupiedTerminals(
    occupiedTerminalNames: _cabc.Sequence[str],
) -> None:
    _qtw.QMessageBox.information(
        None,
        "Terminal already connected",
        f"{' and '.join(occupiedTerminalNames)} already has an electrical connection. "
        "Each terminal takes one connection: use a node (ElNode) to join several.",
    )


def _getUniqueDefaultName(
    fromTerminal: _et.ElectricalTerminalItem,
    toTerminal: _et.ElectricalTerminalItem,
    connections: _cabc.Sequence[ElectricalConnection],
) -> str:
    joinedDisplayNames = f"{fromTerminal.blockItem.displayName}_{toTerminal.blockItem.displayName}"
    # \W alone would keep non-ASCII letters, e.g. "Wärme" stays "Wärme"
    # instead of "Wrme", but TRNSYS names are ASCII (_VALID_NAME).
    baseName = _re.sub(r"\W", "", joinedDisplayNames, flags=_re.ASCII)

    existingNames = {c.name for c in connections}
    name = baseName
    suffix = 2
    while name in existingNames:
        name = f"{baseName}_{suffix}"
        suffix += 1
    return name


def _createTerminalReference(
    terminal: _et.ElectricalTerminalItem,
) -> _emodel.TerminalReference:
    return _emodel.TerminalReference(
        terminal.blockItem.trnsysId, terminal.name
    )


def decodeConnections(
    editor, serializedConnections: _cabc.Sequence[dict[str, _tp.Any]]
) -> None:
    """Connections that can't be restored are left out and reported in one warning."""
    terminalsByReference = _getTerminalsByReference(editor)

    problems: list[str] = []
    for serializedConnection in serializedConnections:
        model = _emodel.ElectricalConnectionModel.from_dict(
            serializedConnection
        )

        try:
            connection = _createConnection(model, terminalsByReference)
        except (_MissingTerminalError, OrientationError) as error:
            problems.append(f"{model.name}: {error}")
            continue

        connection.attach()

    if problems:
        _reportConnectionsNotLoaded(problems)


class _MissingTerminalError(ValueError):
    pass


def _getTerminalsByReference(
    editor,
) -> dict[tuple[int, str], _et.ElectricalTerminalItem]:
    return {
        (blockItem.trnsysId, terminal.name): terminal
        for blockItem in editor.trnsysObj
        if isinstance(blockItem, _bi.BlockItem)
        for terminal in _et.getTerminals(blockItem)
    }


def _createConnection(
    model: _emodel.ElectricalConnectionModel,
    terminalsByReference: TerminalsByReference,
) -> ElectricalConnection:
    terminal1 = _getTerminal(model.terminal1, terminalsByReference)
    terminal2 = _getTerminal(model.terminal2, terminalsByReference)

    fromTerminal, toTerminal = orient(terminal1, terminal2)

    return ElectricalConnection(model.name, fromTerminal, toTerminal)


def _getTerminal(
    reference: _emodel.TerminalReference,
    terminalsByReference: TerminalsByReference,
) -> _et.ElectricalTerminalItem:
    terminal = terminalsByReference.get(
        (reference.blockId, reference.terminal)
    )
    if not terminal:
        raise _MissingTerminalError(
            f"the component with ID {reference.blockId} has no electrical terminal `{reference.terminal}`."
        )
    return terminal


def _reportConnectionsNotLoaded(problems: _cabc.Sequence[str]) -> None:
    message = (
        "The following electrical connections could not be restored and were left out:\n\n"
        + "\n".join(problems)
    )
    _qtw.QMessageBox.warning(None, "Electrical connections left out", message)


def deleteAll(editor) -> None:
    for connection in list(editor.electricalConnections):
        connection.delete()


def _route(
    fromTerminal: _et.ElectricalTerminalItem,
    toTerminal: _et.ElectricalTerminalItem,
) -> list[_qtc.QPointF]:
    """Orthogonal route: a short stub out of each terminal, joined by one or two elbows."""
    start, end = fromTerminal.scenePos(), toTerminal.scenePos()
    startNormal, endNormal = (
        fromTerminal.getOutwardNormal(),
        toTerminal.getOutwardNormal(),
    )
    startStubEnd = start + startNormal * _STUB_LENGTH
    endStubEnd = end + endNormal * _STUB_LENGTH

    isStartHorizontal = abs(startNormal.x()) > abs(startNormal.y())
    isEndHorizontal = abs(endNormal.x()) > abs(endNormal.y())

    elbows = getElbows(
        startStubEnd, isStartHorizontal, endStubEnd, isEndHorizontal
    )

    points = [start, startStubEnd, *elbows, endStubEnd, end]
    return withoutRepeatedPoints(points)


def getElbows(
    startStubEnd: _qtc.QPointF,
    isStartHorizontal: bool,
    endStubEnd: _qtc.QPointF,
    isEndHorizontal: bool,
) -> list[_qtc.QPointF]:
    """The corners that join the ends of the two stubs with horizontal and vertical lines."""
    if isStartHorizontal and isEndHorizontal:
        middleX = (startStubEnd.x() + endStubEnd.x()) / 2
        return [
            _qtc.QPointF(middleX, startStubEnd.y()),
            _qtc.QPointF(middleX, endStubEnd.y()),
        ]

    if not isStartHorizontal and not isEndHorizontal:
        middleY = (startStubEnd.y() + endStubEnd.y()) / 2
        return [
            _qtc.QPointF(startStubEnd.x(), middleY),
            _qtc.QPointF(endStubEnd.x(), middleY),
        ]

    if isStartHorizontal:
        return [_qtc.QPointF(endStubEnd.x(), startStubEnd.y())]

    return [_qtc.QPointF(startStubEnd.x(), endStubEnd.y())]


def withoutRepeatedPoints(points: list[_qtc.QPointF]) -> list[_qtc.QPointF]:
    result = [points[0]]
    for point in points[1:]:
        if _length(point - result[-1]) > 1e-6:
            result.append(point)
    return result if len(result) > 1 else points[:2]


def _createPath(points: _cabc.Sequence[_qtc.QPointF]) -> _qtg.QPainterPath:
    path = _qtg.QPainterPath(points[0])
    for point in points[1:]:
        path.lineTo(point)
    return path


def _isHorizontal(vector: _qtc.QPointF) -> bool:
    return abs(vector.x()) >= abs(vector.y())


def _length(vector: _qtc.QPointF) -> float:
    return _math.hypot(vector.x(), vector.y())


def scaledAboutCenter(
    polygon: _qtg.QPolygonF, factor: float
) -> _qtg.QPolygonF:
    if polygon.isEmpty():
        return polygon
    center = polygon.boundingRect().center()
    transform = (
        _qtg.QTransform()
        .translate(center.x(), center.y())
        .scale(factor, factor)
        .translate(-center.x(), -center.y())
    )
    return transform.map(polygon)


def getLongestSegment(
    points: _cabc.Sequence[_qtc.QPointF],
) -> tuple[_qtc.QPointF, _qtc.QPointF]:
    """The first of the longest segments between consecutive points."""
    segments = zip(points, points[1:])
    return max(segments, key=lambda s: _length(s[1] - s[0]))


def getArrowAtLongestSegment(points: list[_qtc.QPointF]) -> _qtg.QPolygonF:
    start, end = getLongestSegment(points)
    length = _length(end - start)
    if length < 1e-6:
        return _qtg.QPolygonF()

    direction = (end - start) / length
    normal = _qtc.QPointF(-direction.y(), direction.x())
    tip = (start + end) / 2 + direction * _ARROW_TIP_BEYOND_MIDDLE
    base = tip - direction * _ARROW_LENGTH
    return _qtg.QPolygonF(
        [
            tip,
            base + normal * _ARROW_HALF_WIDTH,
            base - normal * _ARROW_HALF_WIDTH,
        ]
    )
