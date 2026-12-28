"""Tests for the Constellations widget. Everything is computed, so these run
offline and are deterministic: each one pins a real position at a real
instant. The reference values come from geometry that cannot be argued with
(the zenith is the centre of the chart, the horizon its rim), from JPL Horizons
via Tonight's Sky, and from well-known galactic coordinates."""

from __future__ import annotations

import json
import math
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import server  # noqa: E402
astro = server.astro

BERLIN = {"latitude": 52.52, "longitude": 13.405, "label": "Berlin", "when": "22"}
SYDNEY = {"latitude": -33.8688, "longitude": 151.2093, "label": "Sydney", "when": "22"}


ZONE = "Europe/Berlin"   # the zone the server is told for the place


def fetch(options=None) -> dict:
    """A fixed hour is read in the place's zone, which the host passes as an
    option; without it the widget falls back to the server's own zone, and
    that is world time on a machine elsewhere."""
    return server.fetch({**BERLIN, "timezone": ZONE, **(options or {})}, {}, ctx={})


# ----- geometry -------------------------------------------------------


def test_zenith_projects_to_the_centre_and_horizon_to_the_rim():
    assert server._project(90.0, 0.0) == (0.0, 0.0)
    x, y = server._project(0.0, 0.0)
    assert abs(math.hypot(x, y) - server.UNIT) < 1e-6
    assert server._project(-0.5, 0.0) is None


def test_east_is_drawn_on_the_left():
    """Looking up, not down: a star due east must land at negative x."""
    x, _y = server._project(45.0, 90.0)
    assert x < 0


def test_celestial_pole_sits_at_the_observers_latitude():
    d = astro.day_number(2026, 8, 15, 11.0)
    lst = astro.lst(d, 11.0, 145.095)
    alt, az = astro.altaz(0.0, -90.0, lst, -37.635)
    assert abs(alt - 37.635) < 1e-6
    assert abs(az - 180.0) < 1e-6


def test_a_point_just_below_the_horizon_lands_just_outside_the_disc():
    x, y = server._project_any(-10.0, 30.0)
    assert 1.0 < math.hypot(x, y) / server.UNIT < 1.45
    assert math.hypot(*server._project_any(-89.9, 30.0)) <= server.UNIT * 1.45 + 1e-6


# ----- the galactic frame ---------------------------------------------


def test_galactic_coordinates_land_on_their_equatorial_positions():
    """Centre of the Milky Way, the galactic pole and two bright stars with
    well-known galactic coordinates, each within two arcminutes."""
    cases = {
        "centre": (0.0, 0.0, 266.40500, -28.936175),
        "pole": (0.0, 90.0, 192.85948, 27.12825),
        "Vega": (67.449, 19.236, 279.234, 38.784),
        "Sirius": (227.23, -8.860, 101.287, -16.716),
    }
    for name, (l, b, ra, dec) in cases.items():
        got_ra, got_dec = server._gal_to_eq(l, b)
        sep = server._separation(got_ra, got_dec, ra, dec)
        assert sep < 2 / 60, (name, sep)


def test_band_is_widest_toward_the_centre_and_narrowest_opposite():
    assert server._band_width(0.0) > server._band_width(180.0)
    assert server._band_width(330.0) >= server._band_width(210.0)


def test_band_is_drawn_as_small_closed_strips_of_which_some_are_in_the_sky():
    d = fetch()
    path = d["milky_way"]
    assert path.startswith("M") and path.endswith("Z")
    strips = path.count("M")
    assert 20 <= strips <= 125
    for strip in path.replace("ZM", "Z|M").split("|"):
        assert strip.count("L") == 3 and strip.endswith("Z")   # four corners
    inside = [p for p in _path_points(path) if math.hypot(*p) < server.UNIT]
    assert inside, "no part of the band is above the horizon at 10 pm in winter"
    assert _mean_width(d["milky_core"]) < 0.6 * _mean_width(path)


def _mean_width(path: str) -> float:
    """How wide the strips are, from the first and last corner of each."""
    widths = []
    for strip in path.split("M")[1:]:
        pts = [(float(a), float(b)) for a, b in (p.split(" ") for p in strip.rstrip("Z").split("L"))]
        widths.append(math.hypot(pts[0][0] - pts[3][0], pts[0][1] - pts[3][1]))
    return sum(widths) / len(widths)


def _path_points(path: str) -> list[tuple[float, float]]:
    pts = []
    for strip in path.split("M")[1:]:
        for pair in strip.rstrip("Z").split("L"):
            x, y = pair.split(" ")
            pts.append((float(x), float(y)))
    return pts


# ----- the zodiac view ------------------------------------------------


