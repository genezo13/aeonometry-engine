"""Parameter sets for the Aeonometry heliacal engine.

Every number that can move a result lives here, so a run can be reproduced
exactly from its manifest. The manifest is hashed (SHA-256 of canonical JSON)
and that hash is printed next to every published result.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field, replace

ENGINE_VERSION = "0.1.0"

# The 12 classical zodiacal constellations plus Ophiuchus (IAU abbreviations).
ZODIAC_13 = ("Ari", "Tau", "Gem", "Cnc", "Leo", "Vir", "Lib",
             "Sco", "Oph", "Sgr", "Cap", "Aqr", "Psc")


@dataclass(frozen=True)
class Atmosphere:
    """Site atmosphere. Defaults follow the International Standard Atmosphere
    at sea level, with 40 % relative humidity (a moderate, clear sky)."""
    pressure_hpa: float = 1013.25
    temperature_c: float = 15.0
    relative_humidity: float = 40.0     # percent, clipped to (1, 99)
    elevation_m: float = 0.0
    aerosol_scale: float = 1.0          # multiplier on Schaefer's aerosol term


@dataclass(frozen=True)
class Observer:
    """Naked-eye observer, both eyes open."""
    age: float = 30.0                   # years; sets pupil size (Garstang 2000)
    snellen: float = 1.0                # visual acuity, 20/20 = 1.0


@dataclass(frozen=True)
class Model:
    precession: str = "iau2006"         # "iau2006" or "vondrak2011"
    scale_heights_m: tuple = (8200.0, 1500.0, 20000.0, 8200.0)  # Rayleigh, aerosol, ozone, water (Schaefer 2000)
    night_sky_b0: float = 1.0e-13       # Schaefer 2000 dark-sky constant (erg-based units)
    solar_cycle: str = "mean"           # night-sky solar-cycle term set to its mean
    moon: str = "none"                  # the Standard evaluates a moonless sky
    use_star_color: bool = True         # scotopic colour correction uses each star's B-V
    zodiac: tuple = ZODIAC_13
    star_mag_limit: float = 6.0
    sun_alt_min_deg: float = -20.0      # sweep of the morning, by true solar altitude
    sun_alt_max_deg: float = 0.0
    sun_alt_step_deg: float = 0.25
    star_horizon_deg: float = -0.5667   # true altitude at apparent rising (refraction 34')
    sun_horizon_deg: float = -0.8333    # upper limb at apparent sunrise
    deltat: str = "morrison_stephenson_2004"


@dataclass(frozen=True)
class RunConfig:
    atmosphere: Atmosphere = field(default_factory=Atmosphere)
    observer: Observer = field(default_factory=Observer)
    model: Model = field(default_factory=Model)

    def with_atmosphere(self, **kw) -> "RunConfig":
        return replace(self, atmosphere=replace(self.atmosphere, **kw))

    def with_observer(self, **kw) -> "RunConfig":
        return replace(self, observer=replace(self.observer, **kw))


def manifest(cfg: RunConfig, extra: dict | None = None) -> dict:
    m = {"engine": "aeonheliacal", "engine_version": ENGINE_VERSION,
         "config": asdict(cfg)}
    if extra:
        m["run"] = extra
    canon = json.dumps(m, sort_keys=True, separators=(",", ":"), default=list)
    m["sha256"] = hashlib.sha256(canon.encode()).hexdigest()
    return m
