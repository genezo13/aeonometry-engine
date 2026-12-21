"""Apparent places of the Sun and stars, true equator and equinox of date.

Built on ERFA (BSD licence, the open implementation of the IAU SOFA routines):
  * Earth: Earth-Moon barycentre from Simon et al. (1994) via eraPlan94,
    corrected to the geocentre with the Moon from eraMoon98. Valid 1000-3000 CE
    to arcsecond level; usable with slowly growing error outside that span.
    For 1900-2100 callers can ask for eraEpv00 (VSOP2000) instead, which puts
    the Sun within a tenth of an arcsecond. The Great Year Standard keeps the
    long-range series throughout, so its centuries stay on one footing.
  * Precession-nutation: IAU 2006/2000A (eraPnm06a), or the Vondrak, Capitaine
    & Wallace (2011) long-term precession (eraLtpb) with IAU 2000A nutation.
  * Stars: rigorous space motion (eraPmsafe) from the catalogue epoch J2000,
    then annual aberration (eraAb).
  * Moon: eraMoon98 with light time, seen from the moving Earth, then aberration.
"""
from __future__ import annotations

import warnings

import numpy as np
import erfa

J2000 = 2451545.0
C_AU_PER_DAY = 173.14463267424034      # speed of light, au/day (IAU 2012 au)
EARTH_MOON_MASS_RATIO = 81.300568      # DE430-family value


MODERN = (2415018.5, 2488436.5)         # 30 December 1899 to 2 January 2101, TT


def _earth_state(tt, earth="plan94"):
    """Heliocentric position (au) and velocity (au/day) of the geocentre.

    earth: "plan94", the long-range series, or "modern": eraEpv00 inside
    MODERN and plan94 outside it."""
    tt = np.asarray(tt, dtype=float)
    if earth == "modern":
        if MODERN[0] <= tt <= MODERN[1]:
            with warnings.catch_warnings():            # ERFA cautions past 100 years from 2000; 2100 is good to 0.1"
                warnings.simplefilter("ignore", erfa.ErfaWarning)
                pvh, _ = erfa.epv00(J2000, tt - J2000)
            return pvh["p"], pvh["v"]
    elif earth != "plan94":
        raise ValueError(f"unknown Earth series {earth!r}")
    emb = erfa.plan94(J2000, tt - J2000, 3)
    moon = erfa.moon98(J2000, tt - J2000)
    f = 1.0 / (1.0 + EARTH_MOON_MASS_RATIO)
    p = emb["p"] - f * moon["p"]
    v = emb["v"] - f * moon["v"]
    return p, v


def npb_matrix(tt, precession="iau2006"):
    """Rotation GCRS -> true equator and equinox of date (classical NPB)."""
    tt = np.asarray(tt, dtype=float)
    if precession == "iau2006":
        return erfa.pnm06a(J2000, tt - J2000)
    if precession == "vondrak2011":
        epj = erfa.epj(J2000, tt - J2000)
        rpb = erfa.ltpb(epj)
        dpsi, deps = erfa.nut06a(J2000, tt - J2000)
        eps_mean = mean_obliquity(tt, precession)
        rn = erfa.numat(eps_mean, dpsi, deps)
        return rn @ rpb
    raise ValueError(f"unknown precession model {precession!r}")


def mean_obliquity(tt, precession="iau2006"):
    tt = np.asarray(tt, dtype=float)
    if precession == "iau2006":
        return erfa.obl06(J2000, tt - J2000)
    epj = erfa.epj(J2000, tt - J2000)
    peq = erfa.ltpequ(epj)
    pec = erfa.ltpecl(epj)
    return np.arccos(np.clip(np.sum(peq * pec, axis=-1), -1.0, 1.0))


def true_obliquity(tt, precession="iau2006"):
    tt = np.asarray(tt, dtype=float)
    _, deps = erfa.nut06a(J2000, tt - J2000)
    return mean_obliquity(tt, precession) + deps


