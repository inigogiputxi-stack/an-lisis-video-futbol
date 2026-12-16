; Instalador del extractor. Se instala dentro de la carpeta del programa ligero
; (...\PitchReplay\extractor), que es donde la ventana lo busca.
#define MyAppName "Pitch Replay - Extractor"
#define MyAppVersion "0.1.0"

[Setup]
AppId={{7C1E4B9A-2D3F-4A6B-8E57-1B9C0D2F3A44}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\PitchReplay\extractor
DisableDirPage=no
OutputDir=..\installer
OutputBaseFilename=PitchReplay-Extractor-Setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
UninstallDisplayName={#MyAppName}

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Files]
Source: "..\dist\PitchReplayExtractor\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
