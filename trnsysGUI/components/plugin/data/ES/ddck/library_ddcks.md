# Block ES: energy sources and costs

This folder holds the ddcks of the project's energy sources and costs (e.g. `costs.ddck`). The block computes
nothing: pytrnsys sums what the ddcks declare with `@energysources(imp|exp, <SOURCE>, :)` into
`ES_<SOURCE>_Pf_imp` / `_Pf_exp` and prints them in `temp/ENERGY_SOURCES_MO.Prt` and `_HR.Prt`
(`bool addAutomaticEnergySources True` in the run config).

## Library ddcks of this block

The conversion of the energy sources is in the pytrnsys_gui ddck library, folder `EnergySources_Library_SPF`
(`data/ddck` of pytrnsys_gui). Include them in the run config, after the ddcks that declare energy sources, with a path
variable that points to that library (here `LIBRARY$`, e.g. `string LIBRARY$ "C:\...\pytrnsys_gui\data\ddck"`):

| ddck | include line | what |
|---|---|---|
| `ES_mass_nnc` | `LIBRARY$ EnergySources_Library_SPF/ES_mass_nnc global` | fuel mass of each fuel from its lower heating value |
| `ES_PE_nnc` | `LIBRARY$ EnergySources_Library_SPF/ES_PE_nnc global` | primary energy, non-renewable and total |
| `ES_CO2_nnc` | `LIBRARY$ EnergySources_Library_SPF/ES_CO2_nnc global` | CO2 of each source |
| `ES_cost_nnc` | `LIBRARY$ EnergySources_Library_SPF/ES_cost_nnc global` | prices (price file `es_prices_default.csv`, constant or hourly) and costs / revenues of each source |

The names start with `ES_`, the name of this block, so the ddcks are included `global`. Choose the fuel of each
component with `energySource <component> <SOURCE>` lines and change prices or factors with `deck` lines; see
`EnergySources_Library_SPF/README.md` in the library.

## Local ddcks of this block

List here the ddcks of this folder and what they do (e.g. `costs.ddck`: costs and revenues of the project on top of
`ES_cost_nnc`), and include them with the project's path variable, e.g. `PROJECT$ ES/costs global`.
