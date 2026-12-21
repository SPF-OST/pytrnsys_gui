import pytest as _pt

import trnsysGUI.connection.ambientTemperatures as _ambient
import trnsysGUI.connection.singlePipeConnection as _spc
import trnsysGUI.connection.singlePipeConnectionModel as _model
import trnsysGUI.connection.values as _values
import trnsysGUI.hydraulicLoops._dialogs.edit.dialog as _dialog
import trnsysGUI.hydraulicLoops._dialogs.edit.model as _gmodel

_CONNECTION_DICT_KEY = ".__ConnectionDict__"


def _createVersion4Dict() -> dict:
    model = _model.ConnectionModelVersion4(
        connectionId=1,
        name="SCnr1",
        id=2,
        segmentsCorners=[(0.0, 0.0)],
        labelPos=(1.0, 2.0),
        massFlowLabelPos=(3.0, 4.0),
        fromPortId=5,
        toPortId=6,
        trnsysId=7,
        diameterInCm=_values.Variable("LoopDia"),
        uValueInWPerM2K=0.5,
        lengthInM=12.0,
        shallBeSimulated=True,
    )
    data = model.to_dict()
    data[_CONNECTION_DICT_KEY] = True
    return data


def testOlderPipeIsUpgradedToTRoomStoreAndKeepsItsOtherValues() -> None:
    model = _model.ConnectionModel.from_dict(_createVersion4Dict())

    assert model.ambientTemperature == _values.Variable("TRoomStore")
    assert model.diameterInCm == _values.Variable("LoopDia")
    assert model.uValueInWPerM2K == 0.5
    assert model.lengthInM == 12.0
    assert model.shallBeSimulated
    assert model.trnsysId == 7


def testAmbientTemperatureSurvivesSaveAndLoad() -> None:
    upgraded = _model.ConnectionModel.from_dict(_createVersion4Dict())
    upgraded.ambientTemperature = _values.Variable(
        _ambient.GROUND.variableName
    )

    reloaded = _model.ConnectionModel.from_dict(upgraded.to_dict())

    assert reloaded.ambientTemperature == _values.Variable("weatherTground")


@_pt.mark.parametrize(
    "ambientTemperature, expectedLine",
    [
        (
            _values.Variable("TRoomStore"),
            "TRoomStore ! ambient temperature [deg C]",
        ),
        (
            _values.Variable("weatherTroom"),
            "weatherTroom ! ambient temperature [deg C]",
        ),
        (
            _values.Variable("weatherTamb"),
            "weatherTamb ! ambient temperature [deg C]",
        ),
        (
            _values.Variable("weatherTground"),
            "weatherTground ! ambient temperature [deg C]",
        ),
        (
            _values.Variable("weatherTuser"),
            "weatherTuser ! ambient temperature [deg C]",
        ),
        (8.0, "8.0 ! ambient temperature [deg C]"),
    ],
)
def testHydraulicDdckUsesThePipesAmbientTemperature(
    ambientTemperature: _values.Value, expectedLine: str
) -> None:
    actualLine = _spc.getAmbientTemperatureInputLine(
        ambientTemperature, isMassFlowSolverExport=False
    )

    assert actualLine == expectedLine


@_pt.mark.parametrize(
    "ambientTemperature, expectedLine",
    [
        (
            _values.Variable("TRoomStore"),
            "TRoomStore ! ambient temperature [deg C]",
        ),
        (
            _values.Variable("troomstore"),
            "TRoomStore ! ambient temperature [deg C]",
        ),
        (
            _values.Variable("weatherTground"),
            "TRoomStore ! ambient temperature [deg C] (weatherTground in hydraulic.ddck)",
        ),
        (
            8.0,
            "TRoomStore ! ambient temperature [deg C] (8.0 in hydraulic.ddck)",
        ),
    ],
)
def testMassFlowSolverDeckKeepsTRoomStoreAndNamesTheAmbient(
    ambientTemperature: _values.Value, expectedLine: str
) -> None:
    actualLine = _spc.getAmbientTemperatureInputLine(
        ambientTemperature, isMassFlowSolverExport=True
    )

    assert actualLine == expectedLine


def testAmbientTemperatureChoicesAreTheFourWeatherTemperatures() -> None:
    names = [a.variableName for a in _ambient.ALL]

    assert names == [
        "weatherTroom",
        "weatherTamb",
        "weatherTground",
        "weatherTuser",
    ]
    assert _ambient.DEFAULT == _ambient.ROOM


@_pt.mark.parametrize(
    "ambientTemperature, expectedText",
    [
        (_values.Variable("weatherTground"), "Ground (weatherTground)"),
        (_values.Variable("WEATHERTAMB"), "Outdoor air (weatherTamb)"),
        (_values.Variable("TRoomStore"), "TRoomStore"),
        (8.0, "8"),
    ],
)
def testDialogShowsTheAmbientTemperature(
    ambientTemperature: _values.Value, expectedText: str
) -> None:
    # pylint: disable=protected-access
    actualText = _dialog._formatAmbientTemperature(ambientTemperature)

    assert actualText == expectedText


def testDialogSetsTheChosenAmbientTemperature() -> None:
    connection = _gmodel.Connection(
        "pipe",
        diameterInCm=1.0,
        uValueInWPerM2K=1.0,
        lengthInM=1.0,
        shallBeSimulated=True,
        ambientTemperature=_values.Variable("TRoomStore"),
        connection=None,  # type: ignore[arg-type]
    )

    # pylint: disable=protected-access
    _dialog._setConnectionAmbientTemperature(connection, "weatherTuser")

    assert connection.ambientTemperature == _values.Variable("weatherTuser")

    with _pt.raises(ValueError):
        _dialog._setConnectionAmbientTemperature(connection, "")
