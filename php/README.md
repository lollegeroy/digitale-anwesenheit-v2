# PHP-/Apache-Version

Die PHP-Version liegt in `php/`; die bisherige Python-Version bleibt als Vergleich und für die Migration im Repository. PHP verwendet SQLite mit WAL, Transaktionen und Versionsprüfung je Anwesenheitseintrag. SQLite-Datei und Konfiguration liegen außerhalb des Web-Verzeichnisses `public/`. Die Anwendung erwartet eine eigene Domain bzw. einen eigenen VirtualHost im Wurzelpfad `/`.

## Voraussetzungen und Installation auf Raspberry Pi OS Lite

Beispiel für Debian/Raspberry Pi OS mit Apache, PHP 8.2 oder neuer und mod_php (bei anderen Versionen Paketnamen anpassen):

```sh
sudo apt update
sudo apt install apache2 libapache2-mod-php php-cli php-sqlite3 php-mbstring php-xml php-gd composer sqlite3
sudo a2enmod rewrite
cd /var/www/digitale-anwesenheit/php
composer install --no-dev --prefer-dist --optimize-autoloader
sudo install -d -o www-data -g www-data -m 0700 var
sudo -u www-data php bin/setup.php
```

Das Setup fragt ein eigenes Admin-Passwort ab (mindestens 12 Zeichen, Eingabe im Terminal sichtbar), erzeugt einen zufälligen 32-stelligen hexadezimalen Client-Schlüssel und gibt ihn einmal aus. Er ist auch nach der Anmeldung unter `/admin` sichtbar. Die Datenbank muss vom Apache-Benutzer einschließlich Verzeichnis schreibbar sein. Nicht erneut über eine bestehende Datenbank einrichten. Für eine Installation außerhalb von `/var/www/digitale-anwesenheit` die Pfade entsprechend ändern.

Beispiel für einen Apache-VirtualHost (nur das `public`-Verzeichnis freigeben):

```apache
<VirtualHost *:80>
    ServerName anwesenheit.local
    DocumentRoot /var/www/digitale-anwesenheit/php/public
    <Directory /var/www/digitale-anwesenheit/php/public>
        Options FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>
    # %U statt %r/%q: Schlüssel im URL-Argument nicht im Access-Log speichern.
    LogFormat "%h %l %u %t \"%m %U %H\" %>s %b" attendance_no_query
    CustomLog ${APACHE_LOG_DIR}/attendance_access.log attendance_no_query
    ErrorLog ${APACHE_LOG_DIR}/attendance_error.log
</VirtualHost>
```

Site mit `a2ensite`, `apachectl configtest` und `systemctl reload apache2` aktivieren. Vor Nutzung mit echten Daten HTTPS einrichten; der Schlüssel steht zunächst in einer URL und kann sonst im Netz mitgelesen werden. Auch andere Proxies und deren Logs dürfen keine Query-Strings speichern. Der Schlüssel gewährt Zugriff auf die gesamte Anwesenheitsliste, nicht nur auf eine Person. Schlüssel nur an berechtigte Nutzer verteilen. Der Client-Link wird nach erfolgreicher Prüfung auf `/` ohne Schlüssel umgeleitet und verwendet eine HttpOnly-Sitzung. `/admin` verlangt zusätzlich ein eigenes Passwort.

## Daten übernehmen und bedienen

Personen werden im Admin-Bereich über die heruntergeladene Excel-Datei verwaltet. Der Ablauf steht unten unter „Personen über Excel verwalten und Backups“. Optional können ältere JSON-Dateien einmalig in eine **leere** Datenbank importiert werden:

```sh
sudo -u www-data php bin/import.php /pfad/persons.json /pfad/attendance_data.json
# Oder nur Personen:
sudo -u www-data php bin/import.php /pfad/persons.json
```

