import PyQt5.QtCore as _qtc
import pytest as _pt

import trnsysGUI.electrical.connection as _econn
import trnsysGUI.electrical.terminals as _et


_START_STUB_END = _qtc.QPointF(0, 0)
_END_STUB_END = _qtc.QPointF(10, 20)


def _toTuples(points: list[_qtc.QPointF]) -> list[tuple[float, float]]:
    return [(p.x(), p.y()) for p in points]


@_pt.mark.parametrize(
    "x, y, expectedNormal",
    [
        (0, 60, (-1, 0)),
        (120, 60, (1, 0)),
        (60, 0, (0, -1)),
        (80, 120, (0, 1)),
        (10, 100, (-1, 0)),
    ],
)
def testOutwardNormalPointsOutOfTheNearestEdge(
    x: float, y: float, expectedNormal: tuple[int, int]
) -> None:
    normal = _et.getOutwardNormalOfNearestEdge(x, y, 120, 120)

    assert normal == expectedNormal


def testElbowsOfTwoHorizontalStubsMeetInTheMiddle() -> None:
    elbows = _econn.getElbows(_START_STUB_END, True, _END_STUB_END, True)

    assert _toTuples(elbows) == [(5, 0), (5, 20)]


def testElbowsOfTwoVerticalStubsMeetInTheMiddle() -> None:
    elbows = _econn.getElbows(_START_STUB_END, False, _END_STUB_END, False)

    assert _toTuples(elbows) == [(0, 10), (10, 10)]


@_pt.mark.parametrize(
    "isStartHorizontal, expectedElbow", [(True, (10, 0)), (False, (0, 20))]
)
def testOneElbowJoinsAHorizontalAndAVerticalStub(
    isStartHorizontal: bool, expectedElbow: tuple[float, float]
) -> None:
    elbows = _econn.getElbows(
        _START_STUB_END,
        isStartHorizontal,
        _END_STUB_END,
        not isStartHorizontal,
    )

    assert _toTuples(elbows) == [expectedElbow]


def testRepeatedPointsAreRemoved() -> None:
    points = [
        _qtc.QPointF(0, 0),
        _qtc.QPointF(0, 0),
        _qtc.QPointF(5, 0),
        _qtc.QPointF(5, 0),
        _qtc.QPointF(5, 5),
    ]

    withoutRepeated = _econn.withoutRepeatedPoints(points)

    assert _toTuples(withoutRepeated) == [(0, 0), (5, 0), (5, 5)]


def testOfPointsAllTheSameTwoAreKept() -> None:
    points = [_qtc.QPointF(1, 1), _qtc.QPointF(1, 1), _qtc.QPointF(1, 1)]

    withoutRepeated = _econn.withoutRepeatedPoints(points)

    assert _toTuples(withoutRepeated) == [(1, 1), (1, 1)]


def testLongestSegmentIsTheFirstOfTheLongest() -> None:
    points = [
        _qtc.QPointF(0, 0),
        _qtc.QPointF(0, 10),
        _qtc.QPointF(30, 10),
        _qtc.QPointF(30, 40),
    ]

    start, end = _econn.getLongestSegment(points)

    assert _toTuples([start, end]) == [(0, 10), (30, 10)]


def testArrowPointsAlongTheLongestSegment() -> None:
    points = [_qtc.QPointF(0, 0), _qtc.QPointF(0, 2), _qtc.QPointF(40, 2)]

    arrow = _econn.getArrowAtLongestSegment(points)

    arrowPoints = [arrow.at(i) for i in range(arrow.count())]
    assert _toTuples(arrowPoints) == [(25, 2), (16, 6), (16, -2)]


def testNoArrowWithoutLength() -> None:
    points = [_qtc.QPointF(3, 3), _qtc.QPointF(3, 3)]

    arrow = _econn.getArrowAtLongestSegment(points)

    assert arrow.isEmpty()
