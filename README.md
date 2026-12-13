# AUTO_FGA

MuMu Player 등의 Android 앱플레이어에서 FGA 또는 FGA-Modified의 접근성 서비스를 준비하고, 한그오(KR)나 일그오(JP)를 실행하는 Windows 유틸리티입니다.

## 주요 기능

- ADB로 연결된 앱플레이어에서 FGA 패키지를 자동으로 검색합니다.
- **즉시 실행**은 FGA를 열고 접근성 서비스를 다시 연결한 뒤, FGA 화면 안의 **서비스 시작** 버튼만 찾아 눌렀을 때 게임을 실행합니다. Android 접근성 설정 화면의 항목은 누르지 않습니다.
- 버튼을 찾지 못하거나 실행 과정이 완료되지 않으면 게임 실행을 중단하고 오류를 표시합니다. 이전처럼 고정 화면 좌표를 누르고 무조건 게임으로 넘어가지 않습니다.
- **부팅 자동화 설치/제거**는 앱플레이어 루트 권한이 필요합니다. 즉시 실행은 ADB 디버깅만으로 사용할 수 있습니다.

## 요구 사항

- Windows 및 Python 3 (tkinter 포함)
- ADB 디버깅이 켜진 앱플레이어
- 지원 FGA 패키지 중 하나:
  1. FGA-Modified: `io.github.fate_grand_automata.cardcount`
  2. FGA 정식 릴리스: `io.github.fate_grand_automata`
  3. FGA CI/nightly: `io.github.fate_grand_automata.debug`
  4. 구버전 원본: `com.mathewsachin.fategrandautomata`

ADB 실행 파일을 자동으로 찾지 못하면 `AUTO_FGA.py`의 `ADB_CANDIDATES`에 설치 경로를 추가하세요.

## 사용 방법

1. 앱플레이어를 켜고 홈 화면이 완전히 표시될 때까지 기다립니다.
2. `AUTO_FGA.exe`를 실행한 다음 한그오 또는 일그오 **실행** 버튼을 누릅니다.
3. 프로그램이 FGA 화면에서 **서비스 시작** 버튼을 찾아 누른 후 게임을 엽니다.

버튼은 화면 해상도에 의존하는 좌표가 아니라 Android UI 계층의 버튼 문구와 경계를 이용해 찾습니다. FGA 화면이 로드되지 않았거나 업데이트 안내창이 남아 버튼을 찾지 못하면 실행을 중단하므로, 팝업을 확인하고 다시 시도하세요. FGA의 화면 캡처/화면 녹화 권한 확인 창이 나타나면 앱플레이어에서 허용해야 할 수 있습니다.

부팅 때마다 자동 실행하려면 **설치** 버튼을 누른 뒤 앱플레이어를 재부팅하세요. 루트 권한이 없는 경우에는 **실행** 버튼을 사용하면 됩니다.

## 빌드

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --noconsole AUTO_FGA.py
```

빌드 결과는 `dist\AUTO_FGA.exe`에 생성됩니다. 상세 안내는 프로그램의 **설명서** 메뉴와 [AUTO_FGA.txt](AUTO_FGA.txt)를 참고하세요.
