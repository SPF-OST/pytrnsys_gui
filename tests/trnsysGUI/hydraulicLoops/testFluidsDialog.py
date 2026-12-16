import pytest as _pt

import trnsysGUI.hydraulicLoops.fluidsDialog as _fd
import trnsysGUI.hydraulicLoops.model as _model


def testUnusedDefaultNameTakesTheFirstFreeNumber() -> None:
    assert _fd.getUnusedDefaultName(set()) == "fluid1"
    assert _fd.getUnusedDefaultName({"fluid1", "fluid3"}) == "fluid2"


@_pt.mark.parametrize("name", ["1fluid", "my fluid", "", "fluid-1"])
def testNamesThatDontStartWithALetterOrContainOtherCharactersAreInvalid(
    name: str,
) -> None:
    problem = _fd.getProblemWithName(name, set())

    assert problem == (
        f"`{name}`: a name must start with a letter and contain only letters, digits and `_`."
    )


def testNamesAreCaseInsensitive() -> None:
    problem = _fd.getProblemWithName("Water", {"water"})

    assert (
        problem
        == "The name `Water` is used twice (names are case insensitive)."
    )


def testValidNewNameHasNoProblem() -> None:
    assert _fd.getProblemWithName("my_Fluid2", {"water", "brine"}) is None


def testFluidIsParsedWithViscosityInMilliPascalSeconds() -> None:
    fluid = _fd.parseFluid("oil", "2050", "920", "0.106", "1.5")

    assert isinstance(fluid, _model.Fluid)
    assert fluid.name == "oil"
    assert fluid.specificHeatCapacityInJPerKgK == 2050.0
    assert fluid.densityInKgPerM3 == 920.0
    assert fluid.thermalConductivityInWPerMK == 0.106
    assert fluid.dynamicViscosityInPaS == 1.5e-3


def testPropertiesThatAreNoNumbersAreReported() -> None:
    problem = _fd.parseFluid("oil", "2050", "heavy", "0.106", "1.5")

    assert problem == "`oil`: the properties must be numbers."


@_pt.mark.parametrize(
    "properties",
    [
        ("0", "920", "0.106", "1.5"),
        ("2050", "-1", "0.106", "1.5"),
        ("2050", "920", "0", "1.5"),
        ("2050", "920", "0.106", "-0.1"),
    ],
)
def testPropertiesThatAreNotPositiveAreReported(
    properties: tuple[str, str, str, str],
) -> None:
    problem = _fd.parseFluid("oil", *properties)

    assert problem == "`oil`: the properties must be positive."
