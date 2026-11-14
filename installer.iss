; AlgoLens installer (Inno Setup 7; also works with Inno Setup 6)
; Build the app first (see BUILD steps), then open this file in Inno Setup
; and press Compile, or run:  iscc installer.iss
; The finished installer appears in the "installer" folder.

#define AppName "AlgoLens"
#define AppVersion "1.0.1"
#define AppPublisher "The AlgoLens Team"
#define AppExe "AlgoLens.exe"

[Setup]
; A fixed id so newer versions upgrade the installed one (don't change it)
AppId={{95ECE8E7-1F38-4AA3-8A8E-207B9AF4DA0F}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://github.com/P1tch-Black/Algo_Visualizer
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
LicenseFile=LICENSE
SetupIconFile=Images\app_icon2.ico
UninstallDisplayIcon={app}\{#AppExe}
OutputDir=installer
OutputBaseFilename=AlgoLens-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Installs for everyone (Program Files) by default; users without admin
; rights can choose "just for me" instead
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; Everything flet pack made in dist\AlgoLens
Source: "dist\AlgoLens\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
