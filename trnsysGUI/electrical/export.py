"""Placeholders and `electrical.ddck` of the electrical layer.

Each connected terminal `T` of a component gets the placeholder `@pel(T)` in `DdckPlaceHolderValues.json`: the
power of its connection [kW]. A connection runs from an `out` terminal to an `in` terminal, so its power is
positive as delivered at the `out` terminal and as received at the `in` terminal. Exactly one of the two components
it connects must define it (e.g. `@pel(El) = PelProduced`), the other reads it.

A component with at least one electrical connection gets placeholders for all its terminals: an unconnected
terminal gets `@pel = 0`, so a ddck can read all its terminals (e.g. D1..D10); it must not assign to it.
"""

import collections.abc as _cabc
import typing as _tp

import trnsysGUI.BlockItem as _bi
import trnsysGUI.electrical.connection as _econn
import trnsysGUI.electrical.terminals as _et

PlaceHoldersByTerminalName = dict[str, dict[str, str]]

_MIN_VARIABLE_COLUMN_WIDTH = 8
_VARIABLES_PER_LINE = 8

_END = """\
*******************************
**END electrical.ddck
*******************************
"""


def getPlaceholders(
    trnsysObjects: _cabc.Sequence[_tp.Any],
) -> dict[str, PlaceHoldersByTerminalName]:
    placeholdersByComponent: dict[str, PlaceHoldersByTerminalName] = {}
    for blockItem in trnsysObjects:
        if not isinstance(blockItem, _bi.BlockItem):
            continue

        terminals = _et.getTerminals(blockItem)
        isPartOfElectricalLayer = any(t.connections for t in terminals)
        if not isPartOfElectricalLayer:
            continue

        placeholdersByComponent[blockItem.displayName] = (
            _getPlaceholdersByTerminalName(terminals)
        )

    return placeholdersByComponent


def _getPlaceholdersByTerminalName(
    terminals: _cabc.Sequence[_et.ElectricalTerminalItem],
) -> PlaceHoldersByTerminalName:
    placeholdersByTerminalName: PlaceHoldersByTerminalName = {}
    for terminal in terminals:
        powerVariable = (
            terminal.connections[0].variableName
            if terminal.connections
            else "0"
        )
        placeholdersByTerminalName[terminal.name] = {"@pel": powerVariable}
    return placeholdersByTerminalName


def addPlaceholders(
    placeholders: _cabc.MutableMapping[str, _tp.Any],
    trnsysObjects: _cabc.Sequence[_tp.Any],
) -> None:
    electricalPlaceholders = getPlaceholders(trnsysObjects)
    for componentName, byTerminal in electricalPlaceholders.items():
        componentPlaceholders = dict(placeholders.get(componentName, {}))
        componentPlaceholders.update(byTerminal)
        placeholders[componentName] = componentPlaceholders


def createElectricalDdck(editor, projectName: str) -> str:
    connections = sorted(editor.electricalConnections, key=lambda c: c.name)

    header = _createHeader(connections)
    if not connections:
        return header + "\n" + _END

    variableNames = [c.variableName for c in connections]
    printer = _createPrinter(variableNames, projectName)

    return header + printer + "\n" + _END


def _createHeader(
    connections: _cabc.Sequence[_econn.ElectricalConnection],
) -> str:
    connectionLines = _createConnectionLines(connections)

    return f"""\
*******************************
**BEGIN electrical.ddck
*******************************

*****************************************
** Contact person : pytrnsys GUI (generated, do not edit: export it again from the diagram)
** Description    : electrical connections of the diagram. Each connection runs from an `out` terminal to an
**                  `in` terminal and has a power Pel<Name> [kW], positive in the direction of its arrow. It is
**                  defined by the ddck of one of the two components it connects (placeholder @pel) and read by
**                  the other one.
*****************************************

** Connections (variable, from -> to):
{connectionLines or "** (none)"}
"""


def _createConnectionLines(
    connections: _cabc.Sequence[_econn.ElectricalConnection],
) -> str:
    width = max(
        [len(c.variableName) for c in connections]
        + [_MIN_VARIABLE_COLUMN_WIDTH]
    )
    return "\n".join(
        f"** {c.variableName:<{width}}  {c.fromTerminal.qualifiedName} -> {c.toTerminal.qualifiedName}"
        for c in connections
    )


def _createPrinter(
    variableNames: _cabc.Sequence[str], projectName: str
) -> str:
    formattedVariables = "\n".join(
        " ".join(variableNames[i : i + _VARIABLES_PER_LINE])
        for i in range(0, len(variableNames), _VARIABLES_PER_LINE)
    )

    return f"""
*****************************************
** Time step printer of the electrical powers [kW]
*****************************************
CONSTANTS 1
unitPrintElectrical = 71

ASSIGN {projectName}_Pel.prt unitPrintElectrical

UNIT 72 TYPE 25
PARAMETERS 10
dtSim                 ! 1 Printing interval
START                 ! 2 Start time
STOP                  ! 3 Stop time
unitPrintElectrical   ! 4 Logical unit
0                     ! 5 Units printing mode
0                     ! 6 Relative or absolute start time
-1                    ! 7 Overwrite or Append
-1                    ! 8 Print header
0                     ! 9 Delimiter
1                     ! 10 Print labels
INPUTS {len(variableNames)}
{formattedVariables}
***
{formattedVariables}
"""
