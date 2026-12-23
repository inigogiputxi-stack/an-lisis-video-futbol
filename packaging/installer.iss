
; Instalador único de Pitch Replay y su extractor.
#define MyAppName "Pitch Replay"
#define MyAppVersion "0.1.0"

[Setup]
AppId={{B3D6C7A2-5B1F-4E0A-9C55-2F6A0F7D1E11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\PitchReplay
DefaultGroupName={#MyAppName}
OutputDir=..\installer
OutputBaseFilename=PitchReplay-Setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
UninstallDisplayName={#MyAppName}

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un icono en el escritorio"; GroupDescription: "Accesos directos:"

[Files]
; Aplicación principal
Source: "..\dist\PitchReplay\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

; Extractor completo dentro de la carpeta extractor
Source: "..\dist\PitchReplayExtractor\*"; DestDir: "{app}\extractor"; Flags: recursesubdirs createallsubdirs ignoreversion

; Documentación
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\docs\dependencies.md"; DestDir: "{app}\licencias"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\PitchReplay.exe"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\PitchReplay.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\PitchReplay.exe"; Description: "Abrir {#MyAppName}"; Flags: nowait postinstall skipifsilent
