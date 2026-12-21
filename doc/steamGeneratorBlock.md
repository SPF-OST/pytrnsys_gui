# Steam generator block (SG): prototype and proposal

Prototype of a dedicated block for a kettle steam generator, for review before it is merged into `master`. First
user: the DigiSolar project Betera (parabolic trough field + pressurised-water storage feeding a kettle steam
generator in parallel with a gas steam boiler, on a 5 barg water-steam loop). Until now Betera draws the steam
generator with the generic heat exchanger block (`ExternalHx`, display name `Hx`), and all the steam physics live in
a project ddck.

![SteamGenerator next to ExternalHx and Boiler](steamGeneratorBlock.png)

## 1. What the prototype adds

| File | What |
| --- | --- |
| `trnsysGUI/SteamGenerator.py` | Block class `SteamGenerator` (a `BlockItemFourPorts`, like `ExternalHx`), 120 x 80 |
| `trnsysGUI/images/SteamGenerator.svg` | Icon: kettle shell with steam dome, U-tube bundle (hot side) at the bottom, feed water nozzle at the side |
| `trnsysGUI/images.py`, `trnsysGUI/blockItems/getBlockItem.py`, `trnsysGUI/components/factory.py` | Registered as component type `SteamGenerator`, default name `SG`, in the component library after `ExternalHx` |
| `data/ddck/Hydronics_SPF/Steam/SteamGeneratorKettle.ddck` | Library ddck template of the block (equation model, section 4) |
| `tests/trnsysGUI/diagram/testSteamGenerator.py`, `testGetBlockItem.py` | Default name, port names, port positions, icon size; creation through `createBlockItem` |

The block is a Python class like the other hydraulic components of the library (decision 1, section 7). It is saved and
loaded by `BlockItemFourPorts.encode` / `decode` (same JSON fields as `ExternalHx`), so it needs no serialization model
of its own.

Ports (block coordinates, all single pipes), named by their role (decision 2):

| Port | Position | Meaning |
| --- | --- | --- |
| `HotIn` | (0, 46) left, upper nozzle of the channel head | hot liquid in (e.g. from a storage) |
| `HotOut` | (0, 66) left, lower nozzle | hot liquid back |
| `SteamIn` | (120, 62) right, below the liquid level | feed water (x = 0) |
| `SteamOut` | (70, 0) top of the steam dome | saturated steam (x = 1) |

The names follow the heat pump blocks: one internal pipe per side, named by its role (`Cond`, `Evap` there; `Hot`,
`Steam` here), with the ports `In` and `Out`. `SteamIn` is the inlet of the steam side, i.e. the feed water. The pipe
names also name the hydraulic variables of the side in `hydraulic.ddck` (e.g. the mass flow `MSG1Hot_A`).

Both hot ports are on the left (U-tube bundle, decision 3).

## 2. Block definition: what is still missing for a definitive version

1. A properties dialog (double click) is not needed for the prototype: the model parameters are in the ddck. If
   variants come (once-through, superheater), choose them with a dialog or as separate component types.
2. Phase of each port: liquid for `HotIn`, `HotOut`, `SteamIn`, vapour for `SteamOut`. Today only the ddck knows it.
   With the `@x` placeholder (section 3, open question) the block would export it, and a diagram check could warn
   when a tee piece or valve joins streams of different phase.
3. The feed water stub is short (10 px) because the shell head is round; acceptable at diagram zoom (picture above).

## 3. Loop properties for a water-steam loop (`@tsat`, `@hfg`): proposal, still open

Today every loop has a fluid with constant `rho`, `cp`, `lambda`, `mu` (`hydraulicLoops/fluidLibrary.py`, exported as
`F<fluid>Rho`, `F<fluid>Cp`, ... and per loop `L<loop>Rho`, `L<loop>Cp` in `hydraulic.ddck`, `Export.exportFluids` /
`exportHydraulicLoops`). A phase change needs two more properties, which Betera defines by hand in
`ddck/fluids/steam_loop3.ddck` (`Lloop3TSat = 158.8`, `Lloop3Hfg = 2086`).

Proposal:

1. On the fluid: `Fluid` (`hydraulicLoops/_serialization.py`) gets two optional fields, `saturationTemperatureInC`
   and `evaporationEnthalpyInJPerKg` (new model version with a new UUID; the upgrade sets both to `None`). A fluid is
   "water-steam at 5 barg", so the saturation state belongs to it; the loop only chooses its fluid, as for `cp`.
   (Alternative: on the loop, if several loops share one water fluid at different pressures.)
2. The fluid library gets e.g. `steam5barg` (water liquid properties + TSat 158.8 C, hfg 2086 kJ/kg) and the Fluids
   dialog two optional columns. Possibly a "saturated steam at p" helper that fills TSat/hfg from the pressure
   (IAPWS-IF97, e.g. via `CoolProp` or a small table), to avoid typing steam-table values.
3. Export: `F<fluid>TSat`, `F<fluid>Hfg` (kJ/kg) in the fluids block, and per loop `L<loop>TSat = F<fluid>TSat`,
   `L<loop>Hfg = F<fluid>Hfg` (only for fluids that have them), names in `hydraulicLoops/names.py`.
