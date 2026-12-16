import PyQt5.QtCore as _qtc
import pytest as _pt

import trnsysGUI.connection.connectionBase as _cb

_START = _qtc.QPointF(0, 0)
_END = _qtc.QPointF(10, 0)


@_pt.mark.parametrize(
    "x, y, expectedDistance",
    [
        (5, 3, 3),
        (0, 0, 0),
        (-3, 4, 5),
        (13, 4, 5),
    ],
)
def testDistanceIsToTheNearestPointOfTheSegment(
    x: float, y: float, expectedDistance: float
) -> None:
    point = _qtc.QPointF(x, y)

    distance = _cb.getDistanceFromPointToSegment(point, _START, _END)

    assert distance == _pt.approx(expectedDistance)


def testDistanceToASegmentWithoutLengthIsToItsStart() -> None:
    point = _qtc.QPointF(3, 4)

    distance = _cb.getDistanceFromPointToSegment(point, _START, _START)

    assert distance == _pt.approx(5)
