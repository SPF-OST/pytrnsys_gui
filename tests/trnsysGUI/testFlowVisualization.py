import pytest

import trnsysGUI.flowVisualization as _fv


class TestGetTemperatureColor:
    def testEndsOfTheScaleGetTheEndColors(self) -> None:
        minColor = _fv.getTemperatureColor(20, 20, 90)
        maxColor = _fv.getTemperatureColor(90, 20, 90)

        assert minColor.getRgb() == (0, 0, 200, 255)
        assert maxColor.getRgb() == (208, 0, 0, 255)

    def testTemperaturesOutsideTheRangeGetTheEndColors(self) -> None:
        belowColor = _fv.getTemperatureColor(-5, 20, 90)
        aboveColor = _fv.getTemperatureColor(200, 20, 90)

        assert belowColor.getRgb() == (0, 0, 200, 255)
        assert aboveColor.getRgb() == (208, 0, 0, 255)

    def testInterpolatesBetweenStops(self) -> None:
        color = _fv.getTemperatureColor(28.75, 20, 90)

        assert color.getRgb() == (0, 80, 228, 255)

    def testEmptyRangeGivesTheMiddleColor(self) -> None:
        color = _fv.getTemperatureColor(30, 50, 50)

        assert color.getRgb() == (32, 192, 64, 255)

    def testUsesTheGivenStops(self) -> None:
        blackToWhite = [(0.0, (0, 0, 0)), (1.0, (255, 255, 255))]

        color = _fv.getTemperatureColor(55, 20, 90, blackToWhite)

        assert color.getRgb() == (128, 128, 128, 255)


class TestGetYearsAndMonths:
    def testWithinOneYear(self) -> None:
        yearsAndMonths = _fv.getYearsAndMonths(2001, 3, 2001, 5)

        assert yearsAndMonths == [(2001, 3), (2001, 4), (2001, 5)]

    def testAcrossTheNewYear(self) -> None:
        yearsAndMonths = _fv.getYearsAndMonths(2001, 11, 2002, 2)

        assert yearsAndMonths == [
            (2001, 11),
            (2001, 12),
            (2002, 1),
            (2002, 2),
        ]


class TestGetTicks:
    def testRoundStepForTheSpan(self) -> None:
        ticks = _fv.getTicks(20, 38)

        assert ticks == pytest.approx([20, 22, 24, 26, 28, 30, 32, 34, 36, 38])

    def testFirstTickIsTheFirstMultipleOfTheStepAboveMin(self) -> None:
        ticks = _fv.getTicks(13, 61)

        assert ticks == pytest.approx([15, 20, 25, 30, 35, 40, 45, 50, 55, 60])
