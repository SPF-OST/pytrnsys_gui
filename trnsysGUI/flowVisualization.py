"""Values the flow visualizer shows, computed from plain numbers: the temperature colour scales,
the ticks of the colour bar and the months of the day picker."""

import collections.abc as _cabc
import typing as _tp

import PyQt5.QtGui as _qtg
import numpy as _np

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
