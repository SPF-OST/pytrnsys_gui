"""Bridges where pipes cross without being connected.

A horizontal pipe that crosses a vertical pipe in the middle of both (not at a tee, a corner or a
port) is drawn with a small arc jumping over the vertical pipe, so a crossing can't be mistaken for
a junction. The bridges are an extra drawing layer on top of the pipes: the pipes themselves and
the saved diagram are not changed. They are recomputed shortly after anything in the diagram changes.
"""

from __future__ import annotations

import typing as _tp

import PyQt5.QtCore as _qtc
import PyQt5.QtGui as _qtg
import PyQt5.QtWidgets as _qtw

if _tp.TYPE_CHECKING:
    import trnsysGUI.connection.connectionBase as _cb
    import trnsysGUI.diagram.Editor as _ed

_BRIDGE_RADIUS = 6.0
_MIN_DISTANCE_FROM_LINE_END = _BRIDGE_RADIUS + 2.0
_RECOMPUTE_DELAY_IN_MS = 150
_QT_ANGLE_UNITS_PER_DEGREE = 16


class Line(_tp.NamedTuple):
    owner: _qtw.QGraphicsItem  # the pipe (or tee piece) the line belongs to
    start: _qtc.QPointF
    end: _qtc.QPointF
    pen: _qtg.QPen
    # how far from its ends a crossing must be; tee legs are short, so crossings close to a port count
    minDistanceFromEnd: float = _MIN_DISTANCE_FROM_LINE_END


class Crossing(_tp.NamedTuple):
    point: _qtc.QPointF
    hopPen: _qtg.QPen  # pipe that jumps (bridge)
    otherPen: _qtg.QPen  # pipe that passes underneath, or ends there
    isHopHorizontal: bool
    # None: the other pipe passes through; -1 / +1: it only comes from that side and ends here
    otherSide: _tp.Optional[int]


class PipeCrossingsOverlay(_qtw.QGraphicsItem):
    def __init__(self, editor: _ed.Editor) -> None:  # type: ignore[name-defined]
        super().__init__()
        self._editor = editor
        self._crossings: list[Crossing] = []
        self._signature: tuple = ()
        self._isEnabled = True
        self.setZValue(0.5)  # above the pipes, below the components
        self.setAcceptedMouseButtons(_qtc.Qt.NoButton)
        self.setAcceptHoverEvents(False)

        self._timer = _qtc.QTimer()
        self._timer.setSingleShot(True)
        self._timer.setInterval(_RECOMPUTE_DELAY_IN_MS)
        self._timer.timeout.connect(self.recompute)

    def setBridgesEnabled(self, isEnabled: bool) -> None:
        self._isEnabled = isEnabled
        self.recompute()

    def scheduleRecompute(self, *_) -> None:
        self._timer.start()

    def recompute(self) -> None:
        crossings = _findCrossings(self._editor) if self._isEnabled else []

        # Repainting although nothing changed would trigger another
        # recomputation, and so on without end.
        signature = _getSignature(crossings)
        if signature == self._signature:
            return

        self.prepareGeometryChange()
        self._crossings = crossings
        self._signature = signature
        self.update()

    def boundingRect(self) -> _qtc.QRectF:
        rect = _qtc.QRectF()
        margin = _BRIDGE_RADIUS + 6
        for crossing in self._crossings:
            p = crossing.point
            crossingRect = _qtc.QRectF(
                p.x() - margin, p.y() - margin, 2 * margin, 2 * margin
            )
            rect = rect.united(crossingRect)
        return rect

    def paint(self, painter: _qtg.QPainter, _option, _widget=None) -> None:
        background = _getBackgroundColor(self.scene())
        painter.setRenderHint(_qtg.QPainter.Antialiasing)
        for crossing in self._crossings:
            gapThickness = max(crossing.hopPen.widthF(), 1.0) + 2
            _paintGap(painter, crossing, gapThickness, background)
            _paintOtherPipe(painter, crossing, gapThickness)
            _paintBridge(painter, crossing)


