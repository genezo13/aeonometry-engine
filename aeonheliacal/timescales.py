"""Calendar and time-scale helpers.

Dates are proleptic Gregorian, years astronomical (1 BCE = 0).
Delta T uses the long-term parabola of Morrison & Stephenson (2004),
dT = -20 + 32 u^2 s, u = (year - 1820)/100. It is used only to place a
calendar morning in TT; the Great Year Standard's Dawn computation is
independent of Delta T because it works in hour angle, not clock time.
"""
from __future__ import annotations

import erfa


def jd_ut_from_calendar(year, month, day):
    d1, d2 = erfa.cal2jd(int(year), int(month), int(day))
    return float(d1 + d2)


def deltat_seconds(year_decimal):
    u = (year_decimal - 1820.0) / 100.0
    return -20.0 + 32.0 * u * u


def calendar_from_tt(tt):
    y, m, d, fd = erfa.jd2cal(tt, 0.0)
    return int(y), int(m), int(d), float(fd)
