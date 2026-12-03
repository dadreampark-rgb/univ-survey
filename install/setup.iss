; 대학 설문조사 자동화 — Windows 설치 파일 (Inno Setup 6, 무료)
; 직접 컴파일하지 말고 tools/build_setup.py 를 실행하세요 (AppVersion, Stage 를 넘겨 줌).
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef Stage
  #define Stage "..\build\setup_stage"
#endif

[Setup]
AppId={{48B8F1D8-1C98-4C8B-9147-F05F669AB6F2}
AppName={cm:AppTitle}
AppVersion={#AppVersion}
AppVerName={cm:AppTitle} {#AppVersion}
AppPublisher=Korea Association of International Student Affairs Practitioners
AppContact=dadreampark@gmail.com
AppComments=제작: 한국대학유학생실무자협의회 · 문의: dadreampark@gmail.com
DefaultDirName=C:\UnivSurvey
DefaultGroupName={cm:AppTitle}
DisableProgramGroupPage=yes
#ifdef TestBuild
PrivilegesRequired=lowest
#else
PrivilegesRequired=admin
#endif
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputBaseFilename=UnivSurvey-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
SetupIconFile=univsurvey.ico
UninstallDisplayIcon={app}\univsurvey.ico
ShowLanguageDialog=yes
LanguageDetectionMethod=uilanguage
UninstallDisplayName={cm:AppTitle} {#AppVersion}
CloseApplications=no
DirExistsWarning=no

[Languages]
Name: "ko"; MessagesFile: "compiler:Languages\Korean.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ar"; MessagesFile: "compiler:Languages\Arabic.isl"

[CustomMessages]
ko.AppTitle=대학 설문조사 자동화
en.AppTitle=University Survey Automation
ar.AppTitle=أتمتة استبيانات الجامعة
ko.OpenAdmin=관리자 화면 열기
en.OpenAdmin=Open the admin page
ar.OpenAdmin=فتح صفحة الإدارة
ko.UserManual=사용 매뉴얼 (PDF)
en.UserManual=User manual (PDF, Korean)
ar.UserManual=دليل الاستخدام (PDF، بالكورية)
ko.Manual=설치·운영 안내서
en.Manual=Installation and operation guide (Korean)
ar.Manual=دليل التثبيت والتشغيل (بالكورية)
ko.PortTitle=접속 포트
en.PortTitle=Port
ar.PortTitle=المنفذ
ko.PortDesc=설문 프로그램이 사용할 포트 번호를 정합니다.
en.PortDesc=Choose the port number the survey program will use.
ar.PortDesc=اختر رقم المنفذ الذي سيستخدمه برنامج الاستبيان.
ko.PortSub=다른 프로그램이 쓰지 않는 번호를 넣으세요. 학교 밖 접속(HTTPS)은 설치·운영 안내서 4장을 보세요.
en.PortSub=Use a port no other program is using. For access from outside campus (HTTPS), see chapter 4 of the guide.
ar.PortSub=استخدم منفذًا لا يستخدمه أي برنامج آخر. للوصول من خارج الحرم الجامعي (HTTPS) راجع الفصل 4 من الدليل.
ko.PortLabel=포트 (기본 8080):
en.PortLabel=Port (default 8080):
ar.PortLabel=المنفذ (الافتراضي 8080):
ko.PortBad=포트는 1~65535 사이의 숫자여야 합니다.
en.PortBad=The port must be a number between 1 and 65535.
ar.PortBad=يجب أن يكون المنفذ رقمًا بين 1 و65535.
ko.KeyTitle=제품 키
en.KeyTitle=Product key
ar.KeyTitle=مفتاح المنتج
ko.KeyDesc=협의회에서 받은 제품 키를 넣으세요.
en.KeyDesc=Enter the product key issued by the association.
ar.KeyDesc=أدخل مفتاح المنتج الصادر عن الجمعية.
ko.KeySub=제품 키가 없으면 비워 두고 [다음]을 누르세요. 7일 동안 모든 기능을 무료로 써 볼 수 있고, 나중에 관리자 화면 [제품 키]에서 넣을 수 있습니다. 이미 등록한 학교는 비워 두면 기존 키가 그대로 유지됩니다.
en.KeySub=If you do not have a key, leave this empty and click Next. You can try every feature free for 7 days and enter a key later on the admin page (Product key). If a key is already registered, leaving this empty keeps it.
ar.KeySub=إذا لم يكن لديك مفتاح فاترك الحقل فارغًا واضغط التالي. يمكنك تجربة جميع الميزات مجانًا لمدة 7 أيام وإدخال المفتاح لاحقًا من صفحة الإدارة. إذا كان هناك مفتاح مسجل مسبقًا فسيبقى كما هو.
ko.KeyLabel=제품 키 (US1-로 시작):
en.KeyLabel=Product key (starts with US1-):
ar.KeyLabel=مفتاح المنتج (يبدأ بـ US1-):
ko.KeyBadFormat=제품 키는 US1- 로 시작합니다. 메일로 받은 키를 통째로 붙여 넣었는지 확인하세요. 키가 없으면 칸을 비우세요.
en.KeyBadFormat=Product keys start with US1-. Paste the whole key from the email, or leave the field empty.
ar.KeyBadFormat=تبدأ مفاتيح المنتج بـ US1-. الصق المفتاح كاملًا من البريد، أو اترك الحقل فارغًا.
ko.KeyTrial=체험판 (7일)
en.KeyTrial=Trial (7 days)
ar.KeyTrial=نسخة تجريبية (7 أيام)
ko.KeyEntered=입력함
en.KeyEntered=Entered
ar.KeyEntered=تم الإدخال
ko.KeyInvalid=제품 키를 확인하지 못해 7일 체험판으로 설치했습니다. 관리자 화면 [제품 키]에서 다시 넣어 주세요.
en.KeyInvalid=The product key could not be verified, so the program was installed as a 7-day trial. Enter the key again on the admin page (Product key).
ar.KeyInvalid=تعذّر التحقق من مفتاح المنتج، لذلك ثُبّت البرنامج كنسخة تجريبية لمدة 7 أيام. أدخل المفتاح مرة أخرى من صفحة الإدارة.
ko.StSetup=설정 파일 만드는 중...
en.StSetup=Writing settings...
ar.StSetup=جارٍ كتابة الإعدادات...
ko.StService=자동 실행 등록 후 시작하는 중... (최대 40초)
en.StService=Registering auto-start and starting... (up to 40 s)
ar.StService=جارٍ تسجيل التشغيل التلقائي والبدء... (حتى 40 ثانية)
ko.SetupFail=설정 파일을 만들지 못했습니다. 설치 폴더 권한을 확인한 뒤 설치 파일을 다시 실행해 주세요.
en.SetupFail=Could not write the settings files. Check the folder permissions and run setup again.
ar.SetupFail=تعذّر إنشاء ملفات الإعدادات. تحقق من صلاحيات المجلد ثم شغّل برنامج التثبيت مرة أخرى.
ko.ServiceWarn=프로그램은 지금 실행되었지만, 서버를 다시 켰을 때 자동으로 실행되도록 등록하지 못했습니다. 아래 기록 파일을 협의회에 보내 주세요.
en.ServiceWarn=The program is running now, but auto-start at server boot could not be registered. Please send the log file below to the association.
ar.ServiceWarn=البرنامج يعمل الآن، لكن تعذّر تسجيل التشغيل التلقائي عند إعادة تشغيل الخادم. يرجى إرسال ملف السجل أدناه إلى الجمعية.
ko.ServiceFail=프로그램이 시작되지 않았습니다. 아래 기록 파일과 data\logs 폴더를 협의회에 보내 주세요.
en.ServiceFail=The program did not start. Please send the log file below and the data\logs folder to the association.
ar.ServiceFail=لم يبدأ البرنامج. يرجى إرسال ملف السجل أدناه ومجلد data\logs إلى الجمعية.
ko.DataKept=설문 데이터(data 폴더)는 지우지 않았습니다. 필요 없으면 직접 지우세요:
en.DataKept=Survey data (the data folder) was kept. Delete it yourself if you no longer need it:
ar.DataKept=تم الاحتفاظ ببيانات الاستبيان (مجلد data). احذفه بنفسك إذا لم تعد بحاجة إليه:
ko.FinishInfo=설치가 끝나면 브라우저에서 관리자 화면이 열립니다. 처음 한 번 학교 이름과 관리자 계정을 설정하세요.
en.FinishInfo=When setup finishes, the admin page opens in your browser. Set the school name and an admin account the first time.
ar.FinishInfo=عند انتهاء التثبيت تُفتح صفحة الإدارة في المتصفح. اضبط اسم الجامعة وحساب المسؤول في المرة الأولى.

[Files]
Source: "{#Stage}\runtime\*"; DestDir: "{app}\runtime"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#Stage}\versions\*"; DestDir: "{app}\versions"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#Stage}\launcher.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Stage}\postinstall.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Stage}\service.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "univsurvey.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Stage}\docs\*"; DestDir: "{app}\docs"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}\data"; Flags: uninsneveruninstall

[INI]
Filename: "{app}\admin.url"; Section: "InternetShortcut"; Key: "URL"; String: "http://localhost:{code:GetPort}/admin"
Filename: "{app}\admin.url"; Section: "InternetShortcut"; Key: "IconFile"; String: "{app}\univsurvey.ico"
Filename: "{app}\admin.url"; Section: "InternetShortcut"; Key: "IconIndex"; String: "0"

[Icons]
Name: "{group}\{cm:OpenAdmin}"; Filename: "{app}\admin.url"; IconFilename: "{app}\univsurvey.ico"
Name: "{group}\{cm:UserManual}"; Filename: "{app}\docs\사용_매뉴얼.pdf"
Name: "{group}\{cm:Manual}"; Filename: "{app}\docs\설치_운영_안내서.md"
Name: "{group}\{cm:UninstallProgram,{cm:AppTitle}}"; Filename: "{uninstallexe}"
#ifndef TestBuild
Name: "{commondesktop}\{cm:AppTitle}"; Filename: "{app}\admin.url"; IconFilename: "{app}\univsurvey.ico"; Comment: "{cm:OpenAdmin}"
#endif

[Run]
; 설정 파일 만들기와 자동 실행 등록은 [Code]의 CurStepChanged 에서 결과를 확인하며 실행한다
Filename: "http://localhost:{code:GetPort}/admin"; Description: "{cm:OpenAdmin}"; Flags: postinstall shellexec nowait skipifsilent

#ifndef TestBuild
[UninstallRun]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\service.ps1"" -Action uninstall -InstallDir ""{app}"""; Flags: runhidden waituntilterminated; RunOnceId: "UnivSurveyService"
#endif

[UninstallDelete]
; 업데이트로 생긴 버전 폴더·캐시는 지우고, data 폴더는 남긴다
Type: filesandordirs; Name: "{app}\versions"
Type: filesandordirs; Name: "{app}\runtime"
Type: filesandordirs; Name: "{app}\__pycache__"
Type: files; Name: "{app}\state.json"
Type: files; Name: "{app}\state.tmp"
Type: files; Name: "{app}\admin.url"

[Code]
var
  PortPage: TInputQueryWizardPage;
  KeyPage: TInputQueryWizardPage;

{ 제품 키에서 글자·숫자·하이픈만 남긴다 (붙여 넣을 때 섞인 공백·줄바꿈 제거) }
function CleanKey(S: String): String;
var
  I: Integer;
  C: Char;
begin
  Result := '';
  S := Uppercase(S);
  for I := 1 to Length(S) do
  begin
    C := S[I];
    if ((C >= 'A') and (C <= 'Z')) or ((C >= '0') and (C <= '9')) or (C = '-') then
      Result := Result + C;
  end;
end;

function GetKey(Param: String): String;
begin
  Result := CleanKey(KeyPage.Values[0]);
end;

procedure InitializeWizard;
begin
  PortPage := CreateInputQueryPage(wpSelectDir, CustomMessage('PortTitle'), CustomMessage('PortDesc'), CustomMessage('PortSub'));
  PortPage.Add(CustomMessage('PortLabel'), False);
  PortPage.Values[0] := GetPreviousData('Port', '8080');
  KeyPage := CreateInputQueryPage(PortPage.ID, CustomMessage('KeyTitle'), CustomMessage('KeyDesc'), CustomMessage('KeySub'));
  KeyPage.Add(CustomMessage('KeyLabel'), False);
  KeyPage.Values[0] := ExpandConstant('{param:KEY|}');  { 조용한 설치: /KEY=US1-... }
end;

procedure RegisterPreviousData(PreviousDataKey: Integer);
begin
  SetPreviousData(PreviousDataKey, 'Port', PortPage.Values[0]);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  P: Integer;
begin
  Result := True;
  if CurPageID = PortPage.ID then
  begin
    P := StrToIntDef(Trim(PortPage.Values[0]), 0);
    if (P < 1) or (P > 65535) then
    begin
      MsgBox(CustomMessage('PortBad'), mbError, MB_OK);
      Result := False;
    end;
  end;
  if CurPageID = KeyPage.ID then
  begin
    if (GetKey('') <> '') and (Copy(GetKey(''), 1, 3) <> 'US1') then
    begin
      MsgBox(CustomMessage('KeyBadFormat'), mbError, MB_OK);
      Result := False;
    end;
  end;
end;

function GetPort(Param: String): String;
begin
  Result := IntToStr(StrToIntDef(Trim(PortPage.Values[0]), 8080));
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
var
  KeyState: String;
begin
  if GetKey('') = '' then KeyState := CustomMessage('KeyTrial') else KeyState := CustomMessage('KeyEntered');
  Result := MemoDirInfo + NewLine + NewLine + CustomMessage('PortTitle') + ': ' + GetPort('') + NewLine + CustomMessage('KeyTitle') + ': ' + KeyState + NewLine + NewLine + CustomMessage('FinishInfo');
end;

{ 덮어 설치 전에 실행 중인 프로그램을 멈춘다 }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Dir: String;
  Code: Integer;
begin
  Result := '';
  Dir := WizardDirValue;
  if FileExists(Dir + '\service.ps1') then
    Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
      '-NoProfile -ExecutionPolicy Bypass -File "' + Dir + '\service.ps1" -Action stop -InstallDir "' + Dir + '"',
      '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

{ 파일 복사 뒤: 설정 파일 만들기 → 자동 실행 등록·시작. 실패하면 알린다 }
procedure CurStepChanged(CurStep: TSetupStep);
var
  App, LogPath, KeyArg: String;
  Code: Integer;
begin
  if CurStep <> ssPostInstall then Exit;
  App := ExpandConstant('{app}');
  LogPath := App + '\data\logs\service.log';

  WizardForm.StatusLabel.Caption := CustomMessage('StSetup');
  KeyArg := '';
  if GetKey('') <> '' then KeyArg := ' --key ' + GetKey('');
  if not Exec(App + '\runtime\python.exe', '"' + App + '\postinstall.py" --version {#AppVersion} --port ' + GetPort('') + KeyArg,
              App, SW_HIDE, ewWaitUntilTerminated, Code) then
    Code := 1;
  if Code = 4 then
    SuppressibleMsgBox(CustomMessage('KeyInvalid'), mbInformation, MB_OK, IDOK)
  else if Code <> 0 then
    SuppressibleMsgBox(CustomMessage('SetupFail') + #13#10 + App, mbError, MB_OK, IDOK);

#ifndef TestBuild
  WizardForm.StatusLabel.Caption := CustomMessage('StService');
  if not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
              '-NoProfile -ExecutionPolicy Bypass -File "' + App + '\service.ps1" -Action install -InstallDir "' + App + '" -Port ' + GetPort(''),
              App, SW_HIDE, ewWaitUntilTerminated, Code) then
    Code := 3;
  if Code = 2 then
    SuppressibleMsgBox(CustomMessage('ServiceWarn') + #13#10#13#10 + LogPath, mbInformation, MB_OK, IDOK)
  else if Code <> 0 then
    SuppressibleMsgBox(CustomMessage('ServiceFail') + #13#10#13#10 + LogPath, mbError, MB_OK, IDOK);
#endif
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and DirExists(ExpandConstant('{app}\data')) and not UninstallSilent then
    MsgBox(CustomMessage('DataKept') + #13#10 + ExpandConstant('{app}\data'), mbInformation, MB_OK);
end;
