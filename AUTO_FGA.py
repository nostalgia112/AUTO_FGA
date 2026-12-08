import os
import re
import subprocess
import tempfile
import threading
import tkinter as tk
from tkinter import messagebox

CREATE_NO_WINDOW = 0x08000000

# 딜레이(초). 화살표 버튼이 안 뜨고 게임만 켜지면 값을 늘려 보세요.
DELAY_A11Y_REBIND = 1.5    # 접근성 서비스를 껐다 켠 뒤 대기
DELAY_BEFORE_TAP = 2.5     # FGA 화면이 안정될 때까지 대기한 뒤 터치 시작
DELAY_BETWEEN_TAPS = 1.2   # [취소] 터치 -> [서비스 시작] 터치 사이
DELAY_BEFORE_GAME = 4      # [서비스 시작] 터치 -> 게임 실행 사이
SCRIPT_TIMEOUT = 60        # 기기에서 스크립트를 실행하는 adb 명령의 제한시간

# FGA 패키지명 (위에서부터 먼저 발견된 것을 사용)
FGA_PACKAGES = [
    "io.github.fate_grand_automata.cardcount",  # FGA-Modified (puruuun)
    "io.github.fate_grand_automata",            # 원본 FGA 정식 릴리스
    "io.github.fate_grand_automata.debug",      # 원본 FGA CI/nightly 빌드
    "com.mathewsachin.fategrandautomata",       # 구버전 원본
]

MANUAL_TEXT = """AUTO_FGA 사용 안내서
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
- adb를 찾지 못하는 앱플레이어는 소스(AUTO_FGA.py)의 ADB_CANDIDATES에 adb.exe 경로를 추가한 뒤 다시 빌드하면 됩니다.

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
2) AUTO_FGA.exe를 더블클릭하여 실행합니다.
3) 원하는 버튼을 클릭합니다. (작업 중에는 버튼이 잠기고, 하단 상태 표시에 진행 상황이 나옵니다.)

[버튼별 기능]

⚙ 부팅 자동화 설치 - 한그오 (KR) / 일그오 (JP)  [루트 필요]
   - 처음 한 번만 설치해 두면, 이후 앱플레이어를 켤 때마다 부팅 완료 직후 자동으로 FGA 권한을 연결하고 게임까지 실행합니다.
   - 설치 완료 팝업이 뜨면 앱플레이어를 한 번 재부팅해 주세요.

▶ 원클릭 즉시 실행 - 한그오 (KR) / 일그오 (JP)  [루트 없이도 가능]
   - 부팅 자동 실행을 설치하지 않고, 버튼을 누를 때만 즉시 실행합니다.
   - FGA 접근성 재연결 → 경고창 닫기 → [서비스 시작] 클릭 → 게임 실행까지 자동으로 처리됩니다.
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

- 화살표(플로팅) 버튼이 안 뜨고 게임만 실행되는 경우
  [서비스 시작]이 끝나기 전에 게임이 먼저 실행된 것입니다. AUTO_FGA.py 위쪽의 DELAY_ 값(특히 DELAY_BEFORE_TAP, DELAY_BEFORE_GAME)을 늘린 뒤 다시 빌드해 보세요.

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
    run_cmd([adb, "kill-server"])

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
            id_out = run_cmd([adb, "-s", dev, "shell", "su -c 'id'"])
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
    lock_name = "fga_boot.lock" if mode == "boot" else "fga_exec.lock"
    wait_boot = 'while [ "$(getprop sys.boot_completed)" != "1" ]; do\n  sleep 0.5\ndone\n' if mode == "boot" else ""
    force_stop = "am force-stop $PKG\n" if mode == "now" else ""
    max_loop = 40 if mode == "boot" else 30

    pkg_list = " ".join(FGA_PACKAGES)

    return f"""#!/system/bin/sh
{wait_boot}LOCK_FILE="/data/local/tmp/{lock_name}"
NOW=$(date +%s)
if [ -f "$LOCK_FILE" ]; then
  LAST=$(cat "$LOCK_FILE")
  DIFF=$((NOW - LAST))
  if [ "$DIFF" -lt 15 ]; then
    exit 0
  fi
