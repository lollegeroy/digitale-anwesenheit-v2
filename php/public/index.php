<?php
declare(strict_types=1);
require dirname(__DIR__).'/bootstrap.php';
ini_set('session.use_strict_mode','1');
session_set_cookie_params(['httponly'=>true,'samesite'=>'Strict','secure'=>!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS']!=='off','path'=>'/']);
session_start();
header('X-Content-Type-Options: nosniff'); header('Referrer-Policy: no-referrer'); header('Cache-Control: no-store');
$path=parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH); $method=$_SERVER['REQUEST_METHOD'];
if ($path==='/admin' || str_starts_with($path,'/admin/')) { require ROOT.'/admin.php'; exit; }
if (array_key_exists('key',$_GET)) {
    $key=$_GET['key']; unset($_SESSION['client_hash']);
    if (!is_string($key) || !preg_match('/^[a-f0-9]{32}$/D',$key) || !hash_equals(setting('client_hash'),hash('sha256',$key))) { http_response_code(403); exit('<!doctype html><meta charset="utf-8"><h1>Zugriff verweigert</h1><p>Der Sitzungsschlüssel ist ungültig.</p>'); }
    session_regenerate_id(true); $_SESSION['client_hash']=setting('client_hash'); $_SESSION['csrf']=bin2hex(random_bytes(32)); redirect('/');
}
if (!client_ok()) { http_response_code(403); if (str_starts_with($path,'/api/')) response(['message'=>'Sitzungsschlüssel fehlt oder ist ungültig.'],403); exit('<!doctype html><meta charset="utf-8"><h1>Zugriff verweigert</h1><p>Sitzungsschlüssel fehlt oder ist ungültig.</p>'); }
if (!isset($_SESSION['client_id'])) $_SESSION['client_id']=bin2hex(random_bytes(16));
if (str_starts_with($path,'/api/')) { $s=db()->prepare('INSERT INTO clients VALUES(?,?) ON CONFLICT(id) DO UPDATE SET last_seen=excluded.last_seen'); $s->execute([$_SESSION['client_id'],time()]); }
if ($path==='/' || $path==='/attendance.html') {
    $template=file_get_contents(ROOT.($path==='/'?'/index.html':'/attendance.html'));
    $template=preg_replace("~\\{\\{ url_for\\('static', filename='([^']+)'\\) \\}\\}~",'/static/$1',$template);
    $template=str_replace('</head>','<meta name="csrf-token" content="'.h(csrf()).'"></head>',$template);
    header('Content-Type: text/html; charset=utf-8'); echo $template; exit;
}
if ($path==='/api/persons' && $method==='GET') {
    $role=$_GET['role']??null; $s=db()->prepare('SELECT name,role FROM persons'.($role!==null?' WHERE role=?':'').' ORDER BY role,name'); $s->execute($role!==null?[$role]:[]); response($s->fetchAll());
}
if ($path==='/api/state' && $method==='GET') {
    $role=$_GET['role']??''; if (!is_string($role)||$role==='') response(['message'=>'Rolle fehlt'],400);
    $s=db()->prepare("SELECT p.name,COALESCE(a.checkin,'') checkin,COALESCE(a.break_start,'') break_start,COALESCE(a.break_end,'') break_end,COALESCE(a.checkout,'') checkout,COALESCE(a.signed,0) signed,COALESCE(a.final,0) final,COALESCE(a.version,0) version FROM persons p LEFT JOIN attendance a ON a.person_id=p.id WHERE p.role=? ORDER BY p.name"); $s->execute([$role]); $rows=$s->fetchAll(); foreach ($rows as &$row) $row['version']=setting('generation').':'.$row['version']; response($rows);
}
if ($path==='/api/submit' && $method==='POST') {
    require_csrf(); if ((int)($_SERVER['CONTENT_LENGTH']??0)>5000000) response(['message'=>'Anfrage zu groß'],413);
    $body=file_get_contents('php://input',false,null,0,5000001); if (strlen($body)>5000000) response(['message'=>'Anfrage zu groß'],413); $input=json_decode($body,true); $subs=$input['submissions']??null;
    if (!is_array($subs)||count($subs)<1||count($subs)>100) response(['message'=>'Ungültige Eingabe'],400);
    $db=db();
    try {
        $db->exec('BEGIN IMMEDIATE'); $seen=[];
        foreach ($subs as $v) {
            if (!is_array($v)||!is_string($v['name']??null)||!is_string($v['role']??null)||!is_string($v['version']??null)||!preg_match('/^[a-f0-9]{32}:[0-9]+$/D',$v['version'])) throw new DomainException('Ungültiger Eintrag');
            $s=$db->prepare('SELECT p.id,COALESCE(a.version,0) version,COALESCE(a.final,0) final FROM persons p LEFT JOIN attendance a ON a.person_id=p.id WHERE p.name=? AND p.role=?'); $s->execute([$v['name'],$v['role']]); $row=$s->fetch();
            if (!$row || isset($seen[$row['id']])) throw new DomainException('Person unbekannt oder doppelt'); $seen[$row['id']]=true;
            if ((setting('generation').':'.$row['version'])!==$v['version'] || $row['final']) throw new UnexpectedValueException('Eintrag wurde zwischenzeitlich geändert oder abgeschlossen. Bitte Seite neu laden.');
            $times=[]; foreach (['checkin','break_start','break_end','checkout'] as $f) { $t=$v[$f]??''; if (!is_string($t)||($t!==''&&!preg_match('/^(?:[01][0-9]|2[0-3]):[0-5][0-9]$/D',$t))) throw new DomainException('Ungültiges Zeitformat'); $times[]=$t; }
            $final=($v['final']??false)===true; $sig=$v['signatureBase64']??null;
            if ($final) { if (!$times[0]||!$times[3]||!is_string($sig)||strlen($sig)>2000000||!str_starts_with($sig,'data:image/png;base64,')) throw new DomainException('Abschluss benötigt Zeiten und Unterschrift'); $raw=base64_decode(substr($sig,22),true); $info=$raw===false?false:@getimagesizefromstring($raw); if (!$info || $info[2]!==IMAGETYPE_PNG || $info[0]>5000 || $info[1]>5000 || $info[0]*$info[1]>10000000) throw new DomainException('Ungültiges Unterschriftsbild'); }
            else $sig=null;
            $s=$db->prepare('INSERT INTO attendance(person_id,checkin,break_start,break_end,checkout,signed,final,signature,version) VALUES(?,?,?,?,?,?,?,?,1) ON CONFLICT(person_id) DO UPDATE SET checkin=excluded.checkin,break_start=excluded.break_start,break_end=excluded.break_end,checkout=excluded.checkout,signed=excluded.signed,final=excluded.final,signature=excluded.signature,version=attendance.version+1');
            $s->execute([$row['id'],...$times,(int)$final,(int)$final,$sig]); audit('attendance',json_encode(['person'=>$v['name'],'role'=>$v['role'],'final'=>$final],JSON_UNESCAPED_UNICODE));
        }
        $db->exec('COMMIT'); response(['status'=>'ok']);
    } catch (Throwable $e) { $db->exec('ROLLBACK'); if ($e instanceof UnexpectedValueException) response(['message'=>$e->getMessage()],409); if ($e instanceof DomainException) response(['message'=>$e->getMessage()],400); error_log((string)$e); response(['message'=>'Speichern fehlgeschlagen'],500); }
}
http_response_code(404); echo 'Nicht gefunden';
