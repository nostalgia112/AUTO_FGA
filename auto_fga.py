import os
import re
import hashlib
import subprocess
import tempfile
import threading
import tkinter as tk
from tkinter import messagebox

CREATE_NO_WINDOW = 0x08000000

# 딜레이(초)
DELAY_BEFORE_TAP = 3       # FGA 화면이 안정될 때까지 대기
DELAY_BEFORE_GAME = 2      # 서비스 시작 확인 후 게임 실행 전 대기
SERVICE_START_TIMEOUT = 60 # 화면 캡처 승인 후 서비스 상태 확인 제한시간
SCRIPT_TIMEOUT = 150       # 서비스 시작 대기시간 포함
SERVICE_BUTTON_RIGHT_DP = 85  # FGA 버튼 중앙의 오른쪽 여백
SERVICE_BUTTON_BOTTOM_DP = 44 # FGA 버튼 중앙의 아래쪽 여백

# FGA 패키지명 (위에서부터 먼저 발견된 것을 사용)
FGA_PACKAGES = [
    "io.github.fate_grand_automata.cardcount",  # FGA-Modified (puruuun)
    "io.github.fate_grand_automata",            # 원본 FGA 정식 릴리스
    "io.github.fate_grand_automata.debug",      # 원본 FGA CI/nightly 빌드
    "com.mathewsachin.fategrandautomata",       # 구버전 원본
]

