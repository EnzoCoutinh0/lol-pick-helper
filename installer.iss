; Instalador do LoL Pick Helper (Inno Setup 6)
; Gerado automaticamente pelo GitHub (ver .github/workflows/build.yml) ou pelo build.bat.

#define MyAppName "LoL Pick Helper"
#ifndef MyAppVersion
  #define MyAppVersion "3.0.0"
#endif
#define MyAppExeName "LoLPickHelper.exe"
#define MyAppPublisher "LoL Pick Helper"
#define MyAppURL "https://github.com/EnzoCoutinh0/lol-pick-helper"

[Setup]
AppId={{8F3C2A51-6B7D-4E2F-9A1C-3D5E7F9B0C24}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=Output
OutputBaseFilename=LoLPickHelper-Setup-{#MyAppVersion}
SetupIconFile=app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=110
CloseApplications=yes
RestartApplications=no
ShowLanguageDialog=no
VersionInfoVersion={#MyAppVersion}
VersionInfoProductName={#MyAppName}
VersionInfoDescription=Instalador do {#MyAppName}

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\LoLPickHelper\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
#if FileExists("MicrosoftEdgeWebview2Setup.exe")
; instalador pequeno do WebView2 (baixa pela internet): só se o completo não puder ser baixado
Source: "MicrosoftEdgeWebview2Setup.exe"; Flags: dontcopy
#endif

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Desinstalar {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
; o programa grava "Iniciar com o Windows" aqui; ao desinstalar, a entrada sai junto (senão o Windows
; tentaria abrir um programa que não existe mais a cada login)
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "LoLPickHelper"; Flags: uninsdeletevalue dontcreatekey

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall

[Code]
// Pré-requisitos da janela do programa: Microsoft Edge WebView2 e .NET Framework 4.6.2+.
// Windows customizados (Tiny11, Atlas, ReviOS...) costumam remover um ou os dois. Quando faltam,
// o instalador baixa os instaladores completos da Microsoft e instala antes do programa.
const
  WebView2Url = 'https://go.microsoft.com/fwlink/?linkid=2124701';   // Evergreen Standalone x64
  WebView2File = 'MicrosoftEdgeWebView2RuntimeInstallerX64.exe';
  DotNetUrl = 'https://go.microsoft.com/fwlink/?linkid=2203305';     // .NET Framework 4.8.1 offline
  DotNetFile = 'ndp481-x86-x64-allos-enu.exe';
  DotNet462 = 394802;

var
  DownloadPage: TDownloadWizardPage;
  Downloaded: Boolean;
  PrecisaReiniciar: Boolean;

const
  WebView2Key = 'Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
  WebView2State = 'Microsoft\EdgeUpdate\ClientState\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';

function VersaoNoRegistro(Root: Integer; const Key: String): String;
begin
  if not RegQueryStringValue(Root, Key, 'pv', Result) or (Result = '0.0.0.0') then
    Result := '';
end;

// A pasta da versão registrada existe com o msedgewebview2.exe?
function TemArquivosDaVersao(const Versao: String): Boolean;
begin
  Result := (Versao <> '') and (
    FileExists(ExpandConstant('{commonpf32}\Microsoft\EdgeWebView\Application\') + Versao + '\msedgewebview2.exe') or
    FileExists(ExpandConstant('{localappdata}\Microsoft\EdgeWebView\Application\') + Versao + '\msedgewebview2.exe') or
    (IsWin64 and FileExists(ExpandConstant('{commonpf64}\Microsoft\EdgeWebView\Application\') + Versao + '\msedgewebview2.exe')));
end;

function VersoesRegistradas: String;
begin
  Result := VersaoNoRegistro(HKLM, 'SOFTWARE\WOW6432Node\' + WebView2Key) + ';' +
            VersaoNoRegistro(HKLM, 'SOFTWARE\' + WebView2Key) + ';' +
            VersaoNoRegistro(HKCU, 'Software\' + WebView2Key);
end;

// Alguma subpasta de Base (uma por versão) com o msedgewebview2.exe?
function TemWebView2NaPasta(const Base: String): Boolean;
var
  F: TFindRec;
begin
  Result := False;
  if FindFirst(Base + '\*', F) then
  try
    repeat
      if (F.Attributes and FILE_ATTRIBUTE_DIRECTORY <> 0) and (F.Name <> '.') and (F.Name <> '..') and
         FileExists(Base + '\' + F.Name + '\msedgewebview2.exe') then
      begin
        Result := True;
        Exit;
      end;
    until not FindNext(F);
  finally
    FindClose(F);
  end;
end;

// O WebView2 do registro com os arquivos no lugar (o que o programa usa primeiro)?
function RegistroComArquivos: Boolean;
begin
  Result := TemArquivosDaVersao(VersaoNoRegistro(HKLM, 'SOFTWARE\WOW6432Node\' + WebView2Key)) or
            TemArquivosDaVersao(VersaoNoRegistro(HKLM, 'SOFTWARE\' + WebView2Key)) or
            TemArquivosDaVersao(VersaoNoRegistro(HKCU, 'Software\' + WebView2Key));
end;

function NeedsWebView2: Boolean;
begin
  Result := not (RegistroComArquivos or
    TemWebView2NaPasta(ExpandConstant('{commonpf32}\Microsoft\EdgeWebView\Application')) or
    TemWebView2NaPasta(ExpandConstant('{localappdata}\Microsoft\EdgeWebView\Application')));
  if Result and IsWin64 then
    Result := not TemWebView2NaPasta(ExpandConstant('{commonpf64}\Microsoft\EdgeWebView\Application'));
end;

// Quebrado: aparece no registro mas os arquivos foram apagados (Windows customizados). O instalador
// do WebView2 acha que já está instalado e não faz nada, então o registro velho tem que sair antes.
function WebView2Quebrado: Boolean;
begin
  Result := NeedsWebView2 and (VersoesRegistradas <> ';;');
end;

function NeedsDotNet: Boolean;
var
  Release: Cardinal;
begin
  Result := not (
    (RegQueryDWordValue(HKLM, 'SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full', 'Release', Release) and (Release >= DotNet462)) or
    (IsWin64 and RegQueryDWordValue(HKLM64, 'SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full', 'Release', Release) and (Release >= DotNet462)));
end;

function OnDownloadProgress(const Url, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  Result := True;
end;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage('Baixando o que falta no Windows',
    'O programa precisa do Microsoft Edge WebView2 e do .NET Framework para abrir a janela.',
    @OnDownloadProgress);
end;

// Baixa um arquivo; se der erro, só registra no log e segue (o programa avisa depois o que falta).
procedure Baixar(const Url, FileName: String; ComPagina: Boolean);
begin
  try
    if ComPagina then
    begin
      DownloadPage.Clear;
      DownloadPage.Add(Url, FileName, '');
      DownloadPage.Show;
      try
        DownloadPage.Download;
      finally
        DownloadPage.Hide;
      end;
    end else
      DownloadTemporaryFile(Url, FileName, '', nil);
  except
    Log('Não foi possível baixar ' + Url + ': ' + GetExceptionMessage);
  end;
end;

procedure BaixarPreRequisitos(ComPagina: Boolean);
begin
  Downloaded := True;
  if NeedsDotNet then
    Baixar(DotNetUrl, DotNetFile, ComPagina);
  if NeedsWebView2 then
    Baixar(WebView2Url, WebView2File, ComPagina);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = wpReady) and not Downloaded then
    BaixarPreRequisitos(True);
end;

procedure MostrarStatus(const Texto: String);
begin
  WizardForm.PreparingLabel.Caption := Texto;
  WizardForm.PreparingLabel.Visible := True;
  WizardForm.Refresh;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
  Arquivo: String;
begin
  Result := '';
  if not Downloaded then
    BaixarPreRequisitos(False);  // instalação silenciosa (atualização pelo programa): sem as páginas

  Arquivo := ExpandConstant('{tmp}\' + DotNetFile);
  if NeedsDotNet and FileExists(Arquivo) then
  begin
    MostrarStatus('Instalando o .NET Framework 4.8.1 (pode levar alguns minutos)...');
    // o .NET precisa de administrador: o Windows pergunta só para esta parte
    if ShellExec('runas', Arquivo, '/q /norestart', '', SW_SHOW, ewWaitUntilTerminated, ResultCode) then
    begin
      Log('.NET Framework: código ' + IntToStr(ResultCode));
      if (ResultCode = 3010) or (ResultCode = 1641) then
        PrecisaReiniciar := True;
    end else
      Log('.NET Framework não instalado: ' + SysErrorMessage(ResultCode));
  end;

  if NeedsWebView2 then
  begin
    MostrarStatus('Instalando o Microsoft Edge WebView2...');
    Arquivo := ExpandConstant('{tmp}\' + WebView2File);
    if not FileExists(Arquivo) then
    begin
#if FileExists("MicrosoftEdgeWebview2Setup.exe")
      ExtractTemporaryFile('MicrosoftEdgeWebview2Setup.exe');
      Arquivo := ExpandConstant('{tmp}\MicrosoftEdgeWebview2Setup.exe');
#endif
    end;
    if not FileExists(Arquivo) then
      Log('WebView2 não instalado: sem o instalador')
    else if WebView2Quebrado then
    begin
      // limpa o registro velho e reinstala para todos os usuários: precisa de administrador (uma pergunta só)
      Log('WebView2 no registro (' + VersoesRegistradas + ') sem os arquivos: limpando e reinstalando');
      RegDeleteKeyIncludingSubkeys(HKCU, 'Software\' + WebView2Key);
      RegDeleteKeyIncludingSubkeys(HKCU, 'Software\' + WebView2State);
      if ShellExec('runas', ExpandConstant('{cmd}'),
          '/c reg delete "HKLM\SOFTWARE\' + WebView2Key + '" /f /reg:32' +
          ' & reg delete "HKLM\SOFTWARE\' + WebView2State + '" /f /reg:32' +
          ' & reg delete "HKLM\SOFTWARE\' + WebView2Key + '" /f /reg:64' +
          ' & reg delete "HKLM\SOFTWARE\' + WebView2State + '" /f /reg:64' +
          ' & "' + Arquivo + '" /silent /install',
          '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
        Log('WebView2 reinstalado: código ' + IntToStr(ResultCode))
      else
        Log('WebView2 não reinstalado: ' + SysErrorMessage(ResultCode));
    end
    else if Exec(Arquivo, '/silent /install', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
      Log('WebView2: código ' + IntToStr(ResultCode))
    else
      Log('WebView2 não instalado');
  end;
  NeedsRestart := PrecisaReiniciar;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Falta: String;
begin
  if CurStep <> ssPostInstall then
    Exit;
  Falta := '';
  if NeedsWebView2 then
    Falta := Falta + #13#10 + '• Microsoft Edge WebView2 (baixe o "Evergreen Standalone Installer" x64 em developer.microsoft.com/microsoft-edge/webview2)';
  if NeedsDotNet and not PrecisaReiniciar then
    Falta := Falta + #13#10 + '• .NET Framework 4.8.1 (dotnet.microsoft.com/download/dotnet-framework/net481)';
  if Falta <> '' then
    SuppressibleMsgBox('O programa foi instalado, mas não foi possível instalar:' + Falta + #13#10#13#10 +
      'Sem isso a janela não abre. Verifique a internet ou instale manualmente e abra o programa de novo.',
      mbError, MB_OK, IDOK);
end;

function NeedRestart: Boolean;
begin
  Result := PrecisaReiniciar;
end;
