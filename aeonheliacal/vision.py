"""Naked-eye visibility of a point source in a moonless sky.

Physics after B. E. Schaefer:
  * "Astronomy and the limits of vision", Vistas in Astronomy 36 (1993) 311
    (extinction bands, scotopic/photopic switch, colour terms);
  * "New methods and techniques for historical astronomy and
    archaeoastronomy", Archaeoastronomy XV (2000), pp. 128-129
    (extinction coefficients, airmasses, night, twilight and day sky,
    threshold constants);
with the age dependence of pupil diameter from R. H. Garstang (2000b, eq. 6),
Mem. Soc. Astron. Ital. 71, 83-92, as reproduced in Cinzano, Falchi & Elvidge
(2001, astro-ph/0011310, eqs. 28-29). The pupil factor is floored at 1: observers
younger than the reference age 23 get no advantage.

This is an independent implementation. Its constants were cross-checked
against the published papers as transcribed in V. Reijs' heliacal module
of the Swiss Ephemeris; no code was taken from that module.

All angles in degrees unless stated. Brightness B in nanolamberts (nL).
"""
from __future__ import annotations

import numpy as np

R_EARTH_M = 6378136.6
NL_PER_UNIT = 1.0 / 1.02e-15          # Schaefer's brightness units -> nL
M_SUN_V = -26.74
M_ZERO = -11.05


# --------------------------------------------------------------------------
# Refraction
# --------------------------------------------------------------------------
def apparent_altitude(h_true, pressure_hpa=1013.25, temp_c=15.0):
    """Saemundsson (1986) refraction, true -> apparent altitude (deg)."""
    h = np.maximum(np.asarray(h_true, float), -1.9)
    r_arcmin = 1.02 / np.tan(np.radians(h + 10.3 / (h + 5.11)))
    r_arcmin *= (pressure_hpa / 1010.0) * (283.0 / (273.0 + temp_c))
    return np.asarray(h_true, float) + r_arcmin / 60.0


# --------------------------------------------------------------------------
# Extinction (Schaefer 2000, p. 128; Schaefer 1993, p. 343)
# --------------------------------------------------------------------------
def _dark_adaptation(sun_alt):
    """0 in daylight/early twilight, 6 when the Sun is 18 deg down."""
    return np.clip(-np.asarray(sun_alt, float) - 12.0, 0.0, 6.0)


def _effective_wavelength(sun_alt):
    """Eye sensitivity shifts from 0.55 um (photopic) to 0.51 um (scotopic)."""
    return 0.55 - 0.04 * _dark_adaptation(sun_alt) / 6.0


def k_rayleigh(sun_alt, atm, model):
    lam = _effective_wavelength(sun_alt)
    return 0.1066 * np.exp(-atm.elevation_m / model.scale_heights_m[0]) * (lam / 0.55) ** -4


def k_aerosol(sun_alt, sun_ra_deg, lat_deg, atm, model):
    lam = _effective_wavelength(sun_alt)
    rh = np.clip(atm.relative_humidity, 1.0, 99.0) / 100.0
    season = 1.0 + 0.33 * np.sign(lat_deg if lat_deg != 0 else 1.0) * np.sin(np.radians(sun_ra_deg))
    k = 0.1 * np.exp(-atm.elevation_m / model.scale_heights_m[1]) * (1 - 0.32 / np.log(rh)) ** 1.33 * season
    return atm.aerosol_scale * k * (lam / 0.55) ** -1.3


def k_ozone(sun_alt, sun_ra_deg, lat_deg):
    lt = np.radians(lat_deg)
    k = 0.031 * (3.0 + 0.4 * (lt * np.cos(np.radians(sun_ra_deg)) - np.cos(3 * lt))) / 3.0
    return k * (100.0 - 11.6 * _dark_adaptation(sun_alt)) / 100.0


def k_water(atm, model):
    rh = np.clip(atm.relative_humidity, 1.0, 99.0)
    return 0.031 * 0.94 * (rh / 100.0) * np.exp(atm.temperature_c / 15.0) * \
        np.exp(-atm.elevation_m / model.scale_heights_m[3])


def _x_extended(scale_h, z_rad, p_hpa):
    a = 0.01 * np.sqrt(scale_h / 1000.0)
    b = 30.0 / np.sqrt(scale_h / 1000.0)
    return (p_hpa / 1013.0) / (np.cos(z_rad) + a * np.exp(-b * np.cos(z_rad)))


def _x_layer(scale_h, z_rad, p_hpa):
    s = np.sin(z_rad) / (1.0 + scale_h / R_EARTH_M)
    return (p_hpa / 1013.0) / np.sqrt(1.0 - s * s)


