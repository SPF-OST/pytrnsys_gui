from __future__ import annotations

import collections.abc as _cabc
import typing as _tp

import PyQt5.QtCore as _qtc
import PyQt5.QtGui as _qtg
import PyQt5.QtWidgets as _qtw

import trnsysGUI.components.plugin.specification.model as _smodel

if _tp.TYPE_CHECKING:
    import trnsysGUI.BlockItem as _bi
    import trnsysGUI.electrical.connection as _econn

# purple of the electrical badges and lines in the component symbols (#6A1B9A)
PURPLE = _qtg.QColor(106, 27, 154)

TerminalSpec = _smodel.ElectricalTerminal

# Terminals of the built-in components (plugin components define them in their `spec.yaml`, under
# `electrical-terminals`). Positions are in the coordinates of the component, i.e. on its edge.
_BUILT_IN_TERMINALS: _cabc.Mapping[str, _cabc.Sequence[TerminalSpec]] = {
    "HP": [TerminalSpec(name="El", position=(80, 120), direction="in")],
    "HPTwoHx": [TerminalSpec(name="El", position=(80, 120), direction="in")],
    "HPDoubleDual": [
        TerminalSpec(name="El", position=(80, 120), direction="in")
    ],
    "HPDual": [TerminalSpec(name="El", position=(80, 120), direction="in")],
    "AirSourceHP": [
        TerminalSpec(name="El", position=(80, 120), direction="in")
    ],
    "PV": [TerminalSpec(name="El", position=(80, 100), direction="out")],
    "powerBlock": [
        TerminalSpec(name="El", position=(180, 160), direction="out")
    ],
}

_SEARCH_RADIUS_FOR_TARGET_TERMINAL = 5


def getTerminalSpecs(blockItem: _bi.BlockItem) -> _cabc.Sequence[TerminalSpec]:
    pluginSpecs = getattr(blockItem, "electricalTerminalSpecs", None)
    if pluginSpecs:
        return pluginSpecs
    return _BUILT_IN_TERMINALS.get(blockItem.name, ())


def addTerminals(blockItem: _bi.BlockItem) -> None:
    blockItem.electricalTerminals = [  # type: ignore[attr-defined]
        ElectricalTerminalItem(spec, blockItem)
        for spec in getTerminalSpecs(blockItem)
    ]


def getTerminals(
    blockItem: _qtw.QGraphicsItem,
) -> list[ElectricalTerminalItem]:
    return getattr(blockItem, "electricalTerminals", [])


def getOutwardNormalOfNearestEdge(
    x: float, y: float, width: float, height: float
) -> tuple[int, int]:
    """The unit vector pointing out of the edge of a `width` x `height` rectangle nearest to (x, y)."""
    distancesAndNormals = [
        (x, (-1, 0)),
        (width - x, (1, 0)),
        (y, (0, -1)),
        (height - y, (0, 1)),
    ]
    _, normal = min(distancesAndNormals, key=lambda dn: dn[0])
    return normal


def _getSignConvention(direction: _smodel.ElectricalTerminalDirection) -> str:
    match direction:
        case "in":
            return "power received is positive"
        case "out":
            return "power delivered is positive"
        case _:
            _tp.assert_never(direction)


