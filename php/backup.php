<?php
declare(strict_types=1);
require_once __DIR__.'/bootstrap.php';
function backup_database(bool $force=false): bool {
    if (!is_file(DATA.'/app.sqlite')) return false;
    $dir=DATA.'/backups'; if (!is_dir($dir) && !@mkdir($dir,0700,true) && !is_dir($dir)) throw new RuntimeException('Backup-Verzeichnis nicht verfügbar');
    $lock=fopen($dir.'/.lock','c'); if (!$lock || !flock($lock,LOCK_EX)) throw new RuntimeException('Backup-Sperre nicht verfügbar');
    try {
        $files=glob($dir.'/backup-*.sqlite') ?: []; rsort($files);
        if (!$force && $files && filemtime($files[0])>time()-21600) return true;
        $path=$dir.'/backup-'.gmdate('Ymd-His').'-'.bin2hex(random_bytes(4)).'.sqlite';
        $src=new SQLite3(DATA.'/app.sqlite',SQLITE3_OPEN_READONLY); $src->busyTimeout(10000); $dst=new SQLite3($path,SQLITE3_OPEN_READWRITE|SQLITE3_OPEN_CREATE);
        try { if (!$src->backup($dst)) throw new RuntimeException('SQLite-Backup fehlgeschlagen'); } finally { $dst->close(); $src->close(); }
        chmod($path,0600); $files=glob($dir.'/backup-*.sqlite') ?: []; rsort($files); foreach(array_slice($files,30) as $old) @unlink($old);
        return true;
    } finally { flock($lock,LOCK_UN); fclose($lock); }
}
