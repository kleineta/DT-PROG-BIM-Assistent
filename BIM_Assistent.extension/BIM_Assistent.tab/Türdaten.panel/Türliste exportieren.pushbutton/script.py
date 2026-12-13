# -*- coding: utf-8 -*-

from pyrevit import forms, revit, script
from excel_service import excel_datei_schreiben
from tuer_service import SPALTEN, tabellenzeilen_erstellen, tuerdaten_lesen

# Dieselbe Tabelle wie beim Prüfbutton vorbereiten.
daten = tuerdaten_lesen(revit.doc)
zeilen = tabellenzeilen_erstellen(daten)

# Speicherort für die Excel-Datei auswählen.
pfad = forms.save_file(
    file_ext="xlsx",
    default_name=u"Türliste.xlsx",
    title=u"Türliste als Excel speichern"
)
if not pfad:
    script.exit()

if not pfad.lower().endswith(".xlsx"):
    pfad += ".xlsx"

# Die Tabelle als Excel-Datei mit dem Blattnamen Türliste schreiben.
try:
    excel_datei_schreiben(pfad, zeilen, SPALTEN, u"Türliste")
except Exception as fehler:
    forms.alert(
        u"Die Excel-Datei konnte nicht gespeichert werden:\n{}".format(fehler),
        title=u"Türliste exportieren"
    )
    script.exit()

forms.alert(
    u"{} Türen exportiert.\n\n{}".format(len(zeilen), pfad),
    title=u"Türliste exportiert"
)