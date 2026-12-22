# Architecture notes

## Saved diagrams

1. Diagrams are saved as JSON. Most blocks and connections are written and read by a dataclass model based on
   `pytrnsys.utils.serialization`, e.g. `BlockItemModel`, `ValveModel` or `GenericBlockModel`. Some older blocks
   (e.g. `HeatPump`) still build their dicts by hand.
2. Models are versioned so that older projects still load: each model has a fixed `__version__` UUID. When a
   saved format changes, keep the old model, add a new one with a new UUID, return the old one from
   `getSupersededClass()` and convert it in `upgrade()`. `from_dict` falls back through these versions
   automatically.
3. Block dicts carry the `.__BlockDict__` key and connection dicts the `.__ConnectionDict__` key, so that
   `Decoder` can tell them apart. It also reads `BlockName` and `BlockDisplayName` (`RequiredDecoderFieldsMixin`)
   before any model is involved. For models, the `*UpgradableJsonSchemaMixin*` classes in
   `trnsysGUI/serialization.py` add and remove the key.
4. A new model's first version builds on `BlockItemUpgradableJsonSchemaMixinVersion0` (blocks). For what
   version 0 means and why `__version__` is optional, see `UpgradableJsonSchemaMixinVersion0` in
   `pytrnsys/utils/serialization.py`.
5. Models forbid additional properties. Don't extend one by subclassing its dataclass; see the docstring of
   `UpgradableJsonSchemaMixinVersion0` in `pytrnsys/utils/serialization.py` for why.
6. Annotate model fields with `typing.Optional` and `typing.Union`, not `X | Y`: `dataclasses_jsonschema` doesn't
   support PEP 604 unions, so such a field gets an empty schema (no validation) and every load warns. SonarCloud
   flags the old style; for suppressing that, see "SonarCloud" in `DEVELOPER-README.md`. For replacing the library,
   see #646.

## Blocks of the project: weather WTH, control CTR, energy sources ES

1. `WTH`, `CTR` and `ES` are plugin blocks (`trnsysGUI/components/plugin/data/<name>/`) with `standalone: true` (no
   ports, no terminals) and `single: true` (at most one per project, always named as their ddck folder, not
   renamable). The rules and the migration are in `trnsysGUI/components/singleBlocks.py`.
2. The weather ddcks are always in `ddck/WTH` and the control in `ddck/CTR`, where `Export user_control_default.ddck`
   and `Export pump_consumption_default.ddck` write. New projects start with both blocks. Files of a plugin's `ddck`
   folder are copied into the block's folder when it is placed (ES: `library_ddcks.md`, the library ddcks of the
   energy sources).
3. The block name is only the folder: the variable names don't change. Without `as`, pytrnsys takes the folder name
   as the namespace, so include lines of these folders name the former one (`WTH/... as weather`, `CTR/... as
   user_control`); "Update run.config" writes them so. The library's weather ddcks read `$weather...`.
4. Older projects: the pictures Weather and Control (`GraphicalItem`) load as the blocks WTH and CTR. If the project
   has `ddck/weather` or `ddck/user_control`, the GUI offers to move them into `WTH` / `CTR`, rewrite the include
   lines of the run configs under the project folder whose path variable points to the project's `ddck` folder
   (`PROJECT$` without definition included), and save. See #664.
5. A project whose `ddck/WTH`, `ddck/CTR` or `ddck/ES` holds files but has no such block gets the block on loading,
   above the diagram: WTH and CTR at the top left, ES at the top right (e.g. projects that had an `ES` folder before
   the block existed).
6. With the block ES, "Update run.config" (`trnsysGUI/configFileUpdater.py`) adds, before `end`, what is missing of
   `bool addAutomaticEnergySources True` (pytrnsys sums the `@energysources` declarations into
   `ES_<SOURCE>_Pf_imp|exp` and adds them at the end of the deck), the exchange rates of the prices
   (`Currencies_Library_SPF/currencies_nnc`, #658) and the four conversion ddcks of `EnergySources_Library_SPF`,
   with a path variable of the config that points to the GUI's ddck library or an added
   `string LIBRARY$`. Lines that are there keep their text; commented-out ones count as switched off.