class ElectricalTerminalItem(_qtw.QGraphicsEllipseItem):
    """Purple empty dot on the edge of a component. Drag from one terminal to another to connect them."""

    RADIUS = 3.5

    def __init__(self, spec: TerminalSpec, blockItem: _bi.BlockItem) -> None:
        radius = self.RADIUS
        super().__init__(-radius, -radius, 2 * radius, 2 * radius, blockItem)

        self.name = spec.name
        self.direction = spec.direction
        self.blockItem = blockItem
        self.connections: list[_econn.ElectricalConnection] = []

        self.setPos(*spec.position)
        pen = _qtg.QPen(PURPLE, 1.3)
        self.setPen(pen)
        self._setBrushColor(_qtc.Qt.white)
        self.setFlag(self.ItemSendsScenePositionChanges, True)
        self.setAcceptHoverEvents(True)
        crossCursor = _qtg.QCursor(_qtc.Qt.CrossCursor)
        self.setCursor(crossCursor)
        self._updateToolTip()

        self._dragLine: _qtw.QGraphicsLineItem | None = None

    @property
    def editor(self):
        return self.blockItem.editor

    @property
    def qualifiedName(self) -> str:
        return f"{self.blockItem.displayName}.{self.name}"

    def _setBrushColor(self, color: _qtg.QColor | _qtc.Qt.GlobalColor) -> None:
        brush = _qtg.QBrush(color)
        self.setBrush(brush)

    def _updateToolTip(self) -> None:
        signConvention = _getSignConvention(self.direction)
        self.setToolTip(f"Electrical terminal {self.name} ({signConvention})")

    def getOutwardNormal(self) -> _qtc.QPointF:
        """Unit vector in scene coordinates pointing away from the component."""
        x, y = self.pos().x(), self.pos().y()
        nx, ny = getOutwardNormalOfNearestEdge(
            x, y, self.blockItem.w, self.blockItem.h
        )

        position = _qtc.QPointF(x, y)
        positionMovedOutward = _qtc.QPointF(x + nx, y + ny)
        start = self.blockItem.mapToScene(position)
        end = self.blockItem.mapToScene(positionMovedOutward)
        return end - start

    def itemChange(self, change, value):
        hasMoved = change == self.ItemScenePositionHasChanged
        isBeingRemovedFromScene = (
            change == self.ItemSceneChange and value is None
        )
        if hasMoved:
            self._updateConnectionPaths()
        elif isBeingRemovedFromScene:
            self._deleteConnections()
        return super().itemChange(change, value)

    def _updateConnectionPaths(self) -> None:
        for connection in self.connections:
            connection.updatePath()

    def _deleteConnections(self) -> None:
        for connection in list(self.connections):
            connection.delete()

    def hoverEnterEvent(self, event):
        highlightColor = PURPLE.lighter(170)
        self._setBrushColor(highlightColor)
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        self._setBrushColor(_qtc.Qt.white)
        super().hoverLeaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() != _qtc.Qt.LeftButton or self.editor.isFrozen:
            event.ignore()
            return

        start = self.scenePos()
        line = _qtc.QLineF(start, start)
        self._dragLine = _qtw.QGraphicsLineItem(line)
        pen = _qtg.QPen(PURPLE, 2, _qtc.Qt.DashLine)
        self._dragLine.setPen(pen)
        self.scene().addItem(self._dragLine)
        event.accept()

    def mouseMoveEvent(self, event):
        if self._dragLine:
            start = self.scenePos()
            end = event.scenePos()
            line = _qtc.QLineF(start, end)
            self._dragLine.setLine(line)

    def mouseReleaseEvent(self, event):
        if not self._dragLine:
            return

        self.scene().removeItem(self._dragLine)
        self._dragLine = None

        releasePosition = event.scenePos()
        target = self._findTerminalAt(releasePosition)
        if target:
            import trnsysGUI.electrical.connection as _econn  # pylint: disable=import-outside-toplevel

            _econn.connect(self, target)

    def _findTerminalAt(
        self, scenePos: _qtc.QPointF
    ) -> ElectricalTerminalItem | None:
        radius = _SEARCH_RADIUS_FOR_TARGET_TERMINAL
        topLeft = scenePos - _qtc.QPointF(radius, radius)
        size = _qtc.QSizeF(2 * radius, 2 * radius)
        searchRect = _qtc.QRectF(topLeft, size)
        for item in self.scene().items(searchRect):
            if (
                isinstance(item, ElectricalTerminalItem)
                and item.blockItem is not self.blockItem
            ):
                return item
        return None
