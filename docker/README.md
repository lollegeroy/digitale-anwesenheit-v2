# Docker-Betrieb auf Raspberry Pi

Diese Variante benötigt Raspberry Pi OS **64 Bit**, Docker Engine und das Docker Compose Plugin. Im geklonten Projektverzeichnis:

```sh
docker compose build
docker compose run --rm --user www-data attendance php bin/setup.php
docker compose up -d
```

Das Setup fragt interaktiv nach dem Admin-Passwort und zeigt den neu erzeugten 32-stelligen Client-Schlüssel an. Danach: `http://PI-IP:8080/admin` und `http://PI-IP:8080/?key=SCHLÜSSEL`. Das Setup nur einmal ausführen; es verweigert das Überschreiben einer vorhandenen Datenbank. Die Datenbank liegt im benannten Volume `attendance_data`; Container-Neustarts und ein erneuter Build löschen sie nicht. `docker compose down -v` würde das Volume und damit die Daten löschen. Projektdateien und Volume nicht auf ein Netzlaufwerk legen; SQLite benötigt ein lokales Dateisystem mit funktionierenden Dateisperren.

Zum Import alter Dateien zunächst Setup ausführen und dann beispielsweise:

```sh
docker compose run --rm --user www-data \
  -v "$(pwd)/config/persons.example.json:/import/persons.json:ro" \
  attendance php bin/import.php /import/persons.json
```

Bei vorhandener alter Anwesenheitsdatei diese ebenfalls mit `-v /absoluter/pfad/attendance_data.json:/import/attendance.json:ro` einbinden und `/import/attendance.json` als zweites Argument angeben. Der Import ist nur in eine leere Datenbank möglich und übernimmt keine alten Logs. Details zur Anwendung stehen in `php/README.md`.

## Betrieb und Sicherung

`docker compose logs -f attendance` zeigt die Logs, `docker compose restart` startet den Dienst neu. Der Apache-Zugriffslog zeichnet keine Query-Parameter auf; andere Proxies und ihre Logs müssen ebenfalls entsprechend konfiguriert werden. Der mitgelieferte Container bietet nur HTTP. Für echte personenbezogene Daten und den Schlüssel HTTPS vorsehen und die gesamte Verbindung sowie die Proxy-Konfiguration prüfen. Über HTTP können Zugangsdaten im Netz mitgelesen werden. Die CPU-Temperatur hängt davon ab, ob der Pi den Sensor unter `/sys/class/thermal/thermal_zone0/temp` im Container lesbar bereitstellt; sonst zeigt das Admin-Panel „Nicht verfügbar“.

Ein konsistentes Backup bei laufendem Betrieb kann über die SQLite-Backup-API erzeugt werden. Beispiel: `docker compose exec -T --user www-data attendance php -r '$d=new SQLite3("/var/www/html/var/app.sqlite"); $b=new SQLite3("/var/www/html/var/backup.sqlite"); if (!$d->backup($b)) exit(1);'` und anschließend `docker compose cp attendance:/var/www/html/var/backup.sqlite ./backup.sqlite`. Das Backup enthält personenbezogene Daten und Schlüssel und muss geschützt aufbewahrt werden. Da es zunächst im Volume liegt, dort nach erfolgreichem Kopieren ebenfalls entfernen.

## Optional: Pi aus dem Admin-Panel herunterfahren

Ein Container kann den Host nicht über sein eigenes `systemctl` herunterfahren. Standardmäßig ist diese Funktion deshalb deaktiviert. Die beiliegende optionale Host-Anbindung überwacht **ausschließlich** eine Anforderungsdatei. Sie gibt dem Container weder den Docker-Socket noch privilegierten Modus oder allgemeine sudo-Rechte. Die Einrichtung erfolgt auf dem Pi als Administrator im Projektverzeichnis:

```sh
sudo install -m 0644 docker/attendance-poweroff.conf /etc/tmpfiles.d/attendance-poweroff.conf
sudo systemd-tmpfiles --create /etc/tmpfiles.d/attendance-poweroff.conf
sudo install -m 0644 docker/attendance-poweroff.path docker/attendance-poweroff.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now attendance-poweroff.path
docker compose -f compose.yaml -f compose.shutdown.yaml up -d --build
```

Im Admin-Panel bleiben die drei Bestätigungen und das erneute Passwort erforderlich. Die Anforderung wird protokolliert und an den Host übergeben; sie bestätigt nur, dass die Anforderung geschrieben wurde, nicht dass der Pi tatsächlich ausgeschaltet wurde. **Jeder Prozess, der auf dem Host als UID 33 läuft oder in dieses Verzeichnis schreiben kann, kann damit ebenfalls ein Herunterfahren auslösen.** Das Verzeichnis und die Container-Zugriffe entsprechend absichern. Nicht aktivieren, wenn diese Berechtigung unerwünscht ist. Die Funktion auf einem echten Pi in einem geeigneten Wartungsfenster testen.

Zum Deaktivieren `docker compose up -d` ohne die zusätzliche Compose-Datei ausführen und `sudo systemctl disable --now attendance-poweroff.path` auf dem Host ausführen. Für spätere Compose-Befehle bei aktivierter Funktion immer beide Dateien angeben oder `COMPOSE_FILE=compose.yaml:compose.shutdown.yaml` setzen, damit die optionale Konfiguration erhalten bleibt.
