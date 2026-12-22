"""Writes the energy source conversion ddcks of data/ddck/EnergySources_Library_SPF from one table of all sources.

Run from the top-level directory after changing the table:

    python dev-tools/generateEnergySourcesDdcks.py

The sources and their directions must match `DIRECTIONS_BY_SOURCE` of `pytrnsys.trnsys_util.energySources`. The
ddcks have no printers: pytrnsys prints the results of the declared sources in ENERGY_SOURCES_MO/HR.
"""

# The description strings are the lines of the ddcks, one string per line.
# pylint: disable=line-too-long

import pathlib
import typing as _tp

OUT = pathlib.Path("data") / "ddck" / "EnergySources_Library_SPF"

IMP, EXP = "imp", "exp"


class S(_tp.NamedTuple):
    """One energy source: acronym, description, directions, lower heating value and its source, factors."""

    acr: str
    desc: str
    dirs: tuple[str, ...]
    lhv: _tp.Optional[float] = None
    lhvSrc: str = ""
    fPE: float = 0
    fPEtot: float = 0
    fCO2: float = 0
    ipcc: str = "0"
    note: str = ""
    credit: _tp.Optional[str] = (
        None  # source whose factors an export is credited with (default: itself)
    )


DIN = "DIN V 18599-1:2018 Table A.1"
H2_NOTE = (
    "grey hydrogen from natural gas (SMR, no capture), derived: CO2 10 kgCO2/kgH2 (IEA, The Future of Hydrogen,"
    " 2019) / 33.3 kWh/kg = 300; PE = natural gas 1.1 / SMR efficiency 0.76 = 1.45. Green hydrogen: set the"
    " factors of its electricity / its efficiency"
)
SOURCES = [
    S(
        "SOLAR",
        "solar radiation on the gross area (information; SOLART and SOLARPV are part of it)",
        (IMP,),
    ),
    S(
        "SOLART",
        "solar heat produced by the collectors",
        (IMP,),
        fPEtot=1.0,
        note=f"fPEtot {DIN}",
    ),
    S(
        "SOLARPV",
        "PV electricity produced",
        (IMP,),
        fPEtot=1.0,
        note=f"fPEtot {DIN}",
    ),
    S(
        "GRID",
        "grid electricity",
        (IMP, EXP),
        fPE=1.8,
        fPEtot=2.8,
        fCO2=560,
        ipcc="-",
        note="Germany (GEG 2024); per country: naming_convention.md 9.4",
    ),
    S(
        "GRID_PV",
        "PV electricity sold to the grid (own price)",
        (EXP,),
        credit="GRID",
    ),
    S(
        "GRID_CHP",
        "CHP electricity sold to the grid (own price)",
        (EXP,),
        credit="GRID",
    ),
    S(
        "NG",
        "natural gas",
        (IMP,),
        48000,
        "IPCC 2006 Vol. 2 Table 1.2",
        1.1,
        1.1,
        240,
        "202",
    ),
    S(
        "OIL",
        "heating oil",
        (IMP,),
        43000,
        "IPCC 2006 Vol. 2 Table 1.2 (gas/diesel oil)",
        1.1,
        1.1,
        310,
        "267",
    ),
    S(
        "LPG",
        "liquefied petroleum gas",
        (IMP,),
        47300,
        "IPCC 2006 Vol. 2 Table 1.2",
        1.1,
        1.1,
        270,
        "227",
    ),
    S(
        "COAL",
        "hard coal",
        (IMP,),
        25800,
        "IPCC 2006 Vol. 2 Table 1.2 (other bituminous coal)",
        1.1,
        1.1,
        400,
        "341",
    ),
    S(
        "LIGNITE",
        "lignite",
        (IMP,),
        11900,
        "IPCC 2006 Vol. 2 Table 1.2",
        1.2,
        1.2,
        430,
        "364",
    ),
    S(
        "WOODCHIP",
        "wood (chips, logs)",
        (IMP,),
        15600,
        "IPCC 2006 Vol. 2 Table 1.2 (wood/wood waste); wet chips less",
        0.2,
        1.2,
        20,
        "0 (biogenic)",
    ),
    S(
        "PELLET",
        "wood pellets",
        (IMP,),
        16500,
        "EN ISO 17225-2, class A1 minimum",
        0.2,
        1.2,
        20,
        "0 (biogenic)",
    ),
    S(
        "BIOGAS",
        "biogas",
        (IMP,),
        18000,
        "about 60 % CH4, as HVAC_Library_SPF/chp_nnc",
        1.1,
        1.5,
        140,
        "0 (biogenic)",
        note="fPE GEG 2024 (DIN: 0.5)",
    ),
    S(
        "BIOOIL",
        "bio oil",
        (IMP,),
        27400,
        "IPCC 2006 Vol. 2 Table 1.2 (other liquid biofuels)",
        1.1,
        1.5,
        210,
        "0 (biogenic)",
        note="fPE GEG 2024 (DIN: 0.5)",
    ),
    S(
        "H2",
        "hydrogen",
        (IMP,),
        120000,
        "physical LHV",
        1.45,
        1.45,
        300,
        "0 (direct)",
        note=H2_NOTE,
    ),
    S(
        "DH",
        "district heat",
        (IMP, EXP),
        ipcc="-",
        note="no default: factors of the network, set them in the config",
    ),
    S(
        "WASTEHEAT",
        "waste heat",
        (IMP,),
        ipcc="-",
        note="project-specific, set it in the config",
    ),
    S(
        "OTHEREL",
        "other renewable electricity on site (wind, mini hydro)",
        (IMP,),
        fPEtot=1.0,
        note=f"fPEtot {DIN}",
    ),
    S(
        "OTHERTH",
        "other renewable heat on site (geothermal)",
        (IMP,),
        fPEtot=1.0,
        note=f"fPEtot {DIN}",
    ),
] + [
    S(
        f"DUMMY{i}",
        f"free source {i}: name it in a comment of the config and set its factors and prices",
        (IMP, EXP),
        lhv=0,
        lhvSrc="set it in the config (0: no mass)",
    )
    for i in (1, 2, 3)
]

