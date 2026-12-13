# -*- coding: utf-8 -*-

# Eine XLSX-Datei ist ein ZIP-Archiv mit XML-Dateien.
from zipfile import ZipFile
from xml.sax.saxutils import escape

# Aktuelles Revit-Modell und Dialoge von pyRevit
from pyrevit import forms, revit, script

# Dieselben Funktionen verwenden wie in der Vorschau
from raum_service import (
    raeume_sammeln,
    raumdaten_lesen,
    raumnummer_vorschlagen
)


def raumbuch_zeilen_lesen(dokument):
    # Die vier Spalten aus der Vorschau zusammenstellen.
    zeilen = []

    for raum in raeume_sammeln(dokument):
        geschoss, nummer, name = raumdaten_lesen(raum, dokument)

        # Dieselbe XX-Regel wie in der Vorschau anwenden.
        alte_nummer = (nummer or "").strip()
        typ = alte_nummer[:1]
        anlagen_nummer = alte_nummer[1:]

        if typ in ("S", "E") and anlagen_nummer.isdigit():
            kennung = typ + anlagen_nummer.zfill(2)
            vorschlag = "ST26-XX-{}".format(kennung)
        else:
            vorschlag = raumnummer_vorschlagen(geschoss, nummer)

        # Offene Fälle genauso beschriften wie in der Vorschau.
        if vorschlag is None:
            vorschlag = u"Noch zu klären"

        zeilen.append([geschoss, nummer, vorschlag, name])

    # Die gleiche Sortierung wie in der Vorschau verwenden.
    zeilen.sort(key=lambda zeile: (zeile[0] or "", zeile[1] or ""))
    return zeilen


def excel_datei_schreiben(pfad, zeilen):
    # Die beiden XML-Namensräume für das Excel-Dateiformat festlegen.
    tabellen_ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    office_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    # Kopfzeile vor die Raumdaten setzen.
    kopfzeile = [
        u"Geschoss",
        u"Bisherige Nummer",
        u"Vorgeschlagene Nummer",
        u"Raumname"
    ]
    excel_zeilen = [kopfzeile] + zeilen

    # Jede Zelle als Text schreiben, damit Excel Nummern nicht umwandelt.
    blatt = [u'<worksheet xmlns="{}"><sheetData>'.format(tabellen_ns)]
    for zeilennummer, zeile in enumerate(excel_zeilen, 1):
        blatt.append(u'<row r="{}">'.format(zeilennummer))

        for spalte, wert in zip("ABCD", zeile):
            # Sonderzeichen wie & und < für XML schützen.
            text = escape(unicode(wert) if wert is not None else u"")
            blatt.append(
                u'<c r="{}{}" t="inlineStr">'
                u'<is><t xml:space="preserve">{}</t></is></c>'.format(
                    spalte, zeilennummer, text
                )
            )

        blatt.append(u"</row>")
    blatt.append(u"</sheetData></worksheet>")

    # Excel mitteilen, welche Dateien im Archiv enthalten sind.
    dateitypen = """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
</Types>"""

    # Die Startdatei mit der Arbeitsmappe und diese mit dem Blatt verbinden.
    verknuepfung = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="{}/{}" Target="{}"/>'
        '</Relationships>'
    )

    # In der Arbeitsmappe ein Blatt mit dem Namen Raumbuch anlegen.
    arbeitsmappe = (
        '<workbook xmlns="{}" xmlns:r="{}">'
        '<sheets><sheet name="Raumbuch" sheetId="1" r:id="rId1"/></sheets>'
        '</workbook>'
    ).format(tabellen_ns, office_ns)

    # Die XML-Dateien zum Excel-Archiv zusammenfügen.
    with ZipFile(pfad, "w") as datei:
        datei.writestr("[Content_Types].xml", dateitypen)
        datei.writestr(
            "_rels/.rels",
            verknuepfung.format(office_ns, "officeDocument", "xl/workbook.xml")
        )
        datei.writestr("xl/workbook.xml", arbeitsmappe)
        datei.writestr(
            "xl/_rels/workbook.xml.rels",
            verknuepfung.format(office_ns, "worksheet", "worksheets/sheet1.xml")
        )
        datei.writestr(
            "xl/worksheets/sheet1.xml",
            u"".join(blatt).encode("utf-8")
        )


# Raumdaten aus dem aktuell geöffneten Modell lesen.
zeilen = raumbuch_zeilen_lesen(revit.doc)

# Speicherort wählen. Bei Abbrechen beendet sich der Button.
pfad = forms.save_file(
    file_ext="xlsx",
    default_name="Raumbuch.xlsx",
    title=u"Raumbuch als Excel speichern"
)
if not pfad:
    script.exit()

# Die Endung ergänzen, falls sie im Dialog weggelassen wurde.
if not pfad.lower().endswith(".xlsx"):
    pfad += ".xlsx"

# Datei schreiben und einen Fehler im Dialog anzeigen.
try:
    excel_datei_schreiben(pfad, zeilen)
except Exception as fehler:
    forms.alert(
        u"Die Excel-Datei konnte nicht gespeichert werden:\n{}".format(fehler),
        title=u"Raumbuch exportieren"
    )
    script.exit()

forms.alert(
    u"{} Räume exportiert.\n\n{}".format(len(zeilen), pfad),
    title=u"Raumbuch exportiert"
)