# EnergySources_Library_SPF

Conversion of the energy sources at the system boundary (pytrnsys_gui#657) into fuel mass, primary energy, CO2 and
costs. Needs pytrnsys with `@energysources` (pytrnsys#657 branch until it is merged).
The ddcks end in `_nnc`: their names follow the new naming convention (`ES_<ACR>_<magnitude>_<unit>`).

## How it fits together

1. Each component ddck declares what crosses the system boundary, in its section "outputs to energy sources":

   ```
   @energysources(imp, SOLAR, :) = IT_Inc_kJhm2/3600*ACollAp
   @energysources(imp, FUEL, :) = PFuel_kW        ! multi-fuel ddck: the fuel is chosen in the run config
   @energysources(exp, GRID_PV, :) = PelPvSurplus_kW
   ```

   `imp`: enters the system, `exp`: leaves it; `:` = the component (the third argument can be left out). The
   declaration becomes `ES_<SOURCE>_Pf_<imp|exp>_<component>` [kW].
2. In the run config:

   ```
   bool addAutomaticEnergySources True
   # sources: SOLAR SOLART SOLARPV GRID GRID_PV GRID_CHP NG OIL LPG COAL LIGNITE WOODCHIP PELLET BIOGAS BIOOIL H2 DH
   #          WASTEHEAT OTHEREL OTHERTH DUMMY1 DUMMY2 DUMMY3; NONE: not counted (e.g. an electric heater)
   energySource KK1 WOODCHIP
   energySource BHKW BIOGAS
   ```

   pytrnsys replaces the `FUEL` of each component by its source, checks the declarations (unknown source, wrong
   direction, `FUEL` without `energySource` line: error) and adds the totals `ES_<SOURCE>_Pf_imp` /
   `ES_<SOURCE>_Pf_exp` of all sources (0 if no ddck declares one) and two printers:
   `ENERGY_SOURCES_MO.Prt` (monthly) with the totals and declarations of the declared sources and, for these sources
   only, the results of the ddcks below that are in the deck, plus their overall totals; `ENERGY_SOURCES_HR.Prt`
   (hourly) with the declared totals and the overall totals. The ddcks below have no printers of their own: printing
   all 23 sources would exceed TRNSYS's limit of 750 printer inputs in a large deck.
   It also warns about a `deck` line whose name is not in the deck (typo in a factor name).
3. The ddcks of this folder convert the totals. Include the ones you need, global, after all components and before
   `end.ddck`:

   ```
   COMMON$ EnergySources_Library_SPF/ES_mass_nnc global
   COMMON$ EnergySources_Library_SPF/ES_PE_nnc global
   COMMON$ EnergySources_Library_SPF/ES_CO2_nnc global
   COMMON$ EnergySources_Library_SPF/ES_cost_nnc global
   ```

   `ES_cost_nnc` uses the exchange rates of `Currencies_Library_SPF/currencies_nnc`: include it once, global, before
   (`COMMON$ Currencies_Library_SPF/currencies_nnc global`).

| Ddck | Per source | Total | Factors |
|---|---|---|---|
| `ES_mass_nnc` | `ES_<ACR>_Mfr_kgh` (fuels) | – | `ES_<ACR>_LHV_kJkg` |
| `ES_PE_nnc` | `ES_<ACR>_PPE`, `ES_<ACR>_PPEtot` [kW] | `ES_PPE`, `ES_PPEtot` | `ES_<ACR>_fPE`, `ES_<ACR>_fPEtot` |
| `ES_CO2_nnc` | `ES_<ACR>_CO2_kgh` | `ES_CO2_kgh` | `ES_<ACR>_fCO2_gCO2kWh` |
| `ES_cost_nnc` | `ES_<ACR>_Cost_EURh` | `ES_Cost_EURh` (net), `ES_CostImp_EURh`, `ES_Rev_EURh` | `ES_<ACR>_Price`, `ES_<ACR>_Price_exp` [EUR/MWh] |

Costs: an export is a revenue, so `ES_<ACR>_Cost_EURh` and `ES_Cost_EURh` are net (revenues negative).
`ES_CostImp_EURh` is the cost of what is bought and `ES_Rev_EURh` the revenue of what is sold, positive:
`ES_Cost_EURh = ES_CostImp_EURh - ES_Rev_EURh`. A project needs no costs ddck of its own for this; one in the block's
folder `ES` only for what the library can't know (fixed charges, a power tariff, costs split between owners).

## Sources

Acronyms of the SPF naming convention for simulations (`naming_convention.md`, section 9.1). The list is the same in pytrnsys
(`pytrnsys.trnsys_util.energySources.DIRECTIONS_BY_SOURCE`) and in these ddcks.

- `SOLAR` is the radiation on the gross area (information); `SOLART` and `SOLARPV` are part of it, so only these two
  carry a primary energy factor (the sun is counted once).
- Exports are credited (negative primary energy, CO2, cost). `GRID_PV` and `GRID_CHP` are electricity sold with
  their own price (e.g. two meters, or two contracts); their factors are the grid's. A plant with one meter and one
  sale price uses `GRID` exp.
- `DUMMY1`, `DUMMY2`, `DUMMY3`: free sources of a project. Say in a comment of the config what they are and set
  their factors and prices with `deck` lines (`deck ES_DUMMY1_fCO2_gCO2kWh 95`).
- Hydrogen: defaults for grey hydrogen (steam reforming of natural gas, no capture), derived in the ddcks; set
  others for green hydrogen.
- District heat and waste heat have no default (factors of the network or the process): set them in the config.

## Factors

- Primary energy, non-renewable `fPE`: GEG 2024 Annex 4 (naming_convention.md 9.3).
- Primary energy, total `fPEtot`: DIN V 18599-1:2018 Table A.1, the standard the GEG values are based on. The total
  gives the whole primary energy and the renewable share `(ES_PPEtot - ES_PPE)/ES_PPEtot`; the non-renewable factor
  alone makes wood (0.2) or solar (0) look free.
- CO2: life cycle CO2eq of GEG 2024 Annex 9; the direct combustion CO2 of IPCC 2006 is in the comments. Grid per
  country: naming_convention.md 9.4.
- Lower heating values: IPCC 2006 Vol. 2 Table 1.2 unless the ddck says otherwise.

All values are to be checked against the source texts. All factors are equations, so the config can set a value or a
variable: `deck ES_GRID_fCO2_gCO2kWh 103` or `deck ES_GRID_fCO2_gCO2kWh GridCO2Hr`.

## Prices: constant or dynamic

`ES_cost_nnc` always reads the price file with a Type 9; per price a flag chooses:

```
deck ES_WOODCHIP_PriceMode 0         # 0: constant (default)
deck ES_WOODCHIP_PriceConst 30       #    EUR/MWh
deck ES_NG_PriceMode 1               # 1: dynamic, column ES_NG_Price of the price file
deck ES_GRID_Price GRID1PriceEl      # or a variable of another ddck (here the day-ahead of ElPrices_nnc)
deck ES_GRID_PV_PriceConst_exp 70    # sale price of the PV electricity
```

The default file `es_prices_default.csv` has one line per year (`ES_PriceDt_h` 8760) for 30 years, all 0, with one
column per price (header line 1). A project file with the same columns, e.g. hourly:

```
replace $"es_prices_default.csv"$"ASSIGN C:\...\my_prices.csv unitReadESPrices"
deck ES_PriceDt_h 1
```

`replace` swaps the whole line that contains the text, so give the whole `ASSIGN` line.

## Currency

Costs and prices are in EUR in every simulation (pytrnsys_gui#658, see `Currencies_Library_SPF/README.md`). Prices in
another currency are converted when read: `ES_PriceCur` 1 EUR (default), 2 CHF, 3 USD, 4 other, for the constant
prices and the price file together:

```
deck ES_PriceCur 2                   # the constant prices and the price file are in CHF
deck ES_WOODCHIP_PriceConst 32       #    CHF/MWh, used as 32/0.9370 = 34.2 EUR/MWh
```

A price set to a variable of another ddck (`deck ES_GRID_Price GRID1PriceEl`) is taken as it is: it is in EUR
already. With 4 and no `deck FxOther_EUR ...` the simulation stops with a division by zero in `ES_SetFxOther_EUR`.

## Changing the list of sources

The four ddcks and the price file are generated from one table by `dev-tools/generateEnergySourcesDdcks.py`
(run it from the top-level directory). A new source has to be added in pytrnsys (`DIRECTIONS_BY_SOURCE`) and in that
table, and the ddcks regenerated. Until then, use a `DUMMY`.
