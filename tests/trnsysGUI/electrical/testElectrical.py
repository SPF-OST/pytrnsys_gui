import types as _types

import pydantic as _pc
import pytest as _pt

import pytrnsys.utils.result as _res

import trnsysGUI.components.plugin.factory as _pfactory
import trnsysGUI.components.plugin.specification.model as _model
import trnsysGUI.electrical.connection as _econn
import trnsysGUI.electrical.export as _eexp
import trnsysGUI.electrical.model as _emodel


def testAllPluginSpecificationsLoad() -> None:
    factory = _pfactory.Factory.createDefault()
    for typeName in factory.getTypeNames():
        result = factory.create(typeName)
        assert not _res.isError(result), typeName


def testElectricalNodeHasSourcesAndTenDemands() -> None:
    plugin = _res.value(_pfactory.Factory.createDefault().create("EBNODE"))

    names = [t.name for t in plugin.electricalTerminals]
    directions = {t.name: t.direction for t in plugin.electricalTerminals}

    assert names == ["PvBat", "Bat", "Grid", *[f"D{i}" for i in range(1, 11)]]
    assert directions["PvBat"] == "in"
    assert directions["Bat"] == directions["Grid"] == "in"
    assert directions["D10"] == "out"


def testSpecificationWithOnlyElectricalTerminalsIsValid() -> None:
    specification = _model.Specification.model_validate(
        {
            "defaultName": "inv",
            "description": "Inverter",
            "size": (120, 120),
            "electrical-terminals": [
                {"name": "Pv", "position": (0, 60), "direction": "in"}
            ],
        }
    )
    assert specification.electricalTerminals
    assert specification.electricalTerminals[0].direction == "in"


@_pt.mark.parametrize("direction", [None, "bi"])
def testTerminalNeedsDirectionInOrOut(direction: str | None) -> None:
    data = {"name": "Pv", "position": (0, 60)}
    if direction:
        data["direction"] = direction

    with _pt.raises(_pc.ValidationError):
        _model.ElectricalTerminal.model_validate(data)


def testSpecificationWithoutAnyConnectionIsInvalid() -> None:
    with _pt.raises(_pc.ValidationError):
        _model.Specification(defaultName="x", description="x", size=(120, 120))


@_pt.mark.parametrize("name", ["pv", "Pv_1", "", "P v"])
def testInvalidTerminalNames(name: str) -> None:
    with _pt.raises(_pc.ValidationError):
        _model.ElectricalTerminal(name=name, position=(0, 0), direction="in")


def _createTerminal(
    qualifiedName: str, direction: str
) -> _types.SimpleNamespace:
    return _types.SimpleNamespace(
        qualifiedName=qualifiedName, direction=direction
    )


def testOrientPutsOutTerminalFirst() -> None:
    pv = _createTerminal("pv.El", "out")
    bus = _createTerminal("ebBus.In1", "in")

    assert _econn.orient(pv, bus) == (pv, bus)  # type: ignore[arg-type]
    assert _econn.orient(bus, pv) == (pv, bus)  # type: ignore[arg-type]


@_pt.mark.parametrize("direction", ["in", "out"])
def testOrientRefusesTerminalsOfTheSameDirection(direction: str) -> None:
    terminal1 = _createTerminal("a.X", direction)
    terminal2 = _createTerminal("b.Y", direction)

    with _pt.raises(_econn.OrientationError):
        _econn.orient(terminal1, terminal2)  # type: ignore[arg-type]


def testConnectionSavedWithFromAndToIsUpgraded() -> None:
    saved = {
        "name": "pv_ebBus",
        "from": {"blockId": 3, "terminal": "El"},
        "to": {"blockId": 7, "terminal": "In1"},
    }

    model = _emodel.ElectricalConnectionModel.from_dict(saved)

    assert model.name == "pv_ebBus"
    assert model.terminal1 == _emodel.TerminalReference(3, "El")
    assert model.terminal2 == _emodel.TerminalReference(7, "In1")

    reloaded = _emodel.ElectricalConnectionModel.from_dict(model.to_dict())
    assert reloaded == model