fi
echo "$NOW" > "$LOCK_FILE"

# 1. 설치된 FGA 종류 자동 감지 (패키지명 정확히 일치)
PKG=""
for P in {pkg_list}; do
  if pm list packages | grep -qx "package:$P"; then
    PKG="$P"
    break
  fi
done
[ -z "$PKG" ] && exit 0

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
  while [ $TRY -lt 3 ]; do
    case "$(dumpsys window | grep mCurrentFocus | head -n 1)" in
      *com.android.vending*|*com.google.android.gms*) input keyevent 4; sleep 1 ;;
      *) return 0 ;;
    esac
    TRY=$((TRY + 1))
  done
}}

# 3. 액티비티 이름에 상관없이 런처 인텐트로 안전하게 실행
monkey -p $PKG -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1

COUNT=0
while ! dumpsys window | grep -q "$PKG"; do
  sleep 0.5
  COUNT=$((COUNT + 1))
  [ $COUNT -ge {max_loop} ] && break
done

settings --user 0 put secure enabled_accessibility_services ""
sleep {DELAY_A11Y_REBIND}
settings --user 0 put secure enabled_accessibility_services "$SVC"
settings --user 0 put secure accessibility_enabled 1

sleep {DELAY_BEFORE_TAP}
dismiss_popup
RES=$(wm size | grep -oE '[0-9]+x[0-9]+' | tail -n 1)
A=$(echo $RES | cut -d'x' -f1)
B=$(echo $RES | cut -d'x' -f2)
if [ "$A" -gt "$B" ]; then
  W=$A; H=$B
else
  W=$B; H=$A
fi

# 경고 팝업 [취소] 좌표 터치 후 우측 하단 [서비스 시작] 버튼 터치
input tap $((W * 58 / 100)) $((H * 74 / 100))
sleep {DELAY_BETWEEN_TAPS}
dismiss_popup
input tap $((W * 90 / 100)) $((H * 93 / 100))

sleep {DELAY_BEFORE_GAME}
monkey -p {game_pkg} -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
"""


class FgaManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AUTO_FGA")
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
            text="AUTO_FGA",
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
        win.title("AUTO_FGA 설명서")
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
                res = run_cmd([adb, "-s", dev, "shell", "su -c '[ -f /data/adb/service.d/fga_fix.sh ] && rm -f /data/adb/service.d/fga_fix.sh /data/local/tmp/fga_boot.lock /data/local/tmp/fga_exec.lock && echo DELETED'"])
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

        try:
            for dev, is_root in devices:
                if mode == "boot" and not is_root:
                    continue
                run_cmd([adb, "-s", dev, "push", tmp_path, "/data/local/tmp/fga_mgr.sh"])
                if mode == "boot":
                    run_cmd([adb, "-s", dev, "shell", "su -c 'mkdir -p /data/adb/service.d && cp -f /data/local/tmp/fga_mgr.sh /data/adb/service.d/fga_fix.sh && chmod 755 /data/adb/service.d/fga_fix.sh && rm -f /data/local/tmp/fga_mgr.sh'"])
                elif is_root:
                    run_cmd([adb, "-s", dev, "shell", "su -c 'chmod 755 /data/local/tmp/fga_mgr.sh && sh /data/local/tmp/fga_mgr.sh && rm -f /data/local/tmp/fga_mgr.sh'"], timeout=SCRIPT_TIMEOUT)
                else:
                    run_cmd([adb, "-s", dev, "shell", "chmod 755 /data/local/tmp/fga_mgr.sh && sh /data/local/tmp/fga_mgr.sh && rm -f /data/local/tmp/fga_mgr.sh"], timeout=SCRIPT_TIMEOUT)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

        if mode == "boot":
            self.root.after(0, lambda: self._finish("상태: 부팅 자동화 설치 완료", "info", "설치 완료", "AUTO_FGA가 설치되었습니다.\n앱플레이어를 재부팅해 주세요."))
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
