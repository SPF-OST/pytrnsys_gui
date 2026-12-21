# pylint: disable = invalid-name  # module named after the component, as BlockItemFourPorts.py
import typing as _tp

import trnsysGUI.images as _img
import trnsysGUI.internalPiping as _ip
import trnsysGUI.massFlowSolver.networkModel as _mfn
from trnsysGUI.BlockItemFourPorts import BlockItemFourPorts

# Port positions as fractions of the block's width and height: where the
# nozzles of the icon (images/SteamGenerator.svg, 120 x 80) are.
_HOT_IN_POSITION = (0, 46 / 80)
_HOT_OUT_POSITION = (0, 66 / 80)
_STEAM_IN_POSITION = (1, 62 / 80)
_STEAM_OUT_POSITION = (70 / 120, 0)


class SteamGenerator(BlockItemFourPorts):
    """Kettle steam generator.

    The hot liquid flows through the U-tube bundle (side `Hot`: `HotIn`,
    `HotOut`, both on the channel head), the feed water enters the shell
    (`SteamIn`) and leaves the steam dome as saturated steam (`SteamOut`).
    The physics are in the ddck, see
    `data/ddck/Hydronics_SPF/Steam/SteamGeneratorKettle.ddck`.
    """

    def __init__(self, trnsysType: str, editor, displayName: str) -> None:
        super().__init__(trnsysType, editor, displayName)

        self.w = 120
        self.h = 80

        self.changeSize()

    @classmethod
    @_tp.override
    def _getImageAccessor(  # pylint: disable=arguments-differ
        cls,
    ) -> _img.SvgImageAccessor:
        return _img.STEAM_GENERATOR_SVG

    def changeSize(self):
        width, height = self._getCappedWidthAndHeight()

        self._positionLabel()

        def scale(position: tuple[float, float]) -> list[float]:
            relativeX, relativeY = position
            return [relativeX * width, relativeY * height]

        self.origInputsPos = [
            scale(_HOT_IN_POSITION),
            scale(_STEAM_IN_POSITION),
        ]
        self.origOutputsPos = [
            scale(_HOT_OUT_POSITION),
            scale(_STEAM_OUT_POSITION),
        ]

        for port, position in zip(
            [*self.inputs, *self.outputs],
            [*self.origInputsPos, *self.origOutputsPos],
        ):
            port.setPos(*position)

        self.updateFlipStateH(self.flippedH)
        self.updateFlipStateV(self.flippedV)

        return width, height

    def _positionLabel(self) -> None:
        width, height = self._getCappedWidthAndHeight()
        labelWidth = self.label.boundingRect().width()
        self.label.setPos((width - labelWidth) / 2, height)

    def getInternalPiping(self) -> _ip.InternalPiping:
        hotInput = _mfn.PortItem("In", _mfn.PortItemDirection.INPUT)
        hotOutput = _mfn.PortItem("Out", _mfn.PortItemDirection.OUTPUT)
        hotPipe = _mfn.Pipe(hotInput, hotOutput, name="Hot")

        steamInput = _mfn.PortItem("In", _mfn.PortItemDirection.INPUT)
        steamOutput = _mfn.PortItem("Out", _mfn.PortItemDirection.OUTPUT)
        steamPipe = _mfn.Pipe(steamInput, steamOutput, name="Steam")

        modelPortItemsToGraphicalPortItem = {
            hotInput: self.inputs[0],
            hotOutput: self.outputs[0],
            steamInput: self.inputs[1],
            steamOutput: self.outputs[1],
        }

        return _ip.InternalPiping(
            [hotPipe, steamPipe], modelPortItemsToGraphicalPortItem
        )