MANUAL_TEXT = """auto_fga 사용 안내서
==================================================

[프로그램 소개]
AUTO_FGA는 앱플레이어 환경에서 FGA의 접근성 권한, 화면 녹화(오버레이) 권한, 배터리 최적화 제외, 와이파이 절전 해제 등을 자동으로 연결하고, 한그오(KR)·일그오(JP)까지 한 번에 실행해 주는 Windows 전용 유틸리티입니다.

--------------------------------------------------
1. 필수 사전 설정 (중요)
--------------------------------------------------
사용 전에 아래 3가지를 확인해 주세요.

① 루트 권한(Root) 활성화 — 부팅 자동화를 쓸 때만 필요
   - 앱플레이어 [설정(톱니바퀴)] > [기타] 또는 [속성] > [루트 권한 켜기]
   - 설정을 바꾼 뒤에는 앱플레이어를 한 번 재부팅해 주세요.
   - 루트를 켜고 싶지 않다면 "4. 루트 없이 사용하기"를 참고하세요.

② ADB 디버깅 활성화 (필수)
   - 앱플레이어 [설정] > [기타] > [ADB 디버깅]을 '열기' 또는 '로컬 연결'로 설정
   - (참고: 최신 MuMu Player 12는 기본으로 켜져 있습니다.)

③ 앱플레이어에 FGA 설치
   - 아래 지원 버전 중 하나가 설치되어 있어야 합니다.

--------------------------------------------------
2. 지원 환경
--------------------------------------------------
[앱플레이어]
- 동작 확인: MuMu Player
- LD플레이어, 블루스택, 녹스의 adb 경로도 후보에 들어 있으나 실제 동작은 확인되지 않았습니다.
- adb를 찾지 못하는 앱플레이어는 소스(auto_fga.py)의 ADB_CANDIDATES에 adb.exe 경로를 추가한 뒤 다시 빌드하면 됩니다.

[FGA 버전] (자동 감지, 위에서부터 먼저 발견된 것을 사용)
1) FGA-Modified (io.github.fate_grand_automata.cardcount)
2) 원본 FGA 정식 릴리스 (io.github.fate_grand_automata)
3) 원본 FGA CI/nightly 빌드 (io.github.fate_grand_automata.debug)
4) 구버전 원본 FGA (com.mathewsachin.fategrandautomata)
※ 여러 버전이 함께 설치되어 있으면 위 순서대로 가장 먼저 발견된 하나만 사용합니다.

--------------------------------------------------
3. 사용 방법
--------------------------------------------------
1) 앱플레이어를 실행하고 홈 화면이 완전히 뜰 때까지 기다립니다.
2) auto_fga.exe를 더블클릭하여 실행합니다.
3) 원하는 버튼을 클릭합니다. (작업 중에는 버튼이 잠기고, 하단 상태 표시에 진행 상황이 나옵니다.)

[버튼별 기능]

⚙ 부팅 자동화 설치 - 한그오 (KR) / 일그오 (JP)  [루트 필요]
   - 선택한 게임(KR 또는 JP)의 부팅 자동화를 설치합니다. 두 버튼은 같은 설치 흐름을 사용하며, 한 앱플레이어에는 마지막으로 설치한 게임 하나가 등록됩니다.
   - 기존 접근성 서비스 설정을 보존하고, FGA가 목록에 없을 때만 추가합니다. 같은 부팅에서 중복 실행하지 않습니다.
   - 설치 완료 팝업이 뜨면 앱플레이어를 한 번 재부팅해 주세요.

▶ 원클릭 즉시 실행 - 한그오 (KR) / 일그오 (JP)  [루트 없이도 가능]
   - 부팅 자동 실행을 설치하지 않고, 버튼을 누를 때만 즉시 실행합니다.
   - KR/JP 모두 동일한 실행 흐름을 사용합니다. 기존 접근성 설정을 끄지 않고, FGA 서비스가 누락된 경우에만 추가합니다.
   - 업데이트 안내창은 UI 계층의 문구로 확인합니다. 좌상단 1/3 영역의 문구는 판정에서 제외하고, 업데이트와 닫기 선택지가 함께 확인될 때만 안내창 닫기를 시도합니다.
   - [서비스 시작]은 화면 방향과 밀도로 계산한 우하단 좌표만 누릅니다. 좌표가 우하단 범위를 벗어나면 터치하지 않습니다. 서비스가 시작됐는지 확인한 뒤에만 게임을 실행합니다.
   - Android 14 이상은 화면 캡처를 매 세션 승인해야 하므로 시스템 승인창이 뜨면 직접 허용해 주세요. 승인 전에는 페그오를 실행하지 않습니다.
   - 서비스 시작 상태를 확인하지 못하면 게임은 실행하지 않고 오류를 표시합니다.
   - 평소에는 일반 용도로 쓰다가 주회할 때만 켜고 싶은 분께 추천합니다.

🗑 부팅 자동화 제거 (원상복구)  [루트 필요]
   - '부팅 자동화 설치'로 등록한 자동 실행 기능을 삭제합니다.
   - 제거 완료 팝업이 뜬 뒤 앱플레이어를 재부팅하면 원래 상태로 돌아갑니다.

--------------------------------------------------
4. 루트 없이 사용하기
--------------------------------------------------
- 루트가 없는 앱플레이어에서는 '원클릭 즉시 실행'만 사용할 수 있습니다. ADB 디버깅만 켜 두면 되고, 루트 여부는 프로그램이 자동으로 판단합니다.
- 루트가 없는 상태에서 '부팅 자동화 설치'를 누르면 안내창이 뜨고 아무것도 설치되지 않습니다.
- 앱플레이어를 켤 때마다 자동으로 실행하는 기능은 루트가 있어야 합니다. 루트를 쓰지 않는다면 앱플레이어를 켠 뒤 '원클릭 즉시 실행'을 한 번 눌러 주세요.
- AUTO_FGA 없이 직접 설정하는 방법: FGA 앱에서 접근성 서비스를 켜고, 다른 앱 위에 표시(오버레이) 권한을 허용한 뒤, [서비스 시작]을 눌러 화면 녹화 허용 창에서 허용합니다. 이는 FGA의 기본 사용법이며 루트도 ADB도 필요 없습니다.
- 루트 없는 방식은 최근에 추가된 기능이라 앱플레이어 환경에 따라 동작하지 않을 수 있습니다. 동작하지 않으면 위의 수동 방법을 사용해 주세요.

--------------------------------------------------
5. 문제 해결
--------------------------------------------------
- "ADB 미발견" 오류
  앱플레이어의 adb.exe를 찾지 못한 경우입니다. 2번의 ADB_CANDIDATES에 경로를 추가하거나, adb.exe가 있는 폴더를 시스템 PATH에 등록해 보세요.

- "활성 기기 없음" 오류
  앱플레이어가 실행 중인지, ADB 디버깅이 켜져 있는지 다시 확인해 주세요. (설정을 바꾼 뒤 재부팅했는지도 확인)

- 버튼을 눌러도 FGA가 실행되지 않는 경우
  앱플레이어에 지원 버전의 FGA가 설치되어 있는지 확인해 주세요.

- 우측 상단의 접근성 상태 알림이 반복되는 경우
  새 버전은 기존 접근성 목록을 초기화하지 않습니다. FGA가 이미 켜져 있으면 설정을 다시 쓰지 않습니다. 부팅 자동화는 부팅마다 한 번만 실행하고, 진행 로그는 `/data/local/tmp/fga_boot.log`에서 확인할 수 있습니다.

- 화살표(플로팅) 버튼이 안 뜨는 경우
  AUTO_FGA는 현재 화면 방향과 밀도로 우하단 [서비스 시작] 위치를 계산하며, 화면 좌표가 우하단 범위에 들지 않으면 터치하지 않습니다. Android 14 이상에서는 화면 캡처 승인을 직접 해야 합니다. 승인 후에도 화면 캡처 서비스가 확인되지 않으면 게임을 실행하지 않습니다.

- 업데이트 안내창 때문에 [서비스 시작]이 안 눌리는 경우
  FGA는 실행할 때마다 구글 플레이에서 새 버전을 확인하고, 있으면 업데이트 안내창을 띄웁니다. AUTO_FGA가 이 창을 뒤로가기로 닫도록 처리했지만 환경에 따라 닫히지 않을 수 있습니다. 그럴 때는 FGA를 최신 버전으로 업데이트하거나, FGA 설정의 '업데이트 확인'을 꺼 주세요.

- FGA가 1턴 후 멈추는 경우
  FGA 고급 설정의 '루트 권한으로 스크린샷 하기'가 켜져 있으면 끄고, 서비스를 껐다 다시 켜 보세요. 이 옵션은 녹스(안드로이드 7)용이며, 켜져 있으면 FGA가 직접 su로 화면을 캡처합니다.
"""