def test_tangent_projection_keeps_north_up_and_east_left():
    east = server._project_tangent(92.0, 10.0, 90.0, 10.0, 30.0)
    north = server._project_tangent(90.0, 12.0, 90.0, 10.0, 30.0)
    assert east[0] < 0 and abs(east[1]) < 1
    assert north[1] < 0 and abs(north[0]) < 1e-6
    assert server._project_tangent(90.0, 10.0, 90.0, 10.0, 30.0) == (0.0, 0.0)
    assert server._project_tangent(90.0, 60.0, 90.0, 10.0, 30.0) is None   # outside the field


def test_edge_of_the_field_lands_on_the_rim():
    """Thirty degrees north of the centre is on the rim of a thirty-degree field."""
    x, y = server._project_tangent(90.0, 40.0, 90.0, 10.0, 30.0)
    assert abs(math.hypot(x, y) - server.UNIT) < 1


# ----- readouts -------------------------------------------------------


def test_seasons_follow_the_months_and_flip_south_of_the_equator():
    north = [server._season_key(datetime(2026, m, 15), 52.5) for m in (1, 4, 7, 10)]
    south = [server._season_key(datetime(2026, m, 15), -33.8) for m in (1, 4, 7, 10)]
    assert north == ["winter", "spring", "summer", "autumn"]
    assert south == ["summer", "autumn", "winter", "spring"]
    assert server._season_key(datetime(2026, 12, 28), 52.5) == "winter"


def test_directions_are_eight_winds():
    assert [server._direction_key(a) for a in (0, 90, 180, 270)] == ["N", "E", "S", "W"]
    assert server._direction_key(359) == "N"
    assert server._direction_key(135) == "SE"


def test_without_a_place_the_widget_says_so_and_raises_nothing():
    assert server.fetch({}, {}, ctx={}) == {"error": "err_location"}
    assert server.fetch({"latitude": "x", "longitude": 1}, {}, ctx={}) == {"error": "err_location"}


# ----- the whole sky --------------------------------------------------


def test_sky_payload_is_complete_and_serialisable():
    d = fetch()
    text = json.dumps(d)
    assert len(text) < 400_000
    for key in ("stars", "lines", "vertices", "hot_vertices", "labels", "starnames",
                "planets", "moon", "milky_way", "hot", "season", "time"):
        assert key in d, key
    assert d["view"] == "all" and d["mode"] == "sky" and d["twilight"] == "night"
    assert d["time"] == "22:00" and d["is_now"] is False
    assert all(math.hypot(s[0], s[1]) <= server.UNIT for s in d["stars"])
    # one path per constellation, each naming its constellation
    ids = [l["a"] for l in d["lines"]]
    assert len(ids) == len(set(ids)) and d["hot"]["a"] in ids
    assert 8 <= len(d["starnames"]) <= 12 and 5 <= len(d["labels"]) <= 14


def test_the_highlighted_constellation_is_the_one_that_stands_highest():
    d = fetch()
    alt = {abbr: server.astro.altaz(*server.astro.precess(ra, dec, _day(d)), _lst(d), 52.52)[0]
           for abbr, (_n, ra, dec) in server.catalog.CONSTELLATIONS.items()}
    with_figure = [a for a in server.figures.LINES if a in alt]
    assert d["hot"]["a"] == max(with_figure, key=lambda a: alt[a])
    assert d["hot"]["alt"] == round(alt[d["hot"]["a"]], 1)


def _day(d: dict) -> float:
    y, mo, dd = (int(x) for x in d["date"].split("-"))
    return astro.day_number(y, mo, dd, 21.0)       # 22:00 CET


def _lst(d: dict) -> float:
    return astro.lst(_day(d), 21.0, 13.405)


def test_the_highlighted_name_is_kept_and_sits_under_its_figure():
    d = fetch()
    hot = [l for l in d["labels"] if l["hot"]]
    assert len(hot) == 1 and hot[0]["a"] == d["hot"]["a"]
    lowest = max(y for _x, y in d["hot_vertices"])
    assert hot[0]["y"] > lowest


def test_names_are_placed_so_that_they_do_not_run_into_each_other():
    d = fetch()
    boxes = []
    for l in d["labels"]:
        boxes.append(("const", l["t"], server._label_box(l["x"], l["y"], l["t"], "const")))
    for s in d["starnames"]:
        boxes.append(("star", s["t"], server._label_box(s["x"], s["y"], s["t"], "star")))
    for i, (kind_a, name_a, a) in enumerate(boxes):
        for kind_b, name_b, b in boxes[i + 1:]:
            assert not server._overlaps(a, b), (name_a, name_b)


