#define AppVersion "2026.12.08.1"
[Setup]
AppId={{B90698E9-7720-4EA6-9852-154697F99858}
AppName=Panel de Administración de Estacionamientos (prueba)
AppVersion={#AppVersion}
AppPublisher=Panel de Estacionamientos
DefaultDirName={localappdata}\Programs\PanelEstacionamientos
DefaultGroupName=Panel de Estacionamientos
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\..\dist\instaladores
OutputBaseFilename=PanelEstacionamientos-Usuarios-Prueba-Windows-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupLogging=yes
UninstallDisplayIcon={app}\PanelEstacionamientos.exe
AppMutex=Local\PanelEstacionamientosUsuario
CloseApplications=yes
[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; Flags: checkedonce
#ifdef ConMariaDB
Name: "mariadb"; Description: "Instalar un servicio local nuevo de MariaDB 10.11 (requiere administrador)"; Flags: unchecked
#endif
[Files]
#ifdef ConMariaDB
Source: "..\..\build\mariadb\mariadb-10.11.20-winx64.zip"; DestDir: "{app}\mariadb"; Flags: ignoreversion
Source: "instalar_mariadb.ps1"; DestDir: "{app}\mariadb"; Flags: ignoreversion
#endif
Source: "..\..\dist\PanelEstacionamientos\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Panel de Estacionamientos"; Filename: "{app}\PanelEstacionamientos.exe"
Name: "{group}\Carpeta de datos y registros"; Filename: "{localappdata}\PanelEstacionamientos\datos"
Name: "{group}\Desinstalar Panel"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Panel de Estacionamientos"; Filename: "{app}\PanelEstacionamientos.exe"; Tasks: desktopicon
Name: "{group}\Configurar MariaDB local"; Filename: "{app}\PanelEstacionamientos.exe"; Parameters: "--configurar-mariadb"
[Run]
Filename: "{app}\PanelEstacionamientos.exe"; Description: "Iniciar el Panel"; Flags: nowait postinstall skipifsilent
; Nunca usar UninstallDelete en la carpeta persistente de datos.

#ifdef ConMariaDB
[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  Codigo: Integer;
begin
  if (CurStep = ssPostInstall) and (not WizardSilent) and WizardIsTaskSelected('mariadb') then begin
    if not ShellExec('runas', ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
      ExpandConstant('-NoProfile -ExecutionPolicy RemoteSigned -File "{app}\mariadb\instalar_mariadb.ps1" -Paquete "{app}\mariadb\mariadb-10.11.20-winx64.zip"'),
      '', SW_SHOW, ewWaitUntilTerminated, Codigo) or (Codigo <> 0) then
      MsgBox('No se completó la instalación de MariaDB. El panel quedó instalado. Revisa permisos, servicio y puerto antes de reintentar.', mbError, MB_OK)
    else
      MsgBox('MariaDB local quedó instalado. Abre Configurar MariaDB local en el menú Inicio para crear las cuentas del panel.', mbInformation, MB_OK);
  end;
end;
#endif
