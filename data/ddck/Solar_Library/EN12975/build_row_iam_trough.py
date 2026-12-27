"""IAM table of a ONE-AXIS TRACKED trough (parabolic trough, PTC) for Type 1357 (27.12.2026, IG, issue #702).

Type 1357 evaluates its IAM table with X(1) = "longitudinal" angle = angle in the plane of the tilt direction of the
collector (perpendicular to a trough axis) and X(2) = "transverse" angle. With the slope and azimuth of the TRACKED
aperture (weather_data_base_type9 with ModeTracking 3, config: deck <Coll>C_tilt weatherslopeActSurfUser_1,
deck <Coll>AziAg weatheraziActSurfUser_1) tracking keeps X(1) at ~0 and X(2) is the true incidence angle theta on the
aperture. The trough IAM K(theta) of the certificate therefore goes on the TRANSVERSE axis; the longitudinal axis
gets two angles (0 and 90 deg) with the same values.

File format read by the TRNSYS kernel (InterpolateData.f90: the LAST variable is read first):
  line 1: the NbTrsvAng transverse angles (X(2))
  line 2: the NbLgtdAng longitudinal angles (X(1)), here 0 and 90
  then the values, one per line, longitudinal angle varying fastest.

End loss of a row: the certificate IAM of a trough is measured on ONE module of length L_test and contains its end
loss (focal line f tan(theta) beyond the module end). In a row of length L_row only one end loss remains:
  IAM_row(theta) = K_opt(theta) x (1 - f tan(theta)/L_row),   K_opt = min(IAM_test / max(1 - f tan(theta)/L_test,
  0.05), 1),  theta <= 89.9 deg,  IAM_test linear between the certificate points (1 at 0 deg).
With L_row = L_test (default) the table is the certificate IAM itself (collector alone, the library file).

Usage (any Python 3.9+):
  python build_row_iam_trough.py OUT.txt --iam 0.97 0.93 0.87 0.78 0.61 0.37 0.19 0.08 0 --focal 0.515 --ltest 5.072
         [--lrow 45.58] [--step 1]
  --iam: certificate IAM at 10, 20, ..., 90 deg (9 values); the table then needs deck <Coll>NbTrsvAng 90/step + 1
  and deck <Coll>NbLgtdAng 2 (printed).
"""

import argparse
import math
import pathlib as pl

LGTD = [0.0, 90.0]


def end_factor(theta: float, focal: float, length: float) -> float:
    return max(0.0, 1 - focal * math.tan(math.radians(theta)) / length)


def iam_test(theta: float, iam: list[float]) -> float:
    angles = [10.0 * i for i in range(len(iam) + 1)]
    values = [1.0] + list(iam)
    for a0, k0, a1, k1 in zip(angles, values, angles[1:], values[1:]):
        if theta <= a1:
            return max(k0 + (k1 - k0) * (theta - a0) / (a1 - a0), 0.0)
    return 0.0


def iam_row(theta: float, iam: list[float], focal: float, ltest: float, lrow: float) -> float:
    t = min(max(theta, 0.0), 89.9)
    k_opt = min(iam_test(t, iam) / max(end_factor(t, focal, ltest), 0.05), 1.0)
    return k_opt * end_factor(t, focal, lrow)


def table(iam: list[float], focal: float, ltest: float, lrow: float, step: float) -> str:
    n = int(round(90 / step))
    trsv = [i * step for i in range(n + 1)]
    lines = ["\t".join(f"{a:.2f}" for a in trsv), "\t".join(f"{a:.2f}" for a in LGTD)]
    for t in trsv:
        v = iam_row(t, iam, focal, ltest, lrow)
        lines += [f"{round(v, 4):g}"] * len(LGTD)
    return "\n".join(lines) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", type=pl.Path)
    p.add_argument("--iam", type=float, nargs=9, required=True, help="certificate IAM at 10..90 deg")
    p.add_argument("--focal", type=float, required=True, help="focal length f [m]")
    p.add_argument("--ltest", type=float, required=True, help="length of the tested module [m]")
    p.add_argument("--lrow", type=float, default=None, help="row length [m] (default: ltest = collector alone)")
    p.add_argument("--step", type=float, default=1.0, help="angle step of the transverse axis [deg]")
    a = p.parse_args()
    lrow = a.lrow if a.lrow else a.ltest
    a.out.write_text(table(a.iam, a.focal, a.ltest, lrow, a.step), encoding="utf-8")
    print(f"written {a.out}: deck <Coll>NbTrsvAng {int(round(90 / a.step)) + 1}, deck <Coll>NbLgtdAng {len(LGTD)}")


if __name__ == "__main__":
    main()
