; Instalador de FM Tactical Copilot (Inno Setup 6)
; Requisito: haber ejecutado antes Crear_EXE.bat (genera dist\FM_Overlay)

#define NombreApp "FM Tactical Copilot"
#define Version "1.0"
#define Exe "FM_Overlay.exe"

[Setup]
AppId={{B6B1C2A4-5E37-4C3E-9B0B-0A1F26C0DE01}
AppName={#NombreApp}
AppVersion={#Version}
DefaultDirName={autopf}\FM_Tactical_Copilot
DefaultGroupName={#NombreApp}
DisableProgramGroupPage=yes
OutputDir=instalador
OutputBaseFilename=Instalar_FM_Tactical_Copilot
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
WizardStyle=modern
UninstallDisplayIcon={app}\{#Exe}

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "icono"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "dist\FM_Overlay\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#NombreApp}"; Filename: "{app}\{#Exe}"
Name: "{autodesktop}\{#NombreApp}"; Filename: "{app}\{#Exe}"; Tasks: icono

[Run]
Filename: "{app}\{#Exe}"; Description: "Abrir {#NombreApp} ahora"; Flags: nowait postinstall skipifsilent

[Code]
function TesseractInstalado(): Boolean;
begin
  Result := FileExists(ExpandConstant('{commonpf64}\Tesseract-OCR\tesseract.exe'))
         or FileExists(ExpandConstant('{commonpf32}\Tesseract-OCR\tesseract.exe'))
         or FileExists(ExpandConstant('{localappdata}\Programs\Tesseract-OCR\tesseract.exe'));
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Codigo: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    if not TesseractInstalado() then
      if MsgBox('No se ha encontrado Tesseract OCR, que el overlay necesita para leer la pantalla (F9).'#13#10#13#10 +
                'Quieres abrir la página de descarga ahora? Instálalo con el idioma español y vuelve a abrir el overlay.',
                mbInformation, MB_YESNO) = IDYES then
        ShellExec('open', 'https://github.com/UB-Mannheim/tesseract/wiki', '', '', SW_SHOWNORMAL, ewNoWait, Codigo);
  end;
end;
