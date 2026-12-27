# Type 1357 and Type1357_NightCoolingEq.ddck

Model documentation of the solar collector with night cooling.
8 December 2026 · Mikel Arenas

## 1. Summary

Type 1357 simulates a collector field certified to EN12975 with biaxial IAM. The ddck `Type1357_NightCoolingEq.ddck` wraps it and, during night cooling, replaces the Type with an analytical model based on an energy balance that includes the long-wave exchange with the sky.

- **Day:** Type 1357 computes the outlet temperature and modulates the flow rate according to the control mode.
- **Night** (`SolarControlNightCooling = 1`): the Type gets zero flow and `TOut` comes from a quadratic equation in the mean fluid temperature.
- **Two night loss models:** `NightModel 0` (certificate coefficients) and `NightModel 1` (M2-N, resistance network of the cover).
- **Options:** anti-freeze circulation through the night model, solar gain after sunrise, and inputs for latent heat and frost.

Location: `data/ddck/Solar_Library/EN12975/Type1357_NightCoolingEq.ddck`. It needs a collector database ddck (`Solar_Library/EN12975/database/...`) included with the same `as <Name>`.

## 2. ddck architecture

```mermaid
flowchart LR
    H["Hydraulic solver<br/>TIn, MfrIn, cp"]
    W["Weather (Type 9)<br/>radiation, Tamb, Tsky, wind"]
    C["Control<br/>SolarControlNightCooling<br/>TSetColl, AntiFreezeIn"]
    D["Type 1357 (day)<br/>EN12975, biaxial IAM<br/>receives MfrInType"]
    N["Night model (night)<br/>quadratic in dTm<br/>NightModel 0 / 1<br/>receives MfrInNight"]
    S["Output selection<br/>TOut = TOutType·NOT(night)<br/>+ TOutNight·night"]
    O["To hydraulic solver<br/>@temp(Out) = TOut"]
    H --> D
    W --> D
    C --> D
    H --> N
    W --> N
    C --> N
    D --> S
    N --> S
    S --> O
    style N fill:#e3edfb,stroke:#1f6feb,stroke-width:2px
```

In every time step both paths are evaluated and a selector passes `TOut` to the hydraulic solver according to `SolarControlNightCooling`. Only the active path receives flow.

- `SolarControlNightCooling = 1`: the Type gets zero flow and `Mode_ctrl_act = 0`.
- With `NightAntiFreezeOn = 1`, the anti-freeze circulation also uses the night model.

## 3. Day mode: Type 1357

During the day Type 1357 solves the field with the quasi-dynamic EN12975 (ISO 9806) performance equation, with a biaxial IAM read from a file and a node model (`NbNodes`, 100 sub-time steps).

$$
\dot q_u = c_0 K_b G_b + c_0 K_d G_d - c_1 \Delta T_m - c_2 \Delta T_m^2 - c_3 u \Delta T_m + c_4 (E_L - \sigma T_a^4) - c_5 \frac{dT_m}{dt} - c_6 u G
$$

With `dTm = Tm - Tamb` and `Tm = (Tin + Tout)/2`. The coefficients `c0..c6`, `Kd`, `AMod` and the IAM file come from the collector database, not from this ddck.

