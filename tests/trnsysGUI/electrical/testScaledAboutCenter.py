import PyQt5.QtCore as _qtc
import PyQt5.QtGui as _qtg

import trnsysGUI.electrical.connection as _econn

_P = _qtc.QPointF


def _triangle() -> _qtg.QPolygonF:
    return _qtg.QPolygonF([_P(0, 0), _P(4, 0), _P(2, 2)])


def testFactorOneKeepsThePolygon() -> None:
    scaled = _econn.scaledAboutCenter(_triangle(), 1.0)

    assert scaled == _triangle()


def testScalesAboutTheBoundingRectsCenter() -> None:
    scaled = _econn.scaledAboutCenter(_triangle(), 2.0)

    assert scaled == _qtg.QPolygonF([_P(-2, -1), _P(6, -1), _P(2, 3)])
    assert (
        scaled.boundingRect().center() == _triangle().boundingRect().center()
    )


def testEmptyPolygonStaysEmpty() -> None:
    scaled = _econn.scaledAboutCenter(_qtg.QPolygonF(), 2.0)

    assert scaled.isEmpty()