def _getSignature(crossings: list[Crossing]) -> tuple:
    return tuple(
        (
            round(c.point.x(), 1),
            round(c.point.y(), 1),
            c.hopPen.color().name(),
            c.hopPen.widthF(),
            c.otherPen.color().name(),
            c.otherPen.widthF(),
            c.isHopHorizontal,
            c.otherSide,
        )
        for c in crossings
    )


def _paintGap(
    painter: _qtg.QPainter,
    crossing: Crossing,
    gapThickness: float,
    background: _qtg.QColor,
) -> None:
    """The gap in the jumping pipe."""
    p, r = crossing.point, _BRIDGE_RADIUS
    if crossing.isHopHorizontal:
        gap = _qtc.QRectF(
            p.x() - r, p.y() - gapThickness / 2, 2 * r, gapThickness
        )
    else:
        gap = _qtc.QRectF(
            p.x() - gapThickness / 2, p.y() - r, gapThickness, 2 * r
        )
    painter.fillRect(gap, background)


def _paintOtherPipe(
    painter: _qtg.QPainter, crossing: Crossing, gapThickness: float
) -> None:
    """The other pipe underneath: through the gap, or only up to its end."""
    p = crossing.point
    otherWidth = max(crossing.otherPen.widthF(), 1.0)
    reachIntoGap = gapThickness / 2 + otherWidth / 2
    otherPen = _qtg.QPen(crossing.otherPen)
    otherPen.setStyle(_qtc.Qt.SolidLine)
    painter.setPen(otherPen)

    low = -reachIntoGap if crossing.otherSide in (None, -1) else 0.0
    high = reachIntoGap if crossing.otherSide in (None, 1) else 0.0
    isOtherPipeVertical = crossing.isHopHorizontal
    if isOtherPipeVertical:
        start = _qtc.QPointF(p.x(), p.y() + low)
        end = _qtc.QPointF(p.x(), p.y() + high)
    else:
        start = _qtc.QPointF(p.x() + low, p.y())
        end = _qtc.QPointF(p.x() + high, p.y())
    painter.drawLine(start, end)


def _paintBridge(painter: _qtg.QPainter, crossing: Crossing) -> None:
    """The bridge: upper half circle for horizontal pipes, right half circle for vertical ones."""
    p, r = crossing.point, _BRIDGE_RADIUS
    hopPen = _qtg.QPen(crossing.hopPen)
    hopPen.setStyle(_qtc.Qt.SolidLine)
    hopPen.setCapStyle(_qtc.Qt.FlatCap)
    painter.setPen(hopPen)
    arcRect = _qtc.QRectF(p.x() - r, p.y() - r, 2 * r, 2 * r)
    startAngleInDegrees = 0 if crossing.isHopHorizontal else -90
    painter.drawArc(
        arcRect,
        startAngleInDegrees * _QT_ANGLE_UNITS_PER_DEGREE,
        180 * _QT_ANGLE_UNITS_PER_DEGREE,
    )


def _getBackgroundColor(
    scene: _tp.Optional[_qtw.QGraphicsScene],
) -> _qtg.QColor:
    if scene is not None:
        brush = scene.backgroundBrush()
        if brush.style() == _qtc.Qt.SolidPattern:
            return brush.color()
    return _qtg.QColor(_qtc.Qt.white)


def _getPipeLines(editor: _ed.Editor) -> list[Line]:  # type: ignore[name-defined]
    """Straight runs of all pipes. Consecutive pieces of the same pipe that continue in the same
    direction (a corner point on a straight line) are merged, so that a crossing exactly at such a
    point is still found."""
    lines = []
    for connection in editor.connectionList:
        piecesPerDrawnLine = _getPiecesPerDrawnLine(connection)
        for pieces in piecesPerDrawnLine.values():
            mergedPieces = mergeStraightContinuations(pieces)
            lines.extend(mergedPieces)

    teePieceLines = _getTeePieceLines(editor)
    lines.extend(teePieceLines)

    return lines


