"""How electrical connections are saved in the diagram (`"electricalConnections"`)."""

import dataclasses as _dc
import typing as _tp
import uuid as _uuid

import pytrnsys.utils.serialization as _ser


@_dc.dataclass
class TerminalReference(_ser.UpgradableJsonSchemaMixinVersion0):
    blockId: int  # `trnsysId` of the component that owns the terminal
    terminal: str

    @classmethod
    def getVersion(cls) -> _uuid.UUID:
        return _uuid.UUID("e44a06de-a776-42c0-a878-6fdfc097664c")


@_dc.dataclass
class ElectricalConnectionModelVersion0(
    _ser.UpgradableJsonSchemaMixinVersion0
):
    """Saved before the terminals' directions decided the direction of a connection."""

    name: str
    fromTerminal: TerminalReference
    toTerminal: TerminalReference

    @classmethod
    def field_mapping(cls) -> dict[str, str]:
        return {"fromTerminal": "from", "toTerminal": "to"}

    @classmethod
    def getVersion(cls) -> _uuid.UUID:
        return _uuid.UUID("119fc7d2-496e-41df-884f-81a762872e24")


@_dc.dataclass
class ElectricalConnectionModel(_ser.UpgradableJsonSchemaMixin):
    """The two terminals in no particular order: their directions (`in`, `out`) orient the connection."""

    name: str
    terminal1: TerminalReference
    terminal2: TerminalReference

    @classmethod
    def upgrade(
        cls, superseded: _ser.UpgradableJsonSchemaMixinVersion0
    ) -> "ElectricalConnectionModel":
        assert isinstance(superseded, ElectricalConnectionModelVersion0)

        return ElectricalConnectionModel(
            superseded.name, superseded.fromTerminal, superseded.toTerminal
        )

    @classmethod
    def getSupersededClass(
        cls,
    ) -> _tp.Type[_ser.UpgradableJsonSchemaMixinVersion0]:
        return ElectricalConnectionModelVersion0

    @classmethod
    def getVersion(cls) -> _uuid.UUID:
        return _uuid.UUID("109c4564-85cf-4e7c-85c5-5c7676b18260")
