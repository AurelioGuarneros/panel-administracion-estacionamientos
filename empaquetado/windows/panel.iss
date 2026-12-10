[Setup]
AppId={{A3979593-D0D1-411C-9E83-B08FEF925A67}
AppName=Panel de estacionamientos
AppVersion={#Version}
AppPublisher=Panel de estacionamientos
VersionInfoVersion={#Version}.0
VersionInfoDescription=Instalador del Panel de estacionamientos
DefaultDirName={localappdata}\Programs\PanelEstacionamientos
DisableDirPage=no
DefaultGroupName=Panel de estacionamientos
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no
OutputDir={#Salida}
OutputBaseFilename={#Nombre}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Panel de estacionamientos"; Filename: "{app}\PanelEstacionamientos.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\Panel de estacionamientos"; Filename: "{app}\PanelEstacionamientos.exe"; WorkingDir: "{app}"; Tasks: escritorio

[Tasks]
Name: "escritorio"; Description: "Crear acceso en el Escritorio"

[Run]
Filename: "{app}\PanelEstacionamientos.exe"; Description: "Abrir el panel"; Flags: nowait postinstall skipifsilent