4. Placeholders: `@tsat(<port>)` and `@hfg(<port>)` in `menus/projectMenu/placeholders.py`
   (`_createInputPlaceholdersDict`), only when the loop's fluid has them, plus the grammar in pytrnsys
   (`ddck.lark`, `replaceTokens`), like `@cp` / `@rho`. A ddck that uses `@tsat` on a loop without TSat fails at
   assembly with the usual "could not replace placeholders" message.
5. Phase flag `@x(<port>)`: exported as the constant 0 or 1 from the block's port (section 2, point 2). Then the
   energy rule `h = cp*T + x*hfg` is written once with placeholders only, and the same ddck works for a boiler, a
   steam generator and a steam consumer.

With 1.-5. the template's `TSat`, `Hfg`, `XSteamIn`, `XSteamOut` constants become `@tsat(SteamIn)`, `@hfg(SteamIn)`,
`@x(SteamIn)`, `@x(SteamOut)`, and `ddck/fluids/steam_loop3.ddck` disappears from Betera.

## 4. ddck template

`data/ddck/Hydronics_SPF/Steam/SteamGeneratorKettle.ddck`, the model of Betera's
`ddck/SG1/steam_generator_hx.ddck` made generic (local names, include it `as SG1`):

- Energy rule `h = cp*T + x*hfg`. Steam side `QSteam = MSteam*(CpSteam*(TSat - TSteamIn) + (XSteamOut - XSteamIn)*Hfg)`;
  the hot side gives exactly this heat: `THotOut = THotIn - QSteam/(MHot*CpHot)`. The energy of the loop is exact by
  construction, consistent with a boiler and a consumer that use the same rule.
- Capacity: kettle with effectiveness `EpsEv = 0.8` of the hot side against `TSat`, economizer with `EpsEco = 0.9` on
  the feed water side. `QPossible_kW` is what the block can evaporate; `QShort_kW = MAX(QSteam - QPossible, 0)` is a
  check that must stay ~0 (the control must send only the feed water the block can evaporate).
- Outputs: `@temp(HotOut)` (inlet temperature at zero flow), `@temp(SteamOut) = TSat`, `MSteam`, `QSteam_kW`.
- `TSat`, `Hfg` are constants until section 3 exists: override with `deck SG1TSat ...`, `deck SG1Hfg ...`.
- It parses with the pytrnsys ddck grammar; it has not been run in a simulation from the library yet (Betera runs
  the same equations from its project ddck).

For the definitive version:

1. Replace the constants by `@tsat`, `@hfg`, `@x` (section 3).
2. Energy balance: the block moves heat between two loops inside the system, so it has no `@energy` output (as the
   Type5 heat exchanger). If shell losses or a blow-down are modelled, they leave the system:
   `@energy(out, heat, SGLoss) = QLoss_kW`.
3. Variants: once-through (outlet quality from the heat available, `x = MIN(Q/(m*hfg), 1)`, needs a two-phase-capable
   consumer) and superheater (outlet above `TSat`, needs `cp` of the vapour: a third fluid property).
4. The printer writes `temp\SG_MO.Prt`; with two SG in one project use `assign temp\SG2_MO.Prt SG2unitPrtMo`.

## 5. Tests

On this branch: default name `SG`, role port names `HotIn`, `HotOut`, `SteamIn`, `SteamOut`, port positions at the
icon's nozzles, icon size = block size, creation through `createBlockItem` (`testGetBlockItem.py`). Checked by hand:
save and load of a flipped block keeps type, name, flip and port positions.

To add for the definitive version:

1. Placeholder export: a small test project (`tests/trnsysGUI/placeholders/data/...`) with a SG connected on both
   sides to two loops, expected `DdckPlaceHolderValues.json` with `HotIn` ... `SteamOut` (and, with section 3,
   `@tsat`, `@hfg`, `@x` only on the steam loop).
2. Deck export: the same project through `DckBuilder`, compare the assembled deck (`tests/trnsysGUI/diagram`
   pattern), so the template's placeholders are checked to resolve.
3. Fluid model upgrade: a diagram saved before `saturationTemperatureInC` loads and saves the new version.
4. Simulation check (in DigiSolar, not here): Betera with the SG block instead of `HX1` gives the same results.

## 6. Moving Betera to the block

After the merge, in the GUI: delete `HX1` (the generic Hx) in `Betera.json`, place a `SteamGenerator` named `SG1`,
reconnect the four pipes (the ports are in other places than on the Hx), and re-export `hydraulic.ddck` and
`DdckPlaceHolderValues.json`. Betera's `ddck/SG1/steam_generator_hx.ddck` then has to use the role names
(`@temp(HotIn)` instead of `@temp(Side1In)`, ...), or be replaced by the library template.

## 7. Decisions and open questions

Decided:

1. Block: a Python class like the other hydraulic components of the library (not a plugin component).
2. Port names by role: `HotIn`, `HotOut`, `SteamIn`, `SteamOut`.
3. U-tube layout: both hot ports on the left.
4. Merge: into `master` through a reviewed pull request, as a prototype.
5. Library folder of the template: a new folder `Hydronics_SPF/Steam`, for the steam components (steam generator
   now; the steam boiler and the steam consumer with condensate return, which Betera has as project ddcks today,
   can follow).

Open:

1. Saturation properties on the fluid (proposed) or on the loop, and typed values or a pressure-based steam-table
   helper (extra dependency, e.g. CoolProp)?
2. `@x` phase flag exported from the block's ports (proposed), or constants in each ddck?
