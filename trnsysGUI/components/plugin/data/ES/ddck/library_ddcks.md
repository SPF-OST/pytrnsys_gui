# Block ES: energy sources and costs

This folder holds what the project adds to the energy sources and costs of the library; usually nothing. The block
computes nothing: pytrnsys sums what the ddcks declare with `@energysources(imp|exp, <SOURCE>, :)` into
`ES_<SOURCE>_Pf_imp` / `_Pf_exp` and prints them in `temp/ENERGY_SOURCES_MO.Prt` and `_HR.Prt`
(`bool addAutomaticEnergySources True` in the run config), with the results of the library ddcks below for the
declared sources: per source `ES_<SOURCE>_Cost_EURh` (net, revenues negative), in total `ES_Cost_EURh` (net),
`ES_CostImp_EURh` (costs of what is bought) and `ES_Rev_EURh` (revenues of what is sold, positive). Renaming or
grouping them (e.g. wood and biogas as "bio") belongs in the post-processing, not in a ddck.

## Library ddcks of this block

The conversion of the energy sources is in the pytrnsys_gui ddck library, folder `EnergySources_Library_SPF`
(`data/ddck` of pytrnsys_gui). With this block in the diagram, the GUI's "Update run.config" adds what is missing,
before `end`: `bool addAutomaticEnergySources True`, the five lines below and, if no path variable of the config points
to that library, `string LIBRARY$ "C:\...\pytrnsys_gui\data\ddck"`. In another run config, add them by hand, after the
ddcks that declare energy sources. To leave one out, comment it out: the GUI then doesn't add it again.

| ddck | include line | what |
|---|---|---|
| `currencies_nnc` | `LIBRARY$ Currencies_Library_SPF/currencies_nnc global` | exchange rates to EUR, for prices in CHF, USD or another currency (`deck ES_PriceCur 2`); costs are in EUR |
| `ES_mass_nnc` | `LIBRARY$ EnergySources_Library_SPF/ES_mass_nnc global` | fuel mass of each fuel from its lower heating value |
| `ES_PE_nnc` | `LIBRARY$ EnergySources_Library_SPF/ES_PE_nnc global` | primary energy, non-renewable and total |
| `ES_CO2_nnc` | `LIBRARY$ EnergySources_Library_SPF/ES_CO2_nnc global` | CO2 of each source |
| `ES_cost_nnc` | `LIBRARY$ EnergySources_Library_SPF/ES_cost_nnc global` | prices (price file `es_prices_default.csv`, constant or hourly) and costs / revenues of each source |

The names start with `ES_`, the name of this block (the rates with `Fx`), so the ddcks are included `global`. Choose the fuel of each
component with `energySource <component> <SOURCE>` lines and change prices or factors with `deck` lines; see
`EnergySources_Library_SPF/README.md` in the library.

## Local ddcks of this block

A ddck here only for what the library can't know, e.g. fixed charges, a power tariff or costs split between owners.
List it here with what it does, and include it with the project's path variable after the library ddcks, e.g.
`PROJECT$ ES/tariff global`.
