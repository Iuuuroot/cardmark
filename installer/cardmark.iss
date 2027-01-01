; CardMark Windows Setup (Inno Setup 6)
;
; Build (CI does this in .github/workflows/build-exe.yml,
; right after PyInstaller makes dist\cardmark.exe):
;   ISCC.exe /DMyAppVersion=3.10.671 installer\cardmark.iss
; Output: dist\cardmark-setup-v3.10.636.exe
;
; What the user gets, in plain words:
;   * pick the install folder (per-user by default, no
;     admin prompt: %LOCALAPPDATA%\Programs\CardMark)
;   * Start-menu shortcuts (CardMark + uninstall) and an
;     optional desktop shortcut
;   * a real uninstaller (Settings > Apps, or the
;     Start-menu entry)
;   * upgrading in place: the AppId below never changes,
;     so a newer Setup replaces the program in the same
;     folder and keeps the shortcuts
;   * data is never touched: progress, settings, decks
;     and the Gemini key live in %APPDATA%\cardmark,
;     outside the install folder, so upgrades AND
;     uninstall keep them.  There is deliberately no
;     [UninstallDelete] entry for that folder.

#ifndef MyAppVersion
  #define MyAppVersion "3.10.671"
#endif
#ifndef SourceDir
  #define SourceDir "..\dist"
#endif

#define MyAppName "CardMark"
#define MyAppExeName "cardmark.exe"
#define MyAppPublisher "CardMark"

[Setup]
; Stable identity: same AppId = upgrade in place,
; shortcuts and install folder remembered.
AppId={{B3990FDA-8A2A-4FBD-93B6-40E93BA355F8}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
VersionInfoVersion={#MyAppVersion}
VersionInfoProductName={#MyAppName}
VersionInfoDescription={#MyAppName} Setup
; Per-user install: no admin prompt, and the folder
; page still lets the user pick another path.
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableDirPage=no
DisableProgramGroupPage=no
DisableReadyPage=no
AllowNoIcons=yes
LicenseFile=..\LICENSE
OutputDir={#SourceDir}
OutputBaseFilename=cardmark-setup-v{#MyAppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Close a running CardMark before replacing it on
; upgrade, then offer to start it again.
CloseApplications=yes
RestartApplications=yes
; Remember the folder / group / tasks chosen last time
; so an upgrade is one click.
UsePreviousAppDir=yes
UsePreviousGroup=yes
UsePreviousTasks=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
Source: "{#SourceDir}\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