Der Import liest das ursprüngliche JSON-Format. Bei unbekannten Personen, ungültigen Zeiten, doppelten Einträgen oder nicht unterstützten Signaturen wird die gesamte Transaktion zurückgerollt. Ursprüngliche Dateien vorher sichern; alte Änderungs- und Export-Logs werden nicht übernommen. Die Beispieldaten liegen in `config/persons.example.json` im Projekt. PDF-Export, QR-Code, Statistik, Passwort- und Schlüsselerneuerung sowie Löschen der Anwesenheit stehen unter `/admin` bereit. Schlüsselrotation beendet bestehende Client-Sitzungen. Einträge, die ein anderer Client geändert hat, werden beim Speichern abgewiesen; danach Seite neu laden und Änderung erneut eintragen. Final unterschriebene Einträge sind gesperrt.

Apache wird als Systemdienst außerhalb der Website gestartet und gestoppt; die Website ersetzt daher nicht die Systemdienstverwaltung. Die CPU-Temperatur in der Admin-Übersicht wird alle 30 Sekunden aus `/sys/class/thermal/thermal_zone0/temp` gelesen; ist die Datei nicht lesbar oder kein Sensor vorhanden, erscheint „Nicht verfügbar“. Die Besucherzahl zählt aktive Client-Sitzungen der letzten 30 Sekunden, keine eindeutig identifizierten Geräte. Für Backups bei laufendem Betrieb die SQLite-Backup-Funktion nutzen, z. B. `sudo -u www-data sqlite3 /var/www/digitale-anwesenheit/php/var/app.sqlite ".backup '/sicherer/pfad/backup.sqlite'"`; Ziel muss für www-data beschreibbar sein. Datenbank, Backup und Schlüssel enthalten personenbezogene bzw. vertrauliche Daten.

## Raspberry Pi herunterfahren (optional)

Standardmäßig ist Herunterfahren deaktiviert. Zum Aktivieren im VirtualHost `SetEnv ATTENDANCE_SHUTDOWN_ENABLED 1` ergänzen und Apache neu laden. Zusätzlich **mit `sudo visudo -f /etc/sudoers.d/attendance-poweroff`** genau folgende Regel hinterlegen (den Pfad zu `systemctl` vorher mit `command -v systemctl` prüfen):

```sudoers
www-data ALL=(root) NOPASSWD: /usr/bin/systemctl poweroff
```

Dies erlaubt jedem als `www-data` laufenden Prozess diesen einen Befehl. Kein allgemeines sudo für den Webserver vergeben. Die Admin-Oberfläche verlangt drei aufeinanderfolgende Bestätigungen und erneut das Passwort. Ohne diese lokale Serverkonfiguration wird kein Herunterfahren ausgeführt. Die Funktion auf einem echten Pi während eines geeigneten Wartungsfensters prüfen.

## Lokaler Entwicklungstest

Nach `composer install` und `php bin/setup.php`: `php -S 127.0.0.1:8080 -t public` innerhalb von `php/`. Der eingebaute Server ist nur für Entwicklung vorgesehen. PHPUnit oder Apache/Pi sind für die Nutzung nicht erforderlich; die Docker-Version wurde auf einem Raspberry Pi getestet; das tatsächliche Herunterfahren muss in einem geeigneten Wartungsfenster geprüft werden.

## Personen über Excel verwalten und Backups

In der freigeschalteten Danger Zone über „Benutzer anpassen“ die aktuelle Excel-Datei herunterladen. In den sichtbaren Spalten Name und Rolle bearbeiten, neue Personen in neuen Zeilen ergänzen oder ganze Zeilen löschen. Die ausgeblendete ID-Spalte und das Systemblatt müssen erhalten bleiben; beim Sortieren oder Verschieben vollständige Zeilen verwenden. Nach dem Hochladen zeigt die Vorschau alle Änderungen und ihre Auswirkungen. Erst nach Bestätigung wird gespeichert. Alte Exporte werden abgelehnt, falls die Personenliste zwischenzeitlich geändert wurde.

Im Docker-Betrieb prüft ein separater Dienst stündlich, ob ein Backup fällig ist, und erstellt spätestens alle sechs Stunden eines. Vor dem Übernehmen von Excel-Änderungen und vor dem Zurücksetzen wird zusätzlich ein Backup erstellt. Die letzten 30 Backups liegen im persistenten Volume unter `var/backups/`. Sie liegen auf demselben Datenträger und ersetzen keine externe Sicherung.
