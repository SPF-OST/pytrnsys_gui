import pkgutil as _pu
import re as _re

import pytrnsys.utils.result as _res

import trnsysGUI as _trnsysGui
from trnsysGUI.components.plugin import _paths
import trnsysGUI.components.plugin.specification.load as _sload
import trnsysGUI.components.plugin.specification.model as _smodel
import trnsysGUI.placeHolderNames as _phn

_TYPE_NAME = "SteamGenerator"


def _getSpecification() -> _smodel.Specification:
    loader = _sload.Loader.createPackageResourceLoader()
    return _res.value(loader.load(_TYPE_NAME))


def testSteamGeneratorHasTheHeatExchangerPortNames() -> None:
    specification = _getSpecification()
    assert specification.connections

    qualifiedPortNames = [
        _phn.getQualifiedPortName(connection.name, portName)
        for connection in specification.connections
        for portName in ["In", "Out"]
    ]

    assert qualifiedPortNames == ["Side1In", "Side1Out", "Side2In", "Side2Out"]


def testSteamGeneratorPortsAreSinglePipesOnTheBorderOfTheBlock() -> None:
    specification = _getSpecification()
    assert specification.connections
    width, height = specification.size

    for connection in specification.connections:
        for port in [connection.input, connection.output]:
            x, y = port.position
            assert x in (0, width) or y in (0, height), port
            assert port.type == "standard", port

    steamOutlet = specification.connections[1].output
    assert steamOutlet.position[1] == 0, "the steam leaves at the top"


def testSteamGeneratorImageHasTheSizeOfTheBlock() -> None:
    specification = _getSpecification()
    width, height = specification.size

    imageResourcePath = (
        f"{_paths.getComponentResourcePath(_TYPE_NAME)}/image.svg"
    )
    svgBytes = _pu.get_data(_trnsysGui.__name__, imageResourcePath)
    assert svgBytes

    viewBox = _re.search(r'viewBox="([^"]+)"', svgBytes.decode())
    assert viewBox
    assert viewBox.group(1) == f"0 0 {width} {height}"
