import PyQt5.QtCore as _qtc
import PyQt5.QtGui as _qtg
import PyQt5.QtWidgets as _qtw

import trnsysGUI.diagram.pipeCrossings as _pc

_P = _qtc.QPointF


class TestGetTeeLegEnds:
    def testHorizontalStraightThroughWithBranchBelow(self) -> None:
        legEnds = _pc.getTeeLegEnds([_P(0, 0), _P(20, 0), _P(10, 10)])

        assert legEnds == ((_P(0, 0), _P(20, 0)), (_P(10, 0), _P(10, 10)))

    def testVerticalStraightThroughWithBranchToTheLeft(self) -> None:
        legEnds = _pc.getTeeLegEnds([_P(-10, 10), _P(0, 0), _P(0, 20)])

        assert legEnds == ((_P(0, 0), _P(0, 20)), (_P(0, 10), _P(-10, 10)))

    def testPortsWithinHalfAPixelCountAsInLine(self) -> None:
        legEnds = _pc.getTeeLegEnds([_P(0, 0), _P(20, 0.4), _P(10, 10)])

        assert legEnds is not None
        straightThrough, _ = legEnds
        assert straightThrough == (_P(0, 0), _P(20, 0.4))

    def testNoTwoPortsInLine(self) -> None:
        legEnds = _pc.getTeeLegEnds([_P(0, 0), _P(10, 5), _P(20, 12)])

        assert legEnds is None


class TestMergeStraightContinuations:
    _PEN = _qtg.QPen()

    def testMergesPiecesContinuingInTheSameDirection(self) -> None:
        pieces = [
            self._line(_P(0, 0), _P(10, 0)),
            self._line(_P(10, 0), _P(30, 0)),
        ]

        merged = _pc.mergeStraightContinuations(pieces)

        assert self._ends(merged) == [(_P(0, 0), _P(30, 0))]

    def testKeepsPiecesMeetingAtACorner(self) -> None:
        pieces = [
            self._line(_P(0, 0), _P(10, 0)),
            self._line(_P(10, 0), _P(10, 20)),
        ]

        merged = _pc.mergeStraightContinuations(pieces)

        assert self._ends(merged) == [
            (_P(0, 0), _P(10, 0)),
            (_P(10, 0), _P(10, 20)),
        ]

    def testKeepsParallelPiecesThatDontTouch(self) -> None:
        pieces = [
            self._line(_P(0, 0), _P(10, 0)),
            self._line(_P(15, 0), _P(30, 0)),
        ]

        merged = _pc.mergeStraightContinuations(pieces)

        assert len(merged) == 2

    def testMergesVerticalPieces(self) -> None:
        pieces = [
            self._line(_P(5, 0), _P(5, 10)),
            self._line(_P(5, 10), _P(5, 25)),
        ]

        merged = _pc.mergeStraightContinuations(pieces)

        assert self._ends(merged) == [(_P(5, 0), _P(5, 25))]

    def _line(self, start: _qtc.QPointF, end: _qtc.QPointF) -> _pc.Line:
        owner = _qtw.QGraphicsRectItem()
        return _pc.Line(owner, start, end, self._PEN)

    @staticmethod
    def _ends(
        lines: list[_pc.Line],
    ) -> list[tuple[_qtc.QPointF, _qtc.QPointF]]:
        return [(line.start, line.end) for line in lines]


class TestGetCrossing:
    _HORIZONTAL_PEN = _qtg.QPen(_qtc.Qt.red)
    _VERTICAL_PEN = _qtg.QPen(_qtc.Qt.blue)

    def testHorizontalPipeJumpsWhereBothGoThrough(self) -> None:
        horizontal = self._horizontal(_P(0, 10), _P(40, 10))
        vertical = self._vertical(_P(20, 0), _P(20, 40))

        crossing = _pc.getCrossing(horizontal, vertical)

        assert crossing == _pc.Crossing(
            _P(20, 10), self._HORIZONTAL_PEN, self._VERTICAL_PEN, True, None
        )

    def testPipeGoingThroughJumpsOverTheEndOfTheOther(self) -> None:
        horizontal = self._horizontal(_P(0, 10), _P(40, 10))
        verticalEndingFromBelow = self._vertical(_P(20, 10), _P(20, 40))

        crossing = _pc.getCrossing(horizontal, verticalEndingFromBelow)

        assert crossing == _pc.Crossing(
            _P(20, 10), self._HORIZONTAL_PEN, self._VERTICAL_PEN, True, 1
        )

    def testVerticalPipeJumpsOverTheEndOfAHorizontalOne(self) -> None:
        horizontalEndingFromTheLeft = self._horizontal(_P(0, 10), _P(20, 10))
        vertical = self._vertical(_P(20, 0), _P(20, 40))

        crossing = _pc.getCrossing(horizontalEndingFromTheLeft, vertical)

        assert crossing == _pc.Crossing(
            _P(20, 10), self._VERTICAL_PEN, self._HORIZONTAL_PEN, False, -1
        )

    def testNoCrossingCloseToTheEndsOfBoth(self) -> None:
        horizontal = self._horizontal(_P(0, 10), _P(40, 10))
        vertical = self._vertical(_P(35, 5), _P(35, 40))

        crossing = _pc.getCrossing(horizontal, vertical)

        assert crossing is None

    def _horizontal(self, start: _qtc.QPointF, end: _qtc.QPointF) -> _pc.Line:
        owner = _qtw.QGraphicsRectItem()
        return _pc.Line(owner, start, end, self._HORIZONTAL_PEN)

    def _vertical(self, start: _qtc.QPointF, end: _qtc.QPointF) -> _pc.Line:
        owner = _qtw.QGraphicsRectItem()
        return _pc.Line(owner, start, end, self._VERTICAL_PEN)


class TestWithoutDuplicates:
    _PEN = _qtg.QPen()

    def testDropsCrossingsLessThanThreePixelsFromAnEarlierOne(self) -> None:
        crossings = [
            self._crossing(_P(10, 10)),
            self._crossing(_P(12.9, 7.1)),
            self._crossing(_P(13, 10)),
        ]

        unique = _pc.withoutDuplicates(crossings)

        assert [c.point for c in unique] == [_P(10, 10), _P(13, 10)]

    def _crossing(self, point: _qtc.QPointF) -> _pc.Crossing:
        return _pc.Crossing(point, self._PEN, self._PEN, True, None)
