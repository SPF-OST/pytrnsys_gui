import numpy as _np
import pandas as _pd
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


class TestGetTemperatureRange:
    def testRoundsOutwardAndIgnoresTheTimeColumnAndNonNumbers(self) -> None:
        temperatureData = _pd.DataFrame(
            {
                "TIME": [-500.0, 1000.0],
                "TA": [20.4, "nan"],
                "TB": [35.5, 60.2],
            }
        )

        temperatureRange = _fv.getTemperatureRange(temperatureData)

        assert temperatureRange == (20.0, 61.0)

    def testWidensAnEmptyRangeToOneDegree(self) -> None:
        temperatureData = _pd.DataFrame({"TIME": [0.0, 1.0], "TA": [40, 40]})

        temperatureRange = _fv.getTemperatureRange(temperatureData)

        assert temperatureRange == (40.0, 41.0)

    def testWithoutTemperatures(self) -> None:
        temperatureData = _pd.DataFrame({"TIME": [0.0, 1.0]})

        temperatureRange = _fv.getTemperatureRange(temperatureData)

        assert temperatureRange == (0.0, 100.0)


class TestElectricalLineWidth:
    def testLargestPowerOfTheFileIgnoresTimeAndSign(self) -> None:
        electricalData = _pd.DataFrame(
            {"TIME": [9000.0], "PelA": [-3.5], "PelB": [2.0]}
        )

        largestPower = _fv.getLargestPower(electricalData)

        assert largestPower == 3.5

    def testWidthGrowsWithTheMagnitudeOfThePower(self) -> None:
        widths = [
            _fv.getElectricalLineWidth(power, 4.0)
            for power in (0.0, -2.0, 4.0, 10.0)
        ]

        assert widths == pytest.approx([1.5, 4.75, 8.0, 8.0])

    def testThinnestLineWithoutAnyPower(self) -> None:
        width = _fv.getElectricalLineWidth(0.0, 0.0)

        assert width == 1.5


class TestRowsOfTimes:
    _TIMES = _np.array([0.0, 0.25, 0.5, 0.75])

    def testFindsTheRowPrintedAtATime(self) -> None:
        row = _fv.findRowPrintedAt(self._TIMES, 0.5)

        assert row == 2

    def testNoRowBetweenPrintedTimes(self) -> None:
        row = _fv.findRowPrintedAt(self._TIMES, 0.6)

        assert row is None

    def testNoRowAfterTheLastTime(self) -> None:
        row = _fv.findRowPrintedAt(self._TIMES, 1.0)

        assert row is None

    def testFirstRowFromATimeBetweenRows(self) -> None:
        row = _fv.getFirstRowFrom(self._TIMES, 0.3)

        assert row == 2

    def testFirstRowFromATimeAfterTheLastIsTheLastRow(self) -> None:
        row = _fv.getFirstRowFrom(self._TIMES, 5.0)

        assert row == 3


class TestFormatSimulationTime:
    def testInTheFirstYear(self) -> None:
        text = _fv.formatSimulationTime(8759.5)

        assert text == "31.12. 23:30"

    def testInTheSecondYear(self) -> None:
        text = _fv.formatSimulationTime(8760.25)

        assert text == "01.01. 00:15 (year 2)"


@pytest.mark.parametrize(
    "selectedFile",
    [r"C:\run\results\sim\sim_Mfr.prt", r"C:\run\results\sim\sim_Pel.prt"],
)
def testFindsAllPrintersOfTheRun(selectedFile: str) -> None:
    base = r"C:\run\results\sim\sim_"
    assert _fv.getPrinterFiles(selectedFile) == (
        base + "Mfr.prt",
        base + "T.prt",
        base + "Pel.prt",
    )


def testRaisesForFileThatIsNoPrinterOfMassFlowsOrPower() -> None:
    with pytest.raises(ValueError):
        _fv.getPrinterFiles(r"C:\run\results\sim\sim_T.prt")