class Extinction:
    """Zenith coefficients for one solar altitude; airmass-weighted totals."""

    def __init__(self, sun_alt, sun_ra_deg, lat_deg, atm, model):
        self.kR = k_rayleigh(sun_alt, atm, model)
        self.kA = k_aerosol(sun_alt, sun_ra_deg, lat_deg, atm, model)
        self.kO = k_ozone(sun_alt, sun_ra_deg, lat_deg)
        self.kW = k_water(atm, model)
        self.k_total = self.kR + self.kA + self.kO + self.kW
        self.atm = atm
        self.model = model

    def delta_m(self, app_alt):
        """Total extinction (mag) toward an object at apparent altitude."""
        z = np.radians(90.0 - np.clip(app_alt, 0.0, 90.0))
        H = self.model.scale_heights_m
        p = self.atm.pressure_hpa
        return (self.kR * _x_extended(H[0], z, p) + self.kA * _x_extended(H[1], z, p)
                + self.kO * _x_layer(H[2], z, p) + self.kW * _x_extended(H[3], z, p))


# --------------------------------------------------------------------------
# Sky brightness (Schaefer 2000, p. 129), moonless
# --------------------------------------------------------------------------
def b_night(app_alt, kx, model):
    alt = np.maximum(app_alt, 10.0)        # below 10 deg the airglow term is held (Schaefer 1993)
    z = np.radians(90.0 - alt)
    b0 = model.night_sky_b0                # solar-cycle term at its mean
    b = b0 * (0.4 + 0.6 / np.sqrt(1.0 - 0.96 * np.sin(z) ** 2)) * 10 ** (-0.4 * kx)
    return b * NL_PER_UNIT


def b_twilight(app_alt, sun_alt, rs_deg, kx, k_total):
    zo = 90.0 - app_alt
    rs = np.maximum(rs_deg, 0.5)
    b = 10 ** (-0.4 * (M_SUN_V - M_ZERO + 32.5 - sun_alt - zo / (360.0 * k_total)))
    return b * (100.0 / rs) * (1.0 - 10 ** (-0.4 * kx)) * NL_PER_UNIT


def b_day(sun_alt, rs_deg, kx, kx_sun):
    rs = np.maximum(rs_deg, 0.5)
    c4 = 10 ** (-0.4 * kx_sun)
    fs = 6.2e7 / rs ** 2 + 10 ** (6.15 - rs / 40.0) + 10 ** 5.36 * (1.06 + np.cos(np.radians(rs)) ** 2)
    b = (fs * c4 + 440000.0 * (1 - c4)) * 10 ** (-0.4 * (M_SUN_V - M_ZERO + 43.27))
    return b * (1.0 - 10 ** (-0.4 * kx)) * NL_PER_UNIT


def sky_brightness(app_alt, sun_alt, sun_app_alt, rs_deg, ext, model):
    kx = ext.delta_m(app_alt)
    tw = b_twilight(app_alt, sun_alt, rs_deg, kx, ext.k_total)
    if np.ndim(sun_alt) == 0 and sun_alt < -3.0:
        b = tw
    else:
        dy = b_day(sun_alt, rs_deg, kx, ext.delta_m(np.maximum(sun_app_alt, 0.0)))
        b = np.where(sun_alt < -3.0, tw, np.where(sun_alt > 4.0, dy, np.minimum(dy, tw)))
    return b + b_night(app_alt, kx, model), kx


# --------------------------------------------------------------------------
# Visual threshold (Schaefer 1993, 2000; Garstang 2000)
# --------------------------------------------------------------------------
def pupil_mm(age, b_nl):
    lb = np.log10(np.maximum(b_nl, 1e-6))
    return 10.0 * (0.534 - 0.00211 * age - (0.236 - 0.00127 * age) * np.tanh(0.4 * lb - 2.2))


def limiting_magnitude(b_nl, kx, bv, obs, use_star_color=True):
    """Faintest V magnitude (above the atmosphere) a point source can have and
    still be seen against background b_nl with extinction kx along the line
    of sight."""
    b = np.maximum(b_nl, 1e-6)
    scotopic = b < 1645.0
    fp = np.maximum(1.0, (pupil_mm(23.0, b) / pupil_mm(obs.age, b)) ** 2)
    fr = 1.0 / obs.snellen ** 2
    ci = bv if use_star_color else 0.5
    fci = np.where(scotopic, 10 ** (-0.4 * (1.0 - np.asarray(ci) / 2.0)), 1.0)
    fcb = np.where(scotopic, 10 ** (-0.4 * (1.0 - 0.7 / 2.0)), 1.0)
    fe = np.where(scotopic, 10 ** (0.48 * kx), 10 ** (0.4 * kx))
    c1 = np.where(scotopic, 10 ** -9.8, 10 ** -8.35)
    c2 = np.where(scotopic, 10 ** -1.9, 10 ** -5.9)
    th = c1 * (1.0 + np.sqrt(c2 * b * fp * fcb)) ** 2 * (fe * fp * fr * fci)
    return -16.57 - 2.5 * np.log10(th)
