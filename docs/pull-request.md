# Submission to the community catalog

The widget was proposed for the Tesserae community catalog
([dmellok/tesserae-widgets](https://github.com/dmellok/tesserae-widgets)) on
28 December 2026: [pull request #268](https://github.com/dmellok/tesserae-widgets/pull/268),
for version 0.1.4 and updated to 0.1.5 on the same day. The catalog's check
passed for both. Until the request is merged,
the widget is not in the catalog.

## What was done

1. The GitHub repository `mattiri/tesserae-constellations` is public. The
   catalog downloads the source archive of a release from there.
2. Version 0.1.4 is tagged (`v0.1.4`) and has a GitHub release with notes.
3. The checksum of the archive of that tag is in
   [`catalog-entry.json`](catalog-entry.json):

   ```sh
   curl -sL https://github.com/mattiri/tesserae-constellations/archive/refs/tags/v0.1.5.tar.gz \
     | shasum -a 256
   ```

4. The archive was checked. It is what Tesserae installs: `plugin.json` is at
   the root of the archive's single top-level folder, and `tests/`, `tools/`,
   `docs/` and `screenshots/` are not in it (`.gitattributes` keeps them out).
5. The pull request holds the entry from `catalog-entry.json` in
   `widgets.json`, `screenshots/constellations/lg.png` and `extra-1.png` to
   `extra-4.png` from this repository's `docs/screenshots/`, and the text
   below.

The main copy of the repository is on a private Forgejo server. GitHub
receives every commit and tag from there: by a push mirror, or, while the
server refuses to mirror to outside addresses, by a push from the working
copy.

## For a later version

Raise the version in `plugin.json` and describe the change in `CHANGELOG.md`.
Tag the new version, take the checksum of its archive, and enter both in
`catalog-entry.json`. Make a GitHub release by hand after each tag, with this
version's part of `CHANGELOG.md` as its notes:

```sh
gh release create vX.Y.Z --repo mattiri/tesserae-constellations --title vX.Y.Z \
  --notes-file <this version's part of CHANGELOG.md> --verify-tag
```

The catalog installs the archive of the tag, which a release does not change.
Then open a pull request in `tesserae-widgets` that updates the entry and, if
the board changed, the screenshots.

## Stability

Everything is computed on the Tesserae server from a catalogue that ships with
the widget. By the definitions in Tesserae's *Widget stability tiers* this is
a **stable** widget: there is no service it depends on.

## Text for the pull request

### What's new

*Constellations*: the sky over a place as a night chart, with a card beside or
under it.

- Stars down to a chosen magnitude, the constellation figures in a colour per
  constellation, the planets and the Moon with its real phase, and the Milky
  Way as a band with a brighter core.
- One constellation highlighted in yellow: the one that stands highest at the
  chart's hour. Its name is printed under its figure.
- A card that names the place and the hour, the highlighted constellation and
  how high it stands, the season at the place and the direction to look.
- A second view that shows one constellation of the zodiac on its own, with its
  boundary, the neighbouring figures and a short text on where it is and how
  to find it.
- Layouts that follow the cell's shape: portrait (1200 × 1600), wide, near
  square and small. A full-bleed layout serves as a wallpaper.
- English and German.

The default time is 10 pm, as on an evening sky chart; “Now” follows the real
sky through the night.

### Relationship to other work

This is a derivative of
[Tonight's Sky](https://github.com/dmellok/tesserae-widget-sky-tonight): its
ephemerides, its star catalogue and its projections are used as they are, and
the licence stays AGPL-3.0. What this widget adds is the look and the two
views described above.

The look follows the frame app “Constellations in the Sky” by paperlesspaper.
That app's repository carries no licence, so no code and no text were taken
from it; the design was rebuilt from scratch, and the texts were written for
this widget.

### Networking + settings

None. `requires` is empty and `render.needs_network` is false. `server.py`
makes no request and writes no file; `client.js` loads only the widget
stylesheet. The widget reads its cell options alone, among them the place the
host resolves from the cell's location field, and declares no settings and no
secrets.

The place chosen in a cell is not sent anywhere: the sky for it is computed on
the host.

### Colours

The widget declares `design.palette: extended`. Every colour it uses is one of
the six inks of a Spectra 6 panel or one of its measured blends, so the chart
stays solid where it should be: the night sky is pure black and small type is
pure white or blue.

### Testing

- `tests/test_server.py`: 27 checks without internet. They pin the positions
  (the zenith is the centre of the chart, the horizon its rim, the celestial
   pole at the observer's latitude), the galactic frame against four known
   positions, the seasons on both hemispheres, the layout of names, and the
   manifest and both languages against each other.
- `plugin.json` validates against the host's `plugin.schema.json`, and the
  host's loader reads the widget without a complaint.
- The chart was rendered through the host and quantised and dithered for
  `waveshare_e6` (the gamut of the paperlesspaper OpenPaper L), which is where
  the palette of 0.1.4 comes from.
- In use on an OpenPaper L.

### Checklist

- [ ] `widgets.json` updated with the entry.
- [ ] `screenshots/constellations/lg.png` and four carousel shots present.
- [ ] Tarball URL and sha256 in the `release` block verified locally.
- [ ] `plugin.json` validates against the host plugin schema.
- [ ] No network egress, settings or files; the section above says so.