ADB_CANDIDATES = [
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "adb.exe"),
    r"C:\Program Files\Netease\MuMuPlayer\nx_main\adb.exe",
    r"C:\Program Files\Netease\MuMu\nx_main\adb.exe",
    r"C:\Program Files\Netease\MuMuPlayerGlobal-12.0\shell\adb.exe",
    r"C:\LDPlayer\LDPlayer9\adb.exe",
    r"C:\LDPlayer\LDPlayer4.0\adb.exe",
    r"D:\LDPlayer\LDPlayer9\adb.exe",
    r"C:\Program Files\BlueStacks_nxt\HD-Adb.exe",
    r"C:\Program Files (x86)\Nox\bin\nox_adb.exe",
]


def run_cmd(cmd_list, timeout=15):
    try:
        res = subprocess.run(
            cmd_list,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="ignore",
            creationflags=CREATE_NO_WINDOW,
            timeout=timeout,
        )
        return res.stdout.strip()
    except Exception:
        return ""


def find_adb():
    for path in ADB_CANDIDATES:
        if os.path.exists(path):
            return path
    which = run_cmd(["where", "adb.exe"])
    if which:
        return which.splitlines()[0].strip()
    return None


def get_active_devices(adb):
    """연결된 앱플레이어를 [(기기, 루트 여부)]로 반환."""
    netstat_out = run_cmd(["netstat", "-ano"])
    ports = set()
    for line in netstat_out.splitlines():
        if "LISTENING" in line:
            m = re.search(r"127\.0\.0\.1:(16\d{3}|5555|5557|5559|62001)\b", line)
            if m:
                ports.add(m.group(1))

    for port in ports:
        run_cmd([adb, "connect", f"127.0.0.1:{port}"])

    devices_out = run_cmd([adb, "devices"])
    valid_devices = []
    seen_boot_ids = set()

    for line in devices_out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            dev = parts[0]
            # MuMu exposes root directly through adbd; other emulators may require su.
            id_out = run_cmd([adb, "-s", dev, "shell", "id"])
            is_root = "uid=0" in id_out
            if not is_root:
                id_out = run_cmd([adb, "-s", dev, "shell", "su -c id"])
                is_root = "uid=0" in id_out
            # 루트가 없을 때는 앱플레이어 주소만 대상으로 (USB로 연결된 실제 폰 보호)
            if not is_root and not dev.startswith(("127.0.0.1:", "emulator-")):
                continue
            boot_id = run_cmd([adb, "-s", dev, "shell", "cat /proc/sys/kernel/random/boot_id"]).strip()
            if not boot_id:
                boot_id = dev
            if boot_id not in seen_boot_ids:
                seen_boot_ids.add(boot_id)
                valid_devices.append((dev, is_root))

    return valid_devices


