# Plakat-Sammlung

Referenzsammlung politischer Plakate und Sharepics (SPD, Grüne, Die Linke, Volt, Die PARTEI)
zu den Themen Klima, Miete, Demokratie und soziales Miteinander. Die Seite ist rein statisch:
`index.html` lädt `data.js`, die Bilder aus `images/` und die Vorschaubilder aus `thumbs/`.

## GitHub Pages

Die Seite läuft ohne Build-Schritt mit der Standardeinstellung von GitHub Pages:

1. Repository auf GitHub anlegen und den Branch `main` hochladen.
2. Unter *Settings → Pages* als Quelle **Deploy from a branch**, Branch `main`, Ordner `/ (root)` wählen.

Die Datei `.nojekyll` sorgt dafür, dass GitHub die Dateien unverändert ausliefert.

## Daten neu erzeugen

`python3 build.py` führt `metadata/*.json` zu `data.js` zusammen und erstellt fehlende
Vorschaubilder (benötigt macOS, da `sips` verwendet wird).

## Rechte

Die Bildrechte liegen bei den jeweiligen Parteien, Archiven und Urhebern; Quelle und
Rechtehinweis stehen bei jedem Plakat. Die Sammlung ist als interne Arbeitsgrundlage gedacht.
