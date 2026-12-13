# -*- coding: utf-8 -*-

from pyrevit import revit, script
from tuer_service import SPALTEN, tabellenzeilen_erstellen, tuerdaten_lesen

# Türnummern und Vorschläge aus dem aktuellen Modell lesen.
daten = tuerdaten_lesen(revit.doc)

# Die Prüfung als Tabelle im pyRevit-Ausgabefenster anzeigen.
ausgabe = script.get_output()
ausgabe.print_table(
    table_data=tabellenzeilen_erstellen(daten),
    columns=SPALTEN,
    title=u"Vorschau der Türnummerierung"
)