def _getPiecesPerDrawnLine(
    connection: _cb.ConnectionBase,
) -> dict[int, list[Line]]:
    """One list per drawn line of the pipe: 1 for single pipes, 2 (cold/hot) for double pipes."""
    piecesPerDrawnLine: dict[int, list[Line]] = {}
    for segment in connection.segments:
        if not segment.isVisible():
            continue

        lineItems = _getVisibleLineItems(segment)
        for index, lineItem in enumerate(lineItems):
            line = lineItem.line()
            if line.isNull():
                continue

            start = lineItem.mapToScene(line.p1())
            end = lineItem.mapToScene(line.p2())
            piece = Line(connection, start, end, lineItem.pen())
            pieces = piecesPerDrawnLine.setdefault(index, [])
            pieces.append(piece)

    return piecesPerDrawnLine


def _getVisibleLineItems(
    segment: _qtw.QGraphicsItem,
) -> list[_qtw.QGraphicsLineItem]:
    return [
        child
        for child in segment.childItems()
        if isinstance(child, _qtw.QGraphicsLineItem) and child.isVisible()
    ]


_TEE_PEN_WIDTH = 4.0
_TEE_MIN_DISTANCE_FROM_END = 2.0


def _getTeePieceLines(editor: _ed.Editor) -> list[Line]:  # type: ignore[name-defined]
    """The legs of the tee pieces, so that a pipe running over a tee it is not connected to is
    bridged as well (it would look like a junction with four pipes)."""
    lines = []
    for item in editor.trnsysObj:
        if "TeePiece" not in type(item).__name__:
            continue
        ports = [*getattr(item, "inputs", []), *getattr(item, "outputs", [])]
        points = [port.scenePos() for port in ports]
        if len(points) != 3:
            continue
        legEnds = getTeeLegEnds(points)
        if not legEnds:
            continue

        pen = _qtg.QPen(_qtc.Qt.black, _TEE_PEN_WIDTH)
        for start, end in legEnds:
            line = Line(item, start, end, pen, _TEE_MIN_DISTANCE_FROM_END)
            lines.append(line)

    return lines


TeeLegEnds = tuple[
    tuple[_qtc.QPointF, _qtc.QPointF], tuple[_qtc.QPointF, _qtc.QPointF]
]


def getTeeLegEnds(
    portPoints: list[_qtc.QPointF],
) -> _tp.Optional[TeeLegEnds]:
    """The straight-through leg between the two ports in line, and the branch from its center to the
    third port; None if no two ports are in line."""
    for i in range(3):
        for j in range(i + 1, 3):
            a, b = portPoints[i], portPoints[j]
            if abs(a.x() - b.x()) < 0.5 or abs(a.y() - b.y()) < 0.5:
                branch = portPoints[3 - i - j]
                center = _qtc.QPointF((a.x() + b.x()) / 2, (a.y() + b.y()) / 2)
                return (a, b), (center, branch)
    return None


def _isSamePoint(a: _qtc.QPointF, b: _qtc.QPointF) -> bool:
    return _isCloserThan(a, b, 0.5)


def _isCloserThan(a: _qtc.QPointF, b: _qtc.QPointF, distance: float) -> bool:
    """Closer than `distance` along both axes."""
    return abs(a.x() - b.x()) < distance and abs(a.y() - b.y()) < distance


def mergeStraightContinuations(pieces: list[Line]) -> list[Line]:
    merged: list[Line] = []
    for piece in pieces:
        if merged and _isStraightContinuation(merged[-1], piece):
            last = merged[-1]
            merged[-1] = Line(last.owner, last.start, piece.end, last.pen)
            continue
        merged.append(piece)
    return merged


def _isStraightContinuation(last: Line, piece: Line) -> bool:
    continuesHorizontally = (
        _isHorizontal(last)
        and _isHorizontal(piece)
        and abs(last.start.y() - piece.start.y()) < 0.5
    )
    continuesVertically = (
        _isVertical(last)
        and _isVertical(piece)
        and abs(last.start.x() - piece.start.x()) < 0.5
    )
    isContinuingInSameDirection = continuesHorizontally or continuesVertically
    return isContinuingInSameDirection and _isSamePoint(last.end, piece.start)


_STRAIGHT_TOLERANCE = 0.01


