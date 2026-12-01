<?php
declare(strict_types=1);
require dirname(__DIR__).'/bootstrap.php';
if (PHP_SAPI!=='cli') exit(1);
if ($argc<2 || $argc>3) { fwrite(STDERR,"Aufruf: php bin/import.php persons.json [attendance_data.json]\n"); exit(1); }
function read_json(string $path): array { $data=json_decode(file_get_contents($path),true,512,JSON_THROW_ON_ERROR); if(!is_array($data)) throw new RuntimeException('JSON muss eine Liste bzw. ein Objekt sein'); return $data; }
try {
    $persons=read_json($argv[1]); $data=$argc===3?read_json($argv[2]):[]; $db=db(); $db->exec('BEGIN IMMEDIATE');
    if ((int)$db->query('SELECT count(*) FROM persons')->fetchColumn() || (int)$db->query('SELECT count(*) FROM attendance')->fetchColumn()) throw new RuntimeException('Import nur in eine leere Datenbank möglich');
    $insert=$db->prepare('INSERT INTO persons(name,role) VALUES(?,?)');
    foreach($persons as $p) { if(!is_array($p)||!is_string($p['name']??null)||!is_string($p['role']??null)||trim($p['name'])===''||trim($p['role'])===''||mb_strlen($p['name'])>100||mb_strlen($p['role'])>100) throw new RuntimeException('Ungültige Person'); $insert->execute([$p['name'],$p['role']]); }
    $find=$db->prepare('SELECT id FROM persons WHERE name=? AND role=?'); $save=$db->prepare('INSERT INTO attendance(person_id,checkin,break_start,break_end,checkout,signed,final,signature,version) VALUES(?,?,?,?,?,?,?,?,1)');
    foreach($data as $role=>$entries) { if (!is_string($role)||!is_array($entries)) throw new RuntimeException('Ungültige Gruppe'); foreach($entries as $entry) { if(!is_array($entry)||!is_string($entry['name']??null)) throw new RuntimeException('Ungültiger Eintrag'); $find->execute([$entry['name'],$role]); $id=$find->fetchColumn(); if(!$id) throw new RuntimeException('Person fehlt: '.$entry['name'].' / '.$role); $times=[]; foreach(['checkin','break_start','break_end','checkout'] as $field) { $t=$entry[$field]??''; if(!is_string($t)||($t!==''&&!preg_match('/^(?:[01][0-9]|2[0-3]):[0-5][0-9]$/D',$t))) throw new RuntimeException('Ungültige Zeit'); $times[]=$t; } $signature=$entry['signatureBase64']??null; if ($signature!==null) { if(!is_string($signature)||strlen($signature)>2000000||!str_starts_with($signature,'data:image/png;base64,')) throw new RuntimeException('Ungültige Signatur'); $raw=base64_decode(substr($signature,22),true); $info=$raw===false?false:@getimagesizefromstring($raw); if(!$info||$info[2]!==IMAGETYPE_PNG||$info[0]*$info[1]>10000000) throw new RuntimeException('Ungültige Signatur'); } $save->execute([$id,...$times,(int)(bool)($entry['signed']??false),(int)(bool)($entry['final']??false),$signature]); } }
    audit('legacy_import'); $db->exec('COMMIT'); echo "Import abgeschlossen.\n";
} catch(Throwable $e) { if(isset($db)) { try { $db->exec('ROLLBACK'); } catch(Throwable $ignored) {} } fwrite(STDERR,"Import abgebrochen: ".$e->getMessage()."\n"); exit(1); }
