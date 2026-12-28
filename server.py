"""constellations — the constellations over your location, drawn, not fetched.

Runs on the Tesserae side, never the client. Returns a JSON-serialisable
dict, or {"error": "friendly message"}; never raises.

The arithmetic is Tonight's Sky's (sky_tonight by Kayden D'Mello,
AGPL-3.0): no API and no network call, a star catalogue baked into
catalog.py, hour angles from the Sun's mean longitude, planets and the
Moon from Schlyter's elements. What this widget adds is what its design
needs:

* figures kept per constellation, so one can be picked out and the rest
  coloured (figures.py);
* the Milky Way as a band along the galactic equator, computed here from
  the galactic pole and centre rather than shipped as outline data;
* a highlighted constellation and a "constellation of the day" view that
  shows one zodiac constellation on its own, in a tangent-plane projection
  that does not depend on whether it is above the horizon just now.

One frame subtlety runs through the whole file. The catalogue is J2000, but an
hour angle is measured from the equinox OF DATE, so everything is precessed
forward before projection. Skip it and by 2026 every star is ~22 arcmin out.

The all-sky projection is stereographic from the zenith: r = tan(z/2),
normalised so the horizon lands at r = 1. North is up and East is LEFT,
because you are looking up at the sky rather than down at a map.
"""

from __future__ import annotations

import base64
import importlib.util
import math
import os
import struct
import zlib
from datetime import datetime, timedelta, timezone, tzinfo
from typing import Any, Callable
from zoneinfo import ZoneInfo

_HERE = os.path.dirname(os.path.abspath(__file__))


