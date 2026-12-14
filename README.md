# AUTO_FGA

MuMu Player 등의 Android 앱플레이어에서 FGA 또는 FGA-Modified를 준비하고, 한그오(KR)나 일그오(JP)를 실행하는 Windows 유틸리티입니다.

## 버튼 동작

첫 네 버튼은 KR/JP 부팅 설치와 KR/JP 원클릭 실행입니다. 네 버튼은 같은 접근성·팝업·서비스 시작 흐름을 사용하고, 선택한 KR/JP에 맞는 게임 패키지만 바꿉니다.

- 접근성 서비스 목록을 비우거나 매번 껐다 켜지 않습니다. FGA 서비스가 이미 켜져 있으면 그대로 두고, 없을 때만 추가합니다.
- 부팅 자동화는 부팅당 한 번만 시작합니다. 부팅 설치 버튼은 같은 `service.d/fga_fix.sh`를 갱신하므로 한 앱플레이어에는 마지막으로 설치한 KR 또는 JP 하나가 등록됩니다.
- 업데이트 안내창은 Android UI 계층의 글자를 검사합니다. OCR은 사용하지 않습니다. 화면 좌상단 1/3 영역에 시작점이 있는 요소는 업데이트 판정에서 제외하며, 업데이트 문구와 닫기 선택지가 모두 확인될 때만 닫기를 시도합니다.
- `서비스 시작`은 화면 방향과 밀도로 계산한 우하단 좌표를 사용합니다. 좌표가 우하단 안전 영역을 벗어나면 누르지 않습니다. 화면 캡처 서비스가 확인된 뒤에만 게임을 실행합니다.
- Android 14 이상에서 화면 캡처 권한 확인창이 뜨면 직접 허용해야 할 수 있습니다.

## 요구 사항

- Windows 및 ADB 디버깅이 켜진 앱플레이어
- 부팅 자동화 설치/제거에는 앱플레이어 root 권한 필요
- 원클릭 즉시 실행은 root 없이 사용할 수 있음
- 지원 FGA 패키지: FGA-Modified, 정식/CI 빌드, 구버전 원본

## 사용

1. 앱플레이어를 켜고 홈 화면이 완전히 표시될 때까지 기다립니다.
2. `Final Release\AUTO_FGA_Final_Release\AUTO_FGA_Final_Release.exe`를 실행합니다.
3. 부팅 자동화를 원하면 KR 또는 JP 설치 버튼을 한 번 누른 뒤 앱플레이어를 재부팅합니다. 직접 실행할 때는 KR 또는 JP 원클릭 버튼을 누릅니다.

부팅 진행 로그는 MuMu의 `/data/local/tmp/fga_boot.log`에 기록됩니다.

## 빌드

```powershell
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean --distpath ".\Final Release" --workpath ".\build_final_release" .\AUTO_FGA.spec
```

빌드 결과는 `Final Release\AUTO_FGA_Final_Release` 폴더에 생성됩니다. 실행 파일 옆의 `_internal` 폴더도 함께 보관해야 합니다. GitHub Release에는 이 폴더를 보존하는 `.tar.gz` 파일을 제공합니다.
