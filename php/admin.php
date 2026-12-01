<?php
declare(strict_types=1);
if ($method==='POST') {
    require_csrf(); $action=$_POST['action']??'';
    if ($action==='login') {
        $ip=$_SERVER['REMOTE_ADDR']??''; $db=db(); $db->exec('BEGIN IMMEDIATE');
        try { $db->prepare('DELETE FROM login_attempts WHERE created<?')->execute([time()-900]); $s=$db->prepare('SELECT count(*) FROM login_attempts WHERE ip=?'); $s->execute([$ip]);
            if ((int)$s->fetchColumn()>=8) { $db->exec('COMMIT'); http_response_code(429); exit('Zu viele Anmeldeversuche. Bitte 15 Minuten warten.'); }
            $ok=password_verify((string)($_POST['password']??''),setting('admin_hash'));
            if (!$ok) $db->prepare('INSERT INTO login_attempts VALUES(?,?)')->execute([$ip,time()]); else $db->prepare('DELETE FROM login_attempts WHERE ip=?')->execute([$ip]);
            $db->exec('COMMIT');
        } catch (Throwable $e) { $db->exec('ROLLBACK'); throw $e; }
        if (!$ok) { http_response_code(403); exit('Anmeldung fehlgeschlagen.'); }
        session_regenerate_id(true); $_SESSION['admin_hash']=setting('admin_hash'); $_SESSION['csrf']=bin2hex(random_bytes(32)); audit('admin_login'); redirect('/admin');
    }
    if (!admin_ok()) { http_response_code(403); exit('Nicht angemeldet'); }
    if ($action==='unlock_danger') {
        if (($_POST['confirm1']??'')!=='yes'||($_POST['confirm2']??'')!=='yes'||($_POST['confirm3']??'')!=='yes'||!password_verify((string)($_POST['password']??''),setting('admin_hash'))) { http_response_code(403); exit('Passwort oder Bestätigungen ungültig.'); }
        $_SESSION['danger_until']=time()+600; audit('danger_unlock'); redirect('/admin#danger');
    }
    if ($action==='lock_danger') { unset($_SESSION['danger_until']); redirect('/admin#danger'); }
    if ($action==='logout') { unset($_SESSION['admin_hash'],$_SESSION['shutdown_stage'],$_SESSION['danger_until'],$_SESSION['pending_import']); session_regenerate_id(true); redirect('/admin'); }
    if (($_SESSION['danger_until']??0)<time()) { http_response_code(403); exit('Danger Zone gesperrt. Bitte erneut freischalten.'); }
    require_once ROOT.'/admin_extra.php';
    if ($action==='reset') { require_once ROOT.'/backup.php'; try { backup_database(true); } catch (Throwable $e) { http_response_code(500); exit('Backup fehlgeschlagen, Löschen abgebrochen.'); } if (($_POST['confirm']??'')!=='LÖSCHEN') exit('Bestätigung fehlt'); db()->exec('BEGIN IMMEDIATE'); try { db()->exec('DELETE FROM attendance'); set_setting('generation',bin2hex(random_bytes(16))); audit('reset'); db()->exec('COMMIT'); } catch(Throwable $e) { db()->exec('ROLLBACK'); throw $e; } redirect('/admin'); }
    if ($action==='change_password') { $old=(string)($_POST['old_password']??''); $new=(string)($_POST['new_password']??''); if (!password_verify($old,setting('admin_hash')) || strlen($new)<12) { http_response_code(400); exit('Aktuelles Passwort falsch oder neues Passwort zu kurz.'); } set_setting('admin_hash',password_hash($new,PASSWORD_DEFAULT)); $_SESSION['admin_hash']=setting('admin_hash'); session_regenerate_id(true); audit('change_password'); redirect('/admin'); }
    if ($action==='rotate_key') { $key=bin2hex(random_bytes(16)); db()->exec('BEGIN IMMEDIATE'); try { set_setting('client_key',$key); set_setting('client_hash',hash('sha256',$key)); audit('rotate_key'); db()->exec('COMMIT'); } catch(Throwable $e) {db()->exec('ROLLBACK'); throw $e;} redirect('/admin'); }
    if ($action==='shutdown_start') { $_SESSION['shutdown_stage']=1; redirect('/admin/shutdown'); }
    if ($action==='shutdown_next') { $stage=(int)($_SESSION['shutdown_stage']??0); if ($stage<1||$stage>2 || (int)($_POST['stage']??0)!==$stage || ($_POST['confirm']??'')!=='yes') exit('Bestätigung ungültig'); $_SESSION['shutdown_stage']=$stage+1; redirect('/admin/shutdown'); }
    if ($action==='shutdown_cancel') { unset($_SESSION['shutdown_stage']); redirect('/admin'); }
    if ($action==='shutdown_execute') {
        if (($_SESSION['shutdown_stage']??0)!==3 || ($_POST['confirm']??'')!=='yes' || !password_verify((string)($_POST['password']??''),setting('admin_hash'))) { unset($_SESSION['shutdown_stage']); http_response_code(403); exit('Bestätigung oder Passwort ungültig.'); }
        unset($_SESSION['shutdown_stage']); if (getenv('ATTENDANCE_SHUTDOWN_ENABLED')!=='1') { http_response_code(403); exit('Herunterfahren ist auf dem Server nicht freigeschaltet.'); }
        audit('shutdown');
        if (getenv('ATTENDANCE_SHUTDOWN_MODE')==='file') {
            $request='/run/attendance-poweroff/request';
            $handle=@fopen($request,'x');
            if ($handle===false) { http_response_code(500); exit('Herunterfahren konnte nicht angefordert werden. Host-Konfiguration prüfen.'); }
            fclose($handle); exit('Herunterfahren wurde beim Host angefordert.');
        }
        exec('/usr/bin/sudo -n /usr/bin/systemctl poweroff 2>&1',$out,$status); if ($status!==0) { http_response_code(500); exit('Herunterfahren fehlgeschlagen. Serverkonfiguration prüfen.'); } exit('Herunterfahren wurde angefordert.');
    }
    http_response_code(400); exit('Unbekannte Aktion');
}
function start_page(string $title): void { echo '<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'.h($title).'</title><link rel="stylesheet" href="/static/css/admin.css"><h1>'.h($title).'</h1>'; }
function form_start(string $action): void { echo '<form method="post"><input type="hidden" name="csrf" value="'.h(csrf()).'"><input type="hidden" name="action" value="'.h($action).'">'; }
if (!admin_ok()) { start_page('Administration – Anmeldung'); form_start('login'); echo '<label>Passwort <input type="password" name="password" required autocomplete="current-password"></label><button>Anmelden</button></form>'; exit; }
require_once ROOT.'/admin_extra.php';
function cpu_temperature(): ?float {
    $path = '/sys/class/thermal/thermal_zone0/temp';
    if (!is_readable($path)) return null;
    $value = @file_get_contents($path);
    if ($value === false || !preg_match('/^-?\d+$/D', trim($value))) return null;
    $degrees = (int)trim($value) / 1000;
    return $degrees >= -40 && $degrees <= 150 ? $degrees : null;
}
if ($path==='/admin/status') response(['cpu_temperature'=>cpu_temperature()]);
if ($path==='/admin/shutdown') {
    $stage=(int)($_SESSION['shutdown_stage']??0); if ($stage<1||$stage>3) redirect('/admin'); start_page('Server herunterfahren – Bestätigung '.$stage.' von 3'); echo '<section class="danger"><p>Der Raspberry Pi wird ausgeschaltet. Offene Arbeiten können unterbrochen werden.</p>';
    form_start($stage===3?'shutdown_execute':'shutdown_next'); echo '<input type="hidden" name="stage" value="'.$stage.'"><label><input type="checkbox" name="confirm" value="yes" required> Ich bestätige Schritt '.$stage.' von 3.</label><br>'; if($stage===3) echo '<label>Admin-Passwort <input type="password" name="password" required></label><br>'; echo '<button>'.($stage===3?'Jetzt herunterfahren':'Weiter').'</button></form>'; form_start('shutdown_cancel'); echo '<button>Abbrechen</button></form></section>'; exit;
}
if ($path==='/admin/qr' && ($_SESSION['danger_until']??0)<time()) { http_response_code(403); exit('Danger Zone gesperrt.'); }
if ($path==='/admin/qr') { require ROOT.'/vendor/autoload.php'; $scheme=(!empty($_SERVER['HTTPS'])&&$_SERVER['HTTPS']!=='off')?'https':'http'; $host=$_SERVER['HTTP_HOST']??''; if (!preg_match('/^[a-zA-Z0-9.\-:\[\]]+$/D',$host)) exit('Ungültiger Host'); $url=$scheme.'://'.$host.'/?key='.setting('client_key'); header('Content-Type: image/svg+xml'); header('Content-Disposition: attachment; filename="client-qr.svg"'); echo (new \chillerlan\QRCode\QRCode(new \chillerlan\QRCode\QROptions(['outputBase64'=>false])))->render($url); exit; }
if ($path==='/admin/pdf') {
    require ROOT.'/vendor/autoload.php'; $rows=db()->query('SELECT p.name,p.role,a.* FROM persons p JOIN attendance a ON a.person_id=p.id ORDER BY p.role,p.name')->fetchAll();
    $html='<meta charset="utf-8"><style>@page{margin:30pt}body{font:9pt DejaVu Sans,sans-serif}table{width:100%;border-collapse:collapse;table-layout:fixed}td,th{border:1px solid #777;padding:4pt;overflow-wrap:break-word}th{background:#ddd}img{max-width:100%;max-height:35pt;width:auto;height:auto}</style><h1>Anwesenheitsbericht</h1>'; $role=null;
    foreach($rows as $r) { if($role!==$r['role']) { if($role!==null)$html.='</table>'; $role=$r['role']; $html.='<h2>'.h($role).'</h2><table><colgroup><col style="width:23%"><col style="width:12%"><col style="width:12%"><col style="width:12%"><col style="width:12%"><col style="width:29%"></colgroup><tr><th>Name</th><th>Ein</th><th>Pause aus</th><th>Pause ein</th><th>Aus</th><th>Unterschrift</th></tr>'; } $html.='<tr><td>'.h($r['name']).'</td>'; foreach(['checkin','break_start','break_end','checkout'] as $f)$html.='<td>'.h($r[$f]).'</td>'; $html.='<td>'.($r['signature']?'<img src="'.h($r['signature']).'">':($r['signed']?'Ja':'')).'</td></tr>'; } if($role!==null)$html.='</table>'; else $html.='<p>Keine Einträge vorhanden.</p>';
    $pdf=new \Dompdf\Dompdf(); $pdf->loadHtml($html,'UTF-8'); $pdf->setPaper('A4'); $pdf->render(); audit('pdf_export'); $pdf->stream('anwesenheit-'.date('Y-m-d-His').'.pdf',['Attachment'=>true]); exit;
}
if ($path!=='/admin' && $path!=='/admin/') { http_response_code(404); exit('Nicht gefunden'); }
start_page('Anwesenheit – Administration'); form_start('logout'); echo '<button>Abmelden</button></form>';
$stats=db()->query("SELECT count(*) entries, sum(checkin!='') checked_in, sum(checkout!='') checked_out, sum(break_start!='' AND break_end='') on_break, sum(final) final FROM attendance")->fetch(); $total=(int)db()->query('SELECT count(*) FROM persons')->fetchColumn(); $s=db()->prepare('SELECT count(*) FROM clients WHERE last_seen>?'); $s->execute([time()-30]);
$temperature=cpu_temperature();
echo '<section><h2>Übersicht</h2><p>CPU-Temperatur: <strong id="cpu-temperature">'.($temperature === null ? 'Nicht verfügbar' : h(number_format($temperature, 1, ',', '.')).' °C').'</strong></p><p>Personen: '.$total.' · Aktiv: '.(int)$s->fetchColumn().' · Eingetragen: '.(int)$stats['checked_in'].' · Ausgetragen: '.(int)$stats['checked_out'].' · In Pause: '.(int)$stats['on_break'].' · Abgeschlossen: '.(int)$stats['final'].'</p><p><a href="/admin/pdf">Aktuelles PDF herunterladen</a></p></section>';
echo '<section><h2>Live-Ansicht</h2><p>Aktualisierung alle 10 Sekunden. In der Liste scrollen, um weitere Personen zu sehen.</p><div id="live-view">Lade Daten …</div></section>';
echo '<section id="danger" class="danger"><h2>Danger Zone</h2>';
if (($_SESSION['danger_until']??0)<time()) {
    echo '<p>Für Änderungen bitte Passwort eingeben und alle drei Bestätigungen setzen. Die Freigabe gilt 10 Minuten.</p>'; form_start('unlock_danger');
    echo '<label><input type="checkbox" name="confirm1" value="yes" required> Ich möchte Einstellungen oder Daten bearbeiten.</label><br><label><input type="checkbox" name="confirm2" value="yes" required> Ich habe die Auswirkungen geprüft.</label><br><label><input type="checkbox" name="confirm3" value="yes" required> Ich bestätige die Freigabe der Danger Zone.</label><br><input type="password" name="password" placeholder="Admin-Passwort" required><button>Freischalten</button></form>';
} else {
    form_start('lock_danger'); echo '<button>Danger Zone sperren</button></form><p><a href="/admin/qr">QR-Code herunterladen</a></p>';
    echo '<div class="admin-block"><h3>Benutzer anpassen</h3><p>Die aktuelle Liste herunterladen, Namen und Rollen in Excel bearbeiten und anschließend hier hochladen. Bitte Zeilen als ganze Zeilen verschieben; die ausgeblendete ID-Spalte gehört zur jeweiligen Person.</p><a class="action-link" href="/admin/template" id="download-users">Aktuelle Excel herunterladen</a><form id="excel-form" method="post" enctype="multipart/form-data" action="/admin/import"><input type="hidden" name="csrf" value="'.h(csrf()).'"><input type="hidden" name="action" value="import_excel"><label class="upload-zone" id="upload-zone">Bearbeitete Excel-Datei hier ablegen oder auswählen<input type="file" name="file" accept=".xlsx" required></label><p id="file-name"></p><button>Änderungen prüfen</button></form></div>';
    $scheme=(!empty($_SERVER['HTTPS'])&&$_SERVER['HTTPS']!=='off')?'https':'http'; $host=$_SERVER['HTTP_HOST']??''; if (!preg_match('/^[a-zA-Z0-9.\-:\[\]]+$/D',$host)) $host='localhost'; $url=$scheme.'://'.$host.'/?key='.setting('client_key');
    echo '<h3>Client-Zugang</h3><p><code>'.h($url).'</code></p>'; form_start('rotate_key'); echo '<button onclick="return confirm(\'Alle bisherigen Client-Sitzungen ungültig machen?\')">Schlüssel erneuern</button></form>';
    echo '<h3>Admin-Passwort ändern</h3>'; form_start('change_password'); echo '<input type="password" name="old_password" placeholder="Aktuelles Passwort" required><input type="password" name="new_password" minlength="12" placeholder="Neues Passwort" required><button>Passwort ändern</button></form>';
    echo '<h3>Anwesenheit löschen</h3>'; form_start('reset'); echo '<input name="confirm" placeholder="LÖSCHEN" required><button>Einträge löschen</button></form><h3>Raspberry Pi ausschalten</h3>'; form_start('shutdown_start'); echo '<button>Herunterfahren vorbereiten</button></form>';
} echo '</section>';
echo '<script src="/static/js/admin-live.js"></script><script src="/static/js/admin-upload.js"></script>';
