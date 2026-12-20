; Optional: turns dist\DataAnalyticsApp into a normal Windows installer (Start-menu + desktop shortcut, uninstaller).
; 1) Run build_windows.bat  2) Install Inno Setup (jrsoftware.org/isinfo.php)  3) Open this file in it and press Compile.
; Output: installer_output\DataAnalyticsApp_Setup.exe
[Setup]
AppName=Desktop Data Analytics Application
AppVersion=1.0
AppPublisher=Sorsogon State University - CICT
DefaultDirName={autopf}\DataAnalyticsApp
DefaultGroupName=Data Analytics App
SetupIconFile=assets\app_icon.ico
UninstallDisplayIcon={app}\DataAnalyticsApp.exe
OutputDir=installer_output
OutputBaseFilename=DataAnalyticsApp_Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "dist\DataAnalyticsApp\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Data Analytics App"; Filename: "{app}\DataAnalyticsApp.exe"
Name: "{autodesktop}\Data Analytics App"; Filename: "{app}\DataAnalyticsApp.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\DataAnalyticsApp.exe"; Description: "Launch the application"; Flags: nowait postinstall skipifsilent
