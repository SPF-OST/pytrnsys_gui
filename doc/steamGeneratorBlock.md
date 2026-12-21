# Steam generator block (SG): state on this branch and proposal

Branch `steam-generator-block` (from `electrical_layer`). First user: the DigiSolar project Betera (parabolic trough
field + pressurised-water storage TES1 feeding a kettle steam generator in parallel with a gas steam boiler, on a
5 barg water-steam loop). Today Betera draws the steam generator with the generic heat exchanger block (`ExternalHx`,
display name `Hx`), and all the steam physics live in a project ddck.

![SteamGenerator next to ExternalHx and Boiler](steamGeneratorBlock.png)

## 1. What this branch adds (minimal version)

| File | What |
| --- | --- |
| `trnsysGUI/components/plugin/data/SteamGenerator/spec.yaml` | Plugin component `SteamGenerator`, default name `SG`, size 120 x 80, two connections `Side1`, `Side2` |
| `trnsysGUI/components/plugin/data/SteamGenerator/image.svg` | Icon: kettle shell with steam dome, U-tube bundle (hot side) at the bottom, feed water nozzle at the side |
| `data/ddck/Hydronics/Heat_Exchangers/SteamGeneratorKettle.ddck` | Library ddck template of the block (equation model, see section 4) |
| `tests/trnsysGUI/components/plugin/testSteamGenerator.py` | Port names, port positions on the border, single-pipe ports, icon size = block size |

It is a **plugin component** (data only: `spec.yaml` + `image.svg`), not a Python block class. Plugins are listed in the
component library automatically (`components/factory.py: _getPluginComponents`), get a ddck folder, are saved and
loaded by `PluginComponent`, and export their placeholders like every block with internal piping. No Python code
had to change.

Ports (positions in block coordinates, all single pipes):

| Port | Position | Meaning |
| --- | --- | --- |
| `Side1In` | (0, 46) left, upper nozzle of the channel head | hot liquid in (e.g. from TES1) |
| `Side1Out` | (0, 66) left, lower nozzle | hot liquid back |
| `Side2In` | (120, 62) right, below the liquid level | feed water (x = 0) |
| `Side2Out` | (70, 0) top of the steam dome | saturated steam (x = 1) |

The placeholder keys are therefore exactly those of `ExternalHx` (`Side1In`, `Side1Out`, `Side2In`, `Side2Out` with
`@temp`, `@mfr`, `@cp`, `@rho`, `@revtemp`): a ddck written for the Hx block works unchanged with the SG block.

## 2. Block definition (definitive)

Recommendation: **keep it a plugin component.** It needs no Python, it is the way new components are added in this
GUI (PTC, CHP, chiller, ...), and everything specific to steam is a matter of the ddck and of loop properties, not
of the graphics. A Python class (like `ExternalHx`, `BlockItemFourPorts`) would only be needed for a dialog of its
own (e.g. to choose kettle / once-through) or for a different port layout per variant; the plugin spec can grow a
second type for that instead (e.g. `SteamGeneratorOnceThrough`).

Still to decide or add for the definitive version:

1. Name: `SteamGenerator` / `SG` (this branch). Alternative `SolarSteamGenerator` / `SSG`; `SG` is short and matches
   Betera's `SG1`.
2. Port names: keep `Side1` / `Side2` (compatible with the Hx block, with `Type5.ddck` and with Betera), or name them
   by role, e.g. connections `Hot` and `Steam` giving `HotIn`, `HotOut`, `SteamIn`, `SteamOut`
   (`getQualifiedPortName`). Role names read better in the ddck, but `SteamIn` is feed *water*. Proposal: keep
   `Side1`/`Side2`; the ddck comments name the roles.
3. Phase of each port: add an optional `phase: liquid | vapour` to `Port` in
   `components/plugin/specification/model.py` (default `liquid`), set `vapour` on `Side2Out`. Used by the export
   (section 3) and by a check that a tee piece or valve never joins streams of different phase.
4. Icon: the flipped/rotated versions come for free. The feed water stub is short (10 px) because the shell head is
   round; acceptable at diagram zoom, see the picture above.

## 3. Loop properties for a water-steam loop (`@tsat`, `@hfg`)

Today every loop has a fluid with constant `rho`, `cp`, `lambda`, `mu` (`hydraulicLoops/fluidLibrary.py`, exported as
`F<fluid>Rho`, `F<fluid>Cp`, ... and per loop `L<loop>Rho`, `L<loop>Cp` in `hydraulic.ddck`, `Export.exportFluids` /
`exportHydraulicLoops`). A phase change needs two more properties, which Betera defines by hand in
`ddck/fluids/steam_loop3.ddck` (`Lloop3TSat = 158.8`, `Lloop3Hfg = 2086`).

Proposal:

1. `Fluid` (`hydraulicLoops/_serialization.py`) gets two optional fields, `saturationTemperatureInC` and
   `evaporationEnthalpyInJPerKg` (new model version with a new UUID; the upgrade sets both to `None`).
2. The fluid library gets e.g. `steam5barg` (water liquid properties + TSat 158.8 C, hfg 2086 kJ/kg) and the Fluids
   dialog two optional columns. Possibly a "saturated steam at p" helper that fills TSat/hfg from the pressure
   (IAPWS-IF97, e.g. via `CoolProp` or a small table), to avoid typing steam-table values.
3. Export: `F<fluid>TSat`, `F<fluid>Hfg` (kJ/kg) in the fluids block, and per loop `L<loop>TSat = F<fluid>TSat`,
   `L<loop>Hfg = F<fluid>Hfg` (only for fluids that have them), names in `hydraulicLoops/names.py`.
