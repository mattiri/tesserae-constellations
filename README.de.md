# Sternbilder (Constellations)

Ein Tesserae-Widget im Look der paperlesspaper-App „Constellations in the Sky“:
eine Nachthimmelskarte mit einem gelb hervorgehobenen Sternbild, der Milchstraße
als warmem Band, den Planeten und dem Mond. Daneben oder darunter steht eine
schlichte Karte in schwerer Schrift, die sagt, was hervorgehoben ist, welche
Jahreszeit herrscht und in welche Richtung man schauen muss. Eine zweite Ansicht
zeigt ein Sternbild des Tierkreises für sich.

![Der Himmel über Berlin um 22 Uhr auf einem OpenPaper L](screenshots/openpaper-l.png)

## Was es zeigt

**Der ganze Himmel.** Die Mitte ist der Zenit, der Rand ist der Horizont, Norden
ist oben und **Osten ist links**: Man schaut zum Himmel hinauf, nicht auf eine
Karte hinab. Der gelb gestrichelte Ring ist der Horizont, der schwache Kreis
innen markiert 45° Höhe.

- Sterne bis zur gewählten Grenzgröße, hellere größer. Jeder hat einen dunklen
  Rand, damit er vor dem Band und den Linien steht.
- Die Sternbildfiguren, jedes Sternbild in einer eigenen Farbe, mit Punkten auf
  seinen Sternen.
- **Ein Sternbild gelb hervorgehoben**: das zur gewählten Zeit am höchsten
  stehende. Im Lauf des Jahres ist das ein anderes. Sein Name steht unter
  seiner Figur.
- Die Milchstraße als Band entlang des Galaktischen Äquators, mit hellerem Kern.
- Die Planeten mit Namen und der Mond mit seiner echten Phase.
- Sternbildnamen und die Namen der hellsten Sterne, so gesetzt, dass sie
  einander nicht überdecken.

**Ein Tierkreissternbild.** Eine Atlas-Ansicht eines Sternbilds des Tierkreises:
die Figur in Gelb, ihre offizielle Grenze gestrichelt, die Nachbarfiguren im
Ausschnitt darum. Die Karte sagt, wo das Sternbild zur gewählten Zeit steht, und
beschreibt, wie man es findet. „Automatisch“ wählt das am höchsten stehende
Tierkreissternbild; das wechselt etwa einmal im Monat. Oder man legt eines fest.

![Widder für sich](screenshots/openpaper-l-zodiac.png)

## Die Karte

Die Karte nennt Ort und Uhrzeit, das hervorgehobene Sternbild und seine Höhe, die
Jahreszeit am Ort und die Himmelsrichtung. Derselbe Monat bedeutet auf den beiden
Halbkugeln jeweils die entgegengesetzte Jahreszeit. Die Farben der Karte sind
ihre eigenen:

| Karte | Aussehen |
| --- | --- |
| Nacht | schwarze Karte, weiße Schrift (Standard) |
| Hellblau | hellblaue Karte mit blauer Schrift, wie in paperlesspapers Thema „blue-dark“ |
| Papier | weiße Karte, schwarze Schrift |

Der Himmel selbst ist **Nacht** (weiß auf schwarz, Figuren in Farbe) oder
**Karte** (schwarz auf weiß, wie in einem gedruckten Atlas).

![Breite Zelle mit hellblauer Karte](screenshots/wide.png)

## Die Zelle

Die Anordnung richtet sich nach der Form der Zelle, nicht nach ihrer Größe in
Pixeln.

- **Hochformat** (OpenPaper L, 1200 × 1600): die Himmelskarte über die volle
  Breite, die Karte darunter in zwei Spalten.
- **Breit**: die Himmelskarte links, die Textkarte als Spalte rechts davon.
- **Fast quadratisch** und **kleine Zellen**: nur die Himmelskarte. Der Name des
  hervorgehobenen Sternbilds steht in ihrer unteren Ecke.
- **Randlos** füllt die ganze Zelle mit Himmel und lässt jede Schrift weg: ein
  Hintergrundbild statt eines Instruments.