def _isHorizontal(line: Line) -> bool:
    deltaX = abs(line.start.x() - line.end.x())
    deltaY = abs(line.start.y() - line.end.y())
    return deltaY < _STRAIGHT_TOLERANCE < deltaX


def _isVertical(line: Line) -> bool:
    deltaX = abs(line.start.x() - line.end.x())
    deltaY = abs(line.start.y() - line.end.y())
    return deltaX < _STRAIGHT_TOLERANCE < deltaY


def _isStrictlyInside(
    value: float,
    a: float,
    b: float,
    margin: float = _MIN_DISTANCE_FROM_LINE_END,
) -> bool:
    low, high = min(a, b), max(a, b)
    return low + margin < value < high - margin


# A pipe end this close to another pipe counts as lying on it.
_END_ON_LINE_TOLERANCE = 2.0


def _getEndSide(value: float, a: float, b: float) -> _tp.Optional[int]:
    """If value is (within the tolerance) an end of [a, b]: the side the line comes from (-1 / +1)."""
    low, high = min(a, b), max(a, b)
    if abs(value - low) <= _END_ON_LINE_TOLERANCE:
        return 1  # the line goes from here towards larger values
    if abs(value - high) <= _END_ON_LINE_TOLERANCE:
        return -1
    return None


def _findCrossings(editor: _ed.Editor) -> list[Crossing]:  # type: ignore[name-defined]
    """Two cases, between different pipes:
    - real crossing: both pipes go straight through the point -> the horizontal pipe jumps;
    - false junction: one pipe ends exactly on another pipe that goes straight through (looks like
      a tee, but nothing is connected; real junctions always are tee pieces, where all pipes end)
      -> the pipe going through jumps over the end of the other one."""
    lines = _getPipeLines(editor)
    horizontals = [line for line in lines if _isHorizontal(line)]
    verticals = [line for line in lines if _isVertical(line)]
    crossings = []
    for horizontal in horizontals:
        for vertical in verticals:
            # Also skips the crossings of the two lines of a double pipe.
            if vertical.owner is horizontal.owner:
                continue

            crossing = getCrossing(horizontal, vertical)
            if crossing is not None:
                crossings.append(crossing)

    return withoutDuplicates(crossings)


def getCrossing(horizontal: Line, vertical: Line) -> _tp.Optional[Crossing]:
    """The crossing of a horizontal and a vertical line of different pipes, if any (see _findCrossings)."""
    x, y = vertical.start.x(), horizontal.start.y()
    hx0, hx1 = horizontal.start.x(), horizontal.end.x()
    vy0, vy1 = vertical.start.y(), vertical.end.y()
    horizontalGoesThrough = _isStrictlyInside(
        x, hx0, hx1, horizontal.minDistanceFromEnd
    )
    verticalGoesThrough = _isStrictlyInside(
        y, vy0, vy1, vertical.minDistanceFromEnd
    )
    point = _qtc.QPointF(x, y)
    if horizontalGoesThrough and verticalGoesThrough:
        return Crossing(point, horizontal.pen, vertical.pen, True, None)

    if horizontalGoesThrough:
        verticalEndSide = _getEndSide(y, vy0, vy1)
        if verticalEndSide is not None:
            return Crossing(
                point, horizontal.pen, vertical.pen, True, verticalEndSide
            )
    elif verticalGoesThrough:
        horizontalEndSide = _getEndSide(x, hx0, hx1)
        if horizontalEndSide is not None:
            return Crossing(
                point, vertical.pen, horizontal.pen, False, horizontalEndSide
            )

    return None


_DUPLICATE_DISTANCE = 3


def withoutDuplicates(crossings: list[Crossing]) -> list[Crossing]:
    """The same spot can be found twice (e.g. via a pipe and via the tee piece it ends at)."""
    unique: list[Crossing] = []
    for crossing in crossings:
        isDuplicate = any(
            _isCloserThan(crossing.point, other.point, _DUPLICATE_DISTANCE)
            for other in unique
        )
        if not isDuplicate:
            unique.append(crossing)
    return unique
