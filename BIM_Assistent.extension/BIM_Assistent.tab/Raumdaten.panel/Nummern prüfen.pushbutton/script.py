# -*- coding: utf-8 -*-

# Zugriff auf das aktuelle Revit-Modell und das Ausgabefenster
from pyrevit import revit, script

# Funktionen zum Lesen der Räume und Berechnen der Raumnummern
from raum_service import (
    raeume_sammeln,
    raumdaten_lesen,
    raumnummer_vorschlagen
)

# Das aktuelle Modell und das Ausgabefenster abrufen
doc = revit.doc
ausgabe = script.get_output()

# Räume sammeln und eine Liste für die Vorschautabelle anlegen
raeume = raeume_sammeln(doc)
zeilen = []

for raum in raeume:
    # Geschoss, bisherige Nummer und Name aus dem Modell lesen
    geschoss, nummer, name = raumdaten_lesen(raum, doc)

    # Für die Prüfung Leerzeichen entfernen und fehlende Nummern abfangen
    alte_nummer = (nummer or "").strip()

    # S1 wird in den Buchstaben S und die Anlagennummer 1 aufgeteilt
    typ = alte_nummer[:1]
    anlagen_nummer = alte_nummer[1:]

    # S oder E mit anschliessenden Ziffern erhält den Geschosscode XX
    if typ in ("S", "E") and anlagen_nummer.isdigit():
        # zfill(2) ergänzt bei einer einzelnen Ziffer eine führende Null
        kennung = typ + anlagen_nummer.zfill(2)
        vorschlag = "ST26-XX-{}".format(kennung)
    else:
        # Für alle anderen Räume die Regeln aus raum_service.py verwenden
        vorschlag = raumnummer_vorschlagen(geschoss, nummer)

    # Offene Fälle in der Tabelle markieren
    if vorschlag is None:
        vorschlag = u"Noch zu klären"

    # Das tatsächliche Geschoss weiterhin in der ersten Spalte anzeigen
    zeilen.append([geschoss, nummer, vorschlag, name])

# Zuerst nach Geschoss und dann nach bisheriger Nummer sortieren
zeilen.sort(key=lambda zeile: (zeile[0] or "", zeile[1] or ""))

# Die Vorschau im pyRevit-Ausgabefenster anzeigen
ausgabe.print_table(
    table_data=zeilen,
    columns=[
        "Geschoss",
        "Bisherige Nummer",
        "Vorgeschlagene Nummer",
        "Raumname"
    ],
    title=u"Vorschau der Raumnummerierung"
)