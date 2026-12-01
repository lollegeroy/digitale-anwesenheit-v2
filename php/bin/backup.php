<?php
declare(strict_types=1);
require dirname(__DIR__).'/backup.php';
if (PHP_SAPI!=='cli') exit(1);
try { if (backup_database()) echo "Backup geprüft/erstellt.\n"; else echo "Noch keine Datenbank vorhanden.\n"; } catch (Throwable $e) { fwrite(STDERR,$e->getMessage()."\n"); exit(1); }
