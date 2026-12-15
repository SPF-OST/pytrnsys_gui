import logging as _log

import trnsysGUI.Export as _exp


def testPumpConsumptionWithoutPumpsIsZero() -> None:
    logger = _log.getLogger("root")
    exporter = _exp.Export("diagram", [], [], [], logger, None)

    content = exporter.exportPumpConsumption()

    assert "@energy(out, el, PuElTotal) = 0\n" in content
