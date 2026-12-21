import re as _re

import pytest as _pt

import trnsysGUI.connection.values as _values
import trnsysGUI.hydraulicLoops._dialogs.edit.dialog as _dialog
import trnsysGUI.hydraulicLoops._dialogs.edit.model as _gmodel
import trnsysGUI.hydraulicLoops.fluidLibrary as _lib
import trnsysGUI.hydraulicLoops.model as _model


def testLibraryFluidNamesAreValidUniqueAndNotBuiltIn() -> None:
    names = [f.name for f in _lib.LIBRARY_FLUIDS]

    assert all(_re.match(r"^[A-Za-z][A-Za-z0-9_]*$", n) for n in names)
    assert len({n.lower() for n in names}) == len(names)
    assert not set(names) & set(_lib.BUILT_IN_DESCRIPTIONS)
    assert all(
        f.specificHeatCapacityInJPerKgK > 0 and f.densityInKgPerM3 > 0
        for f in _lib.LIBRARY_FLUIDS
    )


def testOwnFluidsAreSavedAndLoadedWithTheDiagram() -> None:
    ownFluid = _model.createFluid(_lib.LIBRARY_FLUIDS[0])
    fluids = _model.Fluids(
        [_model.Fluids.WATER, _model.Fluids.BRINE, ownFluid]
    )

    loaded = _model.Fluids.createFromJson(fluids.toJson())

    assert [f.name for f in loaded.fluids] == [
        "brine",
        ownFluid.name,
        "water",
    ]
    loadedOwnFluid = loaded.getFluid(ownFluid.name)
    assert loadedOwnFluid
    assert loadedOwnFluid.to_dict() == ownFluid.to_dict()
    # fluids are compared by identity: new pipes take the water of this diagram
    assert loaded.getDefaultFluid() is loaded.getFluid("water")


def testDiagramSavedWithoutFluidsHasTheBuiltInOnes() -> None:
    loaded = _model.Fluids.createForDiagramSavedWithoutFluids()

    assert [f.name for f in loaded.fluids] == ["brine", "water"]
    water = loaded.getDefaultFluid()
    assert water.densityInKgPerM3 == 998.0
    assert water.thermalConductivityInWPerMK == 0.58


@_pt.mark.parametrize("missingName", ["water", "brine"])
def testFluidsWithoutABuiltInFluidAreInvalid(missingName: str) -> None:
    fluids = [_model.Fluids.WATER, _model.Fluids.BRINE]
    savedFluids = [f.to_dict() for f in fluids if f.name != missingName]

    with _pt.raises(ValueError, match=missingName):
        _model.Fluids.createFromJson(savedFluids)


def testEditedWaterIsKeptAndUsedForNewPipes() -> None:
    edited = _model.Fluid(
        "water",
        specificHeatCapacityInJPerKgK=4180.0,
        densityInKgPerM3=992.0,
        thermalConductivityInWPerMK=0.63,
        dynamicViscosityInPaS=0.65e-3,
    )
    fluids = _model.Fluids([edited, _model.Fluids.BRINE])

    loaded = _model.Fluids.createFromJson(fluids.toJson())

    default = loaded.getDefaultFluid()
    assert default.densityInKgPerM3 == 992.0
    assert default.dynamicViscosityInPaS == 0.65e-3


_FLUID_VERSION_0 = "5b1d8eb8-e9c0-4c6a-b14f-0a7216b60132"
_VARIABLE_VERSION = "3196024b-6775-42bc-92d2-e11d60c64bac"


def testFluidWithoutConductivityAndViscosityGetsTheValuesOfWater() -> None:
    saved = {
        "name": "myOil",
        "specificHeatCapacityInJPerKgK": 2100.0,
        "densityInKgPerM3": 880.0,
        "__version__": _FLUID_VERSION_0,
    }

    fluid = _model.Fluid.from_dict(saved)

    assert fluid.specificHeatCapacityInJPerKgK == 2100.0
    assert fluid.thermalConductivityInWPerMK == 0.58
    assert fluid.dynamicViscosityInPaS == 1.0e-3


def testBrineWithHeadDdckVariablesGetsTheValuesOfBrine() -> None:
    saved = {
        "name": "brine",
        "specificHeatCapacityInJPerKgK": {
            "name": "CPBRI_SI",
            "__version__": _VARIABLE_VERSION,
        },
        "densityInKgPerM3": {
            "name": "RHOBRI",
            "__version__": _VARIABLE_VERSION,
        },
        "__version__": _FLUID_VERSION_0,
    }

    brine = _model.Fluid.from_dict(saved)

    assert brine.specificHeatCapacityInJPerKgK == 3816.0
    assert brine.densityInKgPerM3 == 1016.0
    assert brine.thermalConductivityInWPerMK == 0.40
    assert brine.dynamicViscosityInPaS == 2.3e-3


def testPipeDiameterIsEnteredInMillimetresAndStoredInCentimetres() -> None:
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
    _dialog._setConnectionDiameter(connection, "200")

    assert connection.diameterInCm == 20.0
