"""The temperatures a single pipe can lose heat to.

The weather base ddcks of the library (`data/ddck/Weather_SPF/weather_data_base*.ddck`) define them; other ddcks
refer to them with the prefix `weather`.
"""

import dataclasses as _dc
import typing as _tp


@_dc.dataclass(frozen=True)
class AmbientTemperature:
    label: str
    variableName: str


ROOM = AmbientTemperature("Room", "weatherTroom")
OUTDOOR_AIR = AmbientTemperature("Outdoor air", "weatherTamb")
GROUND = AmbientTemperature("Ground", "weatherTground")
USER = AmbientTemperature("User", "weatherTuser")

ALL: _tp.Sequence[AmbientTemperature] = [ROOM, OUTDOOR_AIR, GROUND, USER]

DEFAULT = ROOM

# The ambient of all single pipes before they had their own, and still that of the storage tanks.
LEGACY_VARIABLE_NAME = "TRoomStore"
