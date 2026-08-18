; Inno Setup script for Voronoi Studio
; Build with:  iscc packaging\installer.iss     (or open this file in Inno Setup and press F9)
; Expects PyInstaller to have produced dist\VoronoiStudio\ first.

#define MyAppName "Voronoi Studio"
#define MyAppVersion "1.3.0"
#define MyAppPublisher "Masoud Shahryari Sarhadi"
#define MyAppExeName "VoronoiStudio.exe"

[Setup]
AppId={{8C4B1F2E-6A73-4D51-9E0C-3F7A2B5D91C4}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=Voronoi Studio - mining and market charts
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\Output
OutputBaseFilename=VoronoiStudio-Setup-{#MyAppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
ArchitecturesAllowed=x64
; Per-user install: no administrator rights required
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\VoronoiStudio\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\VoronoiStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion isreadme
Source: "..\README_fa.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
; Associate .vsproj project files with the app
Root: HKCU; Subkey: "Software\Classes\.vsproj"; ValueType: string; ValueName: ""; ValueData: "VoronoiStudio.Project"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\VoronoiStudio.Project"; ValueType: string; ValueName: ""; ValueData: "Voronoi Studio Project"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\VoronoiStudio.Project\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#MyAppExeName},0"
Root: HKCU; Subkey: "Software\Classes\VoronoiStudio.Project\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppExeName}"" ""%1"""

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
