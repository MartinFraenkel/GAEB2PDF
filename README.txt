gaeb2md – GAEB-Dateien zu Markdown konvertieren
================================================

Unterstützte Formate:
  .x81 – .x85   GAEB DA XML (Groß- und Kleinschreibung egal)
  .d81 – .d85   GAEB 90


VORAUSSETZUNGEN
---------------
Python 3.9 oder neuer.

Das Terminal muss im Projektverzeichnis geöffnet sein:

  cd "/Users/martinfraenkel/Library/CloudStorage/OneDrive-SakksGmbH/Work Visual Studio Code/GAEB2PDF/GAEB2PDF"


VERWENDUNG
----------

1) Einzelne Datei konvertieren
   ----------------------------
   Ausgabe im gleichen Ordner wie die Eingabedatei:

     python3 -m gaeb2md.cli datei.x83

   Ausgabe in bestimmten Ordner:

     python3 -m gaeb2md.cli datei.x83 -o /pfad/zum/ausgabe-ordner

   Ausgabe auf dem Bildschirm anzeigen (kein File):

     python3 -m gaeb2md.cli datei.x83 --stdout


2) Ganzes Verzeichnis konvertieren
   ---------------------------------
   Alle GAEB-Dateien aus einem Ordner konvertieren,
   MD-Dateien im gleichen Ordner speichern:

     python3 -m gaeb2md.cli /pfad/zum/gaeb-ordner

   MD-Dateien in einen anderen Ordner speichern
   (wird automatisch erstellt, falls nicht vorhanden):

     python3 -m gaeb2md.cli /pfad/zum/gaeb-ordner -o /pfad/zum/ausgabe-ordner


BEISPIELE
---------
  python3 -m gaeb2md.cli LV -o Ausgabe
  python3 -m gaeb2md.cli "LV/Mein Projekt.x83" -o Ausgabe
  python3 -m gaeb2md.cli LV


AUSGABE
-------
Für jede konvertierte Datei erscheint im Terminal:
  OK  Dateiname.x83 → Dateiname.md

Am Ende eine Zusammenfassung:
  3 Datei(en) konvertiert.