def _collectWarnings(monkeypatch: _pt.MonkeyPatch) -> list[str]:
    warnings: list[str] = []
    monkeypatch.setattr(
        _econn._qtw.QMessageBox,  # pylint: disable=protected-access
        "warning",
        lambda parent, title, text: warnings.append(text),
    )
    return warnings


def testConnectionWithMissingTerminalIsReported(
    monkeypatch: _pt.MonkeyPatch,
) -> None:
    warnings = _collectWarnings(monkeypatch)
    editor = _types.SimpleNamespace(
        trnsysObj=[], logger=_types.SimpleNamespace(warning=print)
    )
    serializedConnections = [
        {
            "name": "missing",
            "from": {"blockId": 1, "terminal": "El"},
            "to": {"blockId": 9, "terminal": "In1"},
        },
    ]

    _econn.decodeConnections(editor, serializedConnections)

    assert len(warnings) == 1
    assert "missing: the component with ID 1" in warnings[0]


def testConnectionBetweenTerminalsOfTheSameDirectionIsReported(
    monkeypatch: _pt.MonkeyPatch,
) -> None:
    warnings = _collectWarnings(monkeypatch)
    terminalsByReference = {
        (1, "El"): _createTerminal("battery.El", "out"),
        (2, "El"): _createTerminal("grid.El", "out"),
    }
    monkeypatch.setattr(
        _econn,
        "_getTerminalsByReference",
        lambda editor: terminalsByReference,
    )
    serializedConnections = [
        {
            "name": "outToOut",
            "from": {"blockId": 1, "terminal": "El"},
            "to": {"blockId": 2, "terminal": "El"},
        },
    ]

    _econn.decodeConnections(None, serializedConnections)

    assert len(warnings) == 1
    assert "outToOut: battery.El and grid.El" in warnings[0]


def testVariableNameAndNameValidation() -> None:
    assert _econn.getVariableName("inv_ebNode") == "PelInv_ebNode"

    existing = [_types.SimpleNamespace(name="inv_ebNode")]
    assert _econn.getProblemWithName("ok_Name2", existing) is None  # type: ignore[arg-type]
    assert _econn.getProblemWithName("inv_ebNode", existing)  # type: ignore[arg-type]
    assert _econn.getProblemWithName("2abc", existing)  # type: ignore[arg-type]


def testElectricalDdckListsConnectionsAndPrintsTheirPowers() -> None:
    def terminal(qualifiedName: str) -> _types.SimpleNamespace:
        return _types.SimpleNamespace(qualifiedName=qualifiedName)

    connection = _types.SimpleNamespace(
        name="inv_ebNode",
        variableName="PelInv_ebNode",
        fromTerminal=terminal("inv.Dem"),
        toTerminal=terminal("ebNode.PvBat"),
    )
    editor = _types.SimpleNamespace(electricalConnections=[connection])

    content = _eexp.createElectricalDdck(editor, "project")

    assert "** PelInv_ebNode  inv.Dem -> ebNode.PvBat" in content
    assert "ASSIGN project_Pel.prt unitPrintElectrical" in content
    assert "INPUTS 1\nPelInv_ebNode\n***\nPelInv_ebNode\n" in content


@_pt.mark.parametrize(
    "selectedFile",
    [r"C:\run\results\sim\sim_Mfr.prt", r"C:\run\results\sim\sim_Pel.prt"],
)
def testVisualizerFindsAllPrintersOfTheRun(selectedFile: str) -> None:
    import trnsysGUI.mainWindow as _mw  # pylint: disable=import-outside-toplevel

    base = r"C:\run\results\sim\sim_"
    # pylint: disable=protected-access
    getFiles = _mw._getVisualizerFiles  # type: ignore[attr-defined]
    assert getFiles(selectedFile) == (
        base + "Mfr.prt",
        base + "T.prt",
        base + "Pel.prt",
    )
