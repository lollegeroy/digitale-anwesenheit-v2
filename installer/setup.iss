; ==========================================================================
; InnoSetup-Skript fuer "Digitale Anwesenheit"
; Wird von scripts/build.bat automatisch aufgerufen.
; Pfade sind relativ zu dieser Datei (installer/).
; ==========================================================================

#define AppName      "Digitale Anwesenheit"
#define AppVersion   "1.0.0"
#define AppPublisher "Ghost"
#define AppExeName   "gui.exe"

[Setup]
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\Anwesenheit
DefaultGroupName={#AppName}
OutputDir=..\dist
OutputBaseFilename=AnwesenheitSetup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
LicenseFile=..\LICENSE
WizardStyle=modern
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\{#AppExeName}

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Files]
; Kompilierte EXE inkl. aller Runtime-Dateien
Source: "..\build\gui.dist\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
; Default-Personenkonfiguration (wird beim ersten Start nach Dokumente kopiert)
Source: "..\config\persons.example.json"; DestDir: "{app}"; DestName: "persons.json"
; Lizenz
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"
; Dokumentation
Source: "..\docs\Anwesenheit_Dokumentation.pdf"; DestDir: "{app}\docs"; Flags: skipifsourcedoesntexist

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\Dokumentation"; Filename: "{app}\docs\Anwesenheit_Dokumentation.pdf"; Flags: createonlyiffileexists
Name: "{group}\Lizenz"; Filename: "{app}\LICENSE.txt"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{commondesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Desktop-Verknuepfung erstellen"; GroupDescription: "Zusaetzliche Optionen:"; Flags: checkedonce

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{#AppName} starten"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
