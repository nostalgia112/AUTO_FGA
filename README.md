# AUTO_FGA

앱플레이어(MuMu Player 등)에서 [FGA](https://github.com/Fate-Grand-Automata/FGA) 또는 [FGA-Modified](https://github.com/puruuun/FGA-Modified)의 권한을 ADB로 자동 연결하고, 한그오(KR)/일그오(JP)까지 한 번에 실행해 주는 Windows용 유틸리티입니다.

- 부팅 자동화 설치 / 원클릭 즉시 실행 / 부팅 자동화 제거
- 설치된 FGA 종류를 자동 감지 (FGA-Modified, 원본 정식/CI 빌드, 구버전 원본)
- 자세한 사용법은 프로그램 메뉴의 **설명서** 또는 [AUTO_FGA.txt](AUTO_FGA.txt) 참고

## 요구 사항
- Windows, Python 3 (tkinter 포함)
- ADB 디버깅이 켜진 앱플레이어 (부팅 자동화 기능은 루트 권한도 필요, '원클릭 즉시 실행'은 루트 없이도 가능)

## 빌드
```
python -m pip install pyinstaller
python -m PyInstaller --onefile --noconsole AUTO_FGA.py
```
빌드 결과는 `dist\AUTO_FGA.exe`에 생성됩니다. exe는 저장소에 커밋하지 않고 GitHub Releases로 배포하는 것을 권장합니다.