4. Placeholders: `@tsat(<port>)` and `@hfg(<port>)` in `menus/projectMenu/placeholders.py`
   (`_createInputPlaceholdersDict`), only when the loop's fluid has them, plus the grammar in pytrnsys
   (`ddck.lark`, `replaceTokens`), like `@cp` / `@rho`. A ddck that uses `@tsat` on a loop without TSat fails at
   assembly with the usual "could not replace placeholders" message.
5. Phase flag: `@x(<port>)` exported as the constant 0 or 1 from the port's `phase` (section 2, point 3). Then the
   energy rule `h = cp*T + x*hfg` is written once with placeholders only, and the same ddck works for a boiler, a
   steam generator and a steam consumer.

With 1.-5. the template's `TSat`, `Hfg`, `XSide2In`, `XSide2Out` constants become `@tsat(Side2In)`, `@hfg(Side2In)`,
`@x(Side2In)`, `@x(Side2Out)`, and `ddck/fluids/steam_loop3.ddck` disappears from Betera.

## 4. ddck template

`data/ddck/Hydronics/Heat_Exchangers/SteamGeneratorKettle.ddck`, the model of Betera's
`ddck/SG1/steam_generator_hx.ddck` made generic (local names, include it `as SG1`):

- Energy rule `h = cp*T + x*hfg`. Steam side `QSide2 = MSide2*(CpSide2*(TSat - TSide2In) + (XSide2Out - XSide2In)*Hfg)`;
  the hot side gives exactly this heat: `TSide1Out = TSide1In - QSide2/(MSide1*CpSide1)`. The energy of the loop is
  exact by construction, consistent with a boiler and a consumer that use the same rule.
- Capacity: kettle with effectiveness `EpsEv = 0.8` of the hot side against `TSat`, economizer with `EpsEco = 0.9` on
  the feed water side. `QPossible_kW` is what the block can evaporate; `QShort_kW = MAX(QSide2 - QPossible, 0)` is a
  check that must stay ~0 (the control must send only the feed water the block can evaporate).
- Outputs: `@temp(Side1Out)` (inlet temperature at zero flow), `@temp(Side2Out) = TSat`, `MSteam`.
- `TSat`, `Hfg` are constants until section 3 exists: override with `deck SG1TSat ...`, `deck SG1Hfg ...`.

For the definitive version:

1. Replace the constants by `@tsat`, `@hfg`, `@x` (section 3).
2. Energy balance: the block moves heat between two loops inside the system, so it has no `@energy` output (as the
   Type5 heat exchanger). If the shell losses or a blow-down are modelled, they leave the system:
   `@energy(out, heat, SGLoss) = QLoss_kW`. Proposal: print `QSide1_kW`, `QSide2_kW` and the check `QShort_kW`, no
   `@energy` as long as the model has no losses.
3. Variants: once-through (no kettle, outlet quality from the heat available: `x = MIN(Q/(m*hfg), 1)`, needs a
   two-phase-capable consumer) and superheater (outlet above `TSat`, needs `cp` of the vapour: a third fluid property).
4. The printer writes `temp\SG_MO.Prt`; with two SG in one project use `assign temp\SG2_MO.Prt SG2unitPrtMo` or
   name the file after the component once pytrnsys offers the component name as a token.

## 5. Tests to add

1. On this branch: specification (port names, single pipes, border, icon size). Also covered by
   `testAllPluginSpecificationsLoad` (`tests/trnsysGUI/electrical/testElectrical.py`).
2. Placeholder export: a small test project (`tests/trnsysGUI/placeholders/data/...`) with a SG connected on both
   sides to two loops, expected `DdckPlaceHolderValues.json` with `Side1In` ... `Side2Out` (and, with section 3,
   `@tsat`, `@hfg`, `@x` only on the steam loop).
3. Deck export: the same project through `DckBuilder`, compare the assembled deck (`tests/trnsysGUI/diagram`
   pattern), so the template's placeholders are checked to resolve.
4. Fluid model upgrade: a diagram saved before `saturationTemperatureInC` loads and saves the new version.
5. Simulation check (in DigiSolar, not here): Betera with the SG block instead of `HX1` gives the same results.

## 6. Moving Betera to the block

Not done on this branch (GUI exports are not edited by hand): in the GUI, delete `HX1` (the generic Hx) in
`Betera.json`, place a `SteamGenerator` named `SG1`, reconnect the four pipes (the ports are in other places than on
the Hx), and re-export `hydraulic.ddck` and `DdckPlaceHolderValues.json`. `ddck/SG1/steam_generator_hx.ddck` keeps
working since the port names are the same.

## 7. Open questions for the user

1. Plugin component (proposed) or a Python block class with a dialog of its own?
2. Port names `Side1`/`Side2` (proposed, Hx compatible) or role names (`Hot`, `Steam`)?
3. Port layout: hot side both on the left (U-tube, this branch) or in left / out right like the Hx block?
4. Loop properties: add `TSat`/`hfg` to the fluid (proposed) or to the loop? With a pressure-based steam-table helper
   (extra dependency, e.g. CoolProp) or typed values?
5. `@x` phase flag from the port spec (proposed) or constants in each ddck?
6. Should the template live in the ddck library at `Hydronics/Heat_Exchangers` or in a new `Steam` folder (steam
   boiler, consumer, condensate return of Betera could join it)?
7. Merge target: `electrical_layer` (this branch's base) or `master` directly? The block does not depend on the
   electrical layer.
