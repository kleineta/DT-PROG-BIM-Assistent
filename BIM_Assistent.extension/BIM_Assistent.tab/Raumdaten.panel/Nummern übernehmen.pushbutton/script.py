# -*- coding: utf-8 -*-

# Zugriff auf das Revit-Modell, Dialoge und das Ausgabefenster
from pyrevit import DB, forms, revit, script

# Dieselben Funktionen verwenden wie im Vorschau-Button
from raum_service import (
    raeume_sammeln,
    raumdaten_lesen,
    raumnummer_vorschlagen
)

doc = revit.doc
ausgabe = script.get_output()

# Hier sammeln wir geplante Änderungen und zählen die Nummern,
# die nach der Übernahme im Modell stehen würden.
aenderungen = []
zielnummern_anzahl = {}
offene_faelle = 0

for raum in raeume_sammeln(doc):
    geschoss, nummer, name = raumdaten_lesen(raum, doc)

    # Dieselbe XX-Regel anwenden wie im bestehenden Vorschau-Button.
    alte_nummer = (nummer or "").strip()
    typ = alte_nummer[:1]
    anlagen_nummer = alte_nummer[1:]

    if typ in ("S", "E") and anlagen_nummer.isdigit():
        kennung = typ + anlagen_nummer.zfill(2)
        vorschlag = "ST26-XX-{}".format(kennung)
    else:
        vorschlag = raumnummer_vorschlagen(geschoss, nummer)

    # Offene Räume behalten ihre aktuelle Nummer.
    # Diese Nummer zählt trotzdem bei der Konfliktprüfung mit.
    zielnummer = vorschlag or alte_nummer
    if zielnummer:
        zielnummern_anzahl[zielnummer] = (
            zielnummern_anzahl.get(zielnummer, 0) + 1
        )

    # Nur Räume mit einem neuen Vorschlag zur Übernahme vormerken.
    if vorschlag is None:
        offene_faelle += 1
    elif vorschlag != nummer:
        aenderungen.append((raum, geschoss, nummer, vorschlag, name))

# Nur Konflikte melden, die eine geplante Änderung betreffen.
konflikte = sorted(set(
    eintrag[3] for eintrag in aenderungen
    if zielnummern_anzahl[eintrag[3]] > 1
))

if konflikte:
    forms.alert(
        u"Diese Zielnummern wären mehrfach vergeben:\n\n{}".format(
            u"\n".join(konflikte)
        ),
        title=u"Übernahme abgebrochen"
    )
    script.exit()

if not aenderungen:
    forms.alert(
        u"Keine Nummern zu übernehmen. Offene Fälle: {}.".format(
            offene_faelle
        ),
        title=u"Raumnummern übernehmen"
    )
    script.exit()

# Die geplanten Änderungen vor dem Schreiben anzeigen.
zeilen = []
for raum, geschoss, nummer, vorschlag, name in aenderungen:
    zeilen.append([geschoss, nummer, vorschlag, name])

ausgabe.print_table(
    table_data=zeilen,
    columns=[u"Geschoss", u"Bisher", u"Neu", u"Raumname"],
    title=u"Geplante Änderungen"
)

# Erst nach einem Ja wird eine Revit-Transaktion gestartet.
bestaetigt = forms.alert(
    u"{} Raumnummern im Modell ändern?\n"
    u"Offene Fälle werden übersprungen: {}.".format(
        len(aenderungen), offene_faelle
    ),
    title=u"Raumnummern übernehmen",
    yes=True,
    no=True
)

if not bestaetigt:
    script.exit()

# Alle Änderungen in einer Transaktion bündeln.
# Wenn eine Nummer nicht geschrieben werden kann, alles zurückrollen.
transaktion = DB.Transaction(doc, u"Raumnummern übernehmen")

try:
    if transaktion.Start() != DB.TransactionStatus.Started:
        raise RuntimeError(u"Die Transaktion konnte nicht gestartet werden.")

    for raum, geschoss, nummer, vorschlag, name in aenderungen:
        parameter = raum.get_Parameter(DB.BuiltInParameter.ROOM_NUMBER)

        if parameter is None or parameter.IsReadOnly:
            raise RuntimeError(
                u"Raumnummer {} ist nicht bearbeitbar.".format(nummer)
            )

        if not parameter.Set(vorschlag):
            raise RuntimeError(
                u"Nummer {} konnte nicht gesetzt werden.".format(vorschlag)
            )

    if transaktion.Commit() != DB.TransactionStatus.Committed:
        raise RuntimeError(u"Revit hat die Transaktion nicht bestätigt.")

except Exception as fehler:
    if transaktion.GetStatus() == DB.TransactionStatus.Started:
        transaktion.RollBack()

    forms.alert(
        u"Die Übernahme konnte nicht abgeschlossen werden.\n\n{}".format(
            fehler
        ),
        title=u"Raumnummern übernehmen"
    )
    script.exit()

# Die Tabelle bleibt als Protokoll im pyRevit-Ausgabefenster sichtbar.
ausgabe.print_md(
    u"**Übernommen:** {} Raumnummern. **Offene Fälle:** {}.".format(
        len(aenderungen), offene_faelle
    )
)