class EpochState:
    """Everything that is fixed for one instant: Earth state, NPB, obliquity."""

    def __init__(self, tt, precession="iau2006", earth="plan94"):
        self.tt = float(tt)
        self.precession = precession
        pe, ve = _earth_state(self.tt, earth)
        self.earth_p = pe
        self.earth_v = ve
        self.sun_dist = float(np.linalg.norm(pe))
        vc = ve / C_AU_PER_DAY
        self.vc = vc
        self.bm1 = float(np.sqrt(1.0 - np.dot(vc, vc)))
        self.npb = npb_matrix(self.tt, precession)
        self.eps = float(true_obliquity(self.tt, precession))

    def _apparent(self, unit_vectors):
        u = np.atleast_2d(unit_vectors)
        ppr = erfa.ab(u, self.vc, self.sun_dist, self.bm1)
        return ppr @ self.npb.T

    def moon(self, observer=0.0):
        """Direction of the Moon ready for _apparent, and its distance (au).

        observer: the observer's geocentric position (GCRS, au); 0 for the geocentre.
        The Moon shares the Earth's motion around the Sun. While its light travels,
        the Earth moves on, and that shift nearly cancels the annual aberration
        _apparent adds. Leaving it out misplaces the Moon by up to 20.5 arcseconds.
        """
        tau = float(np.linalg.norm(erfa.moon98(J2000, self.tt - J2000)["p"])) / C_AU_PER_DAY
        p = erfa.moon98(J2000, self.tt - J2000 - tau)["p"] - observer
        dist = float(np.linalg.norm(p))
        seen = p - self.vc * dist
        return seen / np.linalg.norm(seen), dist

    def sun(self):
        """Apparent RA, Dec (rad) and true ecliptic longitude (rad) of the Sun."""
        pnat = -self.earth_p / self.sun_dist
        p = self._apparent(pnat)[0]
        ra = np.arctan2(p[1], p[0]) % (2 * np.pi)
        dec = np.arcsin(p[2])
        lam = np.arctan2(p[1] * np.cos(self.eps) + p[2] * np.sin(self.eps), p[0]) % (2 * np.pi)
        return ra, dec, lam

    def stars(self, cat):
        """Apparent RA, Dec (rad) of catalogue stars at this instant."""
        ra2, dec2, *_ = erfa.pmsafe(cat.ra, cat.dec, cat.pmr, cat.pmd, cat.px, cat.rv,
                                    J2000, 0.0, J2000, self.tt - J2000)
        u = erfa.s2c(ra2, dec2)
        p = self._apparent(u)
        ra = np.arctan2(p[:, 1], p[:, 0]) % (2 * np.pi)
        dec = np.arcsin(np.clip(p[:, 2], -1, 1))
        return ra, dec

    def ecliptic(self, ra, dec):
        """True-of-date ecliptic longitude and latitude (rad)."""
        x = np.cos(dec) * np.cos(ra)
        y = np.cos(dec) * np.sin(ra)
        z = np.sin(dec)
        ce, se = np.cos(self.eps), np.sin(self.eps)
        lam = np.arctan2(y * ce + z * se, x) % (2 * np.pi)
        bet = np.arcsin(np.clip(z * ce - y * se, -1, 1))
        return lam, bet


def sun_longitude(tt, precession="iau2006", earth="plan94"):
    return EpochState(tt, precession, earth).sun()[2]


def march_equinox(year, precession="iau2006"):
    """TT Julian Date of the March equinox (apparent solar longitude 0)."""
    jd = erfa.cal2jd(int(year), 3, 20)
    tt = float(jd[0] + jd[1]) + 0.5
    for _ in range(8):
        lam = sun_longitude(tt, precession)
        d = (lam + np.pi) % (2 * np.pi) - np.pi          # wrap to (-pi, pi]
        step = -d / (2 * np.pi / 365.2422)
        tt += step
        if abs(step) < 1e-7:
            break
    return tt