def _sibling(name: str):
    """Import a module sitting next to this file, whatever sys.path looks like."""
    spec = importlib.util.spec_from_file_location(
        f"constellations_{name}", os.path.join(_HERE, f"{name}.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


astro = _sibling("astro")
catalog = _sibling("catalog")
figures = _sibling("figures")

RAD = math.pi / 180.0
DEG = 180.0 / math.pi
UNIT = 1000.0                      # horizon radius in the client's viewBox units

PLANET_ORDER = ["Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"]
PLANET_SYMBOL = {
    "Mercury": "☿", "Venus": "♀", "Mars": "♂", "Jupiter": "♃",
    "Saturn": "♄", "Uranus": "♅", "Neptune": "♆",
}
# rough mean apparent magnitudes; only used to size the dot
PLANET_MAG = {
    "Mercury": -0.2, "Venus": -4.1, "Mars": 0.7, "Jupiter": -2.2,
    "Saturn": 0.6, "Uranus": 5.7, "Neptune": 7.8,
}

ZODIAC = ["Ari", "Tau", "Gem", "Cnc", "Leo", "Vir", "Lib", "Sco", "Sgr", "Cap", "Aqr", "Psc"]
SEASONS = ["winter", "spring", "summer", "autumn"]
DIRECTIONS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]

# Half-width of the luminous band, in degrees of galactic latitude, at a few
# longitudes. It is widest toward the centre in Sagittarius and the Carina
# arm, and narrowest opposite the centre in Auriga and Taurus.
_BAND = [
    (0.0, 12.0), (30.0, 12.0), (60.0, 9.5), (90.0, 9.0), (120.0, 7.5),
    (150.0, 5.5), (180.0, 5.0), (210.0, 5.0), (240.0, 6.5), (270.0, 9.5),
    (300.0, 12.0), (330.0, 13.0), (360.0, 12.0),
]


# --------------------------------------------------------------------------
# stars
# --------------------------------------------------------------------------

def _stars():
    """Decode the packed catalogue into (ra, dec, mag), brightest first."""
    raw = zlib.decompress(base64.b64decode(catalog.STARS_B64))
    out = []
    for i in range(0, len(raw), 5):
        ra, dec, mag = struct.unpack_from("<HhB", raw, i)
        out.append((ra / 65535.0 * 360.0, dec / 180.0, mag / 25.0 - 2.0))
    return out


_STAR_CACHE: list | None = None


def _star_list():
    global _STAR_CACHE
    if _STAR_CACHE is None:
        _STAR_CACHE = _stars()
    return _STAR_CACHE


# --------------------------------------------------------------------------
# galactic coordinates and the Milky Way
# --------------------------------------------------------------------------

def _unit(ra: float, dec: float) -> tuple[float, float, float]:
    return (math.cos(dec * RAD) * math.cos(ra * RAD),
            math.cos(dec * RAD) * math.sin(ra * RAD),
            math.sin(dec * RAD))


def _gal_frame() -> tuple[tuple, tuple, tuple]:
    """The galactic frame as three J2000 unit vectors: centre, 90 deg, pole."""
    pole = _unit(192.85948, 27.12825)
    centre = _unit(266.40500, -28.936175)
    dot = sum(pole[i] * centre[i] for i in range(3))
    centre = tuple(centre[i] - dot * pole[i] for i in range(3))      # exactly 90 deg out
    norm = math.sqrt(sum(c * c for c in centre))
    centre = tuple(c / norm for c in centre)
    y = (pole[1] * centre[2] - pole[2] * centre[1],
         pole[2] * centre[0] - pole[0] * centre[2],
         pole[0] * centre[1] - pole[1] * centre[0])
    return centre, y, pole


_GAL = _gal_frame()


def _gal_to_eq(l: float, b: float) -> tuple[float, float]:
    """Galactic (l, b) in degrees -> J2000 (ra, dec)."""
    x, y, z = _GAL
    cb = math.cos(b * RAD)
    v = (cb * math.cos(l * RAD) * x[0] + cb * math.sin(l * RAD) * y[0] + math.sin(b * RAD) * z[0],
         cb * math.cos(l * RAD) * x[1] + cb * math.sin(l * RAD) * y[1] + math.sin(b * RAD) * z[1],
         cb * math.cos(l * RAD) * x[2] + cb * math.sin(l * RAD) * y[2] + math.sin(b * RAD) * z[2])
    return math.atan2(v[1], v[0]) * DEG % 360.0, math.asin(max(-1.0, min(1.0, v[2]))) * DEG


def _band_width(l: float) -> float:
    for (l0, w0), (l1, w1) in zip(_BAND, _BAND[1:]):
        if l0 <= l <= l1:
            return w0 + (w1 - w0) * (l - l0) / (l1 - l0)
    return _BAND[-1][1]


# --------------------------------------------------------------------------
# projections
# --------------------------------------------------------------------------

def _project_any(alt: float, az: float) -> tuple[float, float]:
    """Alt/az -> chart x,y, above or below the horizon alike.

    Below the horizon the stereographic radius grows past 1 and would be
    infinite at the nadir, so it is capped just outside the disc: the band is
    only ever drawn up to a little way under the horizon, and a capped point
    keeps its azimuth, which is all the clipping needs."""
    z = (90.0 - alt) * RAD
    r = min(math.tan(z / 2.0), 1.45) * UNIT
    return (-r * math.sin(az * RAD), -r * math.cos(az * RAD))


def _project(alt: float, az: float):
    """Alt/az -> chart x,y. Returns None below the horizon."""
    if alt < 0:
        return None
    z = (90.0 - alt) * RAD
    r = math.tan(z / 2.0) * UNIT
    return (-r * math.sin(az * RAD), -r * math.cos(az * RAD))


def _band(width: float, lst_deg: float, lat: float, d: float, step: float = 3.0) -> str:
    """The Milky Way band as small adjoining quadrilaterals, as one SVG path.

    The band is a closed ring around the whole sphere, and the half of it that
    is below the horizon projects far outside the disc. Drawn as one outline,
    that far half wraps around everything and the fill lands on the wrong side
    of the band. So the ring is cut into strips of ``step`` degrees of
    longitude, each filled on its own, and a strip that lies entirely below the
    horizon is left out. A strip with one corner above the horizon has all its
    corners within a few degrees of it, so its corners below the horizon stay
    just outside the circle and the client's clip to the horizon cuts it clean.
    Neighbouring strips overlap a little so no seam shows between them."""
    def point(l: float, side: float):
        ra, dec = _gal_to_eq(l, side * width * _band_width(l))
        alt, az = astro.altaz(*astro.precess(ra, dec, d), lst_deg, lat)
        return alt, _project_any(alt, az)

    out: list[str] = []
    l = 0.0
    while l < 360.0 - 1e-9:
        l1 = min(l + step, 360.0)
        n0, n1 = point(l, 1.0), point(l1 + (0.6 if l1 < 360.0 else 0.0), 1.0)
        s0, s1 = point(l, -1.0), point(l1 + (0.6 if l1 < 360.0 else 0.0), -1.0)
        if max(n0[0], n1[0], s0[0], s1[0]) >= 0:
            quad = (n0[1], n1[1], s1[1], s0[1])
            out.append("M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in quad) + "Z")
        l = l1
    return "".join(out)


def _project_tangent(ra: float, dec: float, ra0: float, dec0: float, radius: float):
    """Tangent-plane ("atlas") projection about (ra0, dec0), north up and east
    left like the all-sky chart. The circle of ``radius`` degrees around the
    centre lands at r = 1. None when the point is outside the field with a
    margin, because the projection opens out infinitely toward 90 degrees."""
    dra = (ra - ra0) * RAD
    cosc = (math.sin(dec0 * RAD) * math.sin(dec * RAD)
            + math.cos(dec0 * RAD) * math.cos(dec * RAD) * math.cos(dra))
    if cosc <= math.cos((radius + 6.0) * RAD):
        return None
    x = math.cos(dec * RAD) * math.sin(dra) / cosc
    y = (math.cos(dec0 * RAD) * math.sin(dec * RAD)
         - math.sin(dec0 * RAD) * math.cos(dec * RAD) * math.cos(dra)) / cosc
    k = UNIT / math.tan(radius * RAD)
    return (-x * k, -y * k)


def _separation(ra0: float, dec0: float, ra: float, dec: float) -> float:
    c = (math.sin(dec0 * RAD) * math.sin(dec * RAD)
         + math.cos(dec0 * RAD) * math.cos(dec * RAD) * math.cos((ra - ra0) * RAD))
    return math.acos(max(-1.0, min(1.0, c))) * DEG


def _polyline_path(poly, project: Callable) -> str:
    """One figure, subdivided so it curves as the projection does and breaks
    wherever the projection drops a point (below the horizon, outside the field)."""
    out: list[str] = []
    run: list[str] = []
    prev = None
    for ra, dec in poly:
        pts: list[tuple[float, float]] = []
        if prev is not None:
            span = math.hypot(((ra - prev[0] + 180) % 360) - 180, dec - prev[1])
            steps = max(1, int(span / 3.0))
            for s in range(1, steps):
                f = s / steps
                dra = ((ra - prev[0] + 180) % 360) - 180
                pts.append((prev[0] + dra * f, prev[1] + (dec - prev[1]) * f))
        pts.append((ra, dec))
        for pra, pdec in pts:
            xy = project(pra, pdec)
            if xy is None:
                if len(run) > 1:
                    out.append("M" + "L".join(run))
                run = []
            else:
                run.append(f"{xy[0]:.1f} {xy[1]:.1f}")
        prev = (ra, dec)
    if len(run) > 1:
        out.append("M" + "L".join(run))
    return "".join(out)


# --------------------------------------------------------------------------
# readouts
# --------------------------------------------------------------------------

def _phase_name(illum: float, waxing: bool) -> str:
    keys = ["new", "wax_cres", "first_q", "wax_gibb", "full", "wan_gibb", "last_q", "wan_cres"]
    x = illum / 2.0 if waxing else 1.0 - illum / 2.0
    for i, edge in enumerate((0.02, 0.24, 0.27, 0.49, 0.52, 0.74, 0.77, 0.99)):
        if x <= edge:
            return keys[i]
    return "new"


def _season_key(when_local: datetime, lat: float) -> str:
    """Winter, spring, summer or autumn at the place: the same months mean
    opposite seasons on either side of the equator."""
    index = (when_local.month % 12) // 3             # Dec-Feb -> 0, Mar-May -> 1 ...
    if lat < 0:
        index = (index + 2) % 4
    return SEASONS[index]


def _direction_key(az: float) -> str:
    return DIRECTIONS[int((az + 22.5) // 45.0) % 8]


def _twilight(sun_alt: float) -> str:
    if sun_alt > 0:
        return "day"
    if sun_alt > -6:
        return "civil"
    if sun_alt > -12:
        return "nautical"
    if sun_alt > -18:
        return "astronomical"
    return "night"


def _tz_from_name(name: Any) -> tzinfo | None:
    if not isinstance(name, str) or not name.strip():
        return None
    try:
        return ZoneInfo(name.strip())
    except (ValueError, KeyError, OSError):
        return None


def _location_tz(options: dict[str, Any], lon: float) -> tzinfo:
    """The zone whose wall clock "now" and "9 pm tonight" are read in.

    Newer servers carry the geocoder's IANA zone on the location option.
    Older saved locations and pasted coordinates have none, and with no
    network call there is no way to look one up, so the server's own zone is
    used when it is plausible for the longitude (within a couple of hours of
    the solar offset). A location far from the server's zone falls back to
    the whole-hour solar offset for its longitude."""
    for value in (options.get("timezone"), options.get("location")):
        if isinstance(value, dict):
            value = value.get("timezone")
        tz = _tz_from_name(value)
        if tz is not None:
            return tz
    server_now = datetime.now().astimezone()
    server_offset_h = (server_now.utcoffset() or timedelta(0)).total_seconds() / 3600.0
    solar_h = round(lon / 15.0)
    gap = ((server_offset_h - solar_h + 12.0) % 24.0) - 12.0
    if abs(gap) <= 2.5:
        return server_now.tzinfo or timezone.utc
    return timezone(timedelta(hours=max(-12, min(14, solar_h))))


def _place_name(options: dict[str, Any]) -> str:
    """The name the card shows for the place: a typed one wins, then the
    picked place's own name, then "" (the client falls back to the latitude)."""
    typed = options.get("label")
    if isinstance(typed, str) and typed.strip():
        return typed.strip()
    location = options.get("location")
    if isinstance(location, dict):
        location = location.get("name")
    if isinstance(location, str):
        return location.strip()
    return ""


def _when(option: str, now_local: datetime) -> datetime:
    """Resolve the 'when' option to a local datetime."""
    if option in ("now", "", None):
        return now_local
    try:
        hour = int(option)
    except (TypeError, ValueError):
        return now_local
    target = now_local.replace(hour=hour, minute=0, second=0, microsecond=0)
    # "9pm tonight" means the coming evening for most of the day, but between
    # midnight and dawn it means the evening that has just been.
    if now_local.hour < 6 and hour >= 12:
        target -= timedelta(days=1)
    return target


# --------------------------------------------------------------------------
# labels
# --------------------------------------------------------------------------

# Approximate label metrics in chart units: only the SHAPE of the space a
# label takes has to be right for two of them not to be printed over each other.
LABEL_H = 56.0
CHAR_W = {"star": 22.0, "planet": 25.0, "const": 36.0}
FLIP_AT = UNIT * 0.55          # must match sideText() in client.js
GAP = {"star": 28.0, "planet": 34.0}


def _label_box(x: float, y: float, text: str, kind: str) -> list[float]:
    w = CHAR_W[kind] * len(text)
    if kind == "const":
        x0 = x - w / 2.0
    else:
        x0 = x - GAP[kind] - w if x > FLIP_AT else x + GAP[kind]
    return [x0, y - LABEL_H / 2, x0 + w, y + LABEL_H / 2]


def _overlaps(a: list[float], b: list[float], pad: float = 26.0) -> bool:
    return not (a[2] + pad < b[0] or b[2] + pad < a[0]
                or a[3] + pad < b[1] or b[3] + pad < a[1])


def _place_labels(items: list, kind: str, taken: list, limit: int) -> list:
    """Keep labels in priority order, reserving each one's box as it lands."""
    out = []
    for it in items:
        box = _label_box(it["x"], it["y"], it["t"], kind)
        if any(_overlaps(box, b) for b in taken):
            continue
        taken.append(box)
        out.append(it)
        if len(out) >= limit:
            break
    return out


# --------------------------------------------------------------------------
# fetch
# --------------------------------------------------------------------------

def fetch(
    options: dict[str, Any], settings: dict[str, Any], *, ctx: dict[str, Any]
) -> dict[str, Any]:
    try:
        lat = float(options.get("latitude"))
        lon = float(options.get("longitude"))
    except (TypeError, ValueError):
        return {"error": "err_location"}

    label = _place_name(options)
    try:
        maglim = float(options.get("mag") or 5.0)
    except (TypeError, ValueError):
        maglim = 5.0

    def on(name: str, default: bool = True) -> bool:
        return options.get(name, default) is not False

    mode = str(options.get("mode") or "sky")
    if mode not in ("sky", "sign"):
        mode = "sky"

    now_local = datetime.now(_location_tz(options, lon))
    when_local = _when(str(options.get("when") or "now"), now_local)
    when_utc = when_local.astimezone(timezone.utc)
    ut_hours = when_utc.hour + when_utc.minute / 60.0 + when_utc.second / 3600.0
    d = astro.day_number(when_utc.year, when_utc.month, when_utc.day, ut_hours)
    lst_deg = astro.lst(d, ut_hours, lon)

    def up(abbr: str) -> tuple[float, float, float, float]:
        """(ra, dec, alt, az) of a constellation's centre, precessed to the date."""
        name, ra, dec = catalog.CONSTELLATIONS[abbr]
        pra, pdec = astro.precess(ra, dec, d)
        alt, az = astro.altaz(pra, pdec, lst_deg, lat)
        return pra, pdec, alt, az

    # Which constellations to single out. In the sky it is the one that stands
    # highest, which changes with the hour and with the seasons; in the zodiac
    # view it is the sign that stands highest, which changes about monthly,
    # unless the cell names one.
    with_figure = [a for a in figures.LINES if a in catalog.CONSTELLATIONS]
    highest = max(with_figure, key=lambda a: up(a)[2]) if with_figure else "UMa"
    chosen = str(options.get("sign") or "auto")
    if chosen not in ZODIAC:
        chosen = max(ZODIAC, key=lambda a: up(a)[2])
    hot = highest if mode == "sky" else chosen

    pra0, pdec0, hot_alt, hot_az = up(hot)

    # ---- Sun, Moon, planets (the all-sky view only) ----
    sra, sdec, *_ = astro.sun(d)
    sun_alt, sun_az = astro.altaz(sra, sdec, lst_deg, lat)
    sun_xy = _project(sun_alt, sun_az)

    mra, mdec, _elong, _pa, illum, waxing = astro.moon(d)
    moon_alt, moon_az = astro.altaz(mra, mdec, lst_deg, lat)
    moon_xy = _project(moon_alt, moon_az)
    moon = {
        "illum": round(illum, 3),
        "waxing": bool(waxing),
        "phase": _phase_name(illum, waxing),
        "alt": round(moon_alt, 1),
        "up": moon_xy is not None,
        # From the southern hemisphere a waxing Moon is lit on the LEFT, not
        # the right: the whole sky is effectively turned over.
        "flip": lat < 0,
    }
    if moon_xy:
        moon["x"], moon["y"] = round(moon_xy[0], 1), round(moon_xy[1], 1)

    base: dict[str, Any] = {
        "label": label or f"{abs(lat):.1f}°{'S' if lat < 0 else 'N'}",
        "lat": round(lat, 4),
        "lon": round(lon, 4),
        "when": when_local.strftime("%Y-%m-%dT%H:%M"),
        "time": when_local.strftime("%H:%M"),
        "date": when_local.strftime("%Y-%m-%d"),
        "hour": when_local.hour,
        "is_now": str(options.get("when") or "now") == "now",
        "mode": mode,
        "season": _season_key(when_local, lat),
        "hot": {
            "a": hot,
            "alt": round(hot_alt, 1),
            "az": round(hot_az, 1),
            "dir": _direction_key(hot_az),
            "up": hot_alt >= 0,
        },
        "sun_alt": round(sun_alt, 1),
        "twilight": _twilight(sun_alt),
        "dark": sun_alt < -18,
        "moon": moon,
        "moon_phase": moon["phase"],
        "moon_illum": round(illum * 100),
        "mag": maglim,
        "show_lines": on("show_lines"),
        "show_labels": on("show_labels"),
        "show_star_names": on("show_star_names"),
        "show_planets": on("show_planets"),
        "show_milky_way": on("show_milky_way"),
        "card": str(options.get("card") or "night"),
        "sky": str(options.get("sky") or "night"),
        "layout": str(options.get("layout") or "board"),
    }

    if mode == "sky":
        base.update(_sky_view(lat, lst_deg, d, maglim, hot, sun_xy, options))
    else:
        base.update(_sign_view(lat, lst_deg, d, maglim, hot, pra0, pdec0, options))
    return base


def _sky_view(lat, lst_deg, d, maglim, hot, sun_xy, options) -> dict[str, Any]:
    """Everything above the horizon, in the all-sky projection."""

    def project(ra: float, dec: float):
        alt, az = astro.altaz(*astro.precess(ra, dec, d), lst_deg, lat)
        return _project(alt, az)

    stars = []
    for ra, dec, mag in _star_list():
        if mag > maglim:
            break                                  # catalogue is sorted brightest first
        xy = project(ra, dec)
        if xy is not None:
            stars.append([round(xy[0], 1), round(xy[1], 1), round(mag, 1)])

    lines = []
    vertices: list[tuple[float, float]] = []
    hot_vertices: list[tuple[float, float]] = []
    for abbr, polys in figures.LINES.items():
        paths = [_polyline_path(poly, project) for poly in polys]
        for poly in polys:
            for ra, dec in poly:
                xy = project(ra, dec)
                if xy is not None:
                    p = (round(xy[0]), round(xy[1]))
                    if p not in vertices:
                        vertices.append(p)
                    if abbr == hot and p not in hot_vertices:
                        hot_vertices.append(p)
        joined = "".join(paths)
        if joined:
            lines.append({"a": abbr, "d": joined})

    # ---- named stars ----
    starnames = []
    for ra, dec, name, mag in catalog.STAR_NAMES:
        alt, az = astro.altaz(*astro.precess(ra, dec, d), lst_deg, lat)
        xy = _project(alt, az)
        if xy is not None and alt > 8:             # skip the murk right at the rim
            starnames.append({"t": name, "x": round(xy[0], 1), "y": round(xy[1], 1),
                              "m": round(mag, 2)})
    starnames.sort(key=lambda s: s["m"])

    # ---- constellation names ----
    labels = []
    for abbr, (name, ra, dec) in catalog.CONSTELLATIONS.items():
        alt, az = astro.altaz(*astro.precess(ra, dec, d), lst_deg, lat)
        xy = _project(alt, az)
        if xy is not None and alt > 12:
            labels.append({"a": abbr, "t": name, "x": round(xy[0], 1),
                           "y": round(xy[1], 1), "alt": round(alt, 1), "hot": False})
    labels.sort(key=lambda s: -s["alt"])
    hot_label = next((l for l in labels if l["a"] == hot), None)
    if hot_label is not None:
        hot_label["hot"] = True
        # under the figure rather than across it
        if hot_vertices:
            hot_label["y"] = round(max(p[1] for p in hot_vertices) + 78, 1)
        labels.insert(0, labels.pop(labels.index(hot_label)))

    # ---- planets ----
    planets = []
    for name in PLANET_ORDER:
        pra, pdec, *_ = astro.planet(name, d)
        alt, az = astro.altaz(pra, pdec, lst_deg, lat)
        xy = _project(alt, az)
        if xy is None:
            continue
        planets.append({
            "n": name, "s": PLANET_SYMBOL[name], "m": PLANET_MAG[name],
            "x": round(xy[0], 1), "y": round(xy[1], 1), "alt": round(alt, 1),
        })
    planets = [p for p in planets if p["m"] < 6.0]
    planets.sort(key=lambda p: p["m"])

    # Priority runs the highlighted constellation > planets > star names >
    # constellation names, and each layer dodges the ones above it.
    taken: list = []
    hot_label = next((l for l in labels if l["hot"]), None)
    if hot_label is not None:
        taken.append(_label_box(hot_label["x"], hot_label["y"], hot_label["t"], "const"))
    for p in planets:
        box = _label_box(p["x"], p["y"], p["n"], "planet")
        p["lbl"] = not any(_overlaps(box, b) for b in taken)
        if p["lbl"]:
            taken.append(box)
    starnames = _place_labels(starnames, "star", taken, 12)
    labels = [l for l in labels if l["hot"]] + _place_labels(
        [l for l in labels if not l["hot"]], "const", taken, 13)

    milky = ""
    core = ""
    if options.get("show_milky_way", True) is not False:
        milky = _band(1.0, lst_deg, lat, d)
        core = _band(0.45, lst_deg, lat, d)

    naked_eye = [p for p in planets if p["m"] < 4.0]

    return {
        "view": "all",
        "stars": stars,
        "star_count": len(stars),
        "lines": lines,
        "vertices": [list(p) for p in vertices],
        "hot_vertices": [list(p) for p in hot_vertices],
        "labels": labels,
        "starnames": starnames,
        "planets": planets,
        "planets_up": len(naked_eye),
        "planet_list": [p["n"] for p in naked_eye],
        "sun": {**({"x": round(sun_xy[0], 1), "y": round(sun_xy[1], 1)} if sun_xy else {})},
        "milky_way": milky,
        "milky_core": core if milky else "",
    }


def _sign_view(lat, lst_deg, d, maglim, hot, pra0, pdec0, options) -> dict[str, Any]:
    """One constellation on its own, centred in a tangent-plane field.

    It is an atlas view: the stars are where the constellation is in the sky,
    whether or not it is above the horizon at the chart's hour, so the
    constellation of the day can be shown at noon too."""

    radius = 30.0
    ring = figures.BOUNDS.get(hot)
    if ring:
        reach = max(_separation(pra0, pdec0, *astro.precess(ra, dec, d)) for ra, dec in ring)
        radius = min(60.0, max(22.0, reach + 4.0))

    def project(ra: float, dec: float):
        return _project_tangent(*astro.precess(ra, dec, d), pra0, pdec0, radius)

    stars = []
    for ra, dec, mag in _star_list():
        if mag > maglim + 0.5:                     # a closer view can carry fainter stars
            break
        xy = project(ra, dec)
        if xy is not None and math.hypot(*xy) < UNIT * 0.97:
            stars.append([round(xy[0], 1), round(xy[1], 1), round(mag, 1)])

    lines = []
    vertices: list[tuple[float, float]] = []
    for abbr, polys in figures.LINES.items():
        joined = "".join(_polyline_path(poly, project) for poly in polys)
        if joined:
            lines.append({"a": abbr, "d": joined})
        if abbr == hot:
            for poly in polys:
                for ra, dec in poly:
                    xy = project(ra, dec)
                    if xy is not None:
                        p = (round(xy[0]), round(xy[1]))
                        if p not in vertices:
                            vertices.append(p)

    # ---- named stars in the field ----
    starnames = []
    for ra, dec, name, mag in catalog.STAR_NAMES:
        xy = project(ra, dec)
        if xy is not None and math.hypot(*xy) < UNIT * 0.9 and mag < 4.5:
            starnames.append({"t": name, "x": round(xy[0], 1), "y": round(xy[1], 1),
                              "m": round(mag, 2)})
    starnames.sort(key=lambda s: s["m"])

    # ---- names of the constellations in the field ----
    labels = [{"a": hot, "t": catalog.CONSTELLATIONS[hot][0], "x": 0.0, "y": 0.0, "hot": True}]
    for abbr, (name, ra, dec) in catalog.CONSTELLATIONS.items():
        if abbr == hot:
            continue
        xy = project(ra, dec)
        if xy is not None and math.hypot(*xy) < UNIT * 0.8:
            labels.append({"a": abbr, "t": name, "x": round(xy[0], 1), "y": round(xy[1], 1),
                           "hot": False})

    taken = [_label_box(0.0, 0.0, catalog.CONSTELLATIONS[hot][0], "const")]
    starnames = _place_labels(starnames, "star", taken, 10)
    labels = labels[:1] + _place_labels(labels[1:], "const", taken, 6)

    boundary = ""
    if options.get("show_boundary", True) is not False and ring:
        pts = [project(ra, dec) for ra, dec in ring]
        pts = [p for p in pts if p is not None]
        if len(pts) > 2:
            boundary = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"

    return {
        "view": "field",
        "field": radius,
        "stars": stars,
        "star_count": len(stars),
        "lines": lines,
        "vertices": [list(p) for p in vertices],
        "hot_vertices": [list(p) for p in vertices],
        "labels": labels,
        "starnames": starnames,
        "boundary": boundary,
        "planets": [],
        "planets_up": 0,
        "planet_list": [],
        "sun": {},
        "milky_way": "",
        "milky_core": "",
    }