**IAM table and tracked collectors** (27.12.2026, issue #702). Type 1357 computes the two IAM angles from `C_tilt` and `AziAg`:

- X(1) "longitudinal" = |atan(tan(zenith) cos(AziAg - solar azimuth)) - C_tilt|: the angle in the plane of the tilt direction;
- X(2) "transverse" = atan(sin(zenith) sin|AziAg - solar azimuth| / cos(theta)).

`C_tilt = $weatherslopeActSurfUser_1` and `AziAg = $weatheraziActSurfUser_1`: the **actual** surface of Type 16 in `weather_data_base_type9`, i.e. the fixed slope and azimuth for a fixed surface and the tracked aperture for a tracked one (`ModeTracking` > 1). Until 27.12.2026 the default was `$weatherslopeSurfUser_1`/`$weatheraziSurfUser_1`, which for a tracker are the values of the tracking **axis**: the Type then computed the angles of a fixed plane (Betera, July: mean incidence 14.4° instead of 10.3°). The Type 109 and Type 15 weather readers (`weather_data_base.ddck`, `weather_data_base_type15.ddck`) have no actual-surface outputs and are not supported any more by this ddck.

Which table for which collector:

| Collector | Aperture given to the Type | IAM table |
| --- | --- | --- |
| FPC, fixed or tracked | fixed surface or actual tracked surface | biaxial table of the certificate (FPC: product K(thetaL) K(thetaT)) |
| ETC | fixed surface | biaxial table of the certificate |
| PTC, one-axis tracking | actual tracked aperture | X(1) stays ~0, X(2) = true incidence angle: IAM on the **transverse** axis, longitudinal 0 and 90 deg with the same values; the IAM of a **row**, not of the tested module (`database/<C>_IAM_row.txt`, project row length: `build_row_iam_trough.py`; the module table `<C>_IAM_module.txt` is kept, not used) |
| LFR | fixed aperture | biaxial table of the certificate (to be checked) |

File order of the table (TRNSYS kernel `InterpolateData.f90`, the last variable is read first): line 1 = the `NbTrsvAng` transverse angles, line 2 = the `NbLgtdAng` longitudinal angles, then one value per line with the longitudinal angle varying fastest. The 9 x 9 FPC/ETC files have the same angles on both lines.

Rows of troughs: the certificate IAM is that of one module and contains its end loss (the focal line moves f tan(theta) beyond the module end). In a row of length L_row only one end loss remains:

$$
K_{row}(\theta) = \min\left(\frac{K_{test}(\theta)}{1 - f\tan\theta / L_{test}}, 1\right)\left(1 - \frac{f\tan\theta}{L_{row}}\right)
$$

A field has rows, so the PTC databases assign a row table: `<C>_IAM_row.txt` is the long row (L_row -> infinity, the module IAM without its end loss). `build_row_iam_trough.py --lrow <L>` writes the table of the row length of a project (1 deg steps, same `NbTrsvAng 91`, `NbLgtdAng 2`); the config assigns it with `assign <path> <Name>unitReadIAM` (rows of 40-50 m: -0.2 % of the collector heat against the long row). Before 27.12.2026 the trough files had the IAM on the longitudinal axis, where it hardly acted (Betera, January: flat table 20.1 MWh, old file 19.5 MWh, IAM on the transverse axis 11.0 MWh).

**Flow control** (`Mode_ctrl`, default 4):

| Mode | Behaviour |
| --- | --- |
| 0 | Fixed inlet flow; the outlet temperature is calculated |
| 1 | Modulates the flow to hold `TSetColl`; switches off if it cannot |
| 2 | Modulates towards `TSetColl` if the collector gains energy; switches off if it loses |
| 3 | Modulates towards `TSetColl` whether it gains or loses energy |
| 4 | As 2, but with minimum flow if the outlet is below the set point |

Flow limits: `MfrNom = 20 kg/h/m2 * ACollAp`, `MfrMin = 0.2 * MfrNom`, `MfrMax = 10 * MfrNom`.

At night `Mode_ctrl_act = Mode_ctrl * NOT(SolarControlNightCooling) = 0` and `MfrInType = 0`: the Type is inactive and does not affect `TOut`.

## 4. Night model: energy balance

At night the collector field is a heat exchanger between the fluid and the surroundings. In each time step the steady state is solved with the mean temperature `Tm = (Tin + Tout)/2` and `dTm = Tm - Tamb`.

**Balance** (with `A = ACollAp`):

$$
\dot m\, c_p\, (T_{out} - T_{in}) = A \left[ -a_{lin} \Delta T_m - c_2 \Delta T_m^2 + c_{4N} (E_L - \sigma T_a^4) + c_0 K_d G + q_{lat} \right]
$$

- `a_lin*dTm + c2*dTm^2`: loss from the absorber to the air through the gap and the cover, plus back and edge losses.
- `c4N*(EL - Sigma*Tamb^4)`: long-wave exchange with the sky. At night it is negative (-40 to -100 W/m²), so the sky cools the collector more than the air alone.
- `c0*Kd*G`: solar gain with diffuse IAM. It is zero at night and only counts if night cooling continues after sunrise.
- `q_lat`: latent heat on the cover (model 1; see section 7).
- The thermal capacitance (`c5`) is neglected.

**Solution.** With `Tout = 2*Tm - Tin` the balance becomes a quadratic in `dTm`:

$$
A\, c_2\, \Delta T_m^2 + B\, \Delta T_m - C = 0
$$

$$
B = 2\dot m c_p + A\, a_{lin}, \qquad C = 2\dot m c_p\, \Delta T_{in} + A\,(E_{LW} + E_{sol} + q_{lat})
$$

Numerically stable root, also valid for `c2 = 0`:

$$
\Delta T_m = \frac{2C}{B + \sqrt{B^2 + 4 A c_2 C}}, \qquad T_{out} = T_{in} + 2\,(\Delta T_m - \Delta T_{in})
$$

With `dTin = Tin - Tamb` (inlet temperature minus ambient temperature, variable `dTInAmbNight`). Without flow (`MfrIn = 0`) there is no temperature change: `TOutNight = TIn`.

**Night power** (`PNight_kW`) = convective loss (`PNightConv_kW`) + long-wave (`E_Longwave_kW`) + solar gain (`PNightSol_kW`) + latent heat (`PNightLat_kW`).

## 5. Night loss models: certificate and M2-N

**NightModel 0 (certificate).** Uses `a_lin = c1 + c3*u` and a fixed sky coefficient `c4N = c4_night = 0.1`. With certificates from a steady-state test (c3 = c4 = 0), `a_lin` is the test a1 at the test wind (~3 m/s) for every wind speed.

**NightModel 1 (M2-N).** Report "Night cooling of solar thermal collectors" (I. Gurruchaga, 05.11.2026, section 4.4, Eqs. 41-43). The glass cover is a node between two conductances:

```mermaid
flowchart TB
    SKY["Sky<br/>dEL negative at night"]
    AIR["Outdoor air (Tamb)<br/>wind uc = NightKu·vWind"]
    LAT["Latent heat<br/>qLat, frost"]
    subgraph COL["Collector cross-section (top to bottom)"]
        COV["Glass cover (node Tc)<br/>emittance NightEpsC"]
        GAP["Air gap<br/>convection + radiation"]
        ABS["Absorber (Tm)<br/>plate and fluid tubes"]
        INS["Insulation and casing<br/>losses to the outdoor air"]
    end
    SKY ~~~ AIR
    SKY -. "long-wave, eps·dEL" .- COV
    AIR ---|"Uco(u): radiation + wind"| COV
    LAT -->|"qLat"| COV
    COV --- GAP
    GAP ---|"Ucin: absorber-cover, calibrated with a1"| ABS
    ABS ---|"Ub: back and edge losses"| INS
    style COV fill:#e3edfb,stroke:#1f6feb,stroke-width:2px
    style ABS fill:#d9d9d3
    style GAP fill:#eeeeea
```

$$
U_{co}(u) = 4\, \varepsilon_C\, \sigma T^3 + 2.8 + 3.0\, u_c, \qquad u_c = N_{ku}\, v_{wind}
$$

$$
U_{cin} = \left[ \frac{1}{a_1 - U_b} - \frac{1}{U_{co}(u_{test})} \right]^{-1}
$$

$$
a_{1,N} = U_b + \frac{U_{cin} U_{co}}{U_{cin} + U_{co}}, \qquad a_{4,N} = \varepsilon_C \frac{U_{cin}}{U_{cin} + U_{co}}
$$

- `Ucin` (absorber-cover: gap convection and radiation) is fixed with the certificate a1 at the test wind (`NightUTest = 3 m/s`).
- `a1Night` is the absorber-to-air loss coefficient at the actual wind; `a4Night` is the part of the sky deficit that reaches the absorber.
- `uc = NightKu * vWind`: the interior rows of a large field are sheltered from the wind (`NightKu` 0.3-0.4).
- At low wind `Uco` falls and `a1Night` drops below the certificate a1 (SAVO 16S B: 3.63 to ~3.2 W/m²K at 0.6 m/s), while the sky coefficient rises to ~0.25 (model 0: 0.1). With wind both move back towards the certificate values.
- `NightFf` scales all night losses (field factor; 1.0 = no effect). `c2` is kept from the certificate.

In model 1, `aLin = NightFf * a1Night * 3.6` and `c4N = NightFf * a4Night`.

## 6. Long-wave radiation and sky

The long-wave radiation reaching the collector plane combines sky and ground according to the view factors of the tilt:

$$
F_{sky} = \frac{1 + \cos\beta}{2}, \quad F_{gnd} = 1 - F_{sky}, \quad E_L = F_{sky}\, \sigma T_{sky}^4 + F_{gnd}\, \varepsilon_{gnd}\, \sigma T_{amb}^4
$$

The deficit with respect to a black body at air temperature is:

$$
\Delta E_L = E_L - \sigma T_{amb}^4 < 0 \;\; (\text{clear sky, at night}), \qquad E_{LW} = c_{4N}\, \Delta E_L
$$

- `T_sky` comes from `weatherTsky` (effective sky temperature of Type 9); that is why `EmSkyNight = 1`.
- `EmGnd = 0.95` and sigma = 5.67e-8 W/m²K⁴.
- beta is the collector tilt (`C_tilt`): the actual slope of Type 16, `weatherslopeActSurfUser_1` (fixed or tracked, section 3).
- `EmSky` (dew-point emissivity, limited to 0..1) only feeds Type 1357 during the day; the night model does not use it.
- Conversion to the balance units: `ELw_kJhm2 = E_LW * 3.6`.

## 7. Latent heat and frost

The ddck **does not calculate** frost: it only receives its results through two inputs that default to 0 and applies them with `NightModel = 1`. There is no frost model in the repository yet.

| Input | Unit | Meaning |
| --- | --- | --- |
| `NightQLatCoverIn` | W/m² | Latent heat released on the cover (deposition or condensation minus melting) |
| `NightFrostMIn` | kg/m² | Frost mass on the glass |

**Latent heat.** It is a heat source on the cover node; the absorber feels only the fraction `fCov`:

$$
f_{cov} = \frac{U_{cin}}{U_{cin} + U_{co}}, \qquad q_{lat,abs} = N_{ff}\, f_{cov}\, q_{lat}
$$

**Frost layer of mass M.** It acts on the outer surface in two ways:

$$
U_{co} = \left[ \frac{1}{4 \varepsilon \sigma T^3 + 2.8 + 3 u_c} + \frac{M}{\rho_f k_f} \right]^{-1}, \qquad \varepsilon = \varepsilon_C + (\varepsilon_f - \varepsilon_C)\, \min\left(\frac{M}{M_{eps}}, 1\right)
$$

- Conduction resistance in series with `Uco`, with `rho_f = 100 kg/m3` and `k_f = 0.1 W/mK`. With 0.02 kg/m² it is only 0.002 m²K/W.
- Outer emittance that goes from glass (0.88) to frost (0.98) up to `M_eps = 0.02 kg/m2` (~0.2 mm).

**What is missing.** A cover balance that computes its temperature, when deposition occurs (cover below the frost point), the accumulated mass and the melting. That cover temperature does not exist today as a variable. In night cooling the latent heat is zero; it only matters near air temperature (frost protection).

## 8. Parameters, inputs and outputs

**Solar field** (set per project with `deck <Name>NbModTot ...`):

| Variable | Default | Meaning |
| --- | --- | --- |
| `NbModTot` | 1 | Total number of modules |
| `NbModSr` | 1 | Modules in series per string |
| `ACollAp` | `NbModTot*AMod` | Total aperture area, m² |

**Night model parameters** and their origin:

| Variable | Default | Unit | Use | Origin |
| --- | --- | --- | --- | --- |
| `NightModel` | 0 | - | 0 = certificate, 1 = M2-N | Option |
| `NightConvOn` | 1 | - | 1: includes losses driven by Tm-Tamb; 0: long-wave only | Option |
| `c4_night` | 0.1 | - | Sky coefficient of model 0 | Fixed value, no citation |
| `NightKu` | 0.35 | - | Wind at the collector / station wind | Report, Eq. 35 (range 0.3-0.4) |
| `NightUb` | 0.45 | W/m²K | Back and edge losses | Report: calibrated field, typical 0.4-0.6 |
| `NightEpsC` | 0.88 | - | Emittance of the glass | No citation |
| `NightTTest` | 25 | °C | Cover temperature in the test | No citation |
| `NightUTest` | 3 | m/s | Test wind | EN 12975 / ISO 9806 (3 ± 1 m/s) |
| `NightFf` | 1.0 | - | Factor on all night losses | Field factor of the report |
| `NightAntiFreezeOn` | 0 | - | 1: anti-freeze circulation through the night model | Option |
| `NightRhoFrost` | 100 | kg/m³ | Frost density | Range 50-200, no citation |
| `NightKFrost` | 0.1 | W/mK | Frost conductivity | Range 0.05-0.2, no citation |
| `NightEpsFrost` | 0.98 | - | Frost emittance | No citation |
| `NightMFrostEps` | 0.02 | kg/m² | Mass above which the surface radiates as frost | No citation |
| `EmGnd` | 0.95 | - | Ground emittance | No citation |

The collector's own data (`c0..c6`, `Kd`, IAM) come from the certificate, in the ddcks of `Solar_Library/EN12975/database/`. `Ucin` is not a constant: it is computed from the certificate `c1` and `Ub`.

**Inputs from other ddcks:**

| Variable | Source | Unit |
| --- | --- | --- |
| `IT_Coll_kJhm2`, `IB_`, `IDS_`, `IDG_` | `weather_data_base_type9`, shaded radiation on the plane | kJ/h·m² |
| `vWind`, `tAmb`, `tSky`, `tAmbDewPoint`, `AISZ`, `AISA`, `AI_Coll` | `weather_data_base_type9` | m/s, °C, ° |
| `C_tilt`, `AziAg` | Actual surface of Type 16, `weatherslopeActSurfUser_1`/`weatheraziActSurfUser_1` of `weather_data_base_type9` (fixed or tracked, section 3) | ° |
| `TSetColl` | Control | °C |
| `SolarControlNightCooling` | `NightCooling.ddck` | 0/1 |
| `AntiFreezeIn` | Project (`deck CollAntiFreezeIn ...`) | 0/1 |

**Outputs:** `TOut` (to the hydraulic solver), `TOutType`, `TOutNight`, `P_kW`, `P_kW_calc`, `Eff`, `PNight_kW`, `TmNight`, `a1Night`, `a4Night`, `c4N`. It prints monthly (`COLL_MO.Prt`) and hourly (`COLL_HR.Prt`).

## 9. Limitations and points to watch

1. **Name of `SolarControlNightCooling`.** `$SolarControlNightCooling` (controller input) is used and then redefined without `$`. With the `as <Name>` prefix they are different variables; without a prefix there would be a loop.
2. **Night-to-day transition.** The Type does not see the flow or the temperature of the night model; its nodes cool down on their own with zero flow and may be out of step with `TOutNight` in the morning.
3. **Units of `c3`.** It must be checked that `c3*vWind` is consistent with the units of `c1` (kJ/h·m²·K) in the database.
4. **Night solar gain.** `c0*Kd*IT` applies the diffuse IAM to the total radiation, including the beam, which is grazing at sunrise. It is an approximation.
5. **Field defaults.** `NbModTot = NbModSr = 1`; if the project does not override them, the field is a single module without any warning.
6. **Energy balance.** `PNight_kW` and `TmNight` only go to the hourly printer, not to the collector energy balance.
7. **Constants.** `Ub` and `NightKu` fix `a1Night` and `a4Night`; they come from typical ranges and should be calibrated with measurements of the real field.
8. **Frost.** There is no frost model; the two inputs stay at 0 until one exists.