def test_a_fixed_hour_is_deterministic_and_a_different_hour_is_a_different_sky():
    assert fetch() == fetch()
    later = fetch({"when": "4"})
    assert later["time"] == "04:00" and later["stars"] != fetch()["stars"]
    assert fetch({"show_lines": False})["lines"]
    assert fetch({"show_milky_way": False})["milky_way"] == ""


def test_planets_are_named_and_the_moon_is_drawn_with_its_real_phase():
    d = fetch()
    assert all(p["m"] < 6.0 for p in d["planets"])
    assert all(set(p) >= {"n", "x", "y", "m", "alt", "lbl"} for p in d["planets"])
    assert 0 <= d["moon"]["illum"] <= 1 and d["moon"]["phase"] in {
        "new", "wax_cres", "first_q", "wax_gibb", "full", "wan_gibb", "last_q", "wan_cres"}


def test_southern_sky_flips_the_moon_and_the_season():
    d = server.fetch({**SYDNEY, "timezone": "Australia/Sydney"}, {}, ctx={})
    assert d["moon"]["flip"] is True
    assert d["season"] == "summer"


# ----- the zodiac view ------------------------------------------------


def test_sign_view_shows_one_constellation_with_its_boundary():
    d = fetch({"mode": "sign"})
    assert d["mode"] == "sign" and d["view"] == "field"
    assert d["hot"]["a"] in server.ZODIAC
    assert 22.0 <= d["field"] <= 60.0
    assert d["boundary"].startswith("M") and d["boundary"].endswith("Z")
    assert [l["a"] for l in d["labels"] if l["hot"]] == [d["hot"]["a"]]
    assert all(math.hypot(s[0], s[1]) < server.UNIT for s in d["stars"])
    assert d["planets"] == [] and d["milky_way"] == ""


def test_a_named_sign_wins_over_the_automatic_one():
    d = fetch({"mode": "sign", "sign": "Sco"})
    assert d["hot"]["a"] == "Sco"
    assert fetch({"mode": "sign", "sign": "nonsense"})["hot"]["a"] in server.ZODIAC


def test_a_named_sign_is_shown_whatever_the_hour():
    """An atlas view: the constellation is where it is at 9 in the morning too."""
    evening, morning = fetch({"mode": "sign", "sign": "Sco"}), fetch({"mode": "sign", "sign": "Sco", "when": "9"})
    assert evening["stars"] == morning["stars"]
    assert evening["labels"] == morning["labels"]


def test_the_automatic_sign_follows_the_hour():
    assert fetch({"mode": "sign"})["hot"]["a"] != fetch({"mode": "sign", "when": "9"})["hot"]["a"]


# ----- manifest and languages -----------------------------------------


def test_every_option_is_translated_and_both_languages_carry_the_same_keys():
    manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    en = json.loads((ROOT / "strings" / "en.json").read_text(encoding="utf-8"))
    de = json.loads((ROOT / "strings" / "de.json").read_text(encoding="utf-8"))
    assert manifest["locales"][0] == "en"
    assert set(en) == set(de)
    for opt in manifest["cell_options"]:
        for prop in ("label", "help", "placeholder"):
            if opt.get(prop):
                assert en[f"cell_options.{opt['name']}.{prop}"] == opt[prop], (opt["name"], prop)
            if f"cell_options.{opt['name']}.{prop}" in de:
                assert de[f"cell_options.{opt['name']}.{prop}"]
    for abbr in (*server.figures.LINES, *server.ZODIAC):
        assert f"const.{abbr}" in en and f"const.{abbr}" in de
        if abbr in server.ZODIAC:
            assert en[f"sign_note.{abbr}"] and de[f"sign_note.{abbr}"]
            assert en[f"sign_guide.{abbr}"] and de[f"sign_guide.{abbr}"]


def test_advanced_options_come_last_and_only_hide_behind_real_options():
    manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    names = [o["name"] for o in manifest["cell_options"]]
    assert names[:6] == ["location", "label", "when", "mode", "sign", "layout"]
    seen = False
    for opt in manifest["cell_options"]:
        for key in opt.get("show_if") or {}:
            assert key in names
        if opt.get("advanced"):
            seen = True
        else:
            assert not seen, opt["name"]
    assert manifest["render"]["needs_network"] is False
    assert manifest["design"]["palette"] == "extended"


if __name__ == "__main__":
    failures = 0
    for name, test in sorted(globals().items()):
        if name.startswith("test_") and callable(test):
            try:
                test()
            except Exception as err:  # noqa: BLE001
                failures += 1
                print(f"FAIL {name}: {type(err).__name__}: {err}")
            else:
                print(f"ok   {name}")
    print("all passed" if not failures else f"{failures} failed")
    raise SystemExit(1 if failures else 0)