FLOWS = [(s.acr, d) for s in SOURCES for d in s.dirs]


def pf(acr, d):
    return f"ES_{acr}_Pf_{d}"


def header(name, lines):
    return "\n".join(
        [
            "*******************************",
            f"**BEGIN {name}.ddck",
            "*******************************",
            "",
            "*****************************************",
            "** Contact person : I. Gurruchaga",
            "** Creation date  : 22.12.2026",
            "** Last changes   : 22.12.2026, IG: pytrnsys_gui#657 (energy sources), generated from one table of all sources",
            "*****************************************",
            "",
            "***************************************************************************",
            "** Description:",
        ]
        + [f"** {l}" if l else "**" for l in lines]
        + [
            "***************************************************************************",
            "",
        ]
    )


COMMON = [
    "Include it global, after all components and before end.ddck (the names start with ES_ already), and switch on",
    "the energy sources of pytrnsys in the run config:",
    "   bool addAutomaticEnergySources True",
    "   COMMON$ EnergySources_Library_SPF/<this ddck> global",
    "pytrnsys sums what the ddcks declare with @energysources(imp|exp, <source>, :) into ES_<ACR>_Pf_imp (entering)",
    "and ES_<ACR>_Pf_exp (leaving) [kW], 0 for a source no ddck declares. Sources (naming_convention.md 9.1):",
    "   " + " ".join(s.acr for s in SOURCES[:12]),
    "   " + " ".join(s.acr for s in SOURCES[12:]),
    "DUMMY1..3: free sources of a project, with factors and prices set in the config (deck ES_DUMMY1_fPE 1.3).",
    "Factors are EQUATIONS, not CONSTANTS, so that a config line can set a value or a variable:",
    "   deck ES_GRID_fCO2_gCO2kWh 103     or     deck ES_GRID_fCO2_gCO2kWh GridCO2Hr",
    "pytrnsys warns about a deck line whose name is not in the deck (typo).",
]


PRINT_NOTE = [
    "** No printer here: pytrnsys prints the results of the declared sources and the totals in",
    "** temp\\ENERGY_SOURCES_MO.Prt (monthly) and the totals in temp\\ENERGY_SOURCES_HR.Prt (hourly).",
    "",
]


def footer(name):
    return [
        "*******************************",
        f"**END {name}.ddck",
        "*******************************",
        "",
    ]


def comment(s, extra=""):
    parts = (
        [s.desc] + ([extra] if extra else []) + ([s.note] if s.note else [])
    )
    return "! " + "; ".join(parts)


def creditLines(factor, unit=""):
    """Export factors: ES_<ACR>_<factor>_exp[_unit] = factor of the source it is credited like."""
    lines = []
    for s in SOURCES:
        if EXP in s.dirs:
            ref = s.credit or s.acr
            lines.append(
                f"ES_{s.acr}_{factor}_exp{unit} = ES_{ref}_{factor}{unit}   ! credit of the {s.acr} exported"
            )
    return lines