## Einstellungen

Ort, Ortsname, Zeit, Anzeige, Anordnung, Himmel und Karte stehen immer oben;
das Übrige steht unter **Weitere Optionen**.

| Einstellung | Hinweise |
| --- | --- |
| Ort | Dessen Himmel gezeichnet wird. Bleibt das Feld leer, gilt der Ort aus den Einstellungen. |
| Ortsname | Optional. Der Name auf der Textkarte. |
| Zeit | **Jetzt** folgt dem echten Himmel durch die Nacht. Eine feste Uhrzeit zeigt jeden Abend dieselbe Ansicht. **22 Uhr heute Abend** ist voreingestellt, wie auf einer Abendhimmelskarte. |
| Anzeige | Der ganze Himmel oder ein Tierkreissternbild. |
| Tierkreissternbild | Automatisch oder eines der zwölf. |
| Anordnung | Himmelskarte und Textkarte, nur die Himmelskarte oder randlos. |
| Himmel | Nacht oder Karte. |
| Karte | Nacht, Hellblau oder Papier. |
| Schwachste Sterne, Sternbildfiguren, Sternbildnamen, Sternnamen, Planeten, Milchstraße, Grenze | Weitere Optionen. Jede lässt sich ändern oder ausschalten. |

Zur Zeitzone: Eine **feste** Uhrzeit wird in der Zeitzone des Ortes gelesen, wenn
der Server sie kennt, sonst in seiner eigenen.

## Zur Wahl der Zeit

Mit **Jetzt** zeigt die Karte den Himmel zu diesem Zeitpunkt, mitsamt den Sternen,
auch am hellichten Tag. Die Sonne wird dann als gelber gestrichelter Ring
gezeichnet. Soll die Karte immer einen Abendhimmel zeigen, eine feste
Abendstunde wählen.

## Installieren

In Tesserae: **Widgets → Upload widget** mit `constellations.zip`. Das
Zip-Archiv wird mit `python3 tools/build_zip.py` gebaut. Die Widget-Dateien
liegen direkt im Projektordner, so wie es der Installer des Community-Katalogs
verlangt.

## Entwicklung

Tests und Werkzeuge stehen im [Quellrepository](https://github.com/mattiri/tesserae-constellations); ein Release-Archiv enthält nur das Widget.

- `python3 tests/test_server.py` prüft Rechnung, Daten und Manifest ohne Netz.
- `python3 tools/preview.py --cells 1200x1600 --solo` stellt das Widget in einem
  Chrome ohne Fenster so dar, wie es der Tesserae-Editor tun würde. Dazu braucht
  es Google Chrome und einen Tesserae-Quellordner (`--tesserae-src`) oder ein
  laufendes Tesserae (`--server`) für das Stylesheet und die Schrift der Seite.
- `python3 tools/build_figures.py [Ordner]` schreibt `figures.py` aus den
  Sternbildlinien und -grenzen von d3-celestial. Das Ergebnis liegt im
  Repository; das Skript muss nur laufen, wenn sich die Quelle ändert.

## Lizenz

AGPL-3.0. Siehe [LICENSE](LICENSE).

Dieses Widget ist eine Abwandlung von
[Tonight's Sky](https://github.com/dmellok/tesserae-widget-sky-tonight) von
Kayden D'Mello (AGPL-3.0): Ephemeriden, Sternkatalog und Projektionen werden
unverändert mitgenutzt. Das Design wurde von Grund auf neu gebaut, im Look der
paperlesspaper-Integration „Constellations in the Sky“. Deren Repository trägt
keine Lizenz, deshalb stammt aus ihm weder Code noch Text.

Sterndaten aus der [HYG-Datenbank](https://github.com/astronexus/HYG-Database).
Sternbildfiguren und -grenzen aus
[d3-celestial](https://github.com/ofrohn/d3-celestial) von Olaf Frohn
(BSD-3-Clause; der Hinweis steht in [NOTICES.md](NOTICES.md)).
