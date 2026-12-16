"""Values the flow visualizer shows, computed from plain numbers and the printed results: the
temperature colour scales, the ticks of the colour bar, the months of the day picker, the line
widths of the electrical connections, the printer files of a run and their rows and times."""

import collections.abc as _cabc
import datetime as _dt
import typing as _tp

import PyQt5.QtGui as _qtg
import numpy as _np
import pandas as _pd

Rgb = tuple[int, int, int]
ColorScaleStops = _cabc.Sequence[tuple[float, Rgb]]

# Temperature colour scales, from min (0) to max (1)
COLOR_SCALES: dict[str, ColorScaleStops] = {
    # blue -> cyan -> green -> yellow -> red
    "Default": [
        (0.0, (0, 0, 200)),
        (0.25, (0, 160, 255)),
        (0.5, (32, 192, 64)),
        (0.75, (255, 208, 0)),
        (1.0, (208, 0, 0)),
    ],
    # viridis: dark purple -> blue -> green -> yellow, readable with colour blindness and in grey
    "Colour-blind safe": [
        (0.0, (68, 1, 84)),
        (0.25, (59, 82, 139)),
        (0.5, (33, 145, 140)),
        (0.75, (94, 201, 98)),
        (1.0, (253, 231, 37)),
    ],
    # heat map: dark blue -> blue -> purple -> red -> dark red (no white middle: stays visible on white)
    "Heat map": [
        (0.0, (5, 30, 90)),
        (0.25, (40, 100, 190)),
        (0.5, (140, 80, 160)),
        (0.75, (215, 45, 45)),
        (1.0, (100, 0, 15)),
    ],
}
DEFAULT_COLOR_SCALE_STOPS = COLOR_SCALES["Default"]

# line width of the electrical connections: from no power to the largest power of the file
_MIN_ELECTRICAL_WIDTH = 1.5
_MAX_ELECTRICAL_WIDTH = 8.0


def getTemperatureColor(
    temperature: float,
    minTemperature: float,
    maxTemperature: float,
    stops: _tp.Optional[ColorScaleStops] = None,
) -> _qtg.QColor:
    """Colour of a temperature on the scale; values outside [min, max] get the end colours."""
    stops = stops or DEFAULT_COLOR_SCALE_STOPS
    fraction = _getFractionOfScale(temperature, minTemperature, maxTemperature)

    for (lowerStop, lowerColor), (upperStop, upperColor) in zip(
        stops, stops[1:]
    ):
        if fraction <= upperStop:
            weight = (fraction - lowerStop) / (upperStop - lowerStop)
            return _interpolateColor(lowerColor, upperColor, weight)

    return _qtg.QColor(*stops[-1][1])


def _getFractionOfScale(
    temperature: float, minTemperature: float, maxTemperature: float
) -> float:
    if maxTemperature <= minTemperature:
        fraction = 0.5
    else:
        fraction = (temperature - minTemperature) / (
            maxTemperature - minTemperature
        )
    return min(1.0, max(0.0, fraction))


def _interpolateColor(
    lowerColor: Rgb, upperColor: Rgb, weight: float
) -> _qtg.QColor:
    red, green, blue = (
        round(lower + (upper - lower) * weight)
        for lower, upper in zip(lowerColor, upperColor)
    )
    return _qtg.QColor(red, green, blue)


def getYearsAndMonths(
    firstYear: int, firstMonth: int, lastYear: int, lastMonth: int
) -> list[tuple[int, int]]:
    """The (year, month) pairs from the first to the last month, both included."""
    yearsAndMonths = []
    year, month = firstYear, firstMonth
    while (year, month) <= (lastYear, lastMonth):
        yearsAndMonths.append((year, month))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return yearsAndMonths


def getTicks(minTemperature: float, maxTemperature: float) -> list[float]:
    """The multiples of a round step (1, 2 or 5 times a power of ten) between min and max."""
    span = maxTemperature - minTemperature
    tickStep = _getNiceTickStep(span)
    firstTick = _np.ceil(minTemperature / tickStep) * tickStep

    ticks = []
    tick = firstTick
    while tick <= maxTemperature + 1e-9:
        ticks.append(tick)
        tick += tickStep
    return ticks


def _getNiceTickStep(span: float) -> float:
    rawStep = span / 10
    magnitude = 10 ** _np.floor(_np.log10(rawStep))
    for factor in (1, 2, 5, 10):
        if rawStep <= factor * magnitude:
            return factor * magnitude
    return 10 * magnitude


def getTemperatureRange(temperatureData: _pd.DataFrame) -> tuple[float, float]:
    """Lowest and highest temperature in the temperature file (time column excluded)."""
    temperatures = temperatureData.iloc[:, 1:].apply(
        _pd.to_numeric, errors="coerce"
    )
    values = temperatures.to_numpy(dtype=float).ravel()
    values = values[~_np.isnan(values)]
    if values.size == 0:
        return 0.0, 100.0

    minTemperature = float(_np.floor(values.min()))
    maxTemperature = float(_np.ceil(values.max()))
    if maxTemperature <= minTemperature:
        maxTemperature = minTemperature + 1
    return minTemperature, maxTemperature


def getLargestPower(electricalData: _pd.DataFrame) -> float:
    """The largest magnitude of the powers (time column excluded), 0 without powers."""
    powers = electricalData.iloc[:, 1:].abs().to_numpy(dtype=float)
    if not powers.size:
        return 0.0
    return float(_np.nanmax(powers))


def getElectricalLineWidth(power: float, largestPower: float) -> float:
    if largestPower <= 0:
        return _MIN_ELECTRICAL_WIDTH
    fraction = min(abs(power) / largestPower, 1.0)
    return _MIN_ELECTRICAL_WIDTH + fraction * (
        _MAX_ELECTRICAL_WIDTH - _MIN_ELECTRICAL_WIDTH
    )


def findRowPrintedAt(
    timeColumn: _np.ndarray, time: float
) -> _tp.Optional[int]:
    row = int(_np.searchsorted(timeColumn, time - 1e-9, side="left"))
    hasRow = row < len(timeColumn) and abs(timeColumn[row] - time) < 1e-6
    return row if hasRow else None


def getFirstRowFrom(timeColumn: _np.ndarray, time: float) -> int:
    """The first row at or after `time`, the last row if there is none."""
    row = int(_np.searchsorted(timeColumn, time, side="left"))
    lastRow = len(timeColumn) - 1
    return min(max(row, 0), lastRow)


def formatSimulationTime(hours: float) -> str:
    """Hours of the simulation as day.month hour:minute (+ year if beyond the first one)."""
    hours = float(hours)
    year, hourOfYear = divmod(hours, 8760.0)
    moment = _dt.datetime(2001, 1, 1) + _dt.timedelta(hours=hourOfYear)
    text = moment.strftime("%d.%m. %H:%M")
    if year >= 1:
        text += f" (year {int(year) + 1})"
    return text


def getPrinterFiles(selectedFile: str) -> tuple[str, str, str]:
    """Mass flow, temperature and electrical printers of the run of the selected `*Mfr.prt` or `*Pel.prt`."""
    for suffix in ("Mfr.prt", "Pel.prt"):
        if selectedFile.lower().endswith(suffix.lower()):
            base = selectedFile[: -len(suffix)]
            return base + "Mfr.prt", base + "T.prt", base + "Pel.prt"
    raise ValueError(
        f"Not a mass flow or electrical printer file: {selectedFile}"
    )