def conversion(s, result, factor, unit="", scale=""):
    terms = []
    if IMP in s.dirs:
        terms.append(f"{pf(s.acr, IMP)}*ES_{s.acr}_{factor}{unit}")
    if EXP in s.dirs:
        terms.append(f"{pf(s.acr, EXP)}*ES_{s.acr}_{factor}_exp{unit}")
    expr = " - ".join(terms) if IMP in s.dirs else "-" + terms[0]
    return f"ES_{s.acr}_{result} = ({expr}){scale}"


def importFactorLines(factor, unit, valueOf, extraOf=lambda s: ""):
    return [
        f"ES_{s.acr}_{factor}{unit} = {valueOf(s)}   {comment(s, extraOf(s))}"
        for s in SOURCES
        if IMP in s.dirs
    ]


def writeMass():
    name = "ES_mass_nnc"
    fuels = [s for s in SOURCES if s.lhv is not None]
    lines = [
        header(
            name,
            [
                "Energy to mass: fuel mass flow of each fuel at the system boundary, from its lower heating value (LHV):",
                "   ES_<ACR>_Mfr_kgh = ES_<ACR>_Pf_imp*3600/ES_<ACR>_LHV_kJkg",
                "Defaults to check against the source texts (as naming_convention.md 9.3 says for all factors). A fuel of",
                "another quality: deck ES_WOODCHIP_LHV_kJkg 12500 (e.g. chips with 30 % water). A DUMMY with LHV 0 gives no mass.",
                "",
            ]
            + COMMON,
        )
    ]
    lines += ["EQUATIONS #", "** lower heating values [kJ/kg]"]
    lines += [
        f"ES_{s.acr}_LHV_kJkg = {s.lhv}   ! {s.desc}: {s.lhvSrc}"
        for s in fuels
    ]
    lines += ["", "EQUATIONS #", "** fuel mass flows [kg/h]"]
    lines += [
        f"ES_{s.acr}_Mfr_kgh = GT(ES_{s.acr}_LHV_kJkg,0)*{pf(s.acr, IMP)}*3600/MAX(ES_{s.acr}_LHV_kJkg,1)"
        for s in fuels
    ]
    lines += [""] + PRINT_NOTE + footer(name)
    (OUT / f"{name}.ddck").write_text("\n".join(lines), encoding="utf-8")


def writePe():
    name = "ES_PE_nnc"
    lines = [
        header(
            name,
            [
                "Primary energy of the energy sources [kW], an exported source is credited (negative):",
                "   ES_<ACR>_PPE    = ES_<ACR>_Pf_imp*ES_<ACR>_fPE    - ES_<ACR>_Pf_exp*ES_<ACR>_fPE_exp      (non-renewable)",
                "   ES_<ACR>_PPEtot = ES_<ACR>_Pf_imp*ES_<ACR>_fPEtot - ES_<ACR>_Pf_exp*ES_<ACR>_fPEtot_exp   (total)",
                "fPE: GEG 2024 Annex 4 (naming_convention.md 9.3). fPEtot (renewable + non-renewable): DIN V 18599-1:2018",
                "Table A.1, the standard GEG is based on; the total is needed for the whole primary energy and the renewable",
                "share (ES_PPEtot - ES_PPE)/ES_PPEtot, as the non-renewable factor makes wood (0.2) or solar (0) look free.",
                "All values to check against the source texts. The sun is counted once: SOLART and SOLARPV carry fPEtot 1,",
                "SOLAR (incident radiation, information) 0.",
                "",
            ]
            + COMMON,
        )
    ]
    lines += [
        "EQUATIONS #",
        "** primary energy factors, non-renewable [-] (GEG 2024)",
    ]
    lines += importFactorLines("fPE", "", lambda s: s.fPE)
    lines += creditLines("fPE")
    lines += [
        "",
        "EQUATIONS #",
        "** primary energy factors, total [-] (DIN V 18599-1:2018)",
    ]
    lines += importFactorLines("fPEtot", "", lambda s: s.fPEtot)
    lines += creditLines("fPEtot")
    lines += [
        "",
        "EQUATIONS #",
        "** primary energy, non-renewable and total [kW]",
    ]
    for s in SOURCES:
        lines += [
            conversion(s, "PPE", "fPE"),
            conversion(s, "PPEtot", "fPEtot"),
        ]
    lines += [
        "ES_PPE = "
        + " + ".join(f"ES_{s.acr}_PPE" for s in SOURCES)
        + "   ! total non-renewable [kW]",
        "ES_PPEtot = "
        + " + ".join(f"ES_{s.acr}_PPEtot" for s in SOURCES)
        + "   ! total [kW]",
    ]
    lines += [""] + PRINT_NOTE + footer(name)
    (OUT / f"{name}.ddck").write_text("\n".join(lines), encoding="utf-8")