def build_linux_script(mode, game_pkg):
    wait_boot = 'while [ "$(getprop sys.boot_completed)" != "1" ]; do\n  sleep 0.5\ndone\n' if mode == "boot" else ""
    force_stop = "am force-stop $PKG\n" if mode == "now" else ""
    max_loop = 40 if mode == "boot" else 30
    dismiss_tries = 8 if mode == "boot" else 3
    dismiss_fga_prompt = r'''dismiss_fga_prompt() {
  FOCUS=$(dumpsys window | grep -E 'mCurrentFocus|mFocusedApp')
  case "$FOCUS" in *"$PKG"*) ;; *) return 1 ;; esac
  UI_FILE=/data/local/tmp/fga_ui_hierarchy.xml
  rm -f "$UI_FILE"
  uiautomator dump "$UI_FILE" >/dev/null 2>&1
  if [ ! -s "$UI_FILE" ]; then
    rm -f "$UI_FILE"
    return 1
  fi
  FILTERED_UI_FILE=/data/local/tmp/fga_ui_filtered.xml
  : > "$FILTERED_UI_FILE"
  grep -o '<node[^>]*>' "$UI_FILE" | while IFS= read -r NODE; do
    BOUNDS=$(printf '%s\n' "$NODE" | sed -n 's/.*bounds="\[\([0-9][0-9]*\),\([0-9][0-9]*\)\]\[\([0-9][0-9]*\),\([0-9][0-9]*\)\]".*/\1 \2 \3 \4/p')
    [ -n "$BOUNDS" ] || continue
    set -- $BOUNDS
    X1=$1; Y1=$2; X2=$3; Y2=$4
    if [ "$X1" -lt "$((W / 3))" ] && [ "$Y1" -lt "$((H / 3))" ]; then
      continue
    fi
    printf '%s\n' "$NODE" >> "$FILTERED_UI_FILE"
  done
  if grep -Eiq '(text|content-desc)="[^"]*(update|new version|upgrade|업데이트|새 버전|更新|アップデート|新しいバージョン)' "$FILTERED_UI_FILE"; then
    if grep -Eiq '(text|content-desc)="[^"]*(later|not now|cancel|skip|ignore|close|no thanks|not yet|decline|나중에|취소|건너뛰기|무시|닫기|아니요|キャンセル|後で|スキップ|無視|閉じる|いいえ)' "$FILTERED_UI_FILE" || grep -Eiq '(text|content-desc)="(OK|Okay|Confirm|확인|確認)"' "$FILTERED_UI_FILE"; then
      input tap "$DISMISS_X" "$DISMISS_Y"
      sleep 0.8
      rm -f "$UI_FILE" "$FILTERED_UI_FILE"
      echo "AUTO_FGA_UPDATE_PROMPT_DISMISSED $(date)"
      return 0
    fi
  fi
  rm -f "$UI_FILE" "$FILTERED_UI_FILE"
  return 1
}
'''
    before_service_tap = "  dismiss_fga_prompt\n"
    wait_dismiss = "    dismiss_popup\n"
    retry_service_tap = '''if [ "$WAITED" -gt 0 ] && [ $((WAITED % 5)) -eq 0 ] && [ "$RETRY_COUNT" -lt 3 ]; then
  dismiss_popup
  if tap_service_start; then
    RETRY_COUNT=$((RETRY_COUNT + 1))
    echo "AUTO_FGA_SERVICE_BUTTON_RETRY $RETRY_COUNT $(date)"
  fi
fi
'''
    accessibility_setup = '''ENABLED=$(settings --user 0 get secure enabled_accessibility_services)
case "$ENABLED" in null|"") ENABLED="" ;; esac
case ":$ENABLED:" in
  *":$SVC:"*) ;;
  *)
    if [ -n "$ENABLED" ]; then ENABLED="$ENABLED:$SVC"; else ENABLED="$SVC"; fi
    settings --user 0 put secure enabled_accessibility_services "$ENABLED"
    ;;
esac
settings --user 0 put secure accessibility_enabled 1
COUNT=0
while ! dumpsys accessibility | sed -n '/Bound services:/,/Enabled services:/p' | grep -Fq "$SVC" && [ "$COUNT" -lt 10 ]; do
  sleep 1
  COUNT=$((COUNT + 1))
done
if ! dumpsys accessibility | sed -n '/Bound services:/,/Enabled services:/p' | grep -Fq "$SVC"; then
  echo AUTO_FGA_ACCESSIBILITY_NOT_BOUND
  exit 14
fi
echo "AUTO_FGA_ACCESSIBILITY_BOUND $(date)"
'''
    if mode == "boot":
        lock_setup = '''BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)
LOCK_DIR="/data/local/tmp/fga_boot_${BOOT_ID}.lock"
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  echo "AUTO_FGA_DUPLICATE_BOOT_SKIPPED $(date)"
  exit 0
fi
'''
        boot_log = '''LOG_FILE="/data/local/tmp/fga_boot.log"
exec >> "$LOG_FILE" 2>&1
'''
        boot_start_log = 'echo "AUTO_FGA_BOOT_START $(date)"\n'
    else:
        lock_setup = '''LOCK_DIR=/data/local/tmp/fga_exec.lock
NOW=$(date +%s)
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  LAST=$(cat "$LOCK_DIR/time" 2>/dev/null)
  if [ -n "$LAST" ] && [ "$NOW" -ge "$LAST" ] && [ "$((NOW - LAST))" -lt 15 ]; then exit 0; fi
  rm -rf "$LOCK_DIR"
  mkdir "$LOCK_DIR" 2>/dev/null || exit 0
fi
echo "$NOW" > "$LOCK_DIR/time"
'''
        boot_log = ""
        boot_start_log = ""

    pkg_list = " ".join(FGA_PACKAGES)

    return f"""#!/system/bin/sh
{boot_log}{wait_boot}{lock_setup}{boot_start_log}

# 1. 설치된 FGA 종류 자동 감지 (패키지명 정확히 일치)
PKG=""
for P in {pkg_list}; do
  if pm list packages | grep -qx "package:$P"; then
    PKG="$P"
    break
  fi
done
[ -z "$PKG" ] && exit 0
echo "AUTO_FGA_PACKAGE $PKG $(date)"

# 2. 해당 패키지의 실제 접근성 서비스 클래스명 자동 추출
SVC=$(dumpsys package $PKG | grep -oE "$PKG/[a-zA-Z0-9_.]+(TapperService|accessibility\\.ScriptRunnerService)" | head -n 1)
if [ -z "$SVC" ]; then
  case "$PKG" in
    com.mathewsachin.*) SVC="$PKG/com.mathewsachin.fategrandautomata.accessibility.ScriptRunnerService" ;;
    *) SVC="$PKG/io.github.fate_grand_automata.accessibility.TapperService" ;;
  esac
fi

{force_stop}cmd appops set $PKG ACCESS_RESTRICTED_SETTINGS allow
cmd appops set $PKG PROJECT_MEDIA allow
cmd appops set $PKG SYSTEM_ALERT_WINDOW allow
dumpsys deviceidle whitelist +$PKG
settings put global wifi_sleep_policy 2
settings put global wifi_scan_always_enabled 0

# FGA 위에 구글 플레이 업데이트 안내창 등이 떠 있으면 뒤로가기로 닫기
dismiss_popup() {{
  TRY=0
  while [ $TRY -lt {dismiss_tries} ]; do
    case "$(dumpsys window | grep mCurrentFocus | head -n 1)" in
      *com.android.vending*|*com.google.android.gms*) input keyevent 4; sleep 0.5 ;;
      *) return 0 ;;
    esac
    TRY=$((TRY + 1))
  done
}}
{dismiss_fga_prompt}

# 3. 액티비티 이름에 상관없이 런처 인텐트로 안전하게 실행
monkey -p $PKG -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1

COUNT=0
while ! dumpsys window | grep -q "$PKG"; do
  sleep 0.5
  COUNT=$((COUNT + 1))
  [ $COUNT -ge {max_loop} ] && break
done

{accessibility_setup}

sleep {DELAY_BEFORE_TAP}
dismiss_popup

# 화면 회전과 밀도를 반영해 FGA 우측 아래 버튼 위치를 계산한다.
RES=$(wm size | grep -oE '[0-9]+x[0-9]+' | tail -n 1)
RAW_W=$(echo "$RES" | cut -d'x' -f1)
RAW_H=$(echo "$RES" | cut -d'x' -f2)
ROT=""
ROT_WAIT=0
while [ "$ROT_WAIT" -lt 20 ]; do
  ROT=$(dumpsys input | grep -m 1 -oE 'orientation=[0-3]' | cut -d= -f2)
  case "$ROT" in 1|3) break ;; esac
  sleep 1
  ROT_WAIT=$((ROT_WAIT + 1))
done
DENSITY=$(wm density | grep -oE '[0-9]+' | tail -n 1)
if [ "$ROT" = "1" ] || [ "$ROT" = "3" ]; then
  W=$((RAW_W > RAW_H ? RAW_W : RAW_H))
  H=$((RAW_W < RAW_H ? RAW_W : RAW_H))
else
  W=$((RAW_W < RAW_H ? RAW_W : RAW_H))
  H=$((RAW_W > RAW_H ? RAW_W : RAW_H))
fi
if [ -z "$W" ] || [ -z "$H" ] || [ -z "$DENSITY" ]; then
  echo "AUTO_FGA_BAD_DISPLAY size=$RES rotation=$ROT"
  echo AUTO_FGA_START_BUTTON_NOT_FOUND
  exit 12
fi
TAP_X=$((W - {SERVICE_BUTTON_RIGHT_DP} * DENSITY / 160))
TAP_Y=$((H - {SERVICE_BUTTON_BOTTOM_DP} * DENSITY / 160))
if [ "$TAP_X" -lt "$((W * 2 / 3))" ] || [ "$TAP_Y" -lt "$((H * 2 / 3))" ]; then
  echo "AUTO_FGA_UNSAFE_SERVICE_COORDS x=$TAP_X y=$TAP_Y size=$W,$H"
  echo AUTO_FGA_START_BUTTON_NOT_FOUND
  exit 12
fi
DISMISS_X=$((W * 58 / 100))
DISMISS_Y=$((H * 74 / 100))
echo "AUTO_FGA_TAP_COORDS size=$RES rotation=$ROT density=$DENSITY dismiss=$DISMISS_X,$DISMISS_Y service=$TAP_X,$TAP_Y"
tap_service_start() {{
  FOCUS=$(dumpsys window | grep -E 'mCurrentFocus|mFocusedApp')
  case "$FOCUS" in
    *"$PKG"*) input tap "$TAP_X" "$TAP_Y" ;;
    *) return 1 ;;
  esac
  echo "AUTO_FGA_SERVICE_BUTTON_TAPPED_AT $TAP_X,$TAP_Y $(date)"
}}

STARTED=0
TAPPED=0
TRY=0
while [ "$TRY" -lt 2 ]; do
  if dumpsys media_projection | grep -Fq "$PKG"; then
    STARTED=1
    break
  fi
  dismiss_popup
{before_service_tap}  if [ "$TAPPED" -eq 0 ] && tap_service_start; then
    TAPPED=1
    echo "AUTO_FGA_SERVICE_BUTTON_TAPPED $(date)"
  fi
  WAITED=0
  RETRY_COUNT=0
  while [ "$WAITED" -lt {SERVICE_START_TIMEOUT} ]; do
{wait_dismiss}    sleep 1
    if dumpsys media_projection | grep -Fq "$PKG"; then
      STARTED=1
      echo "AUTO_FGA_PROJECTION_ACTIVE $(date)"
      break
    fi
{retry_service_tap}
    WAITED=$((WAITED + 1))
  done
  [ "$STARTED" -eq 1 ] && break
  TRY=$((TRY + 1))
  sleep 2
done

if [ "$STARTED" -ne 1 ]; then
  if [ "$TAPPED" -eq 1 ]; then
    echo AUTO_FGA_MEDIA_PROJECTION_NOT_ACTIVE
    exit 13
  fi
  echo AUTO_FGA_SERVICE_START_FAILED
  exit 12
fi
echo AUTO_FGA_SERVICE_STARTED
sleep {DELAY_BEFORE_GAME}
echo "AUTO_FGA_GAME_LAUNCH {game_pkg} $(date)"
monkey -p {game_pkg} -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
"""


class FgaManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("auto_fga")
        self.root.geometry("420x450")
        self.root.resizable(False, False)
        self.root.configure(bg="#1E2026")

        self.buttons = []
        self.manual_win = None

        menubar = tk.Menu(self.root)
        menubar.add_command(label="설명서", command=self.show_manual)
        self.root.config(menu=menubar)

        self._build_ui()

    def _build_ui(self):
        tk.Label(
            self.root,
            text="auto_fga",
            font=("맑은 고딕", 14, "bold"),
            fg="#FFFFFF",
            bg="#1E2026",
        ).pack(pady=(20, 4))

        tk.Label(
            self.root,
            text="지원: 순정 FGA & FGA(mod) 자동 감지 | ADB 필수",
            font=("맑은 고딕", 9),
            fg="#B0BEC5",
            bg="#1E2026",
        ).pack(pady=(0, 18))

        menu_items = [
            ("⚙  부팅 자동화 설치 - 한그오 (KR)", "#2E7D32", "boot_kr"),
            ("⚙  부팅 자동화 설치 - 일그오 (JP)", "#1565C0", "boot_jp"),
            ("▶  원클릭 즉시 실행 - 한그오 (KR)", "#2E7D32", "now_kr"),
            ("▶  원클릭 즉시 실행 - 일그오 (JP)", "#1565C0", "now_jp"),
            ("🗑  부팅 자동화 제거 (원상복구)", "#B71C1C", "remove"),
        ]

        for text, color, action in menu_items:
            btn = tk.Button(
                self.root,
                text=text,
                font=("맑은 고딕", 10, "bold"),
                fg="#FFFFFF",
                bg=color,
                activebackground=color,
                activeforeground="#FFFFFF",
                relief="flat",
                cursor="hand2",
                width=36,
                height=2,
                command=lambda a=action: self.start_task(a),
            )
            btn.pack(pady=6)
            self.buttons.append(btn)

        self.status_var = tk.StringVar(value="상태: 대기 중 (원하는 버튼을 클릭하세요)")
        tk.Label(
            self.root,
            textvariable=self.status_var,
            font=("맑은 고딕", 9),
            fg="#81D4FA",
            bg="#1E2026",
        ).pack(pady=(16, 0))

    def show_manual(self):
        if self.manual_win is not None and self.manual_win.winfo_exists():
            self.manual_win.lift()
            self.manual_win.focus_force()
            return

        win = tk.Toplevel(self.root)
        win.title("auto_fga 설명서")
        win.geometry("640x560")
        win.configure(bg="#1E2026")

        scroll = tk.Scrollbar(win)
        scroll.pack(side="right", fill="y")
        text = tk.Text(
            win,
            wrap="word",
            font=("맑은 고딕", 10),
            bg="#262A33",
            fg="#E0E0E0",
            relief="flat",
            padx=14,
            pady=12,
            yscrollcommand=scroll.set,
        )
        text.pack(side="left", fill="both", expand=True)
        scroll.config(command=text.yview)
        text.insert("1.0", MANUAL_TEXT)
        text.config(state="disabled")
        self.manual_win = win

    def set_ui_state(self, enabled, status_text):
        state = "normal" if enabled else "disabled"
        for btn in self.buttons:
            btn.config(state=state)
        self.status_var.set(status_text)

    def start_task(self, action):
        self.set_ui_state(False, "상태: 앱플레이어 탐색 및 작업 중...")
        threading.Thread(target=self._worker, args=(action,), daemon=True).start()

    def _worker(self, action):
        adb = find_adb()
        if not adb:
            self.root.after(0, lambda: self._finish("상태: 오류 (ADB 미발견)", "error", "실행 오류", "adb.exe를 찾지 못했습니다.\n앱플레이어 폴더에 넣고 실행해 주세요."))
            return

        devices = get_active_devices(adb)
        if not devices:
            self.root.after(0, lambda: self._finish("상태: 오류 (활성 기기 없음)", "error", "실행 오류", "ADB 디버깅이 켜진 활성 앱플레이어를 찾지 못했습니다."))
            return
        root_devices = [dev for dev, is_root in devices if is_root]

        if action == "remove":
            deleted = 0
            for dev in root_devices:
                remove_command = "[ -f /data/adb/service.d/fga_fix.sh ] && rm -f /data/adb/service.d/fga_fix.sh /data/local/tmp/fga_boot.lock /data/local/tmp/fga_exec.lock && echo DELETED"
                if "uid=0" in run_cmd([adb, "-s", dev, "shell", "id"]):
                    res = run_cmd([adb, "-s", dev, "shell", remove_command])
                else:
                    res = run_cmd([adb, "-s", dev, "shell", f"su -c '{remove_command}'"])
                if "DELETED" in res:
                    deleted += 1
            if deleted == 0:
                self.root.after(0, lambda: self._finish("상태: 설치된 자동화 없음", "info", "안내", "AUTO_FGA가 설치되지 않았습니다."))
            else:
                self.root.after(0, lambda: self._finish("상태: 자동화 제거 완료", "info", "제거 완료", "제거가 완료되었습니다.\n앱플레이어를 재부팅해 주세요."))
            return

        mode = "boot" if action.startswith("boot_") else "now"
        if mode == "boot" and not root_devices:
            self.root.after(0, lambda: self._finish("상태: 루트 필요 (부팅 자동화)", "error", "루트 권한 필요", "부팅 자동화는 루트 권한이 있어야 설치할 수 있습니다.\n루트 없이 쓰려면 '원클릭 즉시 실행'을 사용해 주세요."))
            return
        pkg = "com.netmarble.fgok" if action.endswith("_kr") else "com.aniplex.fategrandorder"
        sh_script = build_linux_script(mode, pkg)

        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".sh", encoding="utf-8", newline="\n") as tmp:
            tmp.write(sh_script)
            tmp_path = tmp.name

        result = ""
        try:
            for dev, is_root in devices:
                if mode == "boot" and not is_root:
                    continue
                if mode == "boot":
                    remote_script = "/data/adb/service.d/fga_fix.sh"
                    root_id = run_cmd([adb, "-s", dev, "shell", "id"], timeout=10)
                    if "uid=0" in root_id:
                        run_cmd([adb, "-s", dev, "push", tmp_path, remote_script], timeout=20)
                        run_cmd([adb, "-s", dev, "shell", "chmod", "755", remote_script], timeout=10)
                        verify_command = f"test -x {remote_script} && sha256sum {remote_script}"
                        installed = run_cmd([adb, "-s", dev, "shell", verify_command], timeout=10)
                    else:
                        run_cmd([adb, "-s", dev, "push", tmp_path, "/data/local/tmp/fga_mgr.sh"], timeout=20)
                        run_cmd([adb, "-s", dev, "shell", "su -c 'mkdir -p /data/adb/service.d && cp -f /data/local/tmp/fga_mgr.sh /data/adb/service.d/fga_fix.sh && chmod 755 /data/adb/service.d/fga_fix.sh'"])
                        verify_command = f"test -x {remote_script} && sha256sum {remote_script}"
                        installed = run_cmd([adb, "-s", dev, "shell", f"su -c '{verify_command}'"], timeout=10)
                    expected_hash = hashlib.sha256(sh_script.encode("utf-8")).hexdigest()
                    run_cmd([adb, "-s", dev, "shell", "rm", "-f", "/data/local/tmp/fga_mgr.sh"])
                    if expected_hash in installed:
                        result = "AUTO_FGA_BOOT_SCRIPT_INSTALLED"
                elif is_root:
                    run_cmd([adb, "-s", dev, "push", tmp_path, "/data/local/tmp/fga_mgr.sh"])
                    run_command = "chmod 755 /data/local/tmp/fga_mgr.sh && sh /data/local/tmp/fga_mgr.sh && rm -f /data/local/tmp/fga_mgr.sh"
                    if "uid=0" in run_cmd([adb, "-s", dev, "shell", "id"]):
                        result = run_cmd([adb, "-s", dev, "shell", run_command], timeout=SCRIPT_TIMEOUT)
                    else:
                        result = run_cmd([adb, "-s", dev, "shell", f"su -c '{run_command}'"], timeout=SCRIPT_TIMEOUT)
                else:
                    run_cmd([adb, "-s", dev, "push", tmp_path, "/data/local/tmp/fga_mgr.sh"])
                    result = run_cmd([adb, "-s", dev, "shell", "chmod 755 /data/local/tmp/fga_mgr.sh && sh /data/local/tmp/fga_mgr.sh && rm -f /data/local/tmp/fga_mgr.sh"], timeout=SCRIPT_TIMEOUT)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

        if mode == "boot":
            if result != "AUTO_FGA_BOOT_SCRIPT_INSTALLED":
                self.root.after(0, lambda: self._finish("상태: 부팅 자동화 설치 실패", "error", "설치 실패", "부팅 스크립트를 service.d에 기록하지 못했습니다. MuMu 루트 권한과 ADB 연결을 확인해 주세요."))
            else:
                self.root.after(0, lambda: self._finish("상태: 부팅 자동화 설치 완료", "info", "설치 완료", "AUTO_FGA가 설치되었습니다.\n앱플레이어를 재부팅해 주세요."))
        else:
            if "AUTO_FGA_SERVICE_STARTED" not in result:
                if "AUTO_FGA_MEDIA_PROJECTION_NOT_ACTIVE" in result:
                    error_body = "[서비스 시작]을 눌렀지만 화면 캡처 권한이 승인되지 않았습니다. MuMu의 Android 화면에 나타난 화면 캡처 허용 창에서 직접 허용한 뒤 다시 실행해 주세요. 게임은 실행하지 않았습니다."
                elif "AUTO_FGA_START_BUTTON_NOT_FOUND" in result or "AUTO_FGA_SERVICE_START_FAILED" in result:
                    error_body = "FGA가 화면 앞에 있지 않거나 서비스 시작 위치를 계산하지 못했습니다. FGA 메인 화면을 직접 연 뒤 다시 실행해 주세요. 게임은 실행하지 않았습니다."
                else:
                    error_body = "FGA 서비스 시작을 확인하지 못했습니다. MuMu 화면의 권한 안내를 확인한 뒤 다시 실행해 주세요. 게임은 실행하지 않았습니다."
                self.root.after(0, lambda: self._finish("상태: 서비스 시작 확인 실패", "error", "FGA 서비스가 시작되지 않았습니다", error_body))
            else:
                self.root.after(0, lambda: self._finish("상태: FGA 및 게임 즉시 실행 완료", None, None, None))

    def _finish(self, status_text, msg_type, title, body):
        self.set_ui_state(True, status_text)
        if msg_type == "error":
            messagebox.showerror(title, body)
        elif msg_type == "info":
            messagebox.showinfo(title, body)


if __name__ == "__main__":
    root = tk.Tk()
    FgaManagerApp(root)
    root.mainloop()
