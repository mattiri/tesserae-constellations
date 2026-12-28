# Constellations

A Tesserae widget in the look of the paperlesspaper frame app “Constellations
in the Sky”: a night chart with one constellation picked out in yellow, the
Milky Way as a warm band, the planets and the Moon, and a plain, heavy-typed
card beside or under it that says what is highlighted, the season and the
direction to look. A second view shows one constellation of the zodiac on its
own.

![The sky over Berlin at 10 pm, on an OpenPaper L](screenshots/openpaper-l.png)

## No key, no network

There is no API behind this. The star catalogue is baked into the widget and
every position is computed on the spot, so it works on a panel with no
internet and costs nothing to run. `requires` is empty and `needs_network` is
false.

## What it shows

**The whole sky.** Centre is straight up, the rim is the horizon, north is at
the top and **east is on the left**: you are looking up at the sky, not down
at a map. The yellow dashed ring is the horizon, the faint circle marks 45°
altitude.

- Stars down to the chosen magnitude, brightest largest, each with a dark rim
  so it stands out over the band and the lines.
- The constellation figures, one colour per constellation, each with dots on
  its stars.
- **One constellation highlighted in yellow**: the one that stands highest at
  the chart's hour, so it changes through the year. Its name is printed under
  its figure.
- The Milky Way as a band along the galactic equator, with a brighter core.
- The planets with their names and the Moon with its real phase.
- Constellation names and the names of the brightest stars, placed so that
  they do not run into each other.

**A zodiac constellation.** An atlas view of one constellation of the zodiac:
the figure in yellow, its official boundary dashed, the neighbouring figures
in the field around it. The card tells where the constellation is at the
chart's hour and how to find it. Automatic takes the zodiac constellation that
stands highest, which changes about once a month; or name one.

![Aries on its own](screenshots/openpaper-l-zodiac.png)

## The card

The card names the place and the hour, the highlighted constellation and how
high it stands, the season at the place (the same month means opposite seasons
on either side of the equator) and the direction to look. Its colours are its
own:

| Card | Look |
| --- | --- |
| Night | black card, white type (the default) |
| Pale blue | a pale blue card with blue type, as on paperlesspaper's blue-dark theme |
| Paper | white card, black type |

The sky itself is **Night** (white on black, figures in colour) or **Chart**
(black on white, like a printed atlas).

![Wide cell with the pale blue card](screenshots/wide.png)

## Fitting the cell

The layout follows the cell's shape, not its pixel size.

- **Portrait** (the OpenPaper L, 1200 × 1600): the chart over the full width,
  the card under it in two columns.
- **Wide**: the chart on the left, the card as a column on the right.
- **Near square** and **small cells**: the chart on its own, with the
  highlighted constellation written over its lower corner.
- **Full bleed** fills the whole cell with sky and drops every label: a
  wallpaper rather than an instrument.

## Options

Place, place name, time, show, layout, sky and card are always shown; the rest
sit under **More options**.

| Option | Notes |
| --- | --- |
| Place | Whose sky to draw. Falls back to the app-level location. |
| Place name | Optional. The name shown on the card. |
| Time | **Now** follows the real sky through the night; a fixed hour gives the same view every evening. **10 pm tonight** is the default, as on an evening sky chart. |
| Show | The whole sky, or a zodiac constellation. |
| Zodiac constellation | Automatic, or one of the twelve. |
| Layout | Chart and card, chart only, or full bleed. |
| Sky | Night or Chart. |
| Card | Night, pale blue or paper. |
| Faintest stars, constellation figures, constellation names, star names, planets, Milky Way, boundary | More options. Each can be changed or turned off. |

A note on time zones: a **fixed** hour is read in the place's own time zone
when the server knows it, otherwise in the server's.

## A note on time

With **Now** the chart shows the sky at this instant, stars and all, even in
broad daylight. The Sun is then drawn as a dashed yellow ring. Choose a fixed
evening hour for a chart that is always an evening sky.

## Install

In Tesserae: **Widgets → Upload widget** with `constellations.zip`. Build the
zip with `python3 tools/build_zip.py`. The widget files sit in the project
folder directly, as the community catalog's installer expects.

## Development

The tests and tools are in the [source repository](https://github.com/mattiri/tesserae-constellations); a release archive holds the widget alone.

- `python3 tests/test_server.py` checks the arithmetic, the payload and the
  manifest offline.
- `python3 tools/preview.py --cells 1200x1600 --solo` renders the widget in
  headless Chrome the way Tesserae's composer would. It needs Google Chrome
  and a Tesserae source checkout (`--tesserae-src`) or a running Tesserae
  (`--server`) for the page's stylesheet and font.
- `python3 tools/build_figures.py [folder]` writes `figures.py` from
  d3-celestial's constellation lines and boundaries. The result is committed;
  the script only has to run when the source changes.

## Licence

AGPL-3.0. See [LICENSE](LICENSE).

This widget is a derivative of [Tonight's Sky](https://github.com/dmellok/tesserae-widget-sky-tonight)
by Kayden D'Mello (AGPL-3.0): its ephemerides, its star catalogue and its
projections are used as they are. The design was rebuilt from scratch in the
look of the paperlesspaper integration “Constellations in the Sky”, whose
repository carries no licence, so no code and no text were taken from it.

Star data from the [HYG database](https://github.com/astronexus/HYG-Database).
Constellation figures and boundaries from
[d3-celestial](https://github.com/ofrohn/d3-celestial) by Olaf Frohn
(BSD-3-Clause; the notice is in [NOTICES.md](NOTICES.md)).
