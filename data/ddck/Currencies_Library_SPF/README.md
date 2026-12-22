# Currencies_Library_SPF

Exchange rates to EUR (pytrnsys_gui#658).

## EUR in every simulation

Every simulation computes costs and prices in EUR, and the names say so: `ES_Cost_EURh`, prices in EUR/MWh. A unit
that is fixed is clearer for everybody than a name whose unit depends on a setting. Prices given in another currency
are converted to EUR when they are read; a result in another currency is converted outside the simulation, in the
post-processing, with the same rates.

## Rates

`currencies_nnc.ddck` defines the rates, in EUR per unit of the currency:

| Currency | Number | Rate | Default |
|---|---|---|---|
| EUR | 1 | `FxEUR_EUR` | 1 |
| CHF | 2 | `FxCHF_EUR` | 1/0.9370 |
| USD | 3 | `FxUSD_EUR` | 1/1.1300 |
| other | 4 | `FxOther_EUR` | none: set it in the config |

The defaults are the yearly means 2025 of the ECB euro reference rates (0.9370 CHF and 1.1300 USD per EUR), as
tabulated by the Bank of Finland. Update them once a year, with the year in the comment. A project sets its own
rate with a `deck` line, a value or a variable:

```
deck FxCHF_EUR 1.06
deck FxOther_EUR 1/11.7      # SEK
```

## Use

Include it once, global, with the price ddcks:

```
COMMON$ Currencies_Library_SPF/currencies_nnc global
```

Each price ddck has a currency switch (1 EUR, the default, 2 CHF, 3 USD, 4 other) and multiplies the prices it reads
by the rate of that currency:

| Price ddck | Switch | Converted |
|---|---|---|
| `EnergySources_Library_SPF/ES_cost_nnc` | `ES_PriceCur` | constant prices and the price file; not a price the config sets to a variable of another ddck (that one is in EUR already) |
| `Electrical_Library_SPF/ElPrices/ElPrices_nnc` (e.g. "as GRID1") | `GRID1PriceCur` | day-ahead price file and the constants added to it (`PriceElAdd`, `...AW`, `...Add`) |

A price ddck set to 4 (other) without `deck FxOther_EUR ...` stops the simulation: TRNSYS reports a division by zero
in the equation `<prefix>SetFxOther_EUR` (e.g. `ES_SetFxOther_EUR`, `GRID1SetFxOther_EUR`).

To add a currency with a default rate: one line here, one number more in the switch of the price ddcks.
