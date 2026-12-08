![Dimplex Modbus – Community Integration](custom_components/dimplex_modbus/brand/logo@2x.png)

# Dimplex Modbus

[![Open in Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=bradlrein&repository=dimplex-modbus&category=integration)

Unabhängige Community-Integration für Dimplex-Wärmepumpen mit Modbus-Schnittstelle. Version 1.1.0. [English](README.md).

## Kompatibilität

Entwickelt und praktisch getestet an einer LA 12S-TU mit WPM L23.2, Modbus-Erweiterung LWPM-410 und einem RS485-zu-Modbus-TCP-Gateway. Andere Modelle und Firmwareversionen sind nicht validiert. Die Integration akzeptiert derzeit ausschließlich Firmware L23.2. Mindestversion: Home Assistant Core 2026.12.0.

Das Gateway muss Modbus TCP auf Modbus RTU umsetzen (kein transparenter serieller Tunnel). Die seriellen Parameter müssen zur LWPM-410 und dem Regler passen. Die Registeradressen im Code sind nullbasiert.

## Funktionen

- Lokale Abfrage von Temperaturen, aktiven Sollwerten, Betriebsstunden, Wärmemengen, Betriebszuständen und Fehlercodes.
- Status digitaler Ein- und Ausgänge, Pumpen und Verdichter.
- Warmwassereinstellungen, Heizkurvenverschiebung, Betriebsmodus und optional Smart Grid.
- Konfigurierbare Kommunikationsparameter und Entitäten abhängig von der Anlagenkonfiguration.
- Deutsche und englische Übersetzungen, Kommunikationsstatistik und herunterladbare Diagnosedaten.

## Native Zeitprogramme (seit 1.1.0)

In den Integrationsoptionen **Native Zeitprogramme** aktivieren, um die im WPM gespeicherten Zeitschaltuhren bereitzustellen. Die Funktion ist standardmäßig deaktiviert, auch bei bestehenden Installationen. Die Zeitprogramme laufen unabhängig von Home Assistant direkt im Wärmepumpenmanager weiter.

| Zeitprogramm | Einstellmöglichkeiten |
| --- | --- |
| Heizkreis 1 Absenkung und Anhebung | Zwei Zeitfenster, Wochentagszuordnung, 0–19 K |
| Heizkreis 2 Absenkung und Anhebung | Wie HK1, sofern HK2 aktiviert ist |
| Warmwasser-Sperre | Zwei Zeitfenster und Wochentagszuordnung |
| Thermische Desinfektion | Startzeit, Ja/Nein je Wochentag, Solltemperatur 60–85 °C |
| Warmwasser-Zirkulation | Zwei Zeitfenster und Wochentagszuordnung; setzt die Option für Warmwasser-Zirkulation voraus |

Bei normalen Zeitprogrammen stehen je Wochentag vier Einstellungen zur Verfügung: Nein, Ja, Zeitfenster 1 und Zeitfenster 2. Der WPM entscheidet, ob ein Zeitfenster aktiv ist, auch über Mitternacht. Nur lesbare Binärsensoren zeigen die vom WPM gemeldete Aktivität an. Die thermische Desinfektion hat nur einen Aktivitätssensor. Änderungen am WPM werden bei der nächsten Zeitprogrammabfrage in HA übernommen; Änderungen in HA werden an den WPM übertragen und durch Rücklesen geprüft.

Der separate Zeitprogramm-Coordinator fragt alle 60 Sekunden ab und nutzt dieselbe Geräteverbindung und Sperre wie die Betriebsdaten. Auch das Lesen der Zeitprogramme schreibt das Auswahlregister 272, verändert jedoch keine Zeitprogrammeinstellungen. Nur bei exklusivem Modbus-Zugriff aktivieren. Lesen und Schreiben setzen Firmware L23.2 voraus. Ein veralteter Datenstand oder eine fehlgeschlagene Rückleseprüfung blockiert den Schreibzugriff bzw. weitere Änderungen bis zur erfolgreichen Aktualisierung. Unklare Schreibvorgänge am WPM kontrollieren. Es erfolgen keine blinden Wiederholungen oder automatischen Rücksetzungen.

**Sicherheit bei Warmwasser:** Der dokumentierte Einstellbereich für die thermische Desinfektion von 60–85 °C ist keine allgemeine Temperaturempfehlung. Zulässige Temperaturen der Anlage und geeigneten Verbrühschutz beachten. Eine eingestellte Speichertemperatur allein weist keine wirksame thermische Desinfektion des gesamten Systems nach. Durch Aktivierung der Funktion werden keine vorhandenen Zeitprogramme automatisch verändert oder eingeschaltet.

## Installation über den Marketplace

Nach der öffentlichen Veröffentlichung kann das Repository `https://github.com/bradlrein/dimplex-modbus` im Home Assistant Marketplace als benutzerdefiniertes Repository hinzugefügt werden. Die Aufnahme in den öffentlichen Katalog ist ein separater Schritt. Auf Home Assistant ab 2026.11 ersetzt der Marketplace die bisherige HACS-Integration.

## Manuelle Installation

1. Home-Assistant-Konfiguration sichern. Bisherige Modbus-Abfragen derselben Wärmepumpe beenden. Andere Modbus-Hubs (z. B. Wechselrichter) unverändert lassen.
2. Auf dem HA-Server das Zielverzeichnis anlegen, falls es nicht existiert:

   ```sh
   mkdir -p /config/custom_components
   ```

3. Den vollständigen Ordner `custom_components/dimplex_modbus/` in `/config/custom_components/` kopieren. Bei bereits eingerichtetem SSH-Zugang vom Entwicklungsrechner aus:

   ```sh
   scp -r custom_components/dimplex_modbus USER@HA_HOST:/config/custom_components/
   ```

4. Unter Home Assistant OS mit `ha core check` die Konfiguration überprüfen und bei Erfolg mit `ha core restart` neu starten.
5. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach Dimplex Modbus suchen. Gateway-Adresse, Port (üblicherweise 502) und Geräte-ID (üblicherweise 1) eingeben.
6. In den Optionen die Anlagenkomponenten auswählen. Smart Grid nur aktivieren, wenn die Flexeingänge der Wärmepumpe dafür konfiguriert sind.

Standardwerte: Abfrageintervall 10 s, Timeout 10 s, Telegrammpause 0 ms. Der globale Eintrag `modbus: !include modbus.yaml` muss erhalten bleiben, wenn andere Geräte ihn verwenden.

## Wichtige Betriebshinweise

- Nur in einem vertrauenswürdigen lokalen Netz verwenden. Modbus TCP in dieser Konfiguration ist weder authentifiziert noch verschlüsselt. Den Port nicht ins Internet weiterleiten.
- Nur ein Modbus-Master sollte das Gateway steuern. Produktiv- und Testinstallation nicht gleichzeitig auf dasselbe Gateway zugreifen lassen.
- Smart Grid vor der Deaktivierung der Option oder dem Entfernen der Integration auf Normalbetrieb zurückstellen. Eine Verbindungsunterbrechung bzw. ein Neustart setzt bereits übernommene Befehle nicht automatisch zurück. Elektrische Zwangsanhebung ist gesperrt.
- Ein Schreibfehler beweist nicht, dass der Befehl nicht übernommen wurde. Den Zustand am Wärmepumpenmanager kontrollieren. Schreibbefehle werden nicht automatisch wiederholt.
- Heizkreis 2 kann nur verstellt werden, wenn er am Regler ausgewählt ist. Die Integration ändert die Heizkreisauswahl nicht automatisch. Heizkurven, Smart Grid Rot und besondere Betriebsmodi sind an der konkreten Anlage zu prüfen. Die Schutzfunktionen des Reglers bleiben maßgeblich.
- Die Anlagenoptionen beeinflussen die bereitgestellten Entitäten; sie konfigurieren nicht den Wärmepumpenmanager und unterdrücken nicht alle Registerabfragen.

## Update und Diagnose

Den vollständigen aktualisierten Integrationsordner kopieren, die Konfiguration prüfen und Home Assistant neu starten. Eine bestehende Integration nicht für ein normales Update löschen und neu einrichten. Die Unique IDs bleiben erhalten. Bei Automatisierungen die sprachunabhängigen Zustände unter **Entwicklerwerkzeuge → Zustände** verwenden.

Bei Problemen das Systemprotokoll und die optionalen Diagnosesensoren prüfen. Über das Menü der Integration lassen sich Diagnosedaten herunterladen. Vor einer öffentlichen Weitergabe auf private Informationen prüfen.

## Entwicklung

Die führende Gerätebibliothek liegt unter `src/dimplex_modbus/`, die gebündelte Kopie unter `custom_components/dimplex_modbus/api/`. Beide sind Teil des Repositorys. Python 3.14 verwenden.

```sh
python -m pip install -e .
python tools/sync_api.py          # nur vergleichen
python tools/sync_api.py --apply  # nach Prüfung übernehmen
bash tools/check_all.sh
```

Die Unit-Tests verwenden simulierte Zugriffe und benötigen keine Wärmepumpe. Sie ersetzen keine vollständigen Laufzeit- und Gerätetests in Home Assistant.

## Lizenz und Unabhängigkeit

GNU General Public License Version 3, ausschließlich diese Version ([GPL-3.0-only](LICENSE)). Separat installierte Abhängigkeiten behalten ihre jeweiligen Lizenzen.

Dieses Projekt ist unabhängig und wird nicht von Dimplex, Glen Dimplex oder Home Assistant offiziell unterstützt oder freigegeben. Produktnamen dienen zur Beschreibung kompatibler Geräte. Das Projekt verwendet ein eigenes Community-Logo.

Registerreferenz: [Dimplex Modbus RTU (alt)](https://dimplex.atlassian.net/wiki/spaces/DW/pages/3439984643). Die Herstellerunterlagen werden hier nicht weiterverbreitet.
