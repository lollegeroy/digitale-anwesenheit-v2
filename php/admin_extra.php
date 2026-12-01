<?php
declare(strict_types=1);
if ($method==='GET' && $path==='/admin/live') {
    response(db()->query("SELECT p.name,p.role,COALESCE(a.checkin,'') checkin,COALESCE(a.break_start,'') break_start,COALESCE(a.break_end,'') break_end,COALESCE(a.checkout,'') checkout,COALESCE(a.signed,0) signed,COALESCE(a.final,0) final FROM persons p LEFT JOIN attendance a ON a.person_id=p.id ORDER BY p.role,p.name")->fetchAll());
}
if (in_array($path,['/admin/template','/admin/import','/admin/import-preview'],true) && ($_SESSION['danger_until']??0)<time()) { http_response_code(403); exit('Danger Zone gesperrt.'); }
if ($method==='GET' && $path==='/admin/template') {
    require ROOT.'/vendor/autoload.php';
    $book=new \PhpOffice\PhpSpreadsheet\Spreadsheet();$sheet=$book->getActiveSheet();$sheet->setTitle('Personen');$sheet->fromArray([['Name','Rolle','ID']],null,'A1');
    $rows=db()->query('SELECT id,name,role FROM persons ORDER BY role,name')->fetchAll(); $n=2;
    foreach($rows as $p) { $sheet->setCellValueExplicit('A'.$n,$p['name'],\PhpOffice\PhpSpreadsheet\Cell\DataType::TYPE_STRING);$sheet->setCellValueExplicit('B'.$n,$p['role'],\PhpOffice\PhpSpreadsheet\Cell\DataType::TYPE_STRING);$sheet->setCellValue('C'.$n,(int)$p['id']);$n++; }
    $sheet->getStyle('A1:C1')->getFont()->setBold(true);$sheet->getColumnDimension('A')->setWidth(30);$sheet->getColumnDimension('B')->setWidth(24);$sheet->getColumnDimension('C')->setVisible(false);$sheet->freezePane('A2');
    $meta=$book->createSheet();$meta->setTitle('_System');$meta->setCellValue('A1',setting('generation'));$meta->setSheetState(\PhpOffice\PhpSpreadsheet\Worksheet\Worksheet::SHEETSTATE_VERYHIDDEN);$book->setActiveSheetIndex(0);
    header('Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');header('Content-Disposition: attachment; filename="benutzer-aktuell.xlsx"');(new \PhpOffice\PhpSpreadsheet\Writer\Xlsx($book))->save('php://output');exit;
}
if ($method==='POST' && $action==='import_excel' && $path==='/admin/import') {
    $file=$_FILES['file']??null;
    if (!$file || $file['error']!==UPLOAD_ERR_OK || $file['size']>2000000 || !is_uploaded_file($file['tmp_name']) || strtolower(pathinfo($file['name'],PATHINFO_EXTENSION))!=='xlsx') { http_response_code(400); exit('Bitte eine XLSX-Datei bis 2 MB auswählen.'); }
    $zip=new ZipArchive();if($zip->open($file['tmp_name'])!==true){http_response_code(400);exit('Ungültige Excel-Datei.');}$size=0;if($zip->numFiles>1000){$zip->close();http_response_code(400);exit('Zu viele Dateien im Archiv.');}
    for($i=0;$i<$zip->numFiles;$i++) { $size+=(int)$zip->statIndex($i)['size'];if($size>20000000){$zip->close();http_response_code(400);exit('Excel-Datei ist entpackt zu groß.');}}$zip->close();
    require ROOT.'/vendor/autoload.php';
    try {
        $reader=new \PhpOffice\PhpSpreadsheet\Reader\Xlsx();$reader->setReadDataOnly(true);$book=$reader->load($file['tmp_name']);$sheet=$book->getSheetByName('Personen');$meta=$book->getSheetByName('_System');
        if(!$sheet||!$meta||!hash_equals(setting('generation'),(string)$meta->getCell('A1')->getValue()))throw new DomainException('Die Vorlage ist veraltet oder nicht gültig. Bitte aktuelle Excel-Datei erneut herunterladen.');
        if($sheet->getHighestDataRow()>2001||\PhpOffice\PhpSpreadsheet\Cell\Coordinate::columnIndexFromString($sheet->getHighestDataColumn())>3)throw new DomainException('Maximal 2000 Personen und nur die vorhandenen Spalten verwenden.');
        if(trim((string)$sheet->getCell('A1')->getValue())!=='Name'||trim((string)$sheet->getCell('B1')->getValue())!=='Rolle'||trim((string)$sheet->getCell('C1')->getValue())!=='ID')throw new DomainException('Die ursprünglichen Spalten Name, Rolle und ID müssen erhalten bleiben.');
        $existing=[];foreach(db()->query('SELECT p.id,p.name,p.role,COALESCE(a.signed,0) signed,CASE WHEN a.person_id IS NULL THEN 0 ELSE 1 END has_entry FROM persons p LEFT JOIN attendance a ON a.person_id=p.id') as $v)$existing[(int)$v['id']]=$v;
        $new=[];$seen=[];$unique=[];
        for($n=2;$n<=$sheet->getHighestDataRow();$n++) {
            $cells=[];foreach(['A','B','C'] as $col){$cell=$sheet->getCell($col.$n);if($cell->getDataType()==='f')throw new DomainException('Formeln sind nicht erlaubt.');$cells[]=trim((string)$cell->getValue());}[$name,$role,$id]=$cells;
            if($name===''&&$role===''&&$id==='')continue;
            if($name===''||$role===''||mb_strlen($name)>100||mb_strlen($role)>100)throw new DomainException('Zeile '.$n.': Name und Rolle sind erforderlich (maximal 100 Zeichen).');
            $key=json_encode([$name,$role]);if(isset($unique[$key]))throw new DomainException('Doppelter Name mit gleicher Rolle in Zeile '.$n.'.');$unique[$key]=true;
            if($id!==''&&(!ctype_digit($id)||!isset($existing[(int)$id])||isset($seen[(int)$id])))throw new DomainException('Zeile '.$n.': ID unbekannt oder doppelt. Bitte die ID-Spalte unverändert lassen.');
            if($id!=='')$seen[(int)$id]=true;$new[]=['id'=>$id===''?null:(int)$id,'name'=>$name,'role'=>$role];
        }
        $added=0;$changed=0;$removed=0;$affected=0;$details=[];
        foreach($new as $v){if($v['id']===null){$added++;$details[]='Neu: '.$v['name'].' ('.$v['role'].')';}elseif($existing[$v['id']]['name']!==$v['name']||$existing[$v['id']]['role']!==$v['role']){$changed++;$old=$existing[$v['id']];$details[]='Ändern: '.$old['name'].' ('.$old['role'].') → '.$v['name'].' ('.$v['role'].')';if($old['signed'])$affected++;}}
        foreach($existing as $id=>$v)if(!isset($seen[$id])){$removed++;$details[]='Entfernen: '.$v['name'].' ('.$v['role'].')';if($v['has_entry'])$affected++;}
        if(!hash_equals(setting('generation'),(string)$meta->getCell('A1')->getValue()))throw new DomainException('Personenliste wurde geändert. Bitte erneut herunterladen.');
        $_SESSION['pending_import']=['generation'=>setting('generation'),'rows'=>$new,'added'=>$added,'changed'=>$changed,'removed'=>$removed,'affected'=>$affected,'details'=>$details];redirect('/admin/import-preview');
    } catch(Throwable $e) { http_response_code(400);exit('Import abgebrochen: '.h($e instanceof DomainException?$e->getMessage():'Datei konnte nicht gelesen werden.')); }
}
if ($method==='GET' && $path==='/admin/import-preview') {
    $p=$_SESSION['pending_import']??null;if(!$p)redirect('/admin#danger');start_page('Änderungen überprüfen');echo '<section><p>Neu: '.(int)$p['added'].' · Geändert: '.(int)$p['changed'].' · Entfernt: '.(int)$p['removed'].'</p><p>Bei entfernten Personen werden auch ihre Anwesenheitsdaten gelöscht. Bei geänderten Namen oder Rollen werden vorhandene Unterschriften entfernt. Betroffene Einträge: '.(int)$p['affected'].'. Vor dem Übernehmen wird ein Backup erstellt.</p>';if($p['details']){echo '<ul>';foreach($p['details'] as $detail)echo '<li>'.h($detail).'</li>';echo '</ul>';}else echo '<p>Keine Änderungen erkannt.</p>';form_start('apply_excel');echo '<label><input type="checkbox" name="confirm" value="yes" required> Ich habe die Änderungen geprüft und möchte sie übernehmen.</label><br><button>Änderungen übernehmen</button></form><p><a href="/admin#danger">Abbrechen</a></p></section>';exit;
}
if ($method==='POST' && $action==='apply_excel') {
    $p=$_SESSION['pending_import']??null;if(!$p||($_POST['confirm']??'')!=='yes'){http_response_code(400);exit('Bestätigung fehlt.');}
    try {
        require_once ROOT.'/backup.php';if(!backup_database(true))throw new RuntimeException('Backup nicht möglich.');
        $db=db();$db->exec('BEGIN IMMEDIATE');if(!hash_equals(setting('generation'),$p['generation']))throw new DomainException('Die Personenliste wurde zwischenzeitlich geändert. Bitte erneut herunterladen.');
        $old=[];foreach($db->query('SELECT id,name,role FROM persons') as $v)$old[(int)$v['id']]=$v;$kept=[];
        foreach($p['rows'] as $v)if($v['id']!==null){if(!isset($old[$v['id']]))throw new DomainException('Die Personenliste wurde geändert.');$kept[$v['id']]=true;}
        $del=$db->prepare('DELETE FROM persons WHERE id=?');foreach($old as $id=>$v)if(!isset($kept[$id]))$del->execute([$id]);
        $temp=$db->prepare('UPDATE persons SET name=?,role=? WHERE id=?');foreach($p['rows'] as $v)if($v['id']!==null)$temp->execute(['__temp_'.bin2hex(random_bytes(16)),'__temp__',$v['id']]);
        $update=$db->prepare('UPDATE persons SET name=?,role=? WHERE id=?');$insert=$db->prepare('INSERT INTO persons(name,role) VALUES(?,?)');$invalidate=$db->prepare('UPDATE attendance SET signed=0,final=0,signature=NULL,version=version+1 WHERE person_id=?');
        foreach($p['rows'] as $v){if($v['id']===null)$insert->execute([$v['name'],$v['role']]);else{$update->execute([$v['name'],$v['role'],$v['id']]);if($old[$v['id']]['name']!==$v['name']||$old[$v['id']]['role']!==$v['role'])$invalidate->execute([$v['id']]);}}
        set_setting('generation',bin2hex(random_bytes(16)));audit('excel_apply',json_encode(['added'=>$p['added'],'changed'=>$p['changed'],'removed'=>$p['removed']]));$db->exec('COMMIT');unset($_SESSION['pending_import']);redirect('/admin#danger');
    } catch(Throwable $e) { try{db()->exec('ROLLBACK');}catch(Throwable $ignored){} http_response_code(400);exit('Nicht übernommen: '.h($e instanceof DomainException?$e->getMessage():'Backup oder Datenbankfehler.')); }
}