def writeCo2():
    name = "ES_CO2_nnc"
    lines = [
        header(
            name,
            [
                "CO2 of the energy sources: ES_<ACR>_CO2_kgh = (ES_<ACR>_Pf_imp*ES_<ACR>_fCO2_gCO2kWh",
                "- ES_<ACR>_Pf_exp*ES_<ACR>_fCO2_exp_gCO2kWh)/1000 [kg/h]; exports are credited with the factor of the grid",
                "they replace. Defaults: naming_convention.md 9.3, life cycle CO2eq of GEG 2024 Annex 9 (to check against the",
                "source text); the direct combustion CO2 of IPCC 2006 is in the comments. Grid of another country:",
                "naming_convention.md 9.4, e.g. deck ES_GRID_fCO2_gCO2kWh 103 (Austria 2024).",
                "",
            ]
            + COMMON,
        )
    ]
    lines += [
        "EQUATIONS #",
        "** CO2 factors [gCO2eq/kWh], GEG 2024 (IPCC combustion in the comment)",
    ]
    lines += importFactorLines(
        "fCO2", "_gCO2kWh", lambda s: s.fCO2, lambda s: f"IPCC {s.ipcc}"
    )
    lines += creditLines("fCO2", "_gCO2kWh")
    lines += ["", "EQUATIONS #", "** CO2 [kg/h]"]
    lines += [
        conversion(s, "CO2_kgh", "fCO2", "_gCO2kWh", "/1000") for s in SOURCES
    ]
    lines += [
        "ES_CO2_kgh = "
        + " + ".join(f"ES_{s.acr}_CO2_kgh" for s in SOURCES)
        + "   ! total [kg/h]"
    ]
    lines += [""] + PRINT_NOTE + footer(name)
    (OUT / f"{name}.ddck").write_text("\n".join(lines), encoding="utf-8")


def priceName(acr, d, what="Price"):
    return f"ES_{acr}_{what}" + ("_exp" if d == EXP else "")


