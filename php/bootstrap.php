<?php
declare(strict_types=1);
const ROOT = __DIR__;
const DATA = ROOT . '/var';
function db(): PDO {
    static $db;
    if ($db) return $db;
    if (!is_file(DATA.'/app.sqlite')) { http_response_code(503); exit('Anwendung ist noch nicht eingerichtet. Bitte bin/setup.php ausführen.'); }
    $db = new PDO('sqlite:'.DATA.'/app.sqlite', null, null, [PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC]);
    $db->exec('PRAGMA foreign_keys=ON; PRAGMA busy_timeout=10000;');
    return $db;
}
function setting(string $key): string { $s=db()->prepare('SELECT value FROM settings WHERE name=?'); $s->execute([$key]); return (string)$s->fetchColumn(); }
function set_setting(string $key, string $value): void { $s=db()->prepare('INSERT INTO settings(name,value) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value'); $s->execute([$key,$value]); }
function h($v): string { return htmlspecialchars((string)$v, ENT_QUOTES|ENT_SUBSTITUTE, 'UTF-8'); }
function redirect(string $url): never { header('Location: '.$url, true, 303); exit; }
function response($data, int $code=200): never { http_response_code($code); header('Content-Type: application/json; charset=utf-8'); echo json_encode($data, JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE); exit; }
function csrf(): string { return $_SESSION['csrf'] ??= bin2hex(random_bytes(32)); }
function require_csrf(): void { $token=$_SERVER['HTTP_X_CSRF_TOKEN'] ?? $_POST['csrf'] ?? ''; if (!is_string($token) || !hash_equals(csrf(),$token)) response(['message'=>'Ungültige Anfrage. Bitte Seite neu laden.'],403); }
function client_ok(): bool { return isset($_SESSION['client_hash']) && hash_equals(setting('client_hash'), (string)$_SESSION['client_hash']); }
function admin_ok(): bool { return isset($_SESSION['admin_hash']) && hash_equals(setting('admin_hash'), (string)$_SESSION['admin_hash']); }
function audit(string $action, string $details=''): void { $s=db()->prepare('INSERT INTO audit(created,ip,action,details) VALUES(?,?,?,?)'); $s->execute([gmdate('c'),$_SERVER['REMOTE_ADDR']??'cli',$action,$details]); }
