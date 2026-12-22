import collections.abc as _cabc
import typing as _tp

import pydantic as _pc

PortType = _tp.Literal["standard", "hot", "cold"]


def _nameMustBeCapitalized(what: str, name: str | None) -> str | None:
    if name is None:
        return None

    if name != name.capitalize():
        raise ValueError(f"{what} names must be capitalized.")

    return name


class Port(_pc.BaseModel):
    name: str | None = None
    position: tuple[int, int]
    type: PortType = "standard"

    @_pc.field_validator("name")
    @classmethod
    def nameMustBeCapitalized(cls, name: str | None) -> str | None:
        return _nameMustBeCapitalized(cls.__name__, name)


class NodeBase(_pc.BaseModel):
    name: str | None = None

    @_pc.field_validator("name")
    @classmethod
    def _nameMustBeCapitalized(cls, name: str | None) -> str | None:
        return _nameMustBeCapitalized(cls.__name__, name)


class Connection(NodeBase):
    input: Port
    output: Port


class TeePiece(NodeBase):
    input: Port
    output0: Port
    output1: Port

    @_pc.field_validator("name")
    @classmethod
    def _nameMustBeCapitalized(cls, name: str | None) -> str | None:
        return _nameMustBeCapitalized(cls.__name__, name)


ElectricalTerminalDirection = _tp.Literal["in", "out"]


class ElectricalTerminal(_pc.BaseModel):
    """A purple terminal of the electrical layer. Its direction says which sign of the power is positive: power
    received for `in`, power delivered for `out`. Power may flow both ways (e.g. a battery), as a negative value.
    """

    name: str
    position: tuple[int, int]
    direction: ElectricalTerminalDirection

    @_pc.field_validator("name")
    @classmethod
    def _nameMustBeCapitalizedAndAlphanumeric(cls, name: str) -> str:
        if not (name[:1].isupper() and name.isalnum()):
            raise ValueError(
                f"{cls.__name__} names must start with a capital letter and contain only letters and digits."
            )
        return name


class Specification(_pc.BaseModel):
    defaultName: str
    description: str
    connections: _cabc.Sequence[Connection] | None = None
    teePieces: _cabc.Sequence[TeePiece] | None = _pc.Field(
        alias="tee-pieces", default=None
    )
    electricalTerminals: _cabc.Sequence[ElectricalTerminal] | None = _pc.Field(
        alias="electrical-terminals", default=None
    )
    size: tuple[int, int]
    standalone: bool = False
    """A block without ports and terminals (e.g. the energy sources and costs ES): only its ddck folder."""
    single: bool = False
    """At most one per project, always named `defaultName`, which is also its ddck folder (e.g. WTH, CTR, ES)."""

    @_pc.model_validator(mode="after")
    def _oneConnectionTeePieceOrElectricalTerminalMustBeGiven(
        self,
    ) -> _tp.Self:
        if self.standalone:
            return self

        if (
            not self.connections
            and not self.teePieces
            and not self.electricalTerminals
        ):
            raise ValueError(
                "At least one connection, T-piece or electrical terminal must be specified."
            )

        return self

    @_pc.model_validator(mode="after")
    def _connectionOrTeePieceCanOmitNameOnlyIfSingle(self) -> _tp.Self:
        connections = self.connections or []
        teePieces = self.teePieces or []

        connectionsAndTeePieces = [*connections, *teePieces]
        hasWithoutName = any(
            tc for tc in connectionsAndTeePieces if not tc.name
        )
        nTeePiecesAndConnections = len(connectionsAndTeePieces)

        if hasWithoutName and nTeePiecesAndConnections > 1:
            raise ValueError(
                "A connection or tee piece can only not have a name if there "
                "is only a single tee piece or single connection."
            )

        return self