def writeCost():
    name = "ES_cost_nnc"
    nValues = len(FLOWS) + 1
    lines = [
        header(
            name,
            [
                "Costs of the energy sources: ES_<ACR>_Cost_EURh = (ES_<ACR>_Pf_imp*ES_<ACR>_Price",
                "- ES_<ACR>_Pf_exp*ES_<ACR>_Price_exp)/1000 [EUR/h]; an export is a revenue (negative). Different sale prices",
                "for different productions: separate sources (GRID_PV, GRID_CHP), each with its own price column.",
                "Totals: ES_Cost_EURh (net) = ES_CostImp_EURh (costs of what is bought) - ES_Rev_EURh (revenues of what is",
                "sold, positive).",
                "Prices [EUR/MWh] are always read with a Type 9 from a price file; per price a flag chooses where it comes from:",
                "   ES_<ACR>_PriceMode = 0   constant ES_<ACR>_PriceConst (default)",
                "   ES_<ACR>_PriceMode = 1   dynamic: the column ES_<ACR>_Price of the price file",
                "(sale prices: ES_<ACR>_PriceMode_exp, ES_<ACR>_PriceConst_exp, column ES_<ACR>_Price_exp), or the config sets",
                "the price to a variable of another ddck, e.g. the day-ahead price of the grid:",
                "   deck ES_GRID_Price GRID1PriceEl        (Electrical_Library_SPF/ElPrices/ElPrices_nnc as GRID1)",
                "Price file: one column per price, in the order of the header of es_prices_default.csv; line 1 = the interval",
                "that ends ES_PriceDt_h after 1 January of the first year. Default es_prices_default.csv: one line per year",
                "(ES_PriceDt_h = 8760), 30 years, all 0, e.g. for a price path per year. An hourly file:",
                '   replace $"es_prices_default.csv"$"ASSIGN <full path of your file>.csv unitReadESPrices"',
                "   deck ES_PriceDt_h 1",
                "(replace swaps the whole line that contains the text, so give the whole ASSIGN line).",
                "Currency (pytrnsys_gui#658): costs and prices are in EUR. Prices in another currency are converted when",
                "read: ES_PriceCur = 1 EUR (default), 2 CHF, 3 USD, 4 other, with the rates of",
                "Currencies_Library_SPF/currencies_nnc (include it global), e.g.",
                "   deck ES_PriceCur 2",
                "Converted: the constant prices and the price file. A price the config sets to a variable of another ddck is",
                "taken as it is (in EUR already, e.g. GRID1PriceEl). With 4 and no rate (deck FxOther_EUR ...) the",
                "simulation stops with a division by zero in ES_SetFxOther_EUR.",
                "",
            ]
            + COMMON,
        )
    ]
    lines += [
        "CONSTANTS #",
        "ES_PriceDt_h = 8760   ! h, interval of the lines of the price file",
        "",
        "EQUATIONS #",
        "** currency of the prices: 1 EUR, 2 CHF, 3 USD, 4 other (rates of Currencies_Library_SPF/currencies_nnc)",
        "ES_PriceCur = 1",
        "ES_PriceFx = EQL(ES_PriceCur,1)*FxEUR_EUR + EQL(ES_PriceCur,2)*FxCHF_EUR + EQL(ES_PriceCur,3)*FxUSD_EUR"
        " + EQL(ES_PriceCur,4)*FxOther_EUR   ! EUR per unit of the currency of the prices [-]",
        "ES_SetFxOther_EUR = 1/ES_PriceFx   ! stops the simulation (division by zero) when the rate is 0 or unset",
        "",
        "CONSTANTS #",
        "** price modes: 0 constant, 1 dynamic (price file)",
    ]
    lines += [f"{priceName(a, d, 'PriceMode')} = 0" for a, d in FLOWS]
    lines += ["", "CONSTANTS #", "** constant prices [EUR/MWh]"]
    lines += [f"{priceName(a, d, 'PriceConst')} = 0" for a, d in FLOWS]
    lines += [
        "",
        "CONSTANTS 1",
        "unitReadESPrices = 975",
        "ASSIGN PATH$\\EnergySources_Library_SPF\\es_prices_default.csv unitReadESPrices",
        "",
        "UNIT 976 TYPE 9    ! prices of the energy sources",
        f"PARAMETERS {4 + 4 * nValues + 2}",
        "6              ! 1: mode: skip lines up to START, interval-ending values",
        "2              ! 2: header lines",
        f"{nValues}             ! 3: number of values",
        "ES_PriceDt_h   ! 4: time interval [h]",
        "-1 1 0 0       ! hour",
    ]
    lines += [
        f"-1 1 0 0       ! {priceName(a, d)} [EUR/MWh], not interpolated"
        for a, d in FLOWS
    ]
    lines += [
        "unitReadESPrices   ! logical unit",
        "-1             ! free format",
        "",
        "EQUATIONS #",
        "** prices [EUR/MWh], converted from the currency ES_PriceCur",
    ]
    for i, (a, d) in enumerate(FLOWS):
        mode, const = priceName(a, d, "PriceMode"), priceName(
            a, d, "PriceConst"
        )
        lines.append(
            f"{priceName(a, d)} = ((1-{mode})*{const} + {mode}*[976,{i + 2}])*ES_PriceFx"
        )
    lines += ["", "EQUATIONS #", "** costs [EUR/h], revenues negative"]
    lines += [
        conversion(s, "Cost_EURh", "Price", "", "/1000") for s in SOURCES
    ]
    lines += [
        "ES_Cost_EURh = "
        + " + ".join(f"ES_{s.acr}_Cost_EURh" for s in SOURCES)
        + "   ! total, net [EUR/h]"
    ]
    lines += [
        "ES_CostImp_EURh = ("
        + " + ".join(
            f"{pf(s.acr, IMP)}*ES_{s.acr}_Price"
            for s in SOURCES
            if IMP in s.dirs
        )
        + ")/1000   ! costs of what is bought [EUR/h]",
        "ES_Rev_EURh = ("
        + " + ".join(
            f"{pf(s.acr, EXP)}*ES_{s.acr}_Price_exp"
            for s in SOURCES
            if EXP in s.dirs
        )
        + ")/1000   ! revenues of what is sold, positive [EUR/h]",
    ]
    lines += [""] + PRINT_NOTE + footer(name)
    (OUT / f"{name}.ddck").write_text("\n".join(lines), encoding="utf-8")
    priceHeader = "hour," + ",".join(priceName(a, d) for a, d in FLOWS)
    units = "h," + ",".join("EUR/MWh" for _ in FLOWS)
    rows = [
        f"{8760 * (y + 1)}," + ",".join("0" for _ in FLOWS) for y in range(30)
    ]
    (OUT / "es_prices_default.csv").write_text(
        "\n".join([priceHeader, units] + rows) + "\n", encoding="utf-8"
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    writeMass()
    writePe()
    writeCo2()
    writeCost()
    print(f"Wrote {OUT}: {len(SOURCES)} sources, {len(FLOWS)} flows.")


if __name__ == "__main__":
    main()
