#!/usr/bin/env python3
"""Does the Blowhorn Chrome extension reach its native host on Windows? Run on the Windows runner.

Installs a published preview installer silently into a throwaway folder, registers the native host
for the runner's user (`chrome extension-install`), starts installed Google Chrome on a throwaway
`--user-data-dir` with the unpacked extension folder the installer ships, and looks for the host
program Chrome starts when the extension's worker connects (`chrome.runtime.connectNative`). Then it
stops Chrome, removes the registry entry and uninstalls.

Chrome 137+ only takes an unpacked extension over `--remote-debugging-pipe` with
`--enable-unsafe-extension-debugging` (`Extensions.loadUnpacked`), so this speaks the DevTools pipe
protocol itself: UTF-8 JSON messages, each ended by a NUL byte, over two inheritable handles named
by `--remote-debugging-io-pipes=<read>,<write>`, the Windows form of Linux's fds 3 and 4.

This site is public and the product is private: each check prints a fixed label and ok or failed, and
at most Chrome's own one-line DevTools error. Nothing the product prints is echoed. It never opens
or signs in to any website: Chrome stays on about:blank in a profile that is deleted afterwards.

While that Chrome runs it also reads it through the engine's own Chrome commands: `chrome status` (installed, its
version, running, its profile list readable), `chrome profiles` and `chrome map` against a loopback stand-in Cloud
that answers one made-up profile, and whether the pairing page `chrome map` hands off reaches that Chrome's Default
profile; once Chrome is stopped, `chrome status` must read it as not running.

Usage: chrome_lab.py <installer.exe>
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CHROME = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Google" / "Chrome" / "Application" / "chrome.exe"
HOST_KEY = r"HKCU\Software\Google\Chrome\NativeMessagingHosts\com.blowhorn.chrome_extension"
HOST_PROGRAM = "blowhorn-host.exe"
SERVICE_TASK = "ai.blowhorn.service"
TIMEOUT = 300
HOST_WAIT_S = 45
# Chrome writes a new profile's `Local State` a few seconds after it starts.
LOCAL_STATE_WAIT_S = 60
# The one Blowhorn profile the stand-in Cloud answers: made-up ids, no account behind them.
ORGANIZATION = "11111111-1111-4111-8111-111111111111"
LAB_PROFILE = "lab"
PROFILES = {
    "totalCount": 1,
    "page": 0,
    "pageSize": 100,
    "profiles": [
        {
            "id": "aaaaaaaa-0000-4000-8000-000000000001",
            "name": LAB_PROFILE,
            "organizationId": ORGANIZATION,
            "owner": "44444444-4444-4444-8444-444444444444",
            "createdAt": "2026-11-01T10:00:00Z",
            "updatedAt": "2026-11-02T10:00:00Z",
        }
    ],
}
# The pairing page `chrome map` opens: the store extension's own page, never a website.
PAIRING_PREFIX = "chrome-extension://fcflpiagmpcfifgknledeknedfopnapf/"


def say(label, ok, why=""):
    print(f"lab: {label}: {'ok' if ok else 'failed'}{f' ({why})' if why and not ok else ''}", flush=True)
    return ok


def run(argv, env=None):
    try:
        return subprocess.run(argv, env=env, capture_output=True, text=True, timeout=TIMEOUT, check=False, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return None


class Pipe:
    """The DevTools pipe to a Chrome started by `start`."""

    def __init__(self, argv):
        to_chrome_r, self.to_chrome_w = os.pipe()
        self.from_chrome_r, from_chrome_w = os.pipe()
        import msvcrt  # Windows only; imported here so the module's pure parts load anywhere for their tests

        theirs = [msvcrt.get_osfhandle(to_chrome_r), msvcrt.get_osfhandle(from_chrome_w)]
        for handle in theirs:
            os.set_handle_inheritable(handle, True)
        startup = subprocess.STARTUPINFO(lpAttributeList={"handle_list": theirs})
        self.proc = subprocess.Popen(
            argv + [f"--remote-debugging-io-pipes={theirs[0]},{theirs[1]}"],
            startupinfo=startup,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        os.close(to_chrome_r)
        os.close(from_chrome_w)
        self.buffer = b""
        self.next_id = 0

    def call(self, method, params=None, timeout=30):
        self.next_id += 1
        want = self.next_id
        os.write(self.to_chrome_w, json.dumps({"id": want, "method": method, "params": params or {}}).encode() + b"\0")
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            while b"\0" in self.buffer:
                raw, self.buffer = self.buffer.split(b"\0", 1)
                try:
                    message = json.loads(raw)
                except ValueError:
                    continue
                if message.get("id") == want:
                    return message
            chunk = os.read(self.from_chrome_r, 65536)
            if not chunk:
                return None
            self.buffer += chunk
        return None

    def stop(self):
        run(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)])
        for fd in (self.to_chrome_w, self.from_chrome_r):
            try:
                os.close(fd)
            except OSError:
                pass


def service_task():
    """The name of the per-user service task (its name carries the user's id after the label), or None."""
    listed = run(["schtasks", "/Query", "/FO", "CSV", "/NH"])
    for line in listed.stdout.splitlines() if listed else []:
        name = line.split(",")[0].strip('"')
        if SERVICE_TASK in name:
            return name
    return None


def screenshot(name):
    """The whole screen to `name` (PNG), by PowerShell and System.Drawing; the lab shows only Blowhorn's own window."""
    script = (
        "Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"
        "$b=[System.Windows.Forms.SystemInformation]::VirtualScreen;"
        "$bmp=New-Object System.Drawing.Bitmap $b.Width,$b.Height;"
        "$g=[System.Drawing.Graphics]::FromImage($bmp);"
        "$g.CopyFromScreen($b.Left,$b.Top,0,0,$bmp.Size);"
        f"$bmp.Save('{name}');"
    )
    done = run(["powershell", "-NoProfile", "-Command", script])
    return bool(done and done.returncode == 0 and Path(name).is_file())


def start_menu_shortcut():
    """The Start menu entry the installer makes (what the how-to's step 'Open Blowhorn from the Start menu' needs)."""
    folder = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    return any(path.name.lower() in ("blowhorn.lnk",) for path in folder.rglob("*.lnk")) if folder.is_dir() else False


def apps_list_entry():
    """Whether Settings, Apps, Installed apps would list Blowhorn: a per-user uninstall entry with its name."""
    done = run(["reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall", "/s", "/f", "Blowhorn", "/d"])
    return bool(done and done.returncode == 0 and "DisplayName" in done.stdout)


def notify_icon_registered():
    """Whether Windows 11 lists a notification-area icon for the installed app: the shell records every app that has
    created one under HKCU\\Control Panel\\NotifyIconSettings with its executable path. A count only leaves here."""
    script = (
        "$k='HKCU:\\Control Panel\\NotifyIconSettings'; if(Test-Path $k){"
        "(Get-ChildItem $k | Get-ItemProperty | Where-Object { $_.ExecutablePath -like '*Blowhorn*' } | Measure-Object).Count"
        "}else{ 'none' }"
    )
    done = run(["powershell", "-NoProfile", "-Command", script])
    text = (done.stdout.strip().splitlines() or ["none"])[-1] if done else "none"
    return text if text == "none" or text.isdigit() else "unreadable"


def app_windows():
    """Titles of the visible top-level windows of the app (a bare count and the titles it shows)."""
    done = run(["powershell", "-NoProfile", "-Command", "Get-Process -Name Blowhorn -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle } | ForEach-Object { $_.MainWindowTitle }"])
    return [line.strip() for line in (done.stdout.splitlines() if done else []) if line.strip()]


class ProfilesCloud:
    """A loopback stand-in Cloud answering `GET /api/profiles` with one made-up profile and 404 for anything else."""

    def __init__(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path.split("?", 1)[0] == "/api/profiles":
                    body = json.dumps(PROFILES).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_error(404)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


def engine_json(engine, words, env):
    """`blowhorn <words> --json` parsed, or None. Nothing it prints leaves here."""
    done = run([str(engine), *words, "--json"], env=env)
    if not done or done.returncode != 0:
        return None
    try:
        return json.loads(done.stdout)
    except ValueError:
        return None


def chrome_status(engine, env):
    """(installed, has a version, running, profile list read) from `chrome status --json`, all False when unreadable."""
    status = engine_json(engine, ["chrome", "status"], env) or {}
    version = status.get("version") or ""
    return (
        status.get("installed") is True,
        bool(re.fullmatch(r"\d+\.\d+\.\d+\.\d+", version)),
        status.get("running"),
        (status.get("local_state") or {}).get("state") == "ok",
    )


def chrome_commands(engine, profile, root, pipe):
    """The engine's Chrome commands against the lab's running Chrome (see the module's docstring)."""
    deadline = time.monotonic() + LOCAL_STATE_WAIT_S
    while time.monotonic() < deadline and not (profile / "Local State").is_file():
        time.sleep(2)
    cloud = ProfilesCloud()
    env = dict(
        os.environ,
        BLOWHORN_CHROME_DATA_DIR=str(profile),
        BLOWHORN_CHROME_BINDINGS_FILE=str(root / "bindings" / "chrome-bindings.json"),
        BLOWHORN_CLOUD_API_BASE=cloud.base,
        BLOWHORN_CLOUD_TOKEN="lab-token",
        BLOWHORN_CLOUD_ORGANIZATION=ORGANIZATION,
        BLOWHORN_CLOUD_CONFIG_DIR=str(root / "cloud"),
        BLOWHORN_HOST_NAME="lab",
        BLOWHORN_NO_PLATFORM_HOSTS="1",
    )
    try:
        installed, versioned, running, listed = chrome_status(engine, env)
        ok = say("chrome status: chrome installed", installed)
        ok &= say("chrome status: chrome's version read", versioned)
        ok &= say("chrome status: the running chrome is seen running", running is True, f"running {running}")
        ok &= say("chrome status: the profile list is read", listed)
        profiles = engine_json(engine, ["chrome", "profiles"], env) or {}
        directories = [row.get("directory") for row in profiles.get("profiles") or []]
        ok &= say("chrome profiles lists the Default profile", "Default" in directories)
        mapped = engine_json(engine, ["chrome", "map", LAB_PROFILE, "Default"], env) or {}
        ok &= say("chrome map writes the mapping", (mapped.get("binding") or {}).get("directory") == "Default")
        ok &= say("chrome map hands the pairing page to chrome", (mapped.get("pairing") or {}).get("opened") is True)
        seen = False
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline and not seen:
            targets = pipe.call("Target.getTargets") or {}
            urls = [t.get("url", "") for t in (targets.get("result") or {}).get("targetInfos", [])]
            seen = any(url.startswith(PAIRING_PREFIX) for url in urls)
            if not seen:
                time.sleep(1)
        ok &= say("the pairing page opened in the running chrome", seen)
        return ok, env
    finally:
        cloud.stop()


def host_running():
    done = run(["tasklist", "/FI", f"IMAGENAME eq {HOST_PROGRAM}", "/NH"])
    return bool(done and HOST_PROGRAM.lower() in done.stdout.lower())


def main(installer):
    root = Path(tempfile.mkdtemp(prefix="blowhorn-lab-"))
    app = root / "app"
    profile = root / "chrome-profile"
    app.mkdir()
    profile.mkdir()
    ok = say("chrome installed", CHROME.is_file())
    installed = run([installer, "/S", f"/D={app}"])
    if installed is None or installed.returncode != 0:
        # The installer very rarely exits at once with an access violation (0xC0000005); say so, wait out any leftover
        # installer process, and try the folder once more so a flake does not hide what the rest of the lab shows.
        first = "no result" if installed is None else f"{installed.returncode & 0xFFFFFFFF:#x}"
        print(f"lab: install attempt 1 failed (exit {first}); trying again", flush=True)
        time.sleep(10)
        shutil.rmtree(app, ignore_errors=True)
        app.mkdir()
        installed = run([installer, "/S", f"/D={app}"])
    ok &= say("install", installed is not None and installed.returncode == 0, "no result" if installed is None else f"exit {installed.returncode}")
    engine = app / "resources" / "engine" / "bin" / "blowhorn.exe"
    extension = app / "resources" / "engine" / "extension"
    ok &= say("extension folder shipped", (extension / "manifest.json").is_file())
    ok &= say("the installer made a Start menu entry", start_menu_shortcut())
    ok &= say("Settings lists the app under Installed apps", apps_list_entry())
    if not (ok and engine.is_file()):
        return 1
    # A crash probe for `schedule status` on Windows (exit 101 is a Rust panic): which line, which message.
    probe = run([str(engine), "schedule", "status", "--json"], env={**os.environ, "USERPROFILE": str(root), "HOME": str(root)})
    if probe is not None:
        print(f"lab: schedule status exit {probe.returncode & 0xFFFFFFFF:#x}", flush=True)
        sys.path.insert(0, str(Path(__file__).parent))
        import smoke

        found = smoke.panic_lines(probe.stderr)
        if found:
            print(f"lab: schedule status panic: {found[0]} {found[1]}".rstrip(), flush=True)
    # The installed app on its own: does it register the native host by itself shortly after it starts?
    # (Before any explicit registration, so only the app can have written the key.)
    app_exe = next(iter(app.glob("Blowhorn.exe")), None)
    if app_exe is not None:
        run(["reg", "delete", HOST_KEY, "/f"])
        launched = subprocess.Popen([str(app_exe)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        key_seen = False
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline and not key_seen:
            time.sleep(4)
            done = run(["reg", "query", HOST_KEY, "/ve"])
            key_seen = bool(done and done.returncode == 0)
        ok &= say("the app registered the native host by itself", key_seen)
        # The app also sets the background service's per-user task (start at sign-in); give it a minute more.
        task_name = None
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline and task_name is None:
            task_name = service_task()
            if task_name is None:
                time.sleep(4)
        ok &= say("the app set the background service task by itself", task_name is not None)
        titles = app_windows()
        ok &= say("the app shows a window", bool(titles))
        print("lab: window titles:", [re.sub(r"[^A-Za-z0-9 .,:'()_-]", "", t)[:60] for t in titles][:3], flush=True)
        # The blowhorn:// link (the sign-in answer page's Return to Blowhorn, the extension's setup links) needs the
        # app registered as its handler for this user; read its command back, a label and ok or failed only.
        handler = run(["reg", "query", r"HKCU\Software\Classes\blowhorn\shell\open\command", "/ve"])
        ok &= say("the app is registered for blowhorn:// links", bool(handler and handler.returncode == 0 and "Blowhorn" in handler.stdout))
        # Closing the window is what a person does first: does the app stay in the tray, or quit?
        run(["powershell", "-NoProfile", "-Command", "Get-Process -Name Blowhorn -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | ForEach-Object { [void]$_.CloseMainWindow() }"])
        time.sleep(6)
        still = run(["powershell", "-NoProfile", "-Command", "(Get-Process -Name Blowhorn -ErrorAction SilentlyContinue | Measure-Object).Count"])
        left = (still.stdout.strip() if still else "?")[:6]
        ok &= say("the app keeps running after its window is closed", left.isdigit() and int(left) >= 1, f"{left} processes left")
        icons = notify_icon_registered()
        ok &= say("the shell recorded a notification-area icon for the app", icons.isdigit() and int(icons) >= 1, f"count {icons}")
        shots = os.environ.get("LAB_SCREENSHOT_DIR")
        if shots:
            Path(shots).mkdir(parents=True, exist_ok=True)
            say("screenshot taken", screenshot(str(Path(shots) / "app.png")))
        run(["taskkill", "/F", "/T", "/PID", str(launched.pid)])
        run(["taskkill", "/F", "/IM", "Blowhorn.exe", "/T"])
    else:
        say("app executable found", False)
    registered = run([str(engine), "chrome", "extension-install", "--json"])
    ok &= say("host registration", bool(registered and registered.returncode == 0))
    pipe = None
    try:
        pipe = Pipe(
            [
                str(CHROME),
                f"--user-data-dir={profile}",
                "--no-first-run",
                "--no-default-browser-check",
                "--mute-audio",
                "--enable-unsafe-extension-debugging",
                "--remote-debugging-pipe",
                "about:blank",
            ]
        )
        loaded = pipe.call("Extensions.loadUnpacked", {"path": str(extension)})
        error = (loaded or {}).get("error", {}).get("message", "") if loaded else "no answer"
        ok &= say("extension loaded", bool(loaded and "result" in loaded), re.sub(r"[^A-Za-z0-9 .,:'()_-]", "", error)[:160])
        deadline = time.monotonic() + HOST_WAIT_S
        seen = False
        while time.monotonic() < deadline and not seen:
            seen = host_running()
            if not seen:
                time.sleep(2)
        ok &= say("chrome started the native host", seen)
        commands_ok, status_env = chrome_commands(engine, profile, root, pipe)
        ok &= commands_ok
        pipe.stop()
        pipe = None
        # Chrome lets go of its tree's lockfile as it exits.
        stopped = False
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline and not stopped:
            stopped = chrome_status(engine, status_env)[2] is False
            if not stopped:
                time.sleep(2)
        ok &= say("chrome status: a stopped chrome is seen not running", stopped)
    except OSError as error:
        ok &= say("chrome driven over the pipe", False, type(error).__name__)
    finally:
        if pipe:
            pipe.stop()
        uninstaller = next(iter(sorted(app.glob("Uninstall*.exe"))), None)
        if uninstaller:
            run([str(uninstaller), "/S", f"_?={app}"])
            # What the app and the explicit registration left for the uninstaller to remove.
            key_left = run(["reg", "query", HOST_KEY, "/ve"])
            ok &= say("uninstall removed the native host registration", not (key_left and key_left.returncode == 0))
            ok &= say("uninstall removed the service task", service_task() is None)
            ok &= say("uninstall removed the Start menu entry and the Installed apps entry", not start_menu_shortcut() and not apps_list_entry())
        run(["reg", "delete", HOST_KEY, "/f"])
        leftover = service_task()
        if leftover:
            run(["schtasks", "/Delete", "/TN", leftover, "/F"])
    print(f"lab: {'all ok' if ok else 'something failed'}")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: chrome_lab.py <installer.exe>", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
