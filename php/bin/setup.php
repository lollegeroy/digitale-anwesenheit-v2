<?php
declare(strict_types=1);
require dirname(__DIR__).'/bootstrap.php';
if (PHP_SAPI !== 'cli') exit(1);
if (is_file(DATA.'/app.sqlite')) { fwrite(STDERR,"Datenbank existiert bereits. Abbruch.\n"); exit(1); }
if (!is_dir(DATA)) mkdir(DATA, 0700, true);
echo "Admin-Passwort (mindestens 12 Zeichen; Eingabe sichtbar): "; $password=trim(fgets(STDIN));
if (strlen($password)<12) { fwrite(STDERR,"Passwort zu kurz.\n"); exit(1); }
$key=bin2hex(random_bytes(16));
$db=new PDO('sqlite:'.DATA.'/app.sqlite',null,null,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$db->exec("PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;
CREATE TABLE settings(name TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE persons(id INTEGER PRIMARY KEY,name TEXT NOT NULL,role TEXT NOT NULL, UNIQUE(name,role));
CREATE TABLE attendance(person_id INTEGER PRIMARY KEY REFERENCES persons(id) ON DELETE CASCADE, checkin TEXT NOT NULL DEFAULT '',break_start TEXT NOT NULL DEFAULT '',break_end TEXT NOT NULL DEFAULT '',checkout TEXT NOT NULL DEFAULT '',signed INTEGER NOT NULL DEFAULT 0,final INTEGER NOT NULL DEFAULT 0,signature TEXT,version INTEGER NOT NULL DEFAULT 0);
CREATE TABLE audit(id INTEGER PRIMARY KEY,created TEXT NOT NULL,ip TEXT NOT NULL,action TEXT NOT NULL,details TEXT NOT NULL);
CREATE TABLE clients(id TEXT PRIMARY KEY,last_seen INTEGER NOT NULL);
CREATE TABLE login_attempts(ip TEXT NOT NULL,created INTEGER NOT NULL);");
$s=$db->prepare('INSERT INTO settings VALUES(?,?)'); foreach(['admin_hash'=>password_hash($password,PASSWORD_DEFAULT),'client_hash'=>hash('sha256',$key),'client_key'=>$key,'generation'=>bin2hex(random_bytes(16))] as $k=>$v) $s->execute([$k,$v]);
chmod(DATA.'/app.sqlite',0600);
echo "Einrichtung abgeschlossen. Client-Schlüssel: $key\nClient: /?key=$key\nPersonen im Admin-Bereich importieren oder anlegen.\n";
