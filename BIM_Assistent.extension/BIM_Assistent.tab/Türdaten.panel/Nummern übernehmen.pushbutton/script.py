# -*- coding: utf-8 -*-

from pyrevit import DB, forms, revit, script
from tuer_service import SPALTEN, tabellenzeilen_erstellen, tuerdaten_lesen

doc = revit.doc
daten = tuerdaten_lesen(doc)

# Nur Türen mit einem Vorschlag vormerken, der ihre Nummer tatsächlich ändert.
aenderungen = [
    eintrag for eintrag in daten
    if eintrag["vorschlag"] is not None
    and eintrag["vorschlag"] != eintrag["nummer"]
]

offene_faelle = sum(1 for eintrag in daten if eintrag["vorschlag"] is None)

if not aenderungen:
    forms.alert(u"Keine Änderungen vorhanden. Offene Fälle: {}.".format(
        offene_faelle
    ))
    script.exit()

# Zählen, wie oft jede Nummer nach der Übernahme vorkommen würde.
# Auch Türen ohne Vorschlag behalten und belegen ihre bisherige Nummer.
zielnummern = {}
for eintrag in daten:
    ziel = eintrag["vorschlag"] or eintrag["nummer"]
    if ziel:
        schluessel = ziel.strip().upper()
        zielnummern.setdefault(schluessel, []).append(eintrag["id"])

# Konflikte melden, sobald eine betroffene Zielnummer mehrfach vorkommt.
konflikte = []
for eintrag in aenderungen:
    ziel = eintrag["vorschlag"]
    ids = zielnummern[ziel.strip().upper()]
    if len(ids) > 1:
        meldung = u"{} – Element-IDs: {}".format(ziel, u", ".join(ids))
        if meldung not in konflikte:
            konflikte.append(meldung)

if konflikte:
    forms.alert(
        u"Doppelte Zielnummern:\n\n{}".format(u"\n".join(konflikte)),
        title=u"Übernahme abgebrochen"
    )
    script.exit()

# Vor dem Schreiben zeigen, welche Türen geändert werden sollen.
ausgabe = script.get_output()
ausgabe.print_table(
    table_data=tabellenzeilen_erstellen(aenderungen),
    columns=SPALTEN,
    title=u"Geplante Änderungen der Türnummern"
)

if not forms.alert(
    u"{} Türnummern übernehmen?\n"
    u"Offene Fälle werden übersprungen: {}.".format(
        len(aenderungen), offene_faelle
    ),
    title=u"Türnummern übernehmen",
    yes=True,
    no=True
):
    script.exit()

# Alle Änderungen bündeln, damit sie gemeinsam gespeichert werden.
transaktion = DB.Transaction(doc, u"Türnummern übernehmen")
try:
    if transaktion.Start() != DB.TransactionStatus.Started:
        raise RuntimeError(u"Die Transaktion konnte nicht gestartet werden.")

    for eintrag in aenderungen:
        parameter = eintrag["parameter"]
        if parameter is None or parameter.IsReadOnly:
            raise RuntimeError(
                u"Das Kennzeichen der Tür {} ist nicht bearbeitbar.".format(
                    eintrag["id"]
                )
            )

        if not parameter.Set(eintrag["vorschlag"]):
            raise RuntimeError(
                u"Die Tür {} konnte nicht geändert werden.".format(eintrag["id"])
            )

    if transaktion.Commit() != DB.TransactionStatus.Committed:
        raise RuntimeError(u"Revit hat die Änderungen nicht bestätigt.")

except Exception as fehler:
    # Bei einem Schreibfehler die noch offene Transaktion zurückrollen.
    if transaktion.GetStatus() == DB.TransactionStatus.Started:
        transaktion.RollBack()

    forms.alert(
        u"Die Übernahme konnte nicht abgeschlossen werden:\n{}".format(fehler),
        title=u"Türnummern übernehmen"
    )
    script.exit()

# Das Protokoll erst nach erfolgreichem Speichern anzeigen.
ausgabe.print_table(
    table_data=tabellenzeilen_erstellen(aenderungen, uebernommen=True),
    columns=SPALTEN,
    title=u"Übernommene Türnummern"